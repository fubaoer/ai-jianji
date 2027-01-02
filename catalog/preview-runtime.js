const params = new URLSearchParams(window.location.search);
const specId = params.get("spec") || "split-screen";
const renderMode = params.get("render") === "1";
const stage = document.getElementById("preview-stage");

const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));
const progress = (time, start, end) => clamp((time - start) / (end - start));
const smooth = (value) => {
  const t = clamp(value);
  return t * t * (3 - 2 * t);
};

function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function addChrome(root) {
  root.append(
    node("div", "demo-badge", "示意动画"),
    node("div", "demo-note", "代码生成 · 非剪映导出")
  );
}

function person() {
  const wrapper = node("div", "person");
  wrapper.append(
    node("div", "person-body"),
    node("div", "person-head"),
    node("div", "person-hair")
  );
  return wrapper;
}

function buildSplit(spec) {
  const root = node("div", "scene split-scene");
  const top = node("div", "split-pane split-top");
  const bottom = node("div", "split-pane split-bottom");
  const topBackdrop = node("div", "video-backdrop");
  topBackdrop.append(node("div", "video-grid"), person(), node("div", "pane-label", "主视频"));
  const caption = node("div", "video-caption", "");
  top.append(topBackdrop, caption);

  const photo = node("div", "photo-card");
  photo.append(
    node("div", "photo-sun"),
    node("div", "photo-mountain back"),
    node("div", "photo-mountain"),
    node("div", "pane-label", "图片")
  );

  const summary = node("div", "summary-board");
  summary.append(node("h2", "", spec.summary.title));
  for (const item of spec.summary.items) {
    const row = node("div", "summary-row");
    row.append(node("span", "summary-dot"), node("span", "", item));
    summary.append(row);
  }
  bottom.append(photo, summary);
  root.append(top, bottom, node("div", "split-divider"));
  addChrome(root);

  return {
    root,
    update(time) {
      const enterTop = smooth(progress(time, 0.05, 0.48));
      const enterBottom = smooth(progress(time, 0.25, 0.72));
      top.style.opacity = String(enterTop);
      top.style.transform = `translateY(${(1 - enterTop) * -28}px)`;
      bottom.style.opacity = String(enterBottom);
      bottom.style.transform = `translateY(${(1 - enterBottom) * 28}px)`;

      const switchToSummary = smooth(progress(time, 1.55, 1.95));
      photo.style.opacity = String(1 - switchToSummary);
      photo.style.transform = `scale(${1 - switchToSummary * 0.025})`;
      summary.style.opacity = String(switchToSummary);
      summary.style.transform = `translateY(${(1 - switchToSummary) * 18}px)`;

      const cue = spec.captions.find((item) => time >= item.start && time < item.end);
      caption.textContent = cue ? cue.text : "";
      const captionIn = cue ? smooth(progress(time, cue.start, cue.start + 0.18)) : 0;
      caption.style.opacity = String(captionIn);
      caption.style.transform = `translateY(${(1 - captionIn) * 8}px)`;

      const divider = root.querySelector(".split-divider");
      divider.style.opacity = String(0.55 + 0.35 * Math.sin((time / spec.duration) * Math.PI));
    },
  };
}

function buildKeywordCaptions(spec) {
  const root = node("div", "scene keyword-scene");
  const personWrapper = person();
  personWrapper.className = "keyword-person";
  const trackBadges = node("div", "track-badges");
  trackBadges.append(
    node("div", "track-badge accent", "强调词轨"),
    node("div", "track-badge", "正文轨")
  );
  const emphasis = node("div", "emphasis-text", "");
  const caption = node("div", "keyword-caption", "");
  const dots = node("div", "palette-dots");
  for (const color of ["#4DA3FF", "#FF5A4A", "#FFD400"]) {
    const dot = node("span", "palette-dot");
    dot.style.background = color;
    dots.append(dot);
  }
  root.append(personWrapper, trackBadges, emphasis, caption, dots);
  addChrome(root);

  return {
    root,
    update(time) {
      const cue = spec.captions.find((item) => time >= item.start && time < item.end);
      if (!cue) return;
      emphasis.textContent = cue.keyword;
      emphasis.style.color = cue.color;
      caption.textContent = cue.body;
      const local = time - cue.start;
      const appear = smooth(progress(local, 0.02, 0.22));
      emphasis.style.opacity = String(appear);
      emphasis.style.transform = `translateY(${(1 - appear) * 10}px)`;
      caption.style.opacity = String(0.86 + 0.14 * appear);
    },
  };
}

const builders = {
  "split-screen": buildSplit,
  "keyword-captions": buildKeywordCaptions,
};

async function main() {
  const response = await fetch(`preview-specs/${specId}.json`);
  if (!response.ok) throw new Error(`Preview spec not found: ${specId}`);
  const spec = await response.json();
  const builder = builders[spec.kind];
  if (!builder) throw new Error(`Unknown preview kind: ${spec.kind}`);

  document.documentElement.style.setProperty("--preview-w", `${spec.width}px`);
  document.documentElement.style.setProperty("--preview-h", `${spec.height}px`);
  stage.style.width = `${spec.width}px`;
  stage.style.height = `${spec.height}px`;

  const scene = builder(spec);
  stage.replaceChildren(scene.root);
  window.setPreviewTime = (time) => scene.update(time);
  window.setPreviewTime(0);
  window.previewReady = true;

  if (!renderMode) {
    const started = performance.now();
    const tick = (now) => {
      const time = ((now - started) / 1000) % spec.duration;
      window.setPreviewTime(time);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}

main().catch((error) => {
  stage.textContent = `预览加载失败：${error.message}`;
  stage.dataset.error = "true";
});
