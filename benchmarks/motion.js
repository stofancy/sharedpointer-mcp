// Sample the exporter's actual tracks, without capturing a desktop or encoding video.
"use strict";
const fs = require("node:fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const scene = require("../sharedpointer/paint/viewer/engine.js")({
  atlas: true,
  width: 3072,
  height: 1536,
  styles: input.styles,
});
const data = scene.recording(input.lines);
const fps = 60,
  seconds = 46,
  first = fps * 2,
  end = fps * 43;
const baseline = scene.build(data, "together", seconds);
const unfiltered = scene.build(data, "together", seconds, { smooth: false });
const ordered = scene.build(data, "order", seconds);
function distance([x, y], [a, b]) {
  return Math.hypot(x - a, y - b);
}
function p95(numbers) {
  numbers.sort((a, b) => a - b);
  return +numbers[Math.ceil(numbers.length * 0.95) - 1].toFixed(2);
}
function sample(model, sampleHz = fps) {
  const acceleration = [],
    distanceToUnfiltered = [];
  let active = 0,
    moving = 0,
    changed = 0,
    simultaneous = 0;
  const prev = new Map(),
    velocity = new Map();
  for (let i = first - 2; i < end; i++) {
    const t = i / fps,
      shown = sampleHz === fps ? t : Math.floor(t * sampleHz) / sampleHz;
    let movers = 0;
    for (const [index, tr] of model.tracks.entries()) {
      const point = scene.position(tr, shown);
      const previous = prev.get(tr.key) || point;
      const dx = point[0] - previous[0],
        dy = point[1] - previous[1];
      if (i >= first) {
        if (dx || dy) movers++;
        const speed = velocity.get(tr.key);
        acceleration.push(distance([dx, dy], speed));
        if (model !== ordered)
          distanceToUnfiltered.push(
            distance(point, scene.position(unfiltered.tracks[index], t)),
          );
      }
      velocity.set(tr.key, [dx, dy]);
      prev.set(tr.key, point);
    }
    if (i >= first) {
      active++;
      moving += movers;
      changed += Number(movers > 0);
      simultaneous += Number(movers > 1);
    }
  }
  return {
    changed_frames_per_second: +((fps * changed) / active).toFixed(2),
    mean_movers: +(moving / active).toFixed(2),
    multi_motion_pct: +((100 * simultaneous) / active).toFixed(2),
    p95_velocity_change_px_per_frame2: p95(acceleration),
    p95_offset_from_raw_px: distanceToUnfiltered.length
      ? p95(distanceToUnfiltered)
      : null,
  };
}
console.log(
  JSON.stringify({
    default: sample(baseline),
    without_smoothing: sample(unfiltered),
    ordered_timing: sample(ordered),
    hold_11hz: sample(baseline, 11),
  }),
);
