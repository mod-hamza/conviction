import * as THREE from "three";

// Adapted from the project's original film/kit.js. The film renders each frame
// offline. Here the rig and materials live for the entire canvas lifetime.
const BLUE = new THREE.Color("#4a9ff5");
const ROSE = new THREE.Color("#ea6883");
const PEARL = new THREE.Color("#f5eff8");
const WHITE = new THREE.Color("#fff");
const { clamp, lerp, smoothstep } = THREE.MathUtils;
const { sin, cos, PI, sqrt, exp } = Math;

// Four studio lights reflected in the skin, local to Vic's materials.
function studio(renderer) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#1b1022");
  function card(color, intensity, x, y, z, w, h) {
    const mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({
        color: new THREE.Color(color).multiplyScalar(intensity),
        side: THREE.DoubleSide,
      }),
    );
    mesh.position.set(x, y, z);
    mesh.lookAt(0, 0, 0);
    scene.add(mesh);
  }
  card("#fff4ff", 7, -4, 5, 4, 3.2, 2.2);
  card("#9b7be8", 4, 6, 1, -1, 2, 6);
  card("#4a9ff5", 2.5, -6, -1, -2, 2, 5);
  card("#ffd9e2", 1.2, 0, -5, 3, 6, 2);
  const generator = new THREE.PMREMGenerator(renderer);
  try {
    return generator.fromScene(scene, 0.03, 0.1, 100, { size: 128 });
  } finally {
    generator.dispose();
    scene.children.forEach((m) => {
      m.geometry.dispose();
      m.material.dispose();
    });
  }
}

function jelly() {
  const geo = new THREE.SphereGeometry(1, 72, 54);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i),
      y = pos.getY(i),
      z = pos.getZ(i);
    const low = smoothstep(-y, -0.25, 1);
    const width = 1 + 0.2 * low + 0.035 * low * sin(Math.atan2(z, x) * 5 + 1);
    pos.setXYZ(
      i,
      x * width,
      y < -0.62 ? 0.06 - (y + 0.62) * 0.18 : y + 0.68,
      z * width,
    );
  }
  geo.computeVertexNormals();
  return geo;
}

function depth(x, y) {
  const v = y - 0.68,
    w = 1 + 0.2 * smoothstep(-v, -0.25, 1);
  return sqrt(Math.max(0, w * w * (1 - v * v) - x * x));
}

const moods = {
  happy: {
    bl: 0.09,
    tl: 0.1,
    br: 0.09,
    tr: -0.1,
    c: 0.13,
    sk: 0,
    op: 0,
    w: 0.19,
    e: 1.05,
    rose: 0,
    dr: 0,
  },
  curious: {
    bl: 0.12,
    tl: 0.22,
    br: 0.07,
    tr: -0.18,
    c: 0.06,
    sk: 0,
    op: 0,
    w: 0.115,
    e: 1.16,
    rose: 0,
    dr: 0,
  },
  smug: {
    bl: 0,
    tl: -0.12,
    br: 0.1,
    tr: 0.25,
    c: 0.07,
    sk: 0.04,
    op: 0,
    w: 0.15,
    e: 1,
    rose: 0,
    dr: 0.16,
  },
  nervous: {
    bl: 0.08,
    tl: 0.38,
    br: 0.08,
    tr: -0.38,
    c: -0.02,
    sk: 0.02,
    op: 0,
    w: 0.12,
    e: 1.05,
    rose: 0.25,
    dr: 0.3,
  },
  sad: {
    bl: 0.02,
    tl: 0.42,
    br: 0.02,
    tr: -0.42,
    c: -0.08,
    sk: 0,
    op: 0,
    w: 0.13,
    e: 0.95,
    rose: 1,
    dr: 1,
  },
  caught: {
    bl: 0.16,
    tl: 0.3,
    br: 0.16,
    tr: -0.3,
    c: 0,
    sk: 0,
    op: 1,
    w: 0.1,
    e: 1.25,
    rose: 1,
    dr: -0.1,
  },
};
const keys = Object.keys(moods.happy);

