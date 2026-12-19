/* Recorded pencil traces. One cursor per stable contributor, independent of tool process count. */
"use strict";
module.exports = function scene(fmt = {}) {
  const W = fmt.width || 2560,
    H = fmt.height || 1440,
    RATE = 360;
  const atlas = Boolean(fmt.atlas);
  const mix = (a, b, t) => a + (b - a) * t,
    clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const ease = (x) => {
    x = clamp(x);
    return x * x * (3 - 2 * x);
  };
  const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
  const pos = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t)];
  const styleTable = fmt.styles || {
    plan: ["整机俯视", "#7150e9", "Plan"],
    elevations: ["侧视 · 正视", "#0974e6", "Elevations"],
    details: ["局部特写", "#e73c61", "Details"],
    editor: ["主控 · 图注", "#00896c", "Editor"],
  };
  function info(role, i) {
    const a = Object.hasOwn(styleTable, role)
      ? styleTable[role]
      : [role, "hsl(" + ((i * 137.5 + 37) % 360) + ",74%,43%)", role];
    return { key: role, name: a[0], color: a[1], en: a[2] };
  }
  // The journal predates agent_id. In those sessions a role belongs to one agent
  // for the lifetime of the job, even if its MCP connection is re-opened.
  function recording(text) {
    if (text.length > 12000000) throw Error("记录超过 12 MB");
    const rows = text
      .replace(/^\uFEFF/, "")
      .trim()
      .split(/\r?\n/);
    if (rows.length > 20000) throw Error("记录过长");
    let palette,
      ops = [],
      people = new Set(),
      count = 0,
      points = 0,
      pixels = 0;
    const validID = (id) =>
      typeof id === "string" &&
      id.length > 0 &&
      id.length <= 40 &&
      id.trim() === id &&
      !/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/.test(id);
    for (const [n, row] of rows.entries()) {
      const a = JSON.parse(row);
      if (!a || a.seq !== n) throw Error("记录序号不连续");
      if (!n) {
        if (
          a.op !== "prepare" ||
          a.canvas?.[0] !== W ||
          a.canvas?.[1] !== H ||
          !a.palette ||
          typeof a.palette !== "object"
        )
          throw Error("请选择 " + W + " × " + H + " 的画图记录");
        palette = a.palette;
        if (
          Object.keys(palette).length > 128 ||
          Object.values(palette).some(
            (rgb) =>
              !Array.isArray(rgb) ||
              rgb.length !== 3 ||
              rgb.some((c) => !Number.isInteger(c) || c < 0 || c > 255),
          )
        )
          throw Error("调色板无效");
        continue;
      }
      if (
        (a.op === "save" && n === rows.length - 1) ||
        a.op === "visible" ||
        a.op === "color" ||
        (atlas && a.op === "retouch")
      )
        continue;
      const id = a.agent_id ?? a.role;
      if (
        a.op !== "lines" ||
        !validID(id) ||
        !Number.isInteger(a.stage) ||
        !Array.isArray(a.paths) ||
        !a.paths.length ||
        typeof a.color !== "string" ||
        !Object.hasOwn(palette, a.color)
      )
        throw Error("无效的笔画记录");
      people.add(id);
      if (people.size > 64 || (count += a.paths.length) > 40000)
        throw Error("参与者或笔画过多");
      for (const path of a.paths) {
        if (
          !Array.isArray(path) ||
          !path.length ||
          (points += path.length) > 450000
        )
          throw Error("轨迹长度无效");
        let last = path[0];
        for (const p of path) {
          if (
            !Array.isArray(p) ||
            p.length !== 2 ||
            !p.every(Number.isInteger) ||
            p[0] < 0 ||
            p[0] >= W ||
            p[1] < 0 ||
            p[1] >= H
          )
            throw Error("坐标超出画纸");
          pixels += Math.max(
            1,
            Math.abs(p[0] - last[0]),
            Math.abs(p[1] - last[1]),
          );
          if (pixels > 6500000) throw Error("轨迹过长");
          last = p;
        }
      }
      ops.push([id, a.stage, a.color, a.start, a.end, a.paths]);
    }
    if (!count) throw Error("记录里没有笔画");
    return { palette, ops };
  }
  function indexAt(a, v, entry = (x) => x) {
    let l = 0,
      r = a.length;
    while (l < r) {
      const m = (l + r) >> 1;
      if (entry(a[m]) <= v) l = m + 1;
      else r = m;
    }
    return l - 1;
  }
  function table(pts, even = false) {
    let len = 0,
      ts = [0];
    for (let i = 1; i < pts.length; i++) {
      len += even ? 1 : dist(pts[i - 1], pts[i]);
      ts.push(len);
    }
    if (len) for (let i = 0; i < ts.length; i++) ts[i] /= len;
    return { points: pts, ts, len };
  }
  function lookup(tab, t) {
    const a = tab.points;
    if (t <= 0 || a.length === 1) return a[0];
    if (t >= 1) return a[a.length - 1];
    const i = indexAt(tab.ts, t),
      d = tab.ts[i + 1] - tab.ts[i];
    return d ? pos(a[i], a[i + 1], (t - tab.ts[i]) / d) : a[i];
  }
  // Width is simulated in Paint by retracing a shifted contour. During presentation
  // those adjacent passes are revealed together to keep the pointer legible.
  function contours(pts) {
    for (const n of [5, 4]) {
      const m = pts.length / n;
      if (!Number.isInteger(m) || m < 2) continue;
      let ok = true,
        all = [];
      for (let k = 0; k < n && ok; k++) {
        let part = pts.slice(k * m, (k + 1) * m);
        if (k % 2) part.reverse();
        const dx = part[0][0] - pts[0][0],
          dy = part[0][1] - pts[0][1];
        if (Math.abs(dx) > 2 || Math.abs(dy) > 2) {
          ok = false;
          break;
        }
        for (let j = 1; j < m; j++)
          if (part[j][0] - pts[j][0] !== dx || part[j][1] - pts[j][1] !== dy) {
            ok = false;
            break;
          }
        all.push(part);
      }
      if (ok) return all;
    }
    return [pts];
  }
  function gesture(pts, color, num) {
    const strokes = contours(pts);
    const p = strokes[0],
      raw = table(p);
    let x1 = W,
      y1 = H,
      x2 = 0,
      y2 = 0;
    for (const [x, y] of p) {
      x1 = Math.min(x, x1);
      y1 = Math.min(y, y1);
      x2 = Math.max(x, x2);
      y2 = Math.max(y, y2);
    }
    const diag = Math.hypot(x2 - x1, y2 - y1),
      fill = p.length >= 10 && raw.len > 4.6 * diag;
    let spine = raw;
    if (fill) {
      // Follow the centre of each pencil sweep across a shaded patch or letter.
      let arr = [];
      for (let i = 0; i < p.length; i++) {
        let a = 0,
          b = 0,
          count = 0;
        for (
          let j = Math.max(0, i - 4);
          j <= Math.min(i + 4, p.length - 1);
          j++
        ) {
          a += p[j][0];
          b += p[j][1];
          count++;
        }
        arr.push([a / count, b / count]);
      }
      spine = table(arr, true);
    }
    const start = spine.points[0],
      end = spine.points.at(-1);
    const effort = fill
      ? 0.009 + diag * 0.0005 + Math.sqrt(p.length) * 0.005
      : 0.01 + Math.sqrt(diag) * 0.0024 + Math.min(2000, raw.len) * 0.00024;
    return {
      num,
      pts,
      color,
      strokes,
      spine,
      fill,
      start,
      end,
      diag,
      effort: Math.min(effort, 0.55),
    };
  }
  function motion(stroke, t) {
    if (t >= stroke.to) return stroke.end;
    if (t >= stroke.down)
      return lookup(
        stroke.spine,
        clamp((t - stroke.down) / (stroke.to - stroke.down)),
      );
    const u = ease((t - stroke.from) / (stroke.down - stroke.from)),
      a = stroke.prev,
      b = stroke.start;
    const bend = stroke.bend * 4 * u * (1 - u),
      p = pos(a, b, u);
    return [p[0] - (b[1] - a[1]) * bend, p[1] + (b[0] - a[0]) * bend];
  }
  function build(payload, mode, duration, { smooth = true } = {}) {
    const { palette, ops } = payload;
    const tracks = [],
      seen = new Map(),
      list = [];
    for (const [role, stage, color, beg, end, paths] of ops) {
      if (!seen.has(role)) {
        const track = {
          ...info(role, tracks.length),
          commands: [],
          id: tracks.length,
        };
        seen.set(role, track);
        tracks.push(track);
      }
      let track = seen.get(role);
      const group = paths.map((pts) => gesture(pts, color, list.length));
      for (const item of group) {
        item.num = list.length;
        item.stage = stage;
        item.owner = track;
        item.prev = track.commands.at(-1)?.end || item.start;
        item.travel = dist(item.prev, item.start);
        item.glide =
          item.travel < 4
            ? 0.002
            : Math.min(0.57, 0.003 + Math.pow(item.travel / 100, 0.78) * 0.046);
        item.bend =
          ((item.num * 29) % 7 < 4 ? 1 : -1) *
          Math.min(0.073, 26 / Math.max(10, item.travel));
        track.commands.push(item);
        list.push(item);
      }
    }
    tracks.sort(
      (a, b) =>
        Object.keys(styleTable).indexOf(a.key) -
        Object.keys(styleTable).indexOf(b.key),
    );
    const intro = 1.08,
      outro = 2.45,
      span = duration - intro - outro;
    if (mode === "order") {
      let cursor = 0;
      for (const item of list) {
        item.s = cursor;
        cursor += item.effort + item.glide * 0.33;
        item.e = cursor;
      }
      for (const track of tracks) {
        let prev = intro;
        for (const item of track.commands) {
          item.from = prev;
          item.down = intro + ((item.s + item.glide * 0.33) / cursor) * span;
          item.to = intro + (item.e / cursor) * span;
          prev = item.to;
        }
      }
    } else {
      for (let i = 0; i < tracks.length; i++) {
        const tr = tracks[i],
          all = tr.commands;
        // Only split a simple two-round job. Other traces can alternate stages
        // and roles. Their original per-agent pen order must never change.
        const split = all.findIndex((a) => a.stage !== all[0].stage);
        const phases =
          split > 0 &&
          all.slice(split).every((a) => a.stage === all[split].stage)
            ? [all.slice(0, split), all.slice(split)]
            : [all];
        const quota = phases.map((part) =>
          part.reduce((m, a) => m + a.effort + a.glide, 0),
        );
        const sum = quota.reduce((a, b) => a + b, 0);
        const opening = intro + (i % 5) * 0.124,
          finish =
            duration - outro - (tr.key === "plan" ? 0 : 0.15 + (i % 4) * 0.16);
        let base = opening;
        phases.forEach((phase, k) => {
          const ratio =
            phases.length === 2
              ? tr.key === "editor"
                ? 0.875
                : clamp(quota[0] / sum, 0.435, 0.535)
              : 0;
          const end =
            phases.length === 2 && k === 0
              ? atlas
                ? intro + span * 0.46
                : mix(opening, finish, ratio)
              : base +
                (phases.length === 2
                  ? finish - base
                  : ((finish - opening) * quota[k]) / sum);
          const scale = (end - base) / quota[k];
          let t = base;
          for (const a of phase) {
            a.from = t;
            a.down = t + a.glide * scale;
            a.to = a.down + a.effort * scale;
            t = a.to;
          }
          base = end;
        });
      }
    }
    const hz = 160;
    for (const [i, tr] of tracks.entries()) {
      const all = tr.commands;
      tr.a = all[0].from;
      tr.b = all.at(-1).to;
      tr.ordered = mode === "order";
      tr.leave = tr.ordered ? duration - outro : tr.b;
      tr.begin = all[0].start;
      tr.entry = [
        clamp(
          tr.begin[0] + (tr.begin[0] < W / 2 ? -240 : 240),
          atlas ? 24 : -75,
          atlas ? W - 50 : W + 75,
        ),
        clamp(
          tr.begin[1] + (tr.begin[1] < H / 2 ? -155 : 155),
          atlas ? 24 : -60,
          atlas ? H - 58 : H + 60,
        ),
      ];
      const frames = Math.ceil(duration * hz) + 1,
        rawX = new Float32Array(frames),
        rawY = new Float32Array(frames);
      tr.x = new Float32Array(frames);
      tr.y = new Float32Array(frames);
      tr.rate = hz;
      let k = 0;
      for (let j = 0; j < frames; j++) {
        const t = j / hz;
        while (k + 1 < all.length && all[k].to < t) k++;
        let point;
        if (t < tr.a)
          point = pos(
            tr.entry,
            tr.begin,
            ease((t - 0.12 - 0.09 * (i % 5)) / (tr.a - 0.12 - 0.09 * (i % 5))),
          );
        else point = motion(all[k], t);
        rawX[j] = point[0];
        rawY[j] = point[1];
      }
      const radius = smooth ? 22 : 0;
      for (let j = 0; j < frames; j++) {
        let x = 0,
          y = 0,
          m = 0;
        for (let k = -radius; k <= radius; k++) {
          const weight = Math.exp((-k * k) / 94);
          const at = clamp(j + k, 0, frames - 1);
          m += weight;
          x += rawX[at] * weight;
          y += rawY[at] * weight;
        }
        tr.x[j] = x / m;
        tr.y[j] = y / m;
      }
      tr.pulses = [];
      let last = -1;
      for (const a of all)
        if (
          (a.travel >= 115 || a.diag > 180 || !tr.pulses.length) &&
          a.down - last > 0.43
        ) {
          tr.pulses.push(a.down);
          last = a.down;
        }
      tr.count = all.length;
    }
    return { tracks, list, palette };
  }
  function inkTimeline(model, ref, duration) {
    const frames = Array.from(
      { length: Math.ceil(duration * RATE) + 2 },
      () => [],
    );
    const inks = Object.fromEntries(
      Object.entries(model.palette).map(([name, [r, g, b]]) => [
        name,
        (r | (g << 8) | (b << 16) | 0xff000000) >>> 0,
      ]),
    );
    const pix = new Uint32Array(W * H);
    pix.fill(0xffffffff);
    const time = new Uint16Array(W * H);
    function put(x, y, t, c) {
      const p = x + y * W;
      // Two contributors can touch one pixel. Keep that pixel's recorded layer
      // order even when the rest of their strokes are being shown concurrently.
      const tick = Math.max(t, time[p]);
      frames[tick].push(p, c);
      time[p] = tick;
      pix[p] = c;
    }
    for (const a of model.list) {
      const col = inks[a.color],
        base = a.down * RATE,
        span = (a.to - a.down) * RATE;
      for (const pts of a.strokes) {
        const st = table(pts, a.fill).ts;
        let [px, py] = pts[0];
        put(px, py, Math.round(base), col);
        for (let i = 1; i < pts.length; i++) {
          const [x, y] = pts[i],
            dx = x - px,
            dy = y - py,
            n = Math.max(Math.abs(dx), Math.abs(dy)) || 1;
          const b0 = st[i - 1],
            b1 = st[i] ?? 1;
          for (let j = 1; j <= n; j++) {
            const t = Math.round(base + span * mix(b0, b1, j / n));
            put(
              px + Math.round((dx * j) / n),
              py + Math.round((dy * j) / n),
              t,
              col,
            );
          }
          px = x;
          py = y;
        }
      }
    }
    // Paint and Canvas use different rounding on diagonal edges. Use the real saved
    // pixel there at the time the corresponding final pen pass arrives.
    let corrected = 0;
    if (ref) {
      for (let p = 0; p < ref.length; p++)
        if (ref[p] !== pix[p]) {
          let t = time[p];
          if (!t)
            for (const d of [-1, 1, W, -W, W - 1, W + 1, -W - 1, -W + 1])
              t = Math.max(t, time[p + d] || 0);
          if (!t) continue;
          frames[t].push(p, ref[p]);
          corrected++;
        }
    }
    return { steps: frames.map((a) => new Uint32Array(a)), corrected };
  }

  // Headless export shares exactly the interactive player's motion and ink timing.
  function timeline(payload, reference, duration, mode = "together") {
    const model = build(payload, mode, duration);
    const ink = inkTimeline(model, reference, duration);
    return { ...ink, model, rate: RATE };
  }
  function position(tr, t) {
    const u = clamp(t * tr.rate, 0, tr.x.length - 1);
    const k = Math.min(Math.floor(u), tr.x.length - 2);
    const a = u - k;
    return [
      Math.round(tr.x[k] * (1 - a) + tr.x[k + 1] * a),
      Math.round(tr.y[k] * (1 - a) + tr.y[k + 1] * a),
    ];
  }
  return { recording, timeline, build, position };
};
