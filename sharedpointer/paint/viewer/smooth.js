/* Offline headless compositor. Uses exactly the same 160 Hz motion tables
   and 360 Hz pen timeline as the original interactive viewer. No npm deps. */
"use strict";
const fs = require("fs"),
  { spawn } = require("child_process"),
  { once } = require("events"),
  assert = require("assert");
process.chdir(process.argv[2]);
const read = (n) => fs.readFileSync(n);
const q = JSON.parse(read("config.json"));
const {
    width: w,
    height: h,
    box: [X, Y, R, B],
    fps,
    seconds,
  } = q,
  W = R - X,
  H = B - Y;
const TraceFormat = {
  atlas: q.atlas,
  width: W,
  height: H,
  x: X,
  y: Y,
  styles: q.styles,
};
const TraceScene = require("./engine.js")(TraceFormat);
const as32 = (b) => new Uint32Array(b.buffer, b.byteOffset, b.byteLength / 4);
const windowPixels = read("window.raw"),
  ref = read("paper.raw"),
  original = Buffer.from(windowPixels);
assert(ref.length === W * H * 4 && original.length === w * h * 4);
const data = TraceScene.recording(read("actions.jsonl").toString("utf8"));
const { model, steps, rate } = TraceScene.timeline(data, as32(ref), seconds);
const tracks = model.tracks;
const chrome = q.samples.length ? read("chrome.raw") : null;
const glyphs = new Map(),
  lastCoordinates = new Map();
for (const tr of tracks) {
  const variants = q.sprites[tr.key].map(([file, sw, sh, hx, hy]) => {
    const bgra = read(file),
      points = [];
    for (let i = 0; i < sw * sh; i++) {
      const a = bgra[i * 4 + 3];
      if (a)
        points.push(
          (((i / sw) | 0) - hy) * w + (i % sw) - hx,
          bgra[i * 4 + 2],
          bgra[i * 4 + 1],
          bgra[i * 4],
          a,
        );
    }
    return { sw, sh, hx, hy, points: new Int32Array(points) };
  });
  glyphs.set(tr.key, variants);
}
const paper = as32(windowPixels);
for (let j = 0; j < H; j++) {
  const k = (Y + j) * w + X;
  assert(
    windowPixels
      .subarray(k * 4, (k + W) * 4)
      .equals(ref.subarray(j * W * 4, (j + 1) * W * 4)),
  );
  paper.fill(0xffffffff, k, k + W);
}
const out = Buffer.allocUnsafe(w * h * 4),
  frameCount = fps * seconds,
  clamp = (t) => Math.max(0, Math.min(1, t));
const ease = (t) => {
  let x = clamp(t);
  return x * x * (3 - 2 * x);
};
let next = 0,
  lastSample = -1,
  visibleFrames = 0,
  overlapFrames = 0,
  poses = 0,
  peak = 0;