// Bend an indexed ribbon into Vic's smile. Its vertices hug the body, with
// rounded ends and no new meshes or GPU buffers when the expression changes.
function makeSmile() {
  const segments = 24,
    half = 5,
    count = segments + 1 + 2 * half;
  const geo = new THREE.PlaneGeometry(1, 1, count - 1, 1);
  const pos = geo.attributes.position;
  pos.setUsage(THREE.DynamicDrawUsage);
  const paint = (face, gaze) => {
    for (let i = 0; i < count; i++) {
      const u = (i - half) / segments;
      const x = 2 * clamp(u, 0, 1) - 1;
      const slope = (2 * face.c * x + face.sk) / face.w;
      const r = 0.022 / sqrt(1 + slope * slope);
      const arc = ((((u - clamp(u, 0, 1)) * segments) / half) * PI) / 2;
      const cx = x * face.w + gaze * 0.05 + r * sin(arc);
      const cy =
        0.665 + face.c * (x * x - 0.5) + face.sk * x + r * sin(arc) * slope;
      for (let side = 0; side < 2; side++) {
        const normal = r * cos(arc) * (1 - 2 * side);
        const px = cx - normal * slope,
          py = cy + normal;
        pos.setXYZ(i + side * count, px, py, depth(px, py) + 0.022);
      }
    }
    pos.needsUpdate = true;
  };
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.66, 1), 0.45);
  return { geo, paint };
}

