import { spawnSync } from "node:child_process";
import { createReadStream } from "node:fs";
import {
  copyFile,
  mkdir,
  readFile,
  readdir,
  rm,
  stat,
} from "node:fs/promises";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(scriptDir, "..");
const catalogRoot = path.join(repoRoot, "catalog");
const specsRoot = path.join(catalogRoot, "preview-specs");
const framesRoot = path.join(repoRoot, "output", "preview-frames");

const mimeTypes = {
  ".css": "text/css; charset=utf-8",
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml",
};

function run(command, args) {
  const result = spawnSync(command, args, {
    cwd: repoRoot,
    encoding: "utf8",
    stdio: "pipe",
  });
  if (result.status !== 0) {
    throw new Error(
      `${command} failed (${result.status})\n${result.stderr || result.stdout}`
    );
  }
}

function startServer() {
  const server = http.createServer(async (request, response) => {
    try {
      const pathname = decodeURIComponent(
        new URL(request.url || "/", "http://127.0.0.1").pathname
      );
      const relative = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
      const target = path.resolve(catalogRoot, relative);
      if (!target.startsWith(catalogRoot + path.sep) && target !== catalogRoot) {
        response.writeHead(403);
        response.end("Forbidden");
        return;
      }
      const info = await stat(target);
      if (!info.isFile()) throw new Error("Not a file");
      response.writeHead(200, {
        "Content-Type": mimeTypes[path.extname(target).toLowerCase()] || "application/octet-stream",
        "Cache-Control": "no-store",
      });
      createReadStream(target).pipe(response);
    } catch {
      response.writeHead(404);
      response.end("Not found");
    }
  });

  return new Promise((resolve) => {
    server.listen(0, "127.0.0.1", () => {
      resolve({ server, port: server.address().port });
    });
  });
}

async function renderSpec(browser, baseUrl, specPath) {
  const spec = JSON.parse(await readFile(specPath, "utf8"));
  const assetDir = path.join(catalogRoot, "assets", spec.id);
  const frameDir = path.join(framesRoot, spec.id);
  await mkdir(assetDir, { recursive: true });
  await rm(frameDir, { recursive: true, force: true });
  await mkdir(frameDir, { recursive: true });

  const page = await browser.newPage({
    viewport: { width: spec.width, height: spec.height },
    deviceScaleFactor: 1,
  });
  await page.goto(`${baseUrl}/preview.html?spec=${encodeURIComponent(spec.id)}&render=1`, {
    waitUntil: "networkidle",
  });
  await page.waitForFunction(() => window.previewReady === true);

  const frameCount = Math.round(spec.duration * spec.fps);
  for (let index = 0; index < frameCount; index += 1) {
    const time = index / spec.fps;
    await page.evaluate((value) => window.setPreviewTime(value), time);
    await page.screenshot({
      path: path.join(frameDir, `frame-${String(index).padStart(4, "0")}.png`),
      type: "png",
    });
  }

  const posterIndex = Math.min(
    frameCount - 1,
    Math.max(0, Math.round((spec.posterTime || spec.duration * 0.4) * spec.fps))
  );
  await copyFile(
    path.join(frameDir, `frame-${String(posterIndex).padStart(4, "0")}.png`),
    path.join(assetDir, "preview.png")
  );
  await page.close();

  const inputPattern = path.join(frameDir, "frame-%04d.png");
  run("ffmpeg", [
    "-hide_banner",
    "-loglevel",
    "error",
    "-y",
    "-framerate",
    String(spec.fps),
    "-i",
    inputPattern,
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "19",
    "-preset",
    "medium",
    "-movflags",
    "+faststart",
    path.join(assetDir, "preview.mp4"),
  ]);
  run("ffmpeg", [
    "-hide_banner",
    "-loglevel",
    "error",
    "-y",
    "-framerate",
    String(spec.fps),
    "-i",
    inputPattern,
    "-c:v",
    "libvpx-vp9",
    "-b:v",
    "0",
    "-crf",
    "32",
    "-pix_fmt",
    "yuv420p",
    "-row-mt",
    "1",
    "-an",
    path.join(assetDir, "preview.webm"),
  ]);
  run("ffmpeg", [
    "-hide_banner",
    "-loglevel",
    "error",
    "-y",
    "-framerate",
    String(spec.fps),
    "-i",
    inputPattern,
    "-filter_complex",
    "fps=15,scale=360:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4",
    "-loop",
    "0",
    path.join(assetDir, "preview.gif"),
  ]);

  await rm(frameDir, { recursive: true, force: true });
  console.log(`rendered ${spec.id}: ${frameCount} frames`);
}

async function main() {
  const onlyArg = process.argv.find((item) => item.startsWith("--only="));
  const only = onlyArg ? onlyArg.slice("--only=".length).split(",") : null;
  const specFiles = (await readdir(specsRoot))
    .filter((name) => name.endsWith(".json"))
    .filter((name) => !only || only.includes(path.basename(name, ".json")))
    .sort();
  if (specFiles.length === 0) {
    throw new Error("No preview specs matched.");
  }

  const { server, port } = await startServer();
  const browser = await chromium.launch({
    channel: process.env.PLAYWRIGHT_CHANNEL || "chrome",
    headless: true,
  });
  try {
    for (const name of specFiles) {
      await renderSpec(browser, `http://127.0.0.1:${port}`, path.join(specsRoot, name));
    }
  } finally {
    await browser.close();
    await new Promise((resolve) => server.close(resolve));
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
