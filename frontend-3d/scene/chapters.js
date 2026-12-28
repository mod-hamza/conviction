import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const TAU = 2 * Math.PI;
const ease = (x) => T.MathUtils.smoothstep(x, 0, 1);
const blend = T.MathUtils.lerp;
const blue = "#629aff",
  pink = "#ff718f",
  ivory = "#fff3ce",
  gold = "#ffbf59";
const groupIn = (parent) => {
  const g = new T.Group();
  parent.add(g);
  return g;
};
function mesh(parent, geometry, material, x = 0, y = 0, z = 0) {
  const m = new T.Mesh(geometry, material);
  m.position.set(x, y, z);
  parent.add(m);
  return m;
}
const lacquer = (color, emit = 0.12) =>
  new T.MeshStandardMaterial({
    color,
    roughness: 0.29,
    metalness: 0.11,
    emissive: color,
    emissiveIntensity: emit,
  });
const flat = (color) => new T.MeshBasicMaterial({ color, toneMapped: false });
const box = (p, mat, x, y, z, w, h, d, r = 0.04) =>
  mesh(p, new RoundedBoxGeometry(w, h, d, 2, r), mat, x, y, z);
const hoop = (p, mat, radius, thickness, y = 0, z = 0) =>
  mesh(p, new T.TorusGeometry(radius, thickness, 8, 96), mat, 0, y, z);

function tokenCarousel(p) {
  const colors = [blue, "#ac86ff", pink, "#49d8c8", gold];
  const track = hoop(p, flat("#5962a4"), 2.18, 0.009);
  track.scale.y = 0.81;
  track.position.z = -0.48;
  const edge = lacquer(ivory, 0.4);
  const paint = flat("#161830");
  const tokens = colors.map((color, i) => {
    const g = groupIn(p);
    g.userData.factor = i;
    const enamel = lacquer(color, 0.22);
    const profile = [
      [0, -0.11],
      [0.37, -0.11],
      [0.41, -0.099],
      [0.434, -0.077],
      [0.44, -0.05],
      [0.44, 0.05],
      [0.435, 0.077],
      [0.41, 0.099],
      [0.37, 0.11],
      [0, 0.11],
    ];
    mesh(
      g,
      new T.LatheGeometry(
        profile.map(([x, y]) => new T.Vector2(x, y)),
        48,
      ),
      enamel,
    ).rotation.x = Math.PI / 2;
    hoop(g, edge, 0.395, 0.014, 0, 0.102);
    const selected = hoop(g, flat(ivory), 0.495, 0.01);
    // Raised symbols: trend, momentum, participation, volatility and wick rejection.
    const line = (...pts) =>
      pts.slice(1).forEach(([x, y], k) => {
        const [a, b] = pts[k];
        const dash = box(
          g,
          paint,
          (x + a) / 2,
          (y + b) / 2,
          0.124,
          Math.hypot(x - a, y - b) + 0.036,
          0.052,
          0.036,
          0.016,
        );
        dash.rotation.z = Math.atan2(y - b, x - a);
      });
    if (i === 0) {
      line([-0.23, -0.12], [-0.085, 0.035], [0.02, -0.04], [0.21, 0.16]);
      line([0.09, 0.16], [0.21, 0.16], [0.21, 0.04]);
    } else if (i === 1) {
      for (const x of [-0.16, 0.035])
        line([x, -0.15], [x + 0.12, 0], [x, 0.15]);
    } else if (i === 2) {
      [0.19, 0.36, 0.265].forEach((h, k) =>
        box(
          g,
          paint,
          (k - 1) * 0.15,
          -0.185 + h / 2,
          0.124,
          0.09,
          h,
          0.036,
          0.016,
        ),
      );
    } else if (i === 3) {
      line(
        [-0.25, 0],
        [-0.14, 0],
        [-0.055, 0.17],
        [0.045, -0.17],
        [0.13, 0],
        [0.25, 0],
      );
    } else {
      box(g, paint, 0, 0.06, 0.124, 0.175, 0.215, 0.038, 0.017);
      line([0, -0.225], [0, 0.218]);
    }
    return { g, selected, enamel };
  });
  let phase = 0;
  return ({ t, focus, dt, reduced }) => {
    const goal = ((Number.isFinite(focus) ? focus : 0) * TAU) / 5;
    const delta = Math.atan2(Math.sin(goal - phase), Math.cos(goal - phase));
    phase += delta * (reduced ? 1 : 1 - Math.exp(-dt * 6));
    const tilt = 0.09 * Math.sin(t * 0.55);
    track.rotation.z = -tilt;
    tokens.forEach(({ g, selected, enamel }, i) => {
      const a = (i * TAU) / 5 - phase + tilt,
        x = Math.sin(a),
        y = Math.cos(a);
      g.position.set(2.18 * x, 1.77 * y, 0.22 * y - 0.09);
      g.rotation.set(
        0.13 * Math.sin(t * 1.1 + i),
        -0.22 * x + 0.16 * Math.cos(t + i),
        -0.12 * x,
      );
      g.scale.setScalar(0.89 + 0.28 * Math.pow((1 + y) / 2, 4));
      selected.visible = i === focus;
      enamel.emissiveIntensity = i === focus ? 0.43 : 0.15;
    });
  };
}

