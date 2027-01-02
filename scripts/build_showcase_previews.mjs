import { spawnSync } from "node:child_process";
import { createReadStream } from "node:fs";
import { mkdir, rm, stat, writeFile } from "node:fs/promises";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const scriptDir = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(scriptDir, "..");
const catalogRoot = path.join(repoRoot, "catalog");
const framesRoot = path.join(repoRoot, "output", "showcase-preview-frames");
const FPS = 12;
const SKIP = new Set(["keyword-captions", "follow-end-card"]);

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
    throw new Error(`${command} failed (${result.status})\n${result.stderr || result.stdout}`);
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
    server.listen(0, "127.0.0.1", () => resolve({ server, port: server.address().port }));
  });
}

async function renderScene(page, id, duration) {
  const assetDir = path.join(catalogRoot, "assets", id);
  const frameDir = path.join(framesRoot, id);
  await mkdir(assetDir, { recursive: true });
  await rm(frameDir, { recursive: true, force: true });
  await mkdir(frameDir, { recursive: true });

  const frameCount = Math.max(1, Math.round(duration * FPS));
  for (let index = 0; index < frameCount; index += 1) {
    const time = index / FPS;
    const dataUrl = await page.evaluate(
      ({ sceneId, currentTime }) => window.__SHOWCASE_EXPORT__.renderAt(sceneId, currentTime),
      { sceneId: id, currentTime: time }
    );
    const png = Buffer.from(dataUrl.split(",")[1], "base64");
    await writeFile(path.join(frameDir, `frame-${String(index).padStart(4, "0")}.png`), png);
  }

  const posterTime = Math.min(Math.max(0.2, duration * 0.4), Math.max(0.2, duration - 0.1));
  const posterIndex = Math.min(frameCount - 1, Math.round(posterTime * FPS));
  const posterUrl = await page.evaluate(
    ({ sceneId, currentTime }) => window.__SHOWCASE_EXPORT__.renderAt(sceneId, currentTime),
    { sceneId: id, currentTime: posterTime }
  );
  await writeFile(
    path.join(assetDir, "preview.png"),
    Buffer.from(posterUrl.split(",")[1], "base64")
  );

  const inputPattern = path.join(frameDir, "frame-%04d.png");
  run("ffmpeg", [
    "-hide_banner", "-loglevel", "error", "-y",
    "-framerate", String(FPS), "-i", inputPattern,
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
    "-preset", "medium", "-movflags", "+faststart",
    path.join(assetDir, "preview.mp4"),
  ]);
  run("ffmpeg", [
    "-hide_banner", "-loglevel", "error", "-y",
    "-framerate", String(FPS), "-i", inputPattern,
    "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "34",
    "-pix_fmt", "yuv420p", "-row-mt", "1", "-an",
    path.join(assetDir, "preview.webm"),
  ]);
  run("ffmpeg", [
    "-hide_banner", "-loglevel", "error", "-y",
    "-framerate", String(FPS), "-i", inputPattern,
    "-vf", "scale=300:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128:stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4",
    "-loop", "0",
    path.join(assetDir, "preview.gif"),
  ]);
  await rm(frameDir, { recursive: true, force: true });
  console.log(`rendered ${id}: ${frameCount} frames, poster=${posterIndex}`);
}

async function main() {
  await mkdir(framesRoot, { recursive: true });
  const { server, port } = await startServer();
  const browser = await chromium.launch({
    channel: process.env.PLAYWRIGHT_CHANNEL || "chrome",
    headless: true,
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    await page.goto(`http://127.0.0.1:${port}/showcase/index.html?export=1`, {
      waitUntil: "networkidle",
    });
    await page.waitForFunction(() => window.__SHOWCASE_EXPORT__);
    const scenes = await page.evaluate(() => window.__SHOWCASE_EXPORT__.list());
    for (const scene of scenes) {
      if (SKIP.has(scene.id)) continue;
      await renderScene(page, scene.id, scene.duration);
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
