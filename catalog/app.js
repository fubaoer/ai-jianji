(function () {
  "use strict";

  const catalog = window.AI_JIANJI_CATALOG;
  if (!catalog || !Array.isArray(catalog.components)) {
    document.body.textContent = "组件目录数据加载失败。";
    return;
  }

  const components = catalog.components;
  const grid = document.getElementById("component-grid");
  const filters = document.getElementById("category-filters");
  const stats = document.getElementById("catalog-stats");
  const search = document.getElementById("component-search");
  const emptyState = document.getElementById("empty-state");
  const dialog = document.getElementById("component-dialog");
  const dialogContent = document.getElementById("dialog-content");
  const dialogClose = document.getElementById("dialog-close");

  const state = {
    category: "全部",
    query: "",
  };

  const statusText = {
    ready: "可用",
    partial: "部分可用",
    prototype: "已实测原型",
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function statusLabel(status) {
    return statusText[status] || status;
  }

  function repositoryFileUrl(reference) {
    if (/^[a-z]+:/i.test(reference)) return reference;
    const relativePath = reference.replace(/^(\.\.\/)+/, "");
    return `${catalog.project.repository}/blob/main/${relativePath}`;
  }

  function renderStats() {
    const readyCount = components.filter((item) => item.status === "ready").length;
    const partialCount = components.length - readyCount;
    const categories = new Set(components.map((item) => item.category)).size;
    const values = [
      [components.length, "全部能力"],
      [readyCount, "已可用"],
      [partialCount, "待补全"],
      [categories, "分类"],
    ];
    stats.replaceChildren(
      ...values.map(([value, label]) => {
        const box = el("div", "stat-item");
        box.append(el("strong", "", String(value)), el("span", "", label));
        return box;
      })
    );
  }

  function renderFilters() {
    const categories = ["全部", ...new Set(components.map((item) => item.category))];
    filters.replaceChildren(
      ...categories.map((category) => {
        const button = el("button", "filter-button", category);
        button.type = "button";
        if (category === state.category) button.classList.add("active");
        button.addEventListener("click", () => {
          state.category = category;
          renderFilters();
          renderGrid();
        });
        return button;
      })
    );
  }

  function createMedia(preview, detailed) {
    if (preview.type === "flow") {
      const flow = el("div", "flow-preview");
      (preview.steps || []).forEach((step, index) => {
        flow.append(el("div", "flow-step", step));
        if (index < preview.steps.length - 1) {
          flow.append(el("div", "flow-arrow", "↓"));
        }
      });
      return flow;
    }

    if (preview.type === "video") {
      const video = document.createElement("video");
      video.className = detailed ? "" : "preview-media";
      video.muted = true;
      video.autoplay = true;
      video.loop = true;
      video.playsInline = true;
      video.preload = detailed ? "metadata" : "auto";
      if (preview.poster) video.poster = preview.poster;
      if (detailed) video.controls = true;
      video.addEventListener(
        "canplay",
        () => {
          const playback = video.play();
          if (playback) playback.catch(() => {});
        },
        { once: true }
      );
      if (preview.webm) {
        const webm = document.createElement("source");
        webm.src = preview.webm;
        webm.type = "video/webm";
        video.append(webm);
      }
      const source = document.createElement("source");
      source.src = preview.src;
      source.type = "video/mp4";
      video.append(source);
      return video;
    }

    const img = document.createElement("img");
    img.className = detailed ? "" : "preview-media";
    img.src = preview.src;
    img.alt = "";
    img.loading = "lazy";
    return img;
  }

  function matches(item) {
    if (state.category !== "全部" && item.category !== state.category) {
      return false;
    }
    if (!state.query) return true;
    const haystack = [
      item.name,
      item.summary,
      item.category,
      item.ai_usage,
      ...(item.tags || []),
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(state.query.toLowerCase());
  }

  function makeCard(item) {
    const card = el("article", "component-card");
    const frame = el("div", "preview-frame");
    frame.append(createMedia(item.preview, false));

    const body = el("div", "card-body");
    const meta = el("div", "card-meta");
    meta.append(
      el("span", "category-label", item.category),
      el("span", `status-pill status-${item.status}`, statusLabel(item.status))
    );
    if (item.native_first) {
      meta.append(el("span", "native-pill", "剪映原生优先"));
    }

    const title = el("h2", "card-title", item.name);
    const summary = el("p", "card-summary", item.summary);
    const tagRow = el("div", "tag-row");
    (item.tags || []).forEach((tag) => tagRow.append(el("span", "tag", tag)));

    const actions = el("div", "card-actions");
    actions.append(el("span", "component-id", item.id));
    const button = el("button", "detail-button", "查看详情");
    button.type = "button";
    button.addEventListener("click", () => openDetails(item));
    actions.append(button);

    body.append(meta, title, summary, tagRow, actions);
    card.append(frame, body);
    return card;
  }

  function renderGrid() {
    const filtered = components.filter(matches);
    grid.replaceChildren(...filtered.map(makeCard));
    emptyState.hidden = filtered.length !== 0;
  }

  function makeSection(title, content) {
    const section = el("section", "detail-section");
    section.append(el("h3", "", title), content);
    return section;
  }

  function openDetails(item) {
    dialogContent.replaceChildren();

    const heading = el("div", "detail-heading");
    const meta = el("div", "card-meta");
    meta.append(
      el("span", "category-label", item.category),
      el("span", `status-pill status-${item.status}`, statusLabel(item.status))
    );
    if (item.native_first) {
      meta.append(el("span", "native-pill", "剪映原生优先"));
    }
    heading.append(meta, el("h2", "", item.name), el("p", "", item.summary));

    const hero = el("div", "detail-hero");
    hero.append(createMedia(item.preview, true));

    const usage = el("div", "usage-box");
    usage.append(el("p", "", item.ai_usage));
    const copyButton = el("button", "copy-button", "复制给 AI 的描述");
    copyButton.type = "button";
    copyButton.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(item.ai_usage);
        copyButton.textContent = "已复制";
      } catch (_error) {
        const area = document.createElement("textarea");
        area.value = item.ai_usage;
        document.body.append(area);
        area.select();
        document.execCommand("copy");
        area.remove();
        copyButton.textContent = "已复制";
      }
      window.setTimeout(() => {
        copyButton.textContent = "复制给 AI 的描述";
      }, 1400);
    });
    usage.append(copyButton);

    dialogContent.append(heading, hero, makeSection("给 AI 怎么说", usage));

    if (item.props && item.props.length) {
      const table = el("table", "data-table");
      const head = document.createElement("thead");
      const headRow = document.createElement("tr");
      ["参数", "类型", "默认", "说明"].forEach((label) => {
        headRow.append(el("th", "", label));
      });
      head.append(headRow);
      const body = document.createElement("tbody");
      item.props.forEach((prop) => {
        const row = document.createElement("tr");
        [
          prop.name,
          prop.type,
          prop.default,
          prop.description,
        ].forEach((value) => row.append(el("td", "", value)));
        body.append(row);
      });
      table.append(head, body);
      dialogContent.append(makeSection("参数", table));
    }

    if (item.gallery && item.gallery.length) {
      const gallery = el("div", "gallery-grid");
      item.gallery.forEach((entry) => {
        const figure = el("figure", "gallery-item");
        const img = document.createElement("img");
        img.src = entry.src;
        img.alt = entry.caption || "";
        img.loading = "lazy";
        figure.append(img, el("figcaption", "", entry.caption || ""));
        gallery.append(figure);
      });
      dialogContent.append(makeSection("更多预览", gallery));
    }

    if (item.variants && item.variants.length) {
      const list = el("ul", "variant-list");
      item.variants.forEach((variant) => {
        const row = el("li");
        row.append(
          document.createTextNode(`${variant.name}（${variant.status}）：${variant.description}`)
        );
        list.append(row);
      });
      dialogContent.append(makeSection("支持变体", list));
    }

    if (item.examples && item.examples.length) {
      const list = el("ul", "example-list");
      item.examples.forEach((example) => list.append(el("li", "", example)));
      dialogContent.append(makeSection("使用示例", list));
    }

    if (item.notes && item.notes.length) {
      const list = el("ul", "note-list");
      item.notes.forEach((note) => list.append(el("li", "", note)));
      dialogContent.append(makeSection("说明", list));
    }

    if (item.docs || item.skill || item.preview?.live) {
      const links = el("div", "detail-link-row");
      if (item.preview?.live) {
        const live = el("a", "docs-link", "打开实时 HTML 动画");
        live.href = item.preview.live;
        live.target = "_blank";
        live.rel = "noreferrer";
        links.append(live);
      }
      if (item.docs) {
        const docs = el("a", "docs-link", "查看完整文档");
        docs.href = repositoryFileUrl(item.docs);
        docs.target = "_blank";
        docs.rel = "noreferrer";
        links.append(docs);
      }
      if (item.skill) {
        const skill = el("a", "docs-link", "查看 AI Skill");
        skill.href = repositoryFileUrl(item.skill);
        skill.target = "_blank";
        skill.rel = "noreferrer";
        links.append(skill);
      }
      dialogContent.append(makeSection("文档与 Skill", links));
    }

    dialog.showModal();
    dialog.scrollTop = 0;
  }

  search.addEventListener("input", () => {
    state.query = search.value.trim();
    renderGrid();
  });

  dialogClose.addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });

  renderStats();
  renderFilters();
  renderGrid();
  document.getElementById("catalog-updated").textContent = `更新于 ${catalog.updated}`;
})();