// Frozen AAPL OHLC, 13 November through 14 December 2026, in session order.
// The first window stops on the decision date, the second starts on it.
const bars = [
  [357.96, 360.83, 355.75, 356.27],
  [357.13, 357.13, 351.31, 352.78],
  [352.83, 355.36, 349.67, 351.91],
  [351.94, 356.42, 351.47, 352.45],
  [352.91, 355.28, 346.47, 349.21],
  [352.87, 354.34, 340.56, 342.56],
  [347.87, 352.6, 345.44, 349.08],
  [348.06, 354.4, 345.88, 354.07],
  [353.48, 356.75, 345.13, 355.58],
  [358.21, 359.5, 355.64, 358.54],
  [359.05, 359.44, 352.11, 354],
  [350.99, 351.72, 348.45, 351.19],
  [352.07, 352.31, 349.46, 350.95],
  [349.49, 349.49, 343.72, 346.85],
  [349.76, 350.92, 344.27, 345.87],
  [348.84, 352.16, 345.33, 349.46],
  [350.63, 354.7, 348.16, 354.05],
  [353.56, 353.85, 348.14, 352.27],
  [348.2, 351.78, 340.87, 341.43],
  [341.42, 342.35, 338.15, 338.65],
  [339.73, 340.46, 331.28, 332.67],
];
function steps(p) {
  const up = lacquer(blue, 0.28),
    down = lacquer(pink, 0.28);
  const wickUp = flat("#9ccfff"),
    wickDown = flat("#ff9eac");
  const x = (i) => (i - 5) * 0.49;
  const y = (price) => (price - 331.28) * 0.064 - 1.99;
  const sets = [0, 10].map((start) => {
    const g = groupIn(p);
    const heights = bars.slice(start, start + 11).map(([o, h, l, c], i) => {
      const b = groupIn(g);
      b.position.x = x(i);
      box(
        b,
        o < c ? up : down,
        0,
        (y(o) + y(c)) / 2,
        -0.27,
        0.315,
        Math.max(0.045, Math.abs(y(o) - y(c))),
        0.32,
        0.034,
      );
      mesh(
        b,
        new T.CylinderGeometry(0.019, 0.019, y(h) - y(l), 8),
        o < c ? wickUp : wickDown,
        0,
        (y(h) + y(l)) / 2,
        -0.27,
      );
      return y(h) + 0.045;
    });
    return { g, heights };
  });
  const pad = mesh(
    p,
    new T.CylinderGeometry(0.39, 0.34, 0.095, 40),
    lacquer(ivory, 0.3),
  );
  let passed = 0,
    previous;
  return ({ dt, revealed, reduced, entering }) => {
    if (entering || previous !== revealed) {
      passed = 0;
      previous = revealed;
    }
    passed += dt;
    const current = sets[Number(!!revealed)];
    sets.forEach((set) => {
      set.g.visible = current === set;
    });
    // A single forward journey. Never run the chart in reverse.
    const step = Math.min(5, passed * 1.52);
    const from = 2 * Math.floor(step),
      to = Math.min(10, from + 2);
    const f = reduced ? 1 : Math.min(1, (step % 1) * 1.27);
    const a = reduced ? 10 : from,
      b = reduced ? 10 : to;
    const xx = x(blend(a, b, ease(f))) * 0.89;
    const yy = blend(current.heights[a], current.heights[b], f);
    const arc = 4 * f * (1 - f);
    pad.position.set(xx, yy, 0);
    pad.scale.setScalar(1 - arc * 0.35);
    return { x: xx, y: yy + 0.05 + arc * 0.48 };
  };
}