export function createVic(renderer) {
  const target = studio(renderer);
  const group = new THREE.Group(),
    rig = new THREE.Group();
  group.add(rig);
  const gloss = (color, extras = {}) =>
    new THREE.MeshPhysicalMaterial({
      color,
      envMap: target.texture,
      envMapIntensity: 0.8,
      roughness: 0.32,
      clearcoat: 0.8,
      clearcoatRoughness: 0.2,
      ...extras,
    });
  const skin = gloss(BLUE, {
    roughness: 0.28,
    clearcoat: 0.9,
    sheen: 0.6,
    emissiveIntensity: 0.13,
  });
  const ink = gloss("#150b1a", {
    roughness: 0.12,
    clearcoat: 1,
    envMapIntensity: 0.5,
  });
  const blush = new THREE.MeshBasicMaterial({
    color: "#ff9db4",
    transparent: true,
    opacity: 0.5,
    depthWrite: false,
  });
  const glint = new THREE.MeshBasicMaterial({
    color: WHITE,
    toneMapped: false,
  });
  const line = new THREE.MeshBasicMaterial({
    color: "#150b1a",
    side: THREE.DoubleSide,
  });
  function mesh(geometry, material, parent = rig) {
    const m = new THREE.Mesh(geometry, material);
    parent.add(m);
    return m;
  }
  mesh(jelly(), skin).castShadow = true;
  const sphere = new THREE.SphereGeometry(1, 24, 16);
  const bead = new THREE.SphereGeometry(1, 12, 8);
  const browGeo = new THREE.CapsuleGeometry(0.023, 0.17, 5, 12);
  const eyes = [-1, 1].map((sign) => {
    const eye = new THREE.Group();
    rig.add(eye);
    mesh(sphere, ink, eye).scale.set(0.125, 0.125, 0.056);
    const flash = mesh(bead, glint, eye),
      dot = mesh(bead, glint, eye);
    flash.scale.setScalar(0.036);
    dot.scale.setScalar(0.016);
    dot.position.set(-0.035, -0.045, 0.052);
    const cheek = mesh(sphere, blush);
    cheek.scale.set(0.093, 0.053, 0.022);
    cheek.position.set(0.53 * sign, 0.72, depth(0.53, 0.72) + 0.006);
    cheek.rotation.y = sign * 0.55;
    return { eye, flash, dot, sign, brow: mesh(browGeo, ink) };
  });
  const smile = makeSmile(),
    mouth = mesh(smile.geo, line),
    open = mesh(sphere, ink);
  const antenna = new THREE.Group();
  antenna.position.y = 1.62;
  rig.add(antenna);
  mesh(
    new THREE.CylinderGeometry(0.014, 0.014, 0.52, 12),
    gloss(PEARL),
    antenna,
  ).position.y = 0.26;
  const tip = mesh(
    new THREE.CapsuleGeometry(0.062, 0.15, 8, 20),
    gloss(PEARL),
    antenna,
  );
  tip.position.y = 0.3;

  const face = { ...moods.happy };
  let gx = 0,
    gy = 0,
    droop = 0,
    velocity = 0,
    first = true;
  function update({
    time = 0,
    dt = 1 / 60,
    pointerX = 0,
    pointerY = 0,
    mood = "happy",
    tapAge = Infinity,
    reduced = false,
  } = {}) {
    const t = reduced ? 0 : time,
      step = clamp(dt, 0, 0.05);
    const snap = first || reduced;
    const blend = snap ? 1 : 1 - exp(-10 * step);
    const goal = moods[mood] || moods.happy;
    for (const k of keys) face[k] = lerp(face[k], goal[k], blend);
    gx = lerp(gx, reduced ? 0 : clamp(pointerX, -1, 1), blend);
    gy = lerp(gy, reduced ? 0 : clamp(pointerY, -1, 1), blend);
    first = false;
    const blinkAt = (x) => Math.max(0, 1 - Math.abs((t % 8.4) - x) / 0.102);
    const blink = Math.max(blinkAt(1.76), blinkAt(5.12), blinkAt(5.46));
    const age = reduced || tapAge < 0 ? Infinity : tapAge;
    const flight = clamp((age - 0.115) / 0.55, 0, 1);
    const jump = 4 * flight * (1 - flight);
    const turn = smoothstep(flight, 0, 1);
    const anticipation = age < 0.115 ? 0.16 * sin((age / 0.115) * PI) : 0;
    const impact =
      age > 0.665 && age < 1.55
        ? 0.19 * exp(-8 * (age - 0.665)) * sin(26 * (age - 0.665))
        : 0;
    const squash = anticipation + impact - 0.08 * sin(PI * flight) ** 2;
    const h = (1 - squash) * (1 + 0.012 * sin(t * 2.6)),
      w = 1 / sqrt(h);
    rig.scale.set(w, h, w);
    rig.position.y = 0.65 * jump - 0.058 * h;
    rig.rotation.set(
      -0.09 * gy + 0.018 * sin(1.72 * t),
      gx * 0.24 + turn * 2 * PI,
      -0.04 * gx + 0.023 * sin(t * 1.9) + 0.17 * jump,
      "YXZ",
    );
    skin.color.copy(BLUE).lerp(ROSE, face.rose);
    skin.emissive.copy(skin.color);
    skin.sheenColor.copy(skin.color).lerp(WHITE, 0.5);
    for (const { eye, flash, dot, sign, brow } of eyes) {
      const x = sign * 0.31 + gx * 0.07,
        y = 0.92 + gy * 0.06;
      eye.position.set(x, y, depth(x, y) - 0.008);
      eye.rotation.set(-0.19, x * 0.86, 0, "YXZ");
      eye.scale.set(face.e, Math.max(0.07, face.e * 1.3 * (1 - blink)), 1);
      flash.position.set(0.035 + gx * 0.022, 0.05 + gy * 0.018, 0.054);
      dot.visible = flash.visible = blink < 0.53;
      const bx = sign * 0.32 + gx * 0.05,
        by =
          1.17 +
          (sign > 0 ? face.br : face.bl) * 0.7 +
          gy * 0.03 +
          0.028 * jump;
      brow.position.set(bx, by, depth(bx, by) + 0.025);
      brow.rotation.set(
        -0.55,
        bx,
        PI / 2 + (sign > 0 ? face.tr : face.tl),
        "YXZ",
      );
    }
    mouth.visible = face.op < 0.3;
    open.visible = !mouth.visible;
    if (mouth.visible) smile.paint(face, gx);
    open.position.set(gx * 0.05, 0.63, depth(gx * 0.05, 0.63));
    open.scale.set(0.085, 0.085 * (1.25 * face.op + 0.1), 0.034);
    const targetDroop =
      face.dr + 0.053 * sin(t * 3.1) + squash * 0.9 + 0.38 * jump + 0.1 * gx;
    if (snap) {
      droop = targetDroop;
      velocity = 0;
    } else {
      velocity += (210 * (targetDroop - droop) - 13 * velocity) * step;
      droop += velocity * step;
    }
    antenna.rotation.z = droop;
    tip.material.color.copy(PEARL).lerp(ROSE, face.rose * 0.8);
  }
  function dispose() {
    const resources = new Set();
    rig.traverse((item) => {
      if (item.isMesh) {
        resources.add(item.geometry);
        resources.add(item.material);
      }
    });
    resources.forEach((r) => r.dispose());
    target.dispose();
    group.removeFromParent();
  }
  update();
  first = true;
  return { group, update, dispose };
}