function updateInk(t) {
  while (next <= Math.round(t * rate) && next < steps.length) {
    const a = steps[next++];
    for (let k = 0; k < a.length; k += 2) {
      const i = a[k];
      paper[Y * w + X + i + Math.floor(i / W) * (w - W)] = a[k + 1];
    }
  }
  if (!chrome) return;
  const s =
    t >= seconds - 1.8
      ? q.samples.length
      : Math.floor(clamp((t - 0.8) / (seconds - 3.0)) * (q.samples.length - 1));
  if (lastSample === s) return;
  lastSample = s;
  let z = s * q.rects.reduce((n, [x, y, a, b]) => n + a * b * 4, 0);
  for (const [x, y, sw, sh] of q.rects)
    for (let row = 0; row < sh; row++) {
      const k = ((y + row) * w + x) * 4;
      if (s === q.samples.length) original.copy(windowPixels, k, k, k + sw * 4);
      else chrome.copy(windowPixels, k, z, z + sw * 4);
      z += sw * 4;
    }
}
function pointers(t) {
  const placed = [];
  let changed = 0;
  for (const [i, tr] of tracks.entries()) {
    const alpha =
      ease((t - 0.02 - (i % 5) * 0.09) / 0.26) *
      (1 - ease((t - tr.leave - 0.15) / 0.5));
    if (alpha < 0.001) continue;
    const u = t * tr.rate,
      k = Math.floor(u),
      a = u - k;
    const x = X + Math.round(tr.x[k] * (1 - a) + tr.x[k + 1] * a),
      y = Y + Math.round(tr.y[k] * (1 - a) + tr.y[k + 1] * a);
    const offset = y * w + x;
    if (lastCoordinates.get(tr.key) !== offset) changed++;
    lastCoordinates.set(tr.key, offset);
    const variants = glyphs.get(tr.key);
    let chosen = null,
      best = Infinity,
      bb;
    for (let n = 0; n < 4; n++) {
      const sprite = variants[n];
      const { sw, sh, hx, hy } = sprite,
        l = x - hx,
        d = y - hy;
      if (l < 0 || d < 0 || l + sw > w || d + sh > h) continue;
      const x0 = l + 9,
        x1 = l + sw - 9,
        y0 = d + 9,
        y1 = d + sh - 9;
      let cost = n * 350 + (tr.side === n ? -600 : 0);
      for (const [a, b, r, s] of placed)
        cost +=
          Math.max(0, Math.min(x1, r) - Math.max(x0, a)) *
          Math.max(0, Math.min(y1, s) - Math.max(y0, b));
      if (cost < best) {
        chosen = sprite;
        best = cost;
        bb = [x0, y0, x1, y1, n];
      }
    }
    assert(chosen, "No valid space for cursor " + tr.key);
    tr.side = bb[4];
    placed.push(bb);
    const pts = chosen.points;
    for (let j = 0; j < pts.length; j += 5) {
      const p = (offset + pts[j]) * 4;
      const inv = 1 - (alpha * pts[j + 4]) / 255;
      out[p] = Math.min(255, (pts[j + 1] * alpha + out[p] * inv + 0.5) | 0);
      out[p + 1] = Math.min(
        255,
        (pts[j + 2] * alpha + out[p + 1] * inv + 0.5) | 0,
      );
      out[p + 2] = Math.min(
        255,
        (pts[j + 3] * alpha + out[p + 2] * inv + 0.5) | 0,
      );
    }
  }
  if (placed.length === tracks.length) visibleFrames++;
  if (changed >= 2) overlapFrames++;
  peak = Math.max(peak, placed.length);
  poses += changed;
}
async function run() {
  const [dw, dh] = q.size;
  const filters =
    "crop=trunc(iw/2)*2:trunc(ih/2)*2" +
    (dw !== w - (w % 2) || dh !== h - (h % 2)
      ? ",scale=" + dw + ":" + dh + ":flags=lanczos"
      : "") +
    ",setsar=1";
  const codec = q.hw
    ? [
        "-c:v",
        "h264_nvenc",
        "-preset",
        "p4",
        "-rc",
        "constqp",
        "-qp",
        "14",
        "-bf",
        "2",
      ]
    : ["-c:v", "libx264", "-threads", "9", "-preset", "veryfast", "-crf", "14"];
  const ff = spawn(
    q.ffmpeg,
    [
      "-y",
      "-v",
      "error",
      "-f",
      "rawvideo",
      "-pixel_format",
      "rgba",
      "-video_size",
      w + "x" + h,
      "-framerate",
      String(fps),
      "-i",
      "pipe:0",
      "-an",
      "-filter_threads",
      "6",
      "-vf",
      filters,
      "-pix_fmt",
      "yuv420p",
      ...codec,
      "-g",
      String(2 * fps),
      "-movflags",
      "+faststart",
      q.output,
    ],
    { stdio: ["pipe", "ignore", "inherit"], windowsHide: true },
  );
  const end = once(ff, "exit");
  for (let i = 0; i < frameCount; i++) {
    updateInk(i / fps);
    windowPixels.copy(out);
    pointers(i / fps);
    if (!ff.stdin.write(out)) await once(ff.stdin, "drain");
  }
  ff.stdin.end();
  const [status] = await end;
  assert.strictEqual(status, 0);
  assert(
    windowPixels.equals(original),
    "Final frame diverges from the saved, unmodified Paint client.",
  );
  assert(peak === tracks.length);
  console.log(
    JSON.stringify({
      source: "MCP strokes, per-agent retiming on native Paint client",
      timeline_hz: rate,
      cursor_hz: tracks[0].rate,
      all_visible_frames: visibleFrames,
      multi_motion_frames: overlapFrames,
      distinct_pointer_positions: poses,
      final_pixels_match: true,
    }),
  );
}
run().catch((e) => {
  console.error(e);
  process.exit(1);
});