function safety(p) {
  const shell = lacquer("#304985"),
    trim = flat("#91baff"),
    rose = lacquer(pink, 0.4);
  const base = groupIn(p);
  base.rotation.x = Math.PI / 2;
  base.position.y = -1.03;
  hoop(base, shell, 1.69, 0.142);
  hoop(base, trim, 1.54, 0.014);
  hoop(base, trim, 1.85, 0.013);
  const stripes = groupIn(base);
  for (let k = 0; k < 18; k++) {
    const a = (TAU * k) / 18;
    box(
      stripes,
      k % 3 === 0 ? rose : trim,
      1.69 * Math.cos(a),
      1.69 * Math.sin(a),
      -0.13,
      0.056,
      0.24,
      0.042,
      0.018,
    ).rotation.z = a - 0.35;
  }
  // A softly curved toy guard rail wrapped around the rear half of the ring.
  const line = new T.CatmullRomCurve3(
    Array.from({ length: 25 }, (_, i) => {
      const a = (Math.PI * i) / 24;
      return new T.Vector3(
        1.69 * Math.cos(a),
        0.24 + 0.68 * Math.sin(a),
        -1.69 * Math.sin(a),
      );
    }),
  );
  mesh(p, new T.TubeGeometry(line, 64, 0.082, 10), rose);
  for (const d of [-1, 1]) {
    mesh(
      p,
      new T.CylinderGeometry(0.09, 0.13, 1.3, 20),
      shell,
      d * 1.69,
      -0.38,
      0,
    );
    mesh(p, new T.SphereGeometry(0.148, 20, 12), rose, d * 1.69, 0.26, 0);
  }
  const badge = groupIn(p);
  badge.position.set(0, -1.025, 1.75);
  const outline = new T.Shape();
  outline.moveTo(0, 0.32);
  outline.lineTo(0.28, 0.22);
  outline.bezierCurveTo(0.28, -0.12, 0.22, -0.2, 0, -0.33);
  outline.bezierCurveTo(-0.22, -0.2, -0.28, -0.12, -0.28, 0.22);
  outline.closePath();
  mesh(
    badge,
    new T.ExtrudeGeometry(outline, {
      depth: 0.07,
      bevelThickness: 0.025,
      bevelSize: 0.03,
      bevelSegments: 3,
    }),
    lacquer(gold, 0.2),
  );
  box(
    badge,
    shell,
    -0.073,
    -0.014,
    0.108,
    0.16,
    0.055,
    0.035,
    0.017,
  ).rotation.z = -0.77;
  box(
    badge,
    shell,
    0.053,
    0.018,
    0.108,
    0.247,
    0.055,
    0.035,
    0.017,
  ).rotation.z = 0.85;
  return ({ t }) => {
    stripes.rotation.z = t * 0.22;
    badge.rotation.y = 0.12 * Math.sin(t * 2);
  };
}

function comparison(p) {
  const bottom = -1.86;
  const bars = [0.83, 3.18].map((gain, i) => {
    const item = groupIn(p),
      mat = lacquer(i ? blue : pink, 0.22);
    item.position.set(i ? 1.08 : -1.08, bottom, 0);
    const h = (0.96 * gain) / 0.83;
    box(item, mat, 0, h / 2, 0, 1.46, h, 1.17, 0.11);
    box(
      item,
      flat(i ? "#9ed0ff" : "#ffc2cf"),
      0,
      h - 0.116,
      0,
      1.47,
      0.035,
      1.18,
      0.016,
    );
    // Exact numerical labels on the podium fronts, facing the camera.
    if (typeof document !== "undefined") {
      const c = document.createElement("canvas");
      c.width = 512;
      c.height = 144;
      const ctx = c.getContext("2d");
      ctx.font = "bold 110px Arial";
      ctx.fillStyle = "#141639";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("+" + gain.toFixed(2) + "%", 256, 80);
      const map = new T.CanvasTexture(c);
      map.colorSpace = T.SRGBColorSpace;
      mesh(
        item,
        new T.PlaneGeometry(1.26, 0.355),
        new T.MeshBasicMaterial({ transparent: true, map, toneMapped: false }),
        0,
        h - 0.5,
        0.59,
      );
    }
    return item;
  });
  return ({ visibility }) =>
    bars.forEach((item, i) => {
      item.scale.y = 0.001 + 0.999 * ease((visibility - 0.1 * i) / 0.9);
    });
}

