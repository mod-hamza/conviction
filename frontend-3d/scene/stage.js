import * as T from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { createVic } from "./vic";
import { createChapters } from "./chapters";
const { sin, cos, PI } = Math;
const { lerp, clamp } = T.MathUtils;
const mat = (color, opts = {}) =>
  new T.MeshStandardMaterial({
    color,
    roughness: 0.31,
    metalness: 0.11,
    ...opts,
  });
function add(p, g, m, x = 0, y = 0, z = 0) {
  const a = new T.Mesh(g, m);
  p.add(a);
  a.position.set(x, y, z);
  return a;
}
function group(p, x = 0, y = 0, z = 0) {
  const g = new T.Group();
  p.add(g);
  g.position.set(x, y, z);
  return g;
}
function dollar(p) {
  const gold = mat("#ffb32a", { metalness: 0.34 }),
    light = mat("#ffe288", { emissive: "#9e5414", emissiveIntensity: 0.35 });
  const shape = new T.Shape();
  shape.moveTo(0, 0.48);
  shape.absarc(0, 0, 0.48, PI / 2, PI / 2 + PI * 2, false);
  add(
    p,
    new T.ExtrudeGeometry(shape, {
      depth: 0.092,
      bevelSize: 0.036,
      bevelThickness: 0.035,
      bevelSegments: 5,
      curveSegments: 32,
    }),
    gold,
    0,
    0,
    -0.046,
  );
  add(p, new T.TorusGeometry(0.424, 0.018, 10, 56), light, 0, 0, 0.085);
  const path = new T.CatmullRomCurve3(
    [
      [0.13, 0.14],
      [0.062, 0.19],
      [-0.085, 0.184],
      [-0.147, 0.1],
      [-0.1, 0.033],
      [0.09, -0.032],
      [0.145, -0.1],
      [0.089, -0.174],
      [-0.065, -0.19],
      [-0.14, -0.142],
    ].map(([x, y]) => new T.Vector3(x, y, 0.112)),
  );
  add(p, new T.TubeGeometry(path, 40, 0.043, 10), light);
  add(
    p,
    new RoundedBoxGeometry(0.055, 0.55, 0.048, 3, 0.016),
    light,
    0,
    0,
    0.105,
  );
}
function chart(p) {
  const blue = mat("#99ceff"),
    pink = mat("#ff7899");
  const g = group(p);
  for (const [n, y, h] of [
    [0, -0.28, 0.33],
    [1, -0.09, 0.44],
    [2, 0.04, 0.26],
    [3, 0.24, 0.51],
  ]) {
    const m = n === 2 ? pink : blue,
      x = (n - 1.5) * 0.24;
    add(g, new RoundedBoxGeometry(0.16, h, 0.16, 3, 0.038), m, x, y);
    add(g, new T.CylinderGeometry(0.019, 0.019, h + 0.26, 10), m, x, y);
  }
  g.rotation.z = 0.13;
}
function arrow(p) {
  const path = new T.Shape(),
    pts = [
      [-0.57, -0.28],
      [-0.18, 0.11],
      [0.06, -0.09],
      [0.34, 0.2],
      [0.19, 0.21],
      [0.56, 0.37],
      [0.56, -0.005],
      [0.445, 0.106],
      [0.07, -0.29],
      [-0.18, -0.083],
      [-0.47, -0.388],
    ];
  pts.forEach(([x, y], i) => (i ? path.lineTo(x, y) : path.moveTo(x, y)));
  path.closePath();
  add(
    p,
    new T.ExtrudeGeometry(path, {
      depth: 0.125,
      bevelThickness: 0.034,
      bevelSize: 0.026,
      bevelSegments: 5,
    }),
    mat("#fc7094"),
  );
}
function star(p, x, y, z, s, c) {
  const shape = new T.Shape();
  shape.moveTo(0, 1);
  shape.quadraticCurveTo(0.1, 0.12, 0.82, 0);
  shape.quadraticCurveTo(0.1, -0.12, 0, -1);
  shape.quadraticCurveTo(-0.1, -0.12, -0.82, 0);
  shape.quadraticCurveTo(-0.1, 0.12, 0, 1);
  const m = add(
    p,
    new T.ExtrudeGeometry(shape, {
      depth: 0.14,
      bevelSize: 0.04,
      bevelThickness: 0.055,
      bevelSegments: 2,
    }),
    mat(c, { emissive: c, emissiveIntensity: 0.44 }),
    x,
    y,
    z,
  );
  m.scale.setScalar(s);
  return m;
}
function makeHero(parent) {
  const p = group(parent),
    coin = group(p, -1.98, 1.14, -0.14),
    bars = group(p, 1.95, -0.74, 0.36),
    zig = group(p, -1.91, -0.76, 0.33);
  dollar(coin);
  coin.scale.setScalar(0.86);
  chart(bars);
  bars.scale.setScalar(0.97);
  arrow(zig);
  zig.scale.setScalar(0.84);
  const sparks = [
    [-1.28, 1.6, 0.21, 0.13],
    [1.77, 0.65, 0.15, 0.155],
    [-2.51, 0.07, -0.08, 0.075],
    [1.16, -1.32, 0.4, 0.09],
    [0.44, 1.86, 0.5, 0.064],
    [2.5, -0.16, 0.02, 0.065],
    [-1.36, -1.54, 0.49, 0.081],
  ].map(([x, y, z, s], j) =>
    star(p, x, y, z, s, j % 2 ? "#ffda89" : "#bedaff"),
  );
  const orbit = group(p, 0, 0, -0.23);
  orbit.rotation.z = 0.24;
  orbit.rotation.x = 1.22;
  const curve = new T.EllipseCurve(0, 0, 2.72, 2.32);
  const ob = new T.Line(
    new T.BufferGeometry().setFromPoints(curve.getPoints(180)),
    new T.LineBasicMaterial({
      color: "#92c1ff",
      transparent: true,
      opacity: 0.33,
    }),
  );
  orbit.add(ob);
  const bead = add(
    orbit,
    new T.SphereGeometry(0.052, 16, 12),
    mat("#bfa1ff", { emissive: "#c49fff" }),
  );
  const shadow = group(p, 0, -1.64, -0.1);
  shadow.rotation.x = -PI / 2;
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext("2d"),
    gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
  gradient.addColorStop(0, "#010529c0");
  gradient.addColorStop(0.55, "#01052977");
  gradient.addColorStop(1, "#01052900");
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new T.CanvasTexture(canvas);
  add(
    shadow,
    new T.PlaneGeometry(3.7, 2.25),
    new T.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false }),
  );
  return (t, k) => {
    p.visible = k > 0.001;
    if (!p.visible) return;
    p.scale.setScalar(k);
    coin.position.y = 1.11 + 0.09 * sin(t * 1.3);
    coin.rotation.set(-0.24, 0.48 + 0.35 * sin(t * 1.2), 0.28 + 0.12 * cos(t));
    bars.position.y = -0.74 + 0.1 * sin(t * 1.4 + 0.8);
    bars.rotation.set(0.12, -0.41 + 0.2 * cos(t), -0.16);
    zig.position.y = -0.79 + 0.12 * sin(t * 1.2 + 2);
    zig.rotation.set(0.07, 0.32 * cos(t), 0.07 + 0.17 * sin(t));
    sparks.forEach((m, n) => {
      m.rotation.y = 0.59 * sin(t * 2 + n * 5);
      m.rotation.z = 0.2 * cos(t + n);
    });
    bead.position.set(2.72 * cos(t * 0.46), 2.32 * sin(t * 0.46), 0);
  };
}
// A single draw call for all the paper ribbons, with ballistic arcs and tumbling.
function confetti(parent) {
  const count = 92;
  const paper = new T.InstancedMesh(
    new T.PlaneGeometry(0.074, 0.135),
    new T.MeshBasicMaterial({ side: T.DoubleSide, toneMapped: false }),
    count,
  );
  const palette = ["#9ed4ff", "#ff83ac", "#f8f8e8", "#ffd176", "#a08bff"];
  const dummy = new T.Object3D();
  for (let i = 0; i < count; i++)
    paper.setColorAt(i, new T.Color(palette[i % 5]));
  paper.frustumCulled = false;
  parent.add(paper);
  return (age, origin) => {
    paper.visible = age < 2.2;
    if (!paper.visible) return;
    for (let i = 0; i < count; i++) {
      const dt = Math.max(0, age - (i % 9) * 0.027),
        a = i * 2.399,
        spd = 1.4 + (i % 7) * 0.43;
      dummy.position.set(
        origin.x + cos(a) * spd * dt,
        origin.y + 0.45 + (3.3 + (i % 11) * 0.33) * dt - 5.3 * dt * dt,
        sin(a) * dt * 1.9,
      );
      dummy.rotation.set(a + dt * 8, dt * 6 - a, dt * (4 + (i % 5)));
      dummy.scale.setScalar(dt <= 0 ? 0 : clamp(2 - dt, 0, 1));
      dummy.updateMatrix();
      paper.setMatrixAt(i, dummy.matrix);
    }
    paper.instanceMatrix.needsUpdate = true;
  };
}
export function start(canvas, state, onReady, choose) {
  const r = new T.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    powerPreference: "high-performance",
  });
  r.toneMapping = T.ACESFilmicToneMapping;
  r.toneMappingExposure = 1.09;
  r.setClearColor(0x000000, 0);
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(33, 1, 0.1, 65);
  const root = group(scene),
    hero = makeHero(root),
    actor = createVic(r),
    props = createChapters();
  root.add(actor.group, props.group);
  const burst = confetti(root),
    origin = new T.Vector3();
  const light = (c, i, x, y, z) => {
    const m = new T.DirectionalLight(c, i);
    m.position.set(x, y, z);
    scene.add(m);
  };
  light("#fff2fb", 2.65, -4, 5, 4);
  light("#a993ff", 2.5, 4, 3, -3);
  light("#6fc8ff", 1.65, -3, 0.4, -4);
  scene.add(new T.HemisphereLight("#f7fbff", "#cb9dda", 1.22));
  const debug = r.getContext().getExtension("WEBGL_debug_renderer_info");
  const software =
    debug &&
    /swiftshader|llvmpipe|software|basic render/i.test(
      r.getContext().getParameter(debug.UNMASKED_RENDERER_WEBGL),
    );
  let tx = 0,
    ty = 0,
    mx = 0,
    my = 0,
    width = 0,
    height = 0,
    dirty = true;
  const resize = () => {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    if (!width || !height) return;
    r.setPixelRatio(
      Math.min(
        software ? 0.85 : 1.7,
        devicePixelRatio,
        1500 / Math.max(width, height),
      ),
    );
    r.setSize(width, height, false);
    camera.aspect = width / height;
    camera.fov =
      (2 * Math.atan(Math.max(5.23, 6.18 / camera.aspect) / 18) * 180) / PI;
    camera.updateProjectionMatrix();
    dirty = true;
  };
  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  resize();
  function move(e) {
    const rect = canvas.getBoundingClientRect();
    tx = clamp(((e.clientX - rect.left) / rect.width) * 2 - 1, -1, 1);
    ty = clamp(1 - ((e.clientY - rect.top) / rect.height) * 2, -1, 1);
  }
  function reset() {
    tx = ty = 0;
  }
  const ray = new T.Raycaster();
  function pickToken(e) {
    if (state.current.i !== 1) return;
    const box = canvas.getBoundingClientRect();
    ray.setFromCamera(
      {
        x: (2 * (e.clientX - box.left)) / box.width - 1,
        y: 1 - (2 * (e.clientY - box.top)) / box.height,
      },
      camera,
    );
    const token = ray
      .intersectObject(props.group.children[0])
      .find((hit) => hit.object.parent.userData.factor !== undefined);
    canvas.style.cursor = token ? "pointer" : "default";
    if (token && e.type === "click")
      choose(token.object.parent.userData.factor);
  }
  canvas.addEventListener("pointermove", pickToken);
  canvas.addEventListener("click", pickToken);
  window.addEventListener("pointermove", move);
  document.addEventListener("pointerleave", reset);
  let dx = 0,
    dy = 0,
    vx = 0,
    vy = 0,
    ribbons = 99;
  let frame,
    t = 0,
    prev = 0,
    old,
    age = 99,
    chapter = state.current.i || 0,
    src = chapter,
    to = chapter,
    progress = 1,
    visible = true;
  const loss = (e) => {
      e.preventDefault();
      visible = false;
      onReady(false);
    },
    restore = () => {
      visible = true;
      dirty = true;
    };
  canvas.addEventListener("webglcontextlost", loss);
  canvas.addEventListener("webglcontextrestored", restore);
  function draw(now) {
    frame = requestAnimationFrame(draw);
    const s = state.current,
      freeze = s.paused;
    if (
      !visible ||
      !width ||
      !height ||
      document.hidden ||
      (!dirty && old === s && freeze)
    )
      return;
    const dt = Math.min(0.18, Math.max(0, (now - prev) / 1000));
    prev = now;
    if (!freeze) t += dt;
    if (old && s.tap !== old.tap) {
      age = 0;
      ribbons = 0;
      origin.copy(actor.group.position);
    }
    if (old && old.i !== s.i && s.i === 7) {
      ribbons = -0.4;
      origin.set(0, -1.2, 0);
    }
    ribbons += dt;
    burst(freeze || ribbons < 0 ? 99 : ribbons, origin);
    age += dt;
    if (s.i !== to) {
      src = chapter;
      to = s.i;
      progress = 0;
    }
    progress = freeze ? 1 : Math.min(1, progress + dt * 1.55);
    const v = T.MathUtils.smootherstep(progress, 0, 1);
    chapter = lerp(src, to, v);
    const a = 1 - Math.exp(-dt * 6);
    mx = freeze ? 0 : lerp(mx, tx, a);
    my = freeze ? 0 : lerp(my, ty, a);
    const bob = freeze ? 0 : sin(t * 1.9) * 0.055,
      jump = sin(v * PI);
    camera.position.set(
      0.43 * mx + 0.32 * jump,
      0.49 + 0.26 * my,
      9 + 0.63 * jump,
    );
    camera.lookAt(0, 0, 0);
    const ch = Math.round(chapter),
      pose = props.update({
        time: t,
        dt,
        chapter:
          Math.abs(to - src) > 1 && progress < 1
            ? v < 0.5
              ? src - v * 2
              : to + 2 * (1 - v)
            : chapter,
        focus: s.focus,
        revealed: s.revealed,
        cheat: s.cheat,
        reduced: freeze,
      });
    props.group.scale.setScalar(
      1 - 0.13 * clamp(1 - Math.abs(chapter - 5), 0, 1),
    );
    const opening = clamp(
      1 - Math.min(Math.abs(chapter), Math.abs(7 - chapter)) * 1.32,
      0,
      1,
    );
    hero(t, opening);
    const scale = [1.36, 0.97, 0.74, 0.93, 0.88, 0.72, 0.98, 1.36],
      posX = [0, 0, pose.x, 0, -1.08, 0, 0, 0],
      posY = [-1.26, -1, pose.y, -1, -0.9, -1.4, -1, -1.26];
    const pick = (list) =>
      lerp(list[Math.floor(chapter)], list[Math.ceil(chapter)], chapter % 1);
    const target = actor.group,
      step = old && !freeze && chapter !== 2 ? Math.min(1, dt * 18) : 1;
    const pull = s.drag?.current || { x: 0, y: 0 };
    for (let left = dt; left > 0; left -= 0.012) {
      const h = Math.min(0.012, left);
      vx += ((pull.x - dx) * 170 - vx * 16) * h;
      vy += ((pull.y - dy) * 170 - vy * 16) * h;
      dx += vx * h;
      dy += vy * h;
    }
    if (freeze) dx = dy = vx = vy = 0;
    target.rotation.z = clamp(-vx * 0.055, -0.38, 0.38);
    target.position.x = lerp(target.position.x, pick(posX) + dx, step);
    target.position.y = lerp(
      target.position.y,
      pick(posY) + dy + jump * 0.55 + bob * (ch === 2 ? 0 : 1),
      step,
    );
    target.rotation.y = jump * 0.6 * (to < src ? -1 : 1) - 0.095 * opening;
    target.scale.setScalar(pick(scale) * (1 - 0.15 * jump));
    actor.update({
      time: t,
      dt,
      mood: s.mood || "happy",
      pointerX: mx,
      pointerY: my,
      tapAge: age,
      reduced: freeze,
    });
    r.render(scene, camera);
    if (!old || dirty) onReady(true);
    dirty = false;
    old = s;
  }
  frame = requestAnimationFrame(draw);
  return () => {
    cancelAnimationFrame(frame);
    observer.disconnect();
    canvas.removeEventListener("pointermove", pickToken);
    canvas.removeEventListener("click", pickToken);
    window.removeEventListener("pointermove", move);
    document.removeEventListener("pointerleave", reset);
    canvas.removeEventListener("webglcontextlost", loss);
    canvas.removeEventListener("webglcontextrestored", restore);
    actor.dispose();
    props.dispose();
    root.traverse((m) => {
      m.geometry?.dispose();
      m.material?.map?.dispose();
      m.material?.dispose();
    });
    r.dispose();
  };
}