function crowd(p) {
  // One continuous stadium, 40 columns by 25 rows. Compress depth toward the
  // front and compensate for perspective so the farthest rows remain legible.
  const count = 1000,
    bright = 683;
  const torso = new T.SphereGeometry(1, 8, 5);
  const pos = torso.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const y = pos.getY(i),
      r = 1 + 0.23 * ease(0.4 - y);
    pos.setXYZ(i, pos.getX(i) * r, Math.max(-0.58, y) + 0.58, pos.getZ(i) * r);
  }
  torso.computeVertexNormals();
  const bodies = new T.InstancedMesh(torso, lacquer("#fff", 0.015), count);
  const eyes = new T.InstancedMesh(
    new T.CircleGeometry(0.155, 6),
    flat("#110f33"),
    count * 2,
  );
  const antennas = new T.InstancedMesh(
    new T.BoxGeometry(0.12, 0.43, 0.08),
    flat("#9ca5dc"),
    count,
  );
  p.add(bodies, eyes, antennas);
  const m = new T.Matrix4();
  const lit = new T.Color("#87baff"),
    dim = new T.Color("#373a75");
  for (let i = 0; i < count; i++) {
    const col = i % 40,
      row = Math.floor(i / 40);
    const z = -0.85 - row * 0.151;
    const ratio = (9 - z) / 9,
      size = 0.065 * ratio;
    const x = (col - 19.5 + (row % 2) * 0.37) * 0.144 * ratio;
    const y =
      (row * 0.15 - 1.75 - 0.3 * (x / ratio / 3) ** 2) * ratio +
      0.65 * (1 - ratio);
    m.makeScale(size, size, size).setPosition(x, y, z);
    bodies.setMatrixAt(i, m);
    bodies.setColorAt(i, i < bright ? lit : dim);
    for (const s of [-1, 1]) {
      m.makeScale(size, size * 1.28, size).setPosition(
        x + s * size * 0.32,
        y + size * 0.8,
        z + size * 0.92,
      );
      eyes.setMatrixAt(i * 2 + (s + 1) / 2, m);
    }
    m.makeScale(size, size, size).setPosition(x, y + size * 1.75, z);
    antennas.setMatrixAt(i, m);
  }
  let lastCount = bright;
  return ({ t, visibility, reduced }) => {
    const n = reduced ? bright : Math.round(bright * ease(visibility));
    if (n !== lastCount) {
      for (let i = Math.min(n, lastCount); i < Math.max(n, lastCount); i++)
        bodies.setColorAt(i, i < n ? lit : dim);
      lastCount = n;
      bodies.instanceColor.needsUpdate = true;
    }
    p.rotation.y = 0.045 * Math.sin(t * 0.73);
  };
}

function theatre(p) {
  const red = lacquer("#c92f69", 0.1);
  red.side = T.DoubleSide;
  const cord = lacquer(gold, 0.27);
  const rail = mesh(
    p,
    new T.CylinderGeometry(0.048, 0.048, 6.32, 14),
    cord,
    0,
    2.24,
    -1.16,
  );
  rail.rotation.z = Math.PI / 2;
  const wings = [-1, 1].map((s) => {
    const panel = groupIn(p);
    panel.position.set(3.04 * s, 0, -1.25);
    mesh(panel, new T.SphereGeometry(0.124, 16, 10), cord, 0, 2.24, 0);
    const drape = new T.PlaneGeometry(1, 1, 120, 26);
    const points = drape.attributes.position;
    for (let i = 0; i < points.count; i++) {
      const u = points.getX(i) + 0.5,
        v = points.getY(i) + 0.5;
      const phase = TAU * 6 * u + 0.15 * Math.sin(v * 6);
      const x = -s * u * (3.05 + 0.06 * Math.cos(v * TAU));
      const y = 4.3 * v - 2.14 + 0.065 * Math.cos(phase) * (1 - v);
      points.setXYZ(
        i,
        x,
        y,
        0.117 * Math.sin(phase) + 0.045 * Math.sin(phase * 2),
      );
    }
    drape.computeVertexNormals();
    mesh(panel, drape, red);
    // Braided top loops and gold velvet trim.
    for (let j = 0; j < 7; j++) {
      mesh(
        panel,
        new T.TorusGeometry(0.085, 0.02, 6, 16),
        cord,
        -s * 0.5 * j,
        2.185,
        0.015,
      ).rotation.y = 0.78;
    }
    box(panel, cord, -s * 3.045, 0, 0.19, 0.032, 4.29, 0.035, 0.012);
    return panel;
  });
  const bangs = [-1, 1].map((s) => {
    const g = groupIn(p);
    g.position.set(s * 1.32, 0.73, 0);
    g.rotation.z = -s * 0.55;
    box(g, cord, 0, 0.25, 0, 0.115, 0.35, 0.095, 0.044);
    mesh(g, new T.SphereGeometry(0.067, 12, 8), cord, 0, -0.045, 0);
    return g;
  });
  const sign = groupIn(p);
  sign.position.set(0, 1.64, -1.65);
  box(sign, cord, 0, 0, 0, 2.83, 0.6, 0.12, 0.04);
  if (typeof document !== "undefined") {
    const c = document.createElement("canvas");
    c.width = 640;
    c.height = 120;
    const ctx = c.getContext("2d");
    ctx.font = "bold 87px sans-serif";
    ctx.fillStyle = "#271830";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText("TOMORROW", 320, 65);
    const map = new T.CanvasTexture(c);
    map.colorSpace = T.SRGBColorSpace;
    mesh(
      sign,
      new T.PlaneGeometry(2.56, 0.48),
      new T.MeshBasicMaterial({ transparent: true, map, toneMapped: false }),
      0,
      0,
      0.073,
    );
  }
  let opened = 0;
  return ({ t, dt, reduced, cheat }) => {
    opened = blend(opened, cheat ? 1 : 0, reduced ? 1 : 1 - Math.exp(-dt * 6));
    const k = ease(opened);
    sign.visible = k > 0.05;
    sign.rotation.z = 0.06 * Math.sin(t * 3);
    sign.position.y = 1.64 + 0.16 * (1 - k);
    wings.forEach((g, i) => {
      g.scale.x = 1 - k * 0.69;
      g.rotation.y = (i === 0 ? -1 : 1) * (0.012 * Math.sin(t * 2) + 0.09 * k);
    });
    bangs.forEach((g) =>
      g.scale.setScalar(0.001 + k * (1 + 0.07 * Math.sin(t * 5))),
    );
  };
}

export function createChapters() {
  const group = new T.Group();
  const scenes = [tokenCarousel, steps, safety, comparison, crowd, theatre].map(
    (create, index) => {
      const p = groupIn(group);
      p.visible = false;
      return { p, frame: create(p), id: index + 1 };
    },
  );
  function update({
    time = 0,
    dt = 0.016,
    chapter = 0,
    focus = 0,
    revealed = false,
    cheat = false,
    reduced = false,
  } = {}) {
    let foot = { x: 0, y: -1 };
    for (const { p, id, frame } of scenes) {
      const distance = chapter - id;
      const visibility = ease(1 - Math.abs(distance) * 1.6);
      const entering = !p.visible;
      p.visible = visibility > 0.001;
      if (!p.visible) continue;
      p.scale.setScalar(visibility);
      p.position.set(
        -distance * 1.32,
        -0.5 * (1 - visibility),
        -(1 - visibility) * 2.3,
      );
      p.rotation.z = distance * 0.24;
      const pose = frame({
        t: reduced ? 0 : time,
        dt,
        visibility,
        focus,
        revealed,
        cheat,
        reduced,
        entering,
      });
      if (id === 2 && pose) foot = pose;
    }
    return foot;
  }
  function dispose() {
    const resources = new Set();
    group.traverse((node) => {
      if (node.isInstancedMesh) resources.add(node);
      if (node.geometry) resources.add(node.geometry);
      if (node.material) resources.add(node.material);
      if (node.material?.map) resources.add(node.material.map);
    });
    resources.forEach((item) => item.dispose());
    group.removeFromParent();
    group.clear();
  }
  return { group, update, dispose };
}
