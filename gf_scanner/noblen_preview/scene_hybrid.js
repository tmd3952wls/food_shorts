import * as T from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { clone as cloneSkel } from 'three/addons/utils/SkeletonUtils.js';

// ---------------------------------------------------------------------------
// 1. 렌더러 & 2D 하이브리드 합성 캔버스 초기화 (Blender 0% — 순수 WebGL GPU + 2D Canvas)
// ---------------------------------------------------------------------------
const params = new URLSearchParams(location.search);
const W = +(params.get('w') || 720);
const H = Math.round(W * 16 / 9);

const renderer = new T.WebGLRenderer({
  alpha: true,
  antialias: true,
  preserveDrawingBuffer: true,
  powerPreference: 'high-performance',
});
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.toneMapping = T.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;

// 듀얼 분할 스캔(S06)용 보조 렌더러 오프스크린 캔버스
const outCanvas = document.createElement('canvas');
outCanvas.width = W;
outCanvas.height = H;
document.body.appendChild(outCanvas);
const ctx = outCanvas.getContext('2d', { alpha: false });

await Promise.all([
  document.fonts.load('900 64px PretendardBlack'),
  document.fonts.load('800 54px PretendardExtra'),
]);

const { PI, sin, cos, abs, pow, min, max } = Math;
const TAU = PI * 2;
const V3 = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
const clamp01 = x => min(1, max(0, x));
const lerp = (a, b, u) => a + (b - a) * u;
const ramp = (a, b, t) => clamp01((t - a) / (b - a));
const smooth = (a, b, t) => { const u = ramp(a, b, t); return u * u * (3 - 2 * u); };
const pulse = (t, center, width) => Math.exp(-(((t - center) / width) ** 2));

let rngState = 918273;
function srand() {
  rngState = (rngState * 16807) % 2147483647;
  return rngState / 2147483647;
}

// ---------------------------------------------------------------------------
// 2. 실사 3D 아바타·모션캡처·HDRI 로드
// ---------------------------------------------------------------------------
const gltfLoader = new GLTFLoader();
const assetNames = [
  'avaturn', 'avatarsdk', 'brunette', 'rpm_male',
  'F_Talk1', 'F_Talk2', 'F_Talk3', 'F_Walk1', 'M_Expr4', 'M_Expr8', 'croissant'
];
const assets = {};
await Promise.all(assetNames.map(async name => {
  const url = name === 'croissant'
    ? '/gf_scanner/assets_hq/models/croissant/croissant.gltf'
    : `/gf_scanner/assets_living/${name}.glb`;
  assets[name] = await gltfLoader.loadAsync(url);
}));
const hdriEnv = await new RGBELoader().loadAsync('/gf_scanner/assets_hq/cafe_indoor_2k.hdr');
hdriEnv.mapping = T.EquirectangularReflectionMapping;

// ---------------------------------------------------------------------------
// 3. 공통 머티리얼 & 지오메트리 헬퍼
// ---------------------------------------------------------------------------
const stdMat = (color, metalness = 0.0, roughness = 0.45, extra = {}) =>
  new T.MeshStandardMaterial({ color, metalness, roughness, ...extra });
const basicMat = (color, extra = {}) =>
  new T.MeshBasicMaterial({ color, toneMapped: false, side: T.DoubleSide, ...extra });

function makeCanvasTex(w, h, drawFn) {
  const cv = document.createElement('canvas');
  cv.width = w; cv.height = h;
  drawFn(cv.getContext('2d'), w, h);
  const tx = new T.CanvasTexture(cv);
  tx.colorSpace = T.SRGBColorSpace;
  tx.anisotropy = 8;
  return tx;
}

const woodTex = makeCanvasTex(512, 512, (g, w, h) => {
  g.fillStyle = '#8b4e32';
  g.fillRect(0, 0, w, h);
  for (let i = 0; i < 2400; i++) {
    const y = srand() * h;
    g.strokeStyle = (i % 2 === 0) ? 'rgba(42,16,6,0.16)' : 'rgba(255,216,152,0.12)';
    g.lineWidth = 0.8 + srand() * 2.0;
    g.beginPath();
    g.moveTo(0, y);
    g.bezierCurveTo(w * 0.35, y + srand() * 10 - 5, w * 0.7, y + srand() * 10 - 5, w, y + 3);
    g.stroke();
  }
});

const M = {
  gold:    stdMat(0xdca044, 0.86, 0.21),
  copper:  stdMat(0xcf6638, 0.78, 0.24),
  steel:   stdMat(0xc2ced8, 0.90, 0.18),
  dark:    stdMat(0x161f29, 0.72, 0.28),
  cream:   stdMat(0xfff2de, 0.04, 0.24),
  teal:    stdMat(0x0c4c54, 0.05, 0.52),
  cherry:  stdMat(0x882c24, 0.05, 0.45),
  leaf:    stdMat(0x276646, 0.04, 0.55),
  wood:    stdMat(0xffffff, 0.05, 0.32, { map: woodTex }),
  walnut:  stdMat(0x2f1810, 0.05, 0.42),
  tapeBlue:stdMat(0x1e78d6, 0.18, 0.32),
  warmGlow:basicMat(0xffe2a8),
  cyanGlow:basicMat(0x36f9ff),
  redGlow: basicMat(0xff2c16),
};

const boxGeo = new T.BoxGeometry(1, 1, 1);
const sphGeo = new T.SphereGeometry(1, 28, 18);

function put(parent, obj, x = 0, y = 0, z = 0) {
  parent.add(obj);
  obj.position.set(x, y, z);
  return obj;
}
const grp = (parent, x = 0, y = 0, z = 0) => put(parent, new T.Group(), x, y, z);
function addMesh(parent, geo, mat, x = 0, y = 0, z = 0) {
  const m = put(parent, new T.Mesh(geo, mat), x, y, z);
  m.castShadow = m.receiveShadow = !mat.isMeshBasicMaterial;
  return m;
}
function addBox(parent, mat, sx, sy, sz, x = 0, y = 0, z = 0) {
  const m = addMesh(parent, boxGeo, mat, x, y, z);
  m.scale.set(sx, sy, sz);
  return m;
}
function addBall(parent, mat, sx, sy, sz, x = 0, y = 0, z = 0) {
  const m = addMesh(parent, sphGeo, mat, x, y, z);
  m.scale.set(sx, sy, sz);
  return m;
}
function addCyl(parent, mat, rTop, h, x = 0, y = 0, z = 0, rBot = rTop, seg = 48) {
  return addMesh(parent, new T.CylinderGeometry(rTop, rBot, h, seg), mat, x, y, z);
}
function addRing(parent, mat, r, tube, x = 0, y = 0, z = 0) {
  return addMesh(parent, new T.TorusGeometry(r, tube, 12, 64), mat, x, y, z);
}
function addTube(parent, mat, pts, r) {
  const curve = new T.CatmullRomCurve3(pts.map(p => V3(...p)));
  return addMesh(parent, new T.TubeGeometry(curve, 28, r, 10, false), mat);
}

const glowTex = makeCanvasTex(128, 128, g => {
  const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grd.addColorStop(0.0, 'rgba(255,255,255,1)');
  grd.addColorStop(0.22, 'rgba(255,255,255,0.65)');
  grd.addColorStop(0.55, 'rgba(255,255,255,0.16)');
  grd.addColorStop(1.0, 'rgba(255,255,255,0)');
  g.fillStyle = grd;
  g.fillRect(0, 0, 128, 128);
});
function addGlow(parent, color, sx, sy, x = 0, y = 0, z = 0, opacity = 0.8) {
  const sp = put(parent, new T.Sprite(new T.SpriteMaterial({
    color, map: glowTex, transparent: true, opacity,
    depthWrite: false, blending: T.AdditiveBlending,
  })), x, y, z);
  sp.scale.set(sx, sy, 1);
  return sp;
}

function makeExtrudedGear(parent, r, teeth, x, y, z, mat) {
  const g = grp(parent, x, y, z);
  const sh = new T.Shape();
  for (let i = 0; i < teeth * 4; i++) {
    const a = (i * TAU) / (teeth * 4);
    const rad = r * ([0.90, 1.0, 1.0, 0.90][i % 4]);
    if (i === 0) sh.moveTo(rad * cos(a), rad * sin(a));
    else sh.lineTo(rad * cos(a), rad * sin(a));
  }
  sh.closePath();
  const hole = new T.Path();
  hole.absarc(0, 0, r * 0.66, 0, TAU, true);
  sh.holes.push(hole);
  addMesh(g, new T.ExtrudeGeometry(sh, {
    depth: r * 0.11, bevelThickness: r * 0.016, bevelSize: r * 0.012, bevelSegments: 2
  }), mat);
  for (let i = 0; i < 3; i++) {
    const spk = addBox(g, mat, r * 1.52, r * 0.11, r * 0.09, 0, 0, r * 0.05);
    spk.rotation.z = (PI * i) / 3;
  }
  const hub = addCyl(g, mat, r * 0.24, r * 0.19, 0, 0, r * 0.05, r * 0.24, 28);
  hub.rotation.x = PI / 2;
  const pin = addCyl(g, M.dark, r * 0.11, r * 0.22, 0, 0, r * 0.055, r * 0.11, 24);
  pin.rotation.x = PI / 2;
  return g;
}

const cam = new T.PerspectiveCamera(38, 9 / 16, 0.008, 60);
function setCam(pos, aim, fov = 38, roll = 0) {
  cam.position.copy(pos);
  cam.lookAt(aim);
  cam.rotateZ(roll);
  cam.fov = fov;
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld();
}

// ---------------------------------------------------------------------------
// 4. 실사 3D 아바타 + Three.js AnimationMixer(쿼터니언 직접 매핑) + ARKit 표정 컨트롤러
// ---------------------------------------------------------------------------
function createActor(sceneTarget, who, clipName, x, z, rotY) {
  const pivot = grp(sceneTarget, x, 0, z);
  pivot.rotation.y = rotY;
  const model = cloneSkel(assets[who].scene);
  pivot.add(model);

  const mixer = new T.AnimationMixer(model);
  const clip = assets[clipName].animations[0].clone();
  clip.tracks = clip.tracks.filter(
    tr => tr.name.endsWith('quaternion') && !tr.name.includes('Eye') && !tr.name.startsWith('Armature')
  );
  mixer.clipAction(clip).play();

  const morphMeshes = [];
  model.traverse(n => {
    if (!n.isMesh) return;
    n.castShadow = n.receiveShadow = true;
    n.frustumCulled = false;
    if (n.name === 'outfit_top') {
      n.material = stdMat(0x135a6d, 0.0, 0.82, { side: T.DoubleSide });
      const geo = n.geometry;
      if (!geo.userData.inflated) {
        const pos = geo.attributes.position, nor = geo.attributes.normal;
        for (let i = 0; i < pos.count; i++) {
          pos.setXYZ(i,
            pos.getX(i) + 0.004 * nor.getX(i),
            pos.getY(i) + 0.004 * nor.getY(i),
            pos.getZ(i) + 0.004 * nor.getZ(i)
          );
        }
        geo.userData.inflated = true;
        pos.needsUpdate = true;
      }
    }
    if (/Teeth/i.test(n.name)) {
      n.material = stdMat(0x9a8b7e, 0.0, 0.42, { emissive: 0x453832 });
      n.receiveShadow = false;
    }
    if (n.name.toLowerCase().includes('glasses')) n.visible = false;
    if (n.morphTargetDictionary) morphMeshes.push(n);
  });

  const bone = nm => model.getObjectByName(nm);
  const head = bone('Head');
  const le = bone('LeftEye');
  const re = bone('RightEye');
  const worldPos = node => node.getWorldPosition(V3());
  const setMorph = (k, val) => {
    for (const m of morphMeshes) {
      const idx = m.morphTargetDictionary[k];
      if (idx != null) m.morphTargetInfluences[idx] = val;
    }
  };
  const eyeCenter = () => worldPos(le).lerp(worldPos(re), 0.5);
  function poseAt(timeSec) {
    mixer.setTime(timeSec);
    model.updateMatrixWorld(true);
  }
  poseAt(0.2);
  return { pivot, model, mixer, head, le, re, bone, worldPos, setMorph, eyeCenter, poseAt };
}

// ---------------------------------------------------------------------------
// 5. STAGE A: 골든아워 부티크 에스프레소 카페 & 대폭발(S01~S03, S05, S07, S08)
// ---------------------------------------------------------------------------
const cafe = new T.Scene();
cafe.environment = hdriEnv;
cafe.environmentIntensity = 0.56;
cafe.background = new T.Color(0xffdfa8);
cafe.fog = new T.FogExp2(0xffdfa8, 0.046);

const sunLight = put(cafe, new T.DirectionalLight(0xffe3c2, 2.2), 2.4, 4.3, 2.3);
sunLight.castShadow = true;
Object.assign(sunLight.shadow.camera, { left: -1.8, right: 1.8, top: 1.8, bottom: -1.8, near: 0.1, far: 10 });
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.normalBias = 0.0012;
sunLight.shadow.bias = -0.00015;
put(cafe, sunLight.target, 0, 1.25, 0);

const rimLight = put(cafe, new T.DirectionalLight(0xffb874, 3.2), -1.1, 2.1, -3.0);
put(cafe, new T.HemisphereLight(0xfff4e4, 0xebc6be, 0.68));
const hellFireLight = put(cafe, new T.PointLight(0xff3300, 0, 5.5), 0, 1.15, 0.42);

// 카페 인물 4명: 여친(avaturn), 남친(avatarsdk), 지나가는 손님(rpm_male), 뒷좌석 대화 손님(brunette)
const girl = createActor(cafe, 'avaturn',   'F_Talk1',  0.0, -0.46, 0);
const boy  = createActor(cafe, 'avatarsdk', 'M_Expr4',  0.0,  0.68, PI);
const walker = createActor(cafe, 'rpm_male',  'F_Walk1', -1.8, -1.58, PI / 2);
const patron = createActor(cafe, 'brunette',  'F_Talk3',  1.15, -1.92, -0.45);

// 원목 & 황동 비스트로 테이블 + 라떼아트 컵 + 크루아상 + 스푼
const table = grp(cafe, 0, 1.305, 0.10);
addCyl(table, M.wood, 0.365, 0.064, 0, 0, 0);
addCyl(table, M.gold, 0.367, 0.013, 0, -0.018, 0);
addCyl(table, M.gold, 0.042, 1.25, 0, -0.66, 0, 0.075);
addCyl(table, M.dark, 0.25, 0.05, 0, -1.28, 0);

const mug = grp(table, -0.115, 0.043, 0.028);
const plate = grp(table, 0.155, 0.043, 0.012);
addCyl(mug, M.cream, 0.104, 0.011, 0, 0.002, 0);
addRing(mug, M.gold, 0.099, 0.0015, 0, 0.009, 0).rotation.x = PI / 2;
const cup = grp(mug, 0, 0.008, 0);
addMesh(cup, new T.LatheGeometry(
  [[0,0],[0.038,0],[0.042,0.008],[0.056,0.03],[0.062,0.081],[0.058,0.083],[0.053,0.038],[0,0.013]].map(v => new T.Vector2(...v)), 64
), M.teal);
addRing(cup, M.gold, 0.061, 0.0016, 0, 0.082, 0).rotation.x = PI / 2;
addRing(cup, M.teal, 0.026, 0.006, -0.063, 0.047, 0);

const latteTex = makeCanvasTex(512, 512, (g, w, h) => {
  const grd = g.createRadialGradient(248, 240, 0, 256, 256, 256);
  grd.addColorStop(0.0, '#b35722');
  grd.addColorStop(0.88, '#cd7a3d');
  grd.addColorStop(0.95, '#ffde8e');
  grd.addColorStop(1.0, '#692913');
  g.fillStyle = grd; g.fillRect(0, 0, w, h);
  g.translate(256, 212);
  for (let i = 0; i < 8; i++) {
    g.fillStyle = (i % 2 === 0) ? '#fff3cc' : '#c48143';
    g.beginPath();
    g.moveTo(0, 198);
    g.bezierCurveTo(-410, -120, -28, -166, 0, -54);
    g.bezierCurveTo(28, -166, 410, -120, 0, 198);
    g.fill();
    g.scale(0.86, 0.88);
  }
});
addMesh(cup, new T.CircleGeometry(0.057, 64), stdMat(0xffffff, 0, 0.30, { map: latteTex }), 0, 0.076, 0).rotation.x = -PI / 2;

addCyl(plate, M.cream, 0.128, 0.012, 0, 0, 0);
addRing(plate, M.gold, 0.122, 0.002, 0, 0.006, 0).rotation.x = PI / 2;
const pastry = assets.croissant.scene.clone();
plate.add(pastry);
const pBox = new T.Box3().setFromObject(pastry);
const pScale = 0.20 / max(...pBox.getSize(V3()).toArray());
pastry.scale.setScalar(pScale);
pastry.position.copy(pBox.getCenter(V3())).multiplyScalar(-pScale);
pastry.position.y = 0.009 - pBox.min.y * pScale;
pastry.traverse(o => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });

const spoon = grp(table, 0.008, 0.043, 0.128);
addBox(spoon, M.steel, 0.009, 0.004, 0.13, 0, 0.004, 0);
addBall(spoon, M.steel, 0.015, 0.006, 0.022, 0, 0.005, -0.075);
spoon.rotation.y = -0.2;

// 카페 후경 에스프레소 바 선반·식물·에디슨 펜던트 조명·통유리 스카이라인
addBox(cafe, M.teal, 10, 5, 0.1, 0, 1.5, -2.85);
addBox(cafe, M.teal, 10, 5, 0.1, 0, 1.5,  3.05);
addBox(cafe, M.wood, 9, 0.1, 9, 0, -0.05, 0);
addBox(cafe, M.walnut, 9, 0.1, 9, 0, 3.22, 0);

function addPlant(parent, x, y, z, sc) {
  const pot = grp(parent, x, y, z);
  pot.scale.setScalar(sc);
  addCyl(pot, M.copper, 0.13, 0.25, 0, 0.125, 0, 0.095);
  for (let j = 0; j < 14; j++) {
    const a = (TAU * j) / 14, r = 0.09 + srand() * 0.14;
    const lf = addBall(pot, M.leaf, 0.055, 0.14 + srand() * 0.16, 0.02, r * sin(a), 0.36 + srand() * 0.22, r * cos(a));
    lf.rotation.order = 'YXZ'; lf.rotation.y = a; lf.rotation.x = 0.42 + srand() * 0.85;
  }
}

const pendants = [];
const jarMats = [stdMat(0x134a48, 0.3), stdMat(0xee9e48, 0.35), stdMat(0x8a3626, 0.25), M.cream];
for (const sgn of [-1, 1]) {
  const bar = grp(cafe, 0, 0, sgn < 0 ? -2.70 : 2.90);
  if (sgn > 0) bar.rotation.y = PI;
  addBox(bar, M.wood, 7.0, 1.04, 0.65, 0, 0.52, 0.26);
  addBox(bar, M.cream, 7.0, 0.065, 0.77, 0, 1.06, 0.32);
  for (let i = -5; i <= 5; i++) addBox(bar, M.gold, 0.022, 3.0, 0.04, i * 0.70, 1.5, 0);
  for (let j = 0; j < 3; j++) {
    const sy = 1.43 + j * 0.52;
    addBox(bar, M.wood, 6.4, 0.052, 0.28, 0, sy, 0.12);
    addBox(bar, M.warmGlow, 6.4, 0.014, 0.02, 0, sy - 0.03, 0.22);
    for (let k = 0; k < 18; k++) {
      const jx = srand() * 5.2 - 2.6;
      if (abs(jx) < 0.28) continue;
      const jh = 0.10 + srand() * 0.15, jr = 0.038 + srand() * 0.032;
      addCyl(bar, jarMats[k % 4], jr, jh, jx, sy + jh / 2 + 0.026, 0.13);
      addCyl(bar, M.gold, jr * 0.88, 0.028, jx, sy + jh + 0.035, 0.13);
    }
  }
  for (const px of [-2.1, -0.82, 0.84, 2.1]) {
    const pd = grp(bar, px, 3.15, 1.12);
    pendants.push(pd);
    const len = 0.78 + srand() * 0.38;
    addCyl(pd, M.dark, 0.006, len, 0, -len / 2, 0);
    addCyl(pd, M.gold, 0.036, 0.12, 0, -len, 0);
    addCyl(pd, M.copper, 0.048, 0.13, 0, -len - 0.098, 0, 0.15);
    const bulb = addBall(pd, M.warmGlow, 0.115, 0.085, 0.115, 0, -len - 0.155, 0);
    addGlow(pd, 0xffbe5d, 0.92, 0.92, 0, bulb.position.y, 0, 0.44);
  }
  addPlant(bar, -1.35, 1.10, 0.42, 1.45);
  addPlant(bar,  1.35, 1.10, 0.42, 1.45);
}
for (let j = -4; j <= 4; j++) {
  addBox(cafe, M.teal, 0.16, 3.6, 0.056, -2.6, 1.7, j * 0.72);
  addBox(cafe, M.teal, 0.12, 0.04, 0.72, -2.6, 1.4, j * 0.72);
  addBox(cafe, M.teal, 0.12, 0.04, 0.72, -2.6, 2.56, j * 0.72);
}

const skyTex = makeCanvasTex(1024, 512, (g, w, h) => {
  const gr = g.createLinearGradient(0, 0, 0, h);
  gr.addColorStop(0, '#55a0c4'); gr.addColorStop(0.5, '#ffe3b5'); gr.addColorStop(1, '#eca36f');
  g.fillStyle = gr; g.fillRect(0, 0, w, h);
  for (let l = 0; l < 3; l++) {
    for (let x = 0; x < w;) {
      const bw = 28 + srand() * 110, by = 115 + srand() * 165 + l * 75;
      g.fillStyle = ['#9cafb8', '#7c909c', '#4f6775'][l];
      g.fillRect(x, by, bw, h);
      x += bw + 4;
    }
  }
});
const skyMat = basicMat(0xffffff, { map: skyTex });
addBox(cafe, skyMat, 0.02, 5.5, 10, -4.5, 1.52, 0);

// 지옥행 폭발 파편 110개 + 커피 물방울 48개 + 화염 스프라이트 84개
const debris = [], coffeeDrops = [];
const emberMat = basicMat(0xff6e1a);
for (let i = 0; i < 110; i++) {
  const a = srand() * TAU, sp = 0.35 + srand() * 1.55;
  const o = (i < 52)
    ? addMesh(cafe, new T.TetrahedronGeometry(0.018 + srand() * 0.082), (i % 3 ? M.wood : emberMat))
    : addBall(cafe, (i % 3 ? emberMat : M.warmGlow), 0.005, 0.018 + srand() * 0.045, 0.005);
  debris.push({ o, a, sp, x: sin(a) * 0.38, z: cos(a) * 0.38, dt: srand() * 0.48, v: 1.5 + srand() * 4.1 });
}
for (let i = 0; i < 48; i++) {
  const a = srand() * TAU, r = 0.003 + srand() * 0.006;
  const o = addBall(cafe, stdMat(i % 4 ? 0x6e3012 : 0xe9b968, 0.05, 0.14), r, r * 2.2, r);
  coffeeDrops.push({ o, a, v: 1.1 + srand() * 1.7, sp: 0.22 + srand() * 0.82 });
}
const flames = Array.from({ length: 84 }, (_, i) => {
  const a = srand() * TAU, r = 0.65 + srand() * 0.60;
  return { f: addGlow(cafe, (i % 3 ? 0xff4200 : 0xffc63d), 1, 1, sin(a) * r, 0.35, 0.1 + cos(a) * r, 1), k: srand() };
});

// ---------------------------------------------------------------------------
// 6. STAGE B: 3초 시한폭탄 크로노그래프 & 22개 역회전 황동·강철 기어 (S04: 5.994 ~ 7.732s)
// ---------------------------------------------------------------------------
const bombScene = new T.Scene();
bombScene.background = new T.Color(0x160308);
bombScene.environment = hdriEnv;
bombScene.environmentIntensity = 1.2;
put(bombScene, new T.DirectionalLight(0xffecd0, 2.4), 3, 3, 4);
put(bombScene, new T.DirectionalLight(0x62ccff, 3.6), -3, 1, -2);
const alarmRed = put(bombScene, new T.PointLight(0xff1913, 24), 0, 1.5, 1.4);

const bgGears = [];
for (let i = 0; i < 22; i++) {
  const a = i * 2.38, r = 1.48 + (i % 4) * 0.44;
  bgGears.push(makeExtrudedGear(bombScene, 0.46 + (i % 3) * 0.22, 22, sin(a) * r, cos(a) * r, -0.52 - (i % 4) * 0.22, (i % 3 === 0 ? M.steel : (i % 3 === 1 ? M.gold : M.copper))));
}
const clockGrp = grp(bombScene);
addCyl(clockGrp, M.dark, 1.28, 0.42, 0, 0, -0.21).rotation.x = PI / 2;
addCyl(clockGrp, stdMat(0x100c14, 0.7, 0.3), 1.02, 0.14, 0, 0, -0.02).rotation.x = PI / 2;
for (const [r, tb, m] of [[1.29,0.04,M.steel],[1.22,0.042,M.gold],[1.16,0.024,M.redGlow],[1.01,0.044,M.gold],[0.78,0.013,M.redGlow]]) {
  addRing(clockGrp, m, r, tb, 0, 0, 0.082);
}
const clockTicks = [];
for (let i = 0; i < 90; i++) {
  const a = -(TAU * i) / 90, tg = grp(clockGrp);
  tg.rotation.z = a;
  clockTicks.push(addBox(tg, (i % 5 ? M.redGlow : M.cream), (i % 5 ? 0.024 : 0.054), (i % 5 ? 0.10 : 0.165), 0.035, 0, 0.90, 0.078));
}
const sweepHand = grp(clockGrp);
addBox(sweepHand, M.warmGlow, 0.042, 0.34, 0.025, 0, 0.93, 0.17);
addGlow(sweepHand, 0xff3b10, 0.75, 0.75, 0, 0.90, 0.23);
const countMeshes = [0, 1, 2, 3].map(num => {
  const tx = makeCanvasTex(512, 512, g => {
    g.fillStyle = '#fff4de'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = '900 410px PretendardBlack'; g.fillText(String(num), 256, 272);
  });
  return addMesh(clockGrp, new T.PlaneGeometry(1.36, 1.36), basicMat(0xffffff, { map: tx, transparent: true }), 0, 0, 0.085);
});
const clockCorona = addGlow(clockGrp, 0xff1600, 3.5, 3.5, 0, 0, 0.07, 0.45);

// ---------------------------------------------------------------------------
// 7. STAGE C: 과학의 힘 3D 홀로그램 광학 분해도 & 최종 '청테이프 붙은' 스캔 안경 히어로 (S09 & S12 후반)
// ---------------------------------------------------------------------------
const labScene = new T.Scene();
labScene.background = new T.Color(0x051526);
labScene.environment = hdriEnv;
labScene.environmentIntensity = 1.75;
put(labScene, new T.DirectionalLight(0xffecd0, 2.4), 3, 3, 4);
put(labScene, new T.DirectionalLight(0x52d4ff, 3.9), -3, 1, -2);
const labLaser = put(labScene, new T.PointLight(0x32faff, 7), 0.7, 0.7, 1.4);

const heroGlasses = grp(labScene);
const opticPods = [], labRings = [];
const glassLensMat = stdMat(0x066688, 0.6, 0.11, { transparent: true, opacity: 0.72, side: T.DoubleSide });

for (const sgn of [-1, 1]) {
  const pod = grp(heroGlasses, 0.60 * sgn, 0, 0);
  opticPods.push(pod);
  addRing(pod, M.dark, 0.505, 0.062, 0, 0, 0);
  addRing(pod, M.steel, 0.492, 0.024, 0, 0, 0.058);
  addBox(pod, M.dark, 0.23, 0.22, 0.23, 0.53 * sgn, 0, 0);
  addBox(pod, M.gold, 0.17, 0.095, 0.25, 0.55 * sgn, 0, 0);
  addTube(pod, M.dark, [[0.56*sgn,0,0],[0.62*sgn,0.03,-0.8],[0.66*sgn,0.04,-1.62],[0.59*sgn,-0.15,-1.98]], 0.052);
  addTube(pod, M.cyanGlow, [[0.61*sgn,0.018,-0.13],[0.67*sgn,0.055,-0.9],[0.69*sgn,0.044,-1.55]], 0.010);

  const layers = [];
  pod.userData.layers = layers;
  for (let j = 0; j < 6; j++) {
    const lg = grp(pod);
    layers.push(lg);
    if (j === 1 || j === 4) {
      addRing(lg, (j === 4 ? M.cyanGlow : M.gold), 0.436, 0.016, 0, 0, 0);
      addBall(lg, glassLensMat, 0.43, 0.43, 0.04, 0, 0, 0);
    } else if (j === 2) {
      const cg = makeExtrudedGear(lg, 0.455, 38, 0, 0, 0, M.gold);
      cg.children.slice(1).forEach(ch => { ch.visible = false; });
      addRing(lg, M.cyanGlow, 0.31, 0.01, 0, 0, 0);
    } else {
      addRing(lg, (j === 3 ? M.steel : M.dark), 0.46, 0.032, 0, 0, 0);
      for (let k = 0; k < 32; k++) {
        const a = (TAU * k) / 32;
        const tk = addBox(lg, (k % 3 ? M.steel : M.cyanGlow), 0.01, (k % 3 ? 0.022 : 0.05), 0.014, 0.45 * sin(a), 0.45 * cos(a), 0.035);
        tk.rotation.z = -a;
      }
    }
  }
  addGlow(pod, 0x15eeff, 1.85, 1.85, 0, 0, 0.25, 0.48);
}
addTube(heroGlasses, M.steel, [[-0.16, 0.11, 0], [0, 0.16, 0.02], [0.16, 0.11, 0]], 0.042);

// ★ 개그 포인트: 2D 만화에서 청테이프+망치로 뚝딱 만든 뒤 3D 완성본 미간에도 실제로 파란 청테이프가 칭칭 감겨 있음! ★
const gagTapeGrp = grp(heroGlasses, 0, 0.15, 0.02);
addBox(gagTapeGrp, M.tapeBlue, 0.34, 0.17, 0.18, 0, 0, 0).rotation.z = -0.14;
addBox(gagTapeGrp, M.tapeBlue, 0.31, 0.15, 0.19, 0.02, 0.01, 0).rotation.z = 0.19;
const gagPointer = grp(heroGlasses, 1.18, 0.14, -0.35);
addCyl(gagPointer, M.steel, 0.065, 0.72, 0, 0, 0).rotation.x = PI / 2;
addBox(gagPointer, M.tapeBlue, 0.22, 0.20, 0.24, -0.04, -0.02, 0.05);
addGlow(gagPointer, 0xff2222, 0.45, 0.45, 0, 0, 0.38, 0.95);

for (let j = 0; j < 10; j++) {
  const rg = grp(labScene, 0, 0, -2.3 - j * 0.52);
  labRings.push(rg);
  addRing(rg, (j % 3 ? M.dark : M.steel), 2.6, 0.11, 0, 0, 0);
  for (let k = 0; k < 10; k++) {
    const a = (TAU * k) / 10;
    const fin = addBox(rg, (k % 2 ? M.cyanGlow : M.gold), 0.85, 0.044, 0.06, 2.42 * sin(a), 2.42 * cos(a), 0);
    fin.rotation.z = -a;
  }
}
addGlow(labScene, 0x2aaeff, 10, 10, 0, 0, -6, 1.0);

// ---------------------------------------------------------------------------
// 8. 3D 씬 시간축 업데이트 & 카메라 연출 (0.00 ~ 20.80s)
// ---------------------------------------------------------------------------
// 실제 음절 타이밍 기반 여친 립싱크 (3.33 ~ 5.26s)
const GF_SYLLABLES = [3.35, 3.50, 3.63, 3.79, 3.98, 4.16, 4.34, 4.50, 4.70, 4.88, 5.08];
const BF_SHOUT_SYL = [11.55, 11.78, 11.96, 12.16, 12.50, 12.66];

function updateCafeWorld(t) {
  girl.poseAt(0.85 + t * 0.95);
  boy.poseAt(0.45 + t * 0.88);
  walker.poseAt(t * 1.15);
  patron.poseAt(1.2 + t * 0.90);

  walker.pivot.position.x = -1.85 + ((t * 0.95) % 4.2);

  // 여친 눈을 가늘게 뜨는 표정 변화 (1.58 ~ 3.33s) & 대사 립싱크 (3.33 ~ 5.26s)
  const squint = smooth(1.62, 2.15, t) * (1.0 - 0.35 * smooth(3.40, 4.10, t));
  girl.head.rotation.z += -0.13 * squint + 0.04 * sin(t * 4.5);
  girl.head.rotation.x += 0.05 * squint + 0.04 * sin(t * 7.2);
  girl.head.rotation.y += 0.05 * sin(t * 3.6);

  const blinkGF = pulse(t, 0.72, 0.045) + pulse(t, 3.22, 0.045) + pulse(t, 5.05, 0.045) + pulse(t, 10.45, 0.045);
  for (const side of ['Left', 'Right']) {
    girl.setMorph('eyeBlink' + side, min(1, blinkGF));
    girl.setMorph('browDown' + side, 0.90 * squint);
    girl.setMorph('eyeSquint' + side, 0.78 * squint);
    girl.setMorph('cheekSquint' + side, 0.52 * squint);
  }
  girl.setMorph('mouthSmile', max(0, 0.56 - 0.54 * smooth(1.58, 2.05, t)));

  let gfJaw = 0.03;
  for (const st of GF_SYLLABLES) gfJaw += 0.36 * pulse(t, st, 0.065);
  girl.setMorph('jawOpen', min(0.68, gfJaw));
  girl.setMorph('viseme_O', min(0.55, 0.42 * pulse(t, 3.38, 0.08) + 0.40 * pulse(t, 3.80, 0.08) + 0.38 * pulse(t, 4.88, 0.09)));

  // 남친 멘붕·분노 표정 (5.25s~ 및 11.51~12.95s)
  const panic = max(smooth(5.15, 5.55, t) * (1 - smooth(6.0, 6.2, t)), smooth(7.70, 8.10, t));
  let bfJaw = 0.04 + 0.24 * panic;
  for (const st of BF_SHOUT_SYL) bfJaw += 0.44 * pulse(t, st, 0.065);
  boy.setMorph('jawOpen', min(0.78, bfJaw));
  boy.setMorph('browInnerUp', 0.95 * panic);
  for (const side of ['Left', 'Right']) {
    boy.setMorph('eyeWide' + side, 0.90 * panic);
    boy.setMorph('mouthFrown' + side, 0.85 * panic);
    boy.setMorph('eyeBlink' + side, pulse(t, 12.05, 0.04));
  }

  // S05 (7.732 ~ 9.794s): '그날 데이트는 바로 지옥행입니다' 카페 대폭발 물리 & 패닉 몸부림!
  const inHell = (t >= 7.732 && t < 9.794);
  const boomT = inHell ? max(0, t - 8.52) : 0;
  const preQuake = inHell ? max(0, t - 7.80) : 0;

  for (const [i, pd] of pendants.entries()) {
    pd.rotation.z = 0.045 * sin(i + 2.1 * t) + (inHell ? 0.54 * sin(9.5 * preQuake + i * 0.3) * smooth(0, 0.3, preQuake) : 0);
  }

  const fireAmt = inHell ? smooth(8.35, 8.95, t) : 0;
  hellFireLight.intensity = (7.5 + 3.0 * sin(t * 32)) * fireAmt;
  skyMat.color.set(0xffffff).lerp(new T.Color(0x9e1608), fireAmt);
  cafe.environmentIntensity = 0.56 - 0.36 * fireAmt;
  sunLight.intensity = 2.2 - 1.75 * fireAmt;
  rimLight.intensity = 3.2 + 3.4 * fireAmt;
  rimLight.color.set(0xffb874).lerp(new T.Color(0xff3304), fireAmt);

  for (const { f, k } of flames) {
    f.visible = fireAmt > 0.01;
    if (f.visible) {
      const ph = (t * 1.45 + k) % 1;
      f.position.y = 0.42 + (1.85 * ph + k * 0.6) * fireAmt;
      f.scale.set(1.05 * (1 - ph) + 0.16, 1.75 * (1 - ph) + 0.5, 1);
      f.material.opacity = fireAmt * 1.15 * (1 - ph);
    }
  }

  // 테이블·커피잔·크루아상·파편 3D 포물선 폭발 (S05 이후 다른 컷에서는 원상 복구)
  table.rotation.z = inHell ? (-0.10 * preQuake + 0.28 * boomT * boomT) : 0;
  table.position.y = inHell ? (1.305 + 0.03 * sin(30 * preQuake) - 1.15 * boomT * boomT) : 1.305;
  mug.position.set(-0.115 - 0.44 * boomT, 0.043 + 2.45 * boomT - 1.65 * boomT * boomT, 0.028 + 0.18 * boomT);
  cup.rotation.z = 4.5 * boomT;
  plate.position.set(0.155 + 0.38 * boomT, 0.043 + 1.85 * boomT - 0.85 * boomT * boomT, 0.012 - 0.34 * boomT);
  plate.rotation.z = -2.4 * boomT;
  spoon.position.y = 0.043 + 2.2 * boomT - 1.7 * boomT * boomT;
  spoon.rotation.x = 11 * boomT;

  for (const { o, a, v, sp } of coffeeDrops) {
    o.visible = boomT > 0.005;
    if (o.visible) {
      o.position.set(-0.115 + sin(a) * sp * boomT, 1.44 + v * boomT - 1.45 * boomT * boomT, 0.115 + cos(a) * sp * boomT);
    }
  }
  for (const { o, a, sp, x, z, dt, v } of debris) {
    const f = preQuake - dt - 0.35;
    o.visible = inHell && f > 0;
    if (o.visible) {
      o.position.set(x + sp * sin(a) * f, 0.95 + v * f - 2.1 * f * f, 0.1 + z + sp * cos(a) * f);
      o.rotation.set(a + f * 6, f * 8, a + f * 5);
    }
  }

  // 폭발 시 여친·남친 양팔 번쩍 들며 뒤로 튕겨 나가는 리액션
  for (const act of [boy, girl]) {
    const dir = (act === girl) ? 1 : -1;
    act.pivot.rotation.x = inHell ? ((act === girl ? -0.25 : 0.30) * fireAmt) : 0;
    act.pivot.position.z = (act === girl ? -0.46 : 0.68) + (inHell ? dir * 0.22 * fireAmt : 0);
    act.pivot.position.y = inHell ? (0.08 * pulse(t, 8.75, 0.20)) : 0;
    act.pivot.updateMatrixWorld(true);
    if (inHell && fireAmt > 0.02) {
      for (const side of ['Left', 'Right']) {
        const sx = dir * (side === 'Left' ? 1 : -1);
        for (const [bA, bB, tgtDir] of [
          ['Arm', 'ForeArm', V3(sx * 0.8, -0.55, dir * 0.45)],
          ['ForeArm', 'Hand', V3(sx * -0.22, 1.0, dir * 0.55)],
        ]) {
          const nA = act.bone(side + bA), nB = act.bone(side + bB);
          if (!nA || !nB) continue;
          const curV = act.worldPos(nB).sub(act.worldPos(nA)).normalize();
          const pq = nA.parent.getWorldQuaternion(new T.Quaternion());
          const dq = new T.Quaternion().setFromUnitVectors(curV, tgtDir.normalize());
          nA.quaternion.premultiply(
            new T.Quaternion().slerp(pq.clone().invert().multiply(dq).multiply(pq), fireAmt * (0.90 + 0.08 * sin(t * 18 + sx)))
          );
          nA.updateMatrixWorld(true);
        }
      }
    }
  }
  cafe.updateMatrixWorld(true);
}

function renderWithBokeh(fgList, blurPx) {
  const saved = fgList.map(o => o.visible);
  fgList.forEach(o => { o.visible = false; });
  renderer.render(cafe, cam);
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.filter = `blur(${blurPx.toFixed(1)}px)`;
  ctx.drawImage(renderer.domElement, -W * 0.03, -H * 0.03, W * 1.06, H * 1.06);
  ctx.restore();

  const others = cafe.children.filter(o => !o.isLight && o.visible && !fgList.includes(o));
  others.forEach(o => { o.visible = false; });
  fgList.forEach((o, i) => { o.visible = saved[i]; });
  const oldBg = cafe.background;
  cafe.background = null;
  renderer.render(cafe, cam);
  cafe.background = oldBg;
  others.forEach(o => { o.visible = true; });
  ctx.save();
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.drawImage(renderer.domElement, 0, 0, W, H);
  ctx.restore();
}

function render3DBeat(t) {
  // S04: 5.994 ~ 7.732s (3초 시한폭탄 크로노그래프 + 22개 기어)
  if (t >= 5.994 && t < 7.732) {
    const u = ramp(5.994, 7.732, t);
    const p = u * 3.0, ph = p % 1;
    const slam = 1 - smooth(0, 0.22, u);
    bgGears.forEach((g, i) => { g.rotation.z = (i % 2 ? 1 : -1) * (t * (1.1 + (i % 3) * 0.45)); });
    sweepHand.rotation.z = -TAU * p;
    clockGrp.rotation.z = 0.22 * slam - 0.05 * sin(u * TAU);
    clockGrp.rotation.y = -0.42 * slam + 0.22 * sin(u * TAU);
    alarmRed.position.set(sin(12 * u) * 1.5, cos(12 * u) * 1.5, 1.25);
    alarmRed.intensity = 12 + 24 * (1 - ph);
    clockTicks.forEach((tk, i) => { tk.material = (i / 90 < u) ? M.dark : (i % 5 ? M.redGlow : M.cream); });
    const curDigit = max(1, 3 - Math.floor(min(2.99, p)));
    countMeshes.forEach((m, idx) => {
      m.visible = (idx === curDigit);
      m.scale.setScalar(1.0 + 0.30 * (1 - smooth(0, 0.36, ph)));
    });
    clockCorona.material.opacity = 0.42 + 0.52 * (1 - ph);
    setCam(V3(0.25 * sin(5 * u), 0.09 * cos(9 * u), 5.9 - 2.9 * slam - 0.75 * u - 0.32 * (1 - ph)), V3(0, -0.08, 0), 46, 0.30 * slam);
    renderer.toneMappingExposure = 0.88;
    renderer.render(bombScene, cam);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(renderer.domElement, 0, 0, W, H); ctx.restore();
    return;
  }

  // S09 (14.566 ~ 16.72s: 과학의 힘 3D 홀로그램 분해도) & S12 후반 (20.08 ~ 20.80s: 청테이프 붙은 완성 3D 스캔 안경 히어로!)
  if ((t >= 14.566 && t < 16.72) || t >= 20.08) {
    const isHero = (t >= 20.08);
    const u = isHero ? ramp(20.08, 20.80, t) : ramp(14.566, 16.72, t);
    // 과학의 힘 구간에는 진지한 분해도이므로 청테이프를 숨기고, 2D 만화 뚝딱 직후(20.08s~)에는 청테이프+레이저포인터가 떡하니 붙어 있음!
    gagTapeGrp.visible = isHero;
    gagPointer.visible = isHero;

    opticPods.forEach((pod, i) => {
      pod.userData.layers.forEach((lg, j) => {
        const explode = isHero ? (1 - smooth(0, 0.35, u)) * 0.3 : (0.35 + 0.65 * sin(u * PI));
        lg.position.z = 0.034 * j + explode * (j - 2.0) * 0.48;
        lg.rotation.z = (i ? 1 : -1) * (t * (1.2 + j * 0.4));
      });
    });
    labRings.forEach((rg, i) => {
      rg.rotation.z = t * (0.45 + i * 0.08) * (i % 2 ? 1 : -1);
      rg.position.z = -2.4 - i * 0.52 + (isHero ? u * 0.8 : u * 0.5);
    });
    const ang = isHero ? (-0.48 + u * 0.78) : (0.85 - u * 1.15);
    const dist = isHero ? lerp(4.45, 3.45, smooth(0, 0.75, u)) : lerp(4.2, 2.9, u);
    setCam(V3(dist * sin(ang), lerp(0.65, 0.18, u), dist * cos(ang)), V3(0, 0.04, 0), isHero ? 46 : 50, isHero ? (0.18 - 0.25 * u) : (-0.24 + 0.32 * u));
    labLaser.intensity = 3.5 + 8.0 * pulse(u, 0.5, 0.25);
    renderer.toneMappingExposure = 0.98;
    renderer.render(labScene, cam);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(renderer.domElement, 0, 0, W, H); ctx.restore();
    return;
  }

  // S06 (9.794 ~ 11.512s): '솔직히 어제랑 ㅈㄴ 똑같은데' — 좌/우 3D 실시간 분할 스캔 (어제 여친 vs 오늘 여친!)
  if (t >= 9.794 && t < 11.512) {
    updateCafeWorld(t);
    girl.pivot.visible = true; boy.pivot.visible = false; walker.pivot.visible = false; patron.pivot.visible = false;
    renderer.toneMappingExposure = 1.05;
    const ec = girl.eyeCenter();
    const u = ramp(9.794, 11.512, t);
    setCam(ec.clone().add(V3(0.06 * sin(u * PI), -0.01, 0.54 - 0.05 * u)), ec.clone().add(V3(0, -0.035, 0)), 36, 0);
    renderer.render(cafe, cam);

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    // 좌측 절반: 어제 여친, 우측 절반: 오늘 여친 (100% 동일한데 스캔 비교하는 병맛 연출!)
    ctx.beginPath(); ctx.rect(0, 0, W / 2, H); ctx.clip();
    ctx.drawImage(renderer.domElement, -W * 0.24, 0, W, H);
    ctx.restore();

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.beginPath(); ctx.rect(W / 2, 0, W / 2, H); ctx.clip();
    ctx.drawImage(renderer.domElement, W * 0.24, 0, W, H);
    ctx.restore();

    // 2D 포렌식 비교 보드 오버레이 (스캔 레이저 바 + 라벨 + '일치율 99.99% / 바뀐 점 0개' 도장 쾅!)
    ctx.save();
    ctx.setTransform(W / 1080, 0, 0, H / 1920, 0, 0);
    ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(540, 0); ctx.lineTo(540, 1920); ctx.stroke();

    const scanY = 260 + ((u * 2.1) % 1) * 1120;
    const sg = ctx.createLinearGradient(0, scanY - 45, 0, scanY + 15);
    sg.addColorStop(0, 'rgba(0,245,255,0)'); sg.addColorStop(0.8, 'rgba(0,245,255,0.45)'); sg.addColorStop(1, '#70ffff');
    ctx.fillStyle = sg; ctx.fillRect(0, scanY - 45, 1080, 60);

    for (const [lx, title, col] of [[270, '어제 (YESTERDAY)', '#29d8ff'], [810, '오늘 (TODAY)', '#44ff88']]) {
      ctx.fillStyle = 'rgba(10,14,24,0.84)';
      ctx.beginPath(); ctx.roundRect(lx - 210, 185, 420, 78, 18); ctx.fill();
      ctx.strokeStyle = col; ctx.lineWidth = 5; ctx.stroke();
      ctx.font = '900 38px PretendardBlack'; ctx.fillStyle = col; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(title, lx, 224);
    }

    if (t >= 10.55) {
      const stU = smooth(10.55, 10.72, t);
      const sc = 1.65 - 0.65 * stU;
      ctx.save();
      ctx.translate(540, 960); ctx.rotate(-0.14); ctx.scale(sc, sc);
      ctx.fillStyle = 'rgba(20,6,10,0.88)';
      ctx.beginPath(); ctx.roundRect(-340, -110, 680, 220, 26); ctx.fill();
      ctx.strokeStyle = '#ff382e'; ctx.lineWidth = 14; ctx.stroke();
      ctx.font = '900 68px PretendardBlack'; ctx.fillStyle = '#ffe03b'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText('일치율 99.999%', 0, -32);
      ctx.font = '900 50px PretendardBlack'; ctx.fillStyle = '#ff5448';
      ctx.fillText('달라진 점: 0개 ???', 0, 52);
      ctx.restore();
    }
    ctx.restore();
    return;
  }

  // 나머지 카페 컷들: S01, S02, S03, S05(폭발), S07(남친 시발 하드컷), S08(남친 동공 매크로)
  updateCafeWorld(t);
  const gEye = girl.eyeCenter();
  const bEye = boy.eyeCenter();
  renderer.toneMappingExposure = 1.04;

  if (t < 1.578) {
    // S01: 라떼아트 커피잔 크레인 스윕 -> 미소 짓는 여친 등장 + 후경 걸어가는 손님 & 대화 손님 보케!
    girl.pivot.visible = true; boy.pivot.visible = false; walker.pivot.visible = true; patron.pivot.visible = true;
    const u = smooth(-0.12, 1.15, t), s = smooth(0.85, 1.57, t);
    const cupAim = V3(-0.115, 1.43, 0.12);
    setCam(
      V3(-0.24 + 0.44 * u - 0.18 * s, 1.66 + 0.24 * u - 0.16 * s, 0.26 + 0.60 * u - 0.46 * s),
      cupAim.lerp(gEye.clone().add(V3(0, -0.11 + 0.08 * s, 0)), u),
      41 - 4 * s,
      0.14 * (1 - u) - 0.05 * s
    );
    renderWithBokeh([girl.pivot, table], W * (t < 0.45 ? 0.004 : 0.011));
  } else if (t < 3.330) {
    // S02: '갑자기 눈을 가늘게 뜨고' — 여친 실눈 서스펜스 급줌인!
    girl.pivot.visible = true; boy.pivot.visible = false; walker.pivot.visible = true; patron.pivot.visible = true;
    const u = ramp(1.578, 3.330, t);
    setCam(gEye.clone().add(V3(0.05 - 0.08 * u, 0.004, 0.42 - 0.11 * u)), gEye.clone().add(V3(0, -0.022, 0)), 37 - 3 * u, 0.06 - 0.11 * u);
    renderWithBokeh([girl.pivot, table], W * 0.013);
  } else if (t < 5.258) {
    // S03 전반: '오빠 나 오늘 뭐 달라진 거 없어라고' — 여친 음절 립싱크 & 양손 제스처 오빗
    girl.pivot.visible = true; boy.pivot.visible = false; walker.pivot.visible = false; patron.pivot.visible = true;
    const u = ramp(3.330, 5.258, t);
    setCam(gEye.clone().add(V3(-0.30 + 0.34 * u, -0.04 + 0.10 * u, 0.72 - 0.20 * u)), gEye.clone().add(V3(0, -0.05, 0)), 39, -0.04 + 0.08 * u);
    renderWithBokeh([girl.pivot, table], W * 0.011);
  } else if (t < 5.994) {
    // S03 후반: '물어본다면?' — 얼어붙은 남친 표정 휩컷!
    girl.pivot.visible = false; boy.pivot.visible = true; walker.pivot.visible = false; patron.pivot.visible = false;
    const u = ramp(5.258, 5.994, t);
    setCam(bEye.clone().add(V3(-0.14 + 0.18 * u, 0.05 - 0.04 * u, -0.68 + 0.18 * u)), bEye.clone().add(V3(0, -0.04, 0)), 39 - 3 * u, -0.08 + 0.12 * u);
    renderWithBokeh([boy.pivot, table], W * 0.012);
  } else if (t < 9.794) {
    // S05: '그날 데이트는 바로 지옥행입니다' — 카페 전경 -> 화염 대폭발 & 카메라 지진 쉐이크!
    girl.pivot.visible = true; boy.pivot.visible = true; walker.pivot.visible = false; patron.pivot.visible = false;
    const u = ramp(7.732, 9.794, t);
    const shk = smooth(8.48, 8.70, t) * (1 - smooth(9.45, 9.78, t));
    const sx = sin(t * 95) * 0.06 * shk, sy = cos(t * 113) * 0.06 * shk;
    setCam(
      V3(2.38 - 1.15 * u + sx, 1.98 - 0.22 * u + sy, 0.25 - 0.58 * u),
      V3(0, 1.46 + sy * 0.5, 0.12),
      56 + 7 * shk,
      0.05 - 0.28 * u + sx
    );
    renderer.render(cafe, cam);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(renderer.domElement, 0, 0, W, H); ctx.restore();
  } else if (t < 12.946) {
    // S07: '뭘 맞히라는 거야 ㅅㅂ' — 남친 1프레임 하드컷 + 분노 줌펀치!
    girl.pivot.visible = false; boy.pivot.visible = true; walker.pivot.visible = false; patron.pivot.visible = false;
    const u = ramp(11.512, 12.946, t);
    const curseHit = pulse(t, 12.56, 0.11);
    const sx = sin(t * 120) * 0.025 * curseHit;
    setCam(
      bEye.clone().add(V3(0.10 - 0.20 * u + sx, 0.02, -0.62 + 0.18 * u + 0.10 * curseHit)),
      bEye.clone().add(V3(0, -0.035, 0)),
      38 - 5 * curseHit,
      -0.07 + 0.14 * u + 0.12 * curseHit
    );
    renderWithBokeh([boy.pivot, table], W * 0.013);
  } else {
    // S08 (12.946 ~ 14.566s): '인간의 눈으론 어림도 없으니' — 남친 동공 초근접 매크로 줌인!
    girl.pivot.visible = false; boy.pivot.visible = true; walker.pivot.visible = false; patron.pivot.visible = false;
    const u = ramp(12.946, 14.566, t);
    const j = pow(u, 2.2);
    const lePos = boy.worldPos(boy.le);
    const aim = bEye.clone().lerp(lePos, smooth(0.15, 0.75, u));
    setCam(
      aim.clone().add(V3((-0.12 + 0.12 * u) * (1 - j), 0.04 * (1 - j), -lerp(0.52, 0.055, j))),
      aim,
      38,
      0.16 * j
    );
    renderer.render(cafe, cam);
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(renderer.domElement, 0, 0, W, H); ctx.restore();
  }
}

// ---------------------------------------------------------------------------
// 9. ★ 2D 병맛 개그 웹툰 그림체 엔진 (16.72 ~ 20.08s: '아오 복잡한 건 모르겠고 그냥 대충 스캔 안경 하나 뚝딱') ★
// ---------------------------------------------------------------------------
const INK = '#1d1724';
function strokeFill(fillCol, lw = 14, stCol = INK) {
  if (fillCol) { ctx.fillStyle = fillCol; ctx.fill(); }
  if (lw > 0) { ctx.strokeStyle = stCol; ctx.lineWidth = lw; ctx.stroke(); }
}
function drawOval(x, y, rx, ry, fillCol, lw = 14, stCol = INK) {
  ctx.beginPath(); ctx.ellipse(x, y, rx, ry, 0, 0, TAU); strokeFill(fillCol, lw, stCol);
}
function drawSvgPath(d, fillCol, lw = 14, stCol = INK) {
  const p = new Path2D(d);
  if (fillCol) { ctx.fillStyle = fillCol; ctx.fill(p); }
  if (lw > 0) { ctx.strokeStyle = stCol; ctx.lineWidth = lw; ctx.stroke(p); }
}
function drawComicStar(x, y, r, col, rot = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(rot);
  ctx.beginPath();
  for (let i = 0; i < 20; i++) {
    const a = (i * PI) / 10;
    const rad = (i % 2) ? r * 0.50 : r * (1 + 0.16 * sin(i * 2));
    if (i === 0) ctx.moveTo(cos(a) * rad, sin(a) * rad);
    else ctx.lineTo(cos(a) * rad, sin(a) * rad);
  }
  ctx.closePath(); strokeFill(col, 11, INK);
  ctx.restore();
}

function render2DBmatCartoon(t) {
  ctx.save();
  ctx.setTransform(W / 1080, 0, 0, H / 1920, 0, 0);
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  // Phase A (16.72 ~ 18.306s): '하~ 아오 복잡한 건 모르겠고' — 폭발하는 집중선 + 빙글빙글 멘붕 병맛 남친 + 구겨진 수식 날리기!
  if (t < 18.306) {
    ctx.fillStyle = '#ffb61e';
    ctx.fillRect(0, 0, 1080, 1920);

    // 회전하는 만화 집중선
    ctx.save();
    ctx.translate(540, 880);
    ctx.rotate(t * 0.42);
    for (let i = 0; i < 28; i++) {
      ctx.rotate(TAU / 28);
      drawSvgPath('M0 0 L-96 1420 L96 1420 Z', '#ff6b22', 0);
    }
    ctx.restore();

    // 망점(Halftone dots)
    ctx.fillStyle = 'rgba(85,28,42,0.18)';
    for (let x = 18; x < 1080; x += 30) {
      for (let y = 18; y < 1920; y += 30) {
        ctx.beginPath(); ctx.arc(x, y, 4.5, 0, TAU); ctx.fill();
      }
    }

    const u = ramp(16.88, 18.30, t);
    // 덜덜 떨리는 병맛 2D 남친 캐릭터
    ctx.save();
    ctx.translate(540 + sin(t * 44) * 12, 910 + cos(t * 35) * 14);
    const pop = 0.86 + 0.18 * u + 0.30 * (1 - smooth(16.72, 17.02, t));
    ctx.scale(pop, pop);
    ctx.rotate(0.09 * sin(t * 11));

    // 어깨·티셔츠
    drawSvgPath('M-430 1050 L-380 450 Q-395 260 -120 235 L120 235 Q395 260 385 450 L430 1050 Z', '#146678', 20);
    drawOval(0, 255, 128, 74, '#ffc28e', 16);
    drawOval(-296, 10, 66, 86, '#ffc28e', 16);
    drawOval( 296, 10, 66, 86, '#ffc28e', 16);

    // 얼굴 윤곽 & 머리카락
    drawSvgPath('M-298 -115 Q-310 -368 -35 -360 Q325 -390 296 -75 L284 130 Q230 342 12 350 Q-232 345 -286 140 Z', '#ffc28e', 19);
    drawSvgPath('M-306 -35 Q-362 -208 -295 -318 Q-390 -338 -392 -448 Q-308 -402 -220 -454 Q-302 -492 -260 -585 Q-170 -488 24 -528 Q302 -584 318 -324 Q398 -238 295 -32 L222 -280 Q-92 -218 -212 -298 Z', '#963b17', 19);

    // 양손으로 머리 쥐어뜯는 만화 손!
    for (const sgn of [-1, 1]) {
      ctx.save(); ctx.scale(sgn, 1);
      drawSvgPath('M390 360 Q470 50 325 -215', null, 58, '#146678');
      drawSvgPath('M390 360 Q470 50 325 -215', null, 20, INK);
      drawOval(315, -245, 76, 68, '#ffc28e', 17);
      ctx.restore();
    }

    // 빙글빙글 소용돌이 멘붕 눈알 + 폭포수 식은땀
    for (const sgn of [-1, 1]) {
      ctx.save(); ctx.scale(sgn, 1);
      const vib = sin(t * 32 + sgn);
      drawOval(132, -24, 122, 122 + vib * 6, '#fff9e6', 17);
      ctx.save();
      ctx.translate(132, -24);
      ctx.rotate(t * 14 * sgn);
      ctx.strokeStyle = INK; ctx.lineWidth = 12;
      ctx.beginPath();
      for (let a = 0; a < TAU * 2.3; a += 0.25) {
        const rr = 5 + a * 6.2;
        if (a === 0) ctx.moveTo(rr, 0); else ctx.lineTo(cos(a) * rr, sin(a) * rr);
      }
      ctx.stroke();
      ctx.restore();
      drawSvgPath('M44 -205 Q152 -255 252 -162', null, 28);
      // 뚝뚝 떨어지는 대형 땀방울
      ctx.save();
      ctx.translate(292, -170 + (((t + 0.2 * sgn) * 2.5) % 1) * 360);
      drawSvgPath('M0 -85 Q78 15 0 28 Q-65 10 0 -85 Z', '#62e4ff', 11);
      ctx.restore();
      ctx.restore();
    }

    // 절규하는 물결 입
    drawOval(0, 188, 118, 48 + 30 * abs(sin(t * 24)), INK, 10);
    drawOval(0, 206, 58, 20 + 8 * sin(t * 24), '#ff4b33', 0);

    // 머리 위 날아가는 복잡한 공식 종이 & 물음표 3개
    const formulas = ['∫광학수차=몰라', '???', 'CAD 포기!'];
    for (let i = 0; i < 3; i++) {
      ctx.save();
      ctx.translate((i - 1) * 320, -640 + 70 * abs(i - 1) + 28 * cos(t * 11 + i));
      ctx.rotate(0.28 * (i - 1) + 0.14 * sin(t * 9 + i));
      ctx.fillStyle = '#fff9e6';
      ctx.beginPath(); ctx.roundRect(-145, -58, 290, 116, 22); strokeFill('#fff9e6', 12);
      ctx.font = '900 44px PretendardBlack'; ctx.fillStyle = '#e02f1e'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(formulas[i], 0, 2);
      ctx.restore();
    }
    ctx.restore();

    // VHS 되감기 글리치 전환 바 (16.72 ~ 16.95s)
    if (t < 16.96) {
      const gAmt = 1 - ramp(16.72, 16.96, t);
      for (let b = 0; b < 9; b++) {
        const yy = ((b * 215 + t * 2400) % 1920);
        ctx.fillStyle = b % 2 ? `rgba(0,255,255,${0.55 * gAmt})` : `rgba(255,40,90,${0.55 * gAmt})`;
        ctx.fillRect(0, yy, 1080, 26 * gAmt + 6);
      }
      ctx.font = '900 66px PretendardBlack'; ctx.lineWidth = 16; ctx.strokeStyle = INK; ctx.textAlign = 'left';
      ctx.strokeText('◀◀ SKIP SCIENCE', 70, 220);
      ctx.fillStyle = '#ffffff';
      ctx.fillText('◀◀ SKIP SCIENCE', 70, 220);
    }
  } else {
    // Phase B (18.306 ~ 20.08s): '그냥 대충 스캔 안경 하나 / 뚝딱!' — 모눈종이 작업대 + 청테이프 찌익! + 망치 2연타 쾅! 쾅!
    ctx.fillStyle = '#fff0c9';
    ctx.fillRect(0, 0, 1080, 1920);

    // 모눈종이 격자
    ctx.strokeStyle = 'rgba(182,142,88,0.32)'; ctx.lineWidth = 3;
    ctx.beginPath();
    for (let g = 0; g < 1920; g += 60) {
      ctx.moveTo(g, 0); ctx.lineTo(g, 1920);
      ctx.moveTo(0, g); ctx.lineTo(1080, g);
    }
    ctx.stroke();

    // 실제 망치 폴리 효과음 타점(19.57s, 19.74s)과 0.01초 단위 완벽 동기화!
    const hit1 = pulse(t, 19.58, 0.055);
    const hit2 = pulse(t, 19.76, 0.055);
    const hit = min(1.2, hit1 + hit2);
    const dropU = smooth(18.306, 18.72, t);
    const tapeU = smooth(18.55, 19.25, t);

    ctx.save();
    ctx.translate(540 + sin(t * 115) * 24 * hit, 940 + cos(t * 130) * 22 * hit);
    ctx.rotate(-0.08 + 0.04 * sin(t * 8));
    const sc = 0.68 + 0.34 * dropU + 0.14 * hit;
    ctx.scale(sc, sc);

    // 바닥 그림자 & 타격 폭발 별
    drawOval(0, 230, 440, 68, 'rgba(72,44,18,0.22)', 0);
    if (hit > 0.08) drawComicStar(0, -110, 430 * hit, '#ffd11a', t * 2);

    // 망치 맞을 때 찌그러졌다 튕기는 2D 병맛 안경 본체!
    ctx.save();
    ctx.scale(1 + 0.15 * hit, 1 - 0.38 * hit);
    drawSvgPath('M-370 -50 L-215 -320 Q-200 -345 -120 -332 M360 -60 L435 -315 Q435 -372 375 -390', null, 34);
    drawSvgPath('M-84 0 Q0 -96 84 0', null, 40);
    for (const sgn of [-1, 1]) {
      ctx.save();
      ctx.translate(sgn * (212 + (1 - dropU) * 520), 0);
      ctx.rotate(sgn * (1 - dropU) * 2.5);
      drawOval(0, 0, 184, 184, '#145f70', 18);
      drawOval(0, 0, 150, 150, '#85ebff', 12);
      drawSvgPath('M-118 12 L12 -118 Q52 -115 78 -90 L-82 80 Z', '#f0ffff', 0);
      ctx.restore();
    }

    // 옆테에 대충 붙이는 문방구 레이저 포인터
    if (tapeU > 0.02) {
      ctx.save();
      ctx.translate(395, -45 - (1 - tapeU) * 240);
      ctx.rotate(0.15);
      ctx.beginPath(); ctx.roundRect(-45, -130, 90, 260, 22); strokeFill('#d8dde6', 14);
      ctx.beginPath(); ctx.roundRect(-30, 115, 60, 35, 10); strokeFill('#ff2e24', 11);
      ctx.restore();
    }

    // ★ 파란 청테이프가 미간과 옆테에 '찌익!' 감기는 애니메이션! ★
    if (tapeU > 0.05) {
      ctx.save();
      ctx.beginPath();
      ctx.roundRect(-135, -82, 270 * tapeU, 118, 16);
      strokeFill('#1e82e8', 14);
      ctx.beginPath();
      ctx.roundRect(310, -85, 175 * tapeU, 84, 14);
      strokeFill('#1e82e8', 13);
      ctx.restore();
    }
    ctx.restore();

    // 청테이프 롤 & '찌익~!' 의성어 (18.50 ~ 19.45s)
    if (t >= 18.50 && t < 19.52) {
      ctx.save();
      ctx.translate(-260 + tapeU * 540, -240 - sin(tapeU * PI) * 80);
      ctx.rotate(tapeU * 5.0);
      drawOval(0, 0, 115, 115, '#1e82e8', 16);
      drawOval(0, 0, 58, 58, '#e5caa4', 14);
      ctx.restore();

      ctx.save();
      ctx.translate(-210, -370); ctx.rotate(-0.16);
      ctx.font = '900 92px PretendardBlack'; ctx.lineWidth = 20; ctx.strokeStyle = INK;
      ctx.strokeText('찌익―!!', 0, 0); ctx.fillStyle = '#38d8ff'; ctx.fillText('찌익―!!', 0, 0);
      ctx.restore();
    }

    // 대형 만화 망치 2연타 스윙 & '뚝딱!!' 타격 텍스트 (19.45 ~ 20.08s) — 미간 청테이프 정중앙 타격!
    if (t >= 19.42) {
      ctx.save();
      ctx.translate(615, -185);
      ctx.rotate((1 - min(1, hit * 1.15)) * 1.02 + 0.05 * sin(t * 18));
      ctx.beginPath(); ctx.roundRect(-560, -40, 620, 80, 30); strokeFill('#cc7b32', 16);
      ctx.beginPath(); ctx.roundRect(-640, -238, 232, 296, 32); strokeFill('#485970', 17);
      ctx.beginPath(); ctx.roundRect(-670, -270, 290, 68, 14); strokeFill('#b2c6d2', 14);
      ctx.beginPath(); ctx.roundRect(-666, 4, 285, 70, 14); strokeFill('#b2c6d2', 14);
      ctx.restore();

      if (hit > 0.05) {
        ctx.save();
        ctx.translate(0, -430); ctx.scale(0.9 + 0.35 * hit, 0.9 + 0.35 * hit);
        ctx.font = '900 124px PretendardBlack'; ctx.textAlign = 'center';
        ctx.lineWidth = 24; ctx.strokeStyle = INK;
        ctx.strokeText('뚝딱!!', 0, 0); ctx.fillStyle = '#ffe12b'; ctx.fillText('뚝딱!!', 0, 0);
        ctx.restore();
      }
    }

    for (let i = 0; i < 7; i++) {
      const a = (TAU * i) / 7 + t * 0.3;
      drawComicStar(450 * cos(a), 355 * sin(a) - 85, (20 + hit * 42), (i % 2 ? '#ff462c' : '#ffd530'), a);
    }
    ctx.restore();
  }
  ctx.restore();
}

// ---------------------------------------------------------------------------
// 10. 2D 만화적 액션 이펙트 오버레이 (실눈 번쩍⚡, 분노 빠직💢, 동공 HUD, 자막 팝업)
// ---------------------------------------------------------------------------
const SUBS = [
  [0.000,  '만약 데이트하러 나온 여친이',       '여친이'],
  [1.578,  '갑자기 눈을 가늘게 뜨고',           '눈을 가늘게'],
  [3.330,  '“오빠 나 오늘 뭐 달라진 거 없어?”', '뭐 달라진 거'],
  [5.258,  '라고 물어본다면?',                  '물어본다면?'],
  [5.994,  '여기서 3초 안에 정답 못 맞히면',     '3초 안에'],
  [7.732,  '그날 데이트는 바로 지옥행입니다',   '지옥행'],
  [9.794,  '솔직히 어제랑 ㅈㄴ 똑같은데',       'ㅈㄴ 똑같은데'],
  [11.512, '뭘 맞히라는 거야 ㅅㅂ',             'ㅅㅂ'],
  [12.946, '인간의 눈으론 어림도 없으니',       '인간의 눈'],
  [14.566, '과학의 힘을 빌려야 하는데...',      '과학의 힘'],
  [16.680, '하~ 아오 복잡한 건 모르겠고',       '복잡한 건 모르겠고'],
  [18.306, '그냥 대충 스캔 안경 하나',          '대충 스캔 안경'],
  [19.566, '뚝딱!',                             '뚝딱!'],
  [19.910, '만든다 칩시다',                     '만든다 칩시다'],
];

function draw2DOverlaysAndSub(t) {
  ctx.save();
  ctx.setTransform(W / 1080, 0, 0, H / 1920, 0, 0);

  // 1) S02 '눈을 가늘게 뜨고' 안광 찌릿⚡ 이펙트 (2.00 ~ 2.75s)
  if (t >= 1.98 && t < 2.80) {
    const p = pulse(t, 2.22, 0.22);
    ctx.save();
    ctx.globalAlpha = min(1, p * 0.95);
    ctx.fillStyle = 'rgba(255,230,80,0.18)';
    ctx.fillRect(0, 660, 1080, 150);
    ctx.strokeStyle = '#ffe44a'; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(80, 735); ctx.lineTo(390, 715); ctx.lineTo(360, 755); ctx.lineTo(995, 730); ctx.stroke();
    ctx.restore();
  }

  // 2) S07 '뭘 맞히라는 거야 ㅅㅂ' 만화 분노 빠직(💢) + 충격 집중선!
  if (t >= 11.512 && t < 12.946) {
    const hit = pulse(t, 12.56, 0.16);
    ctx.save();
    ctx.translate(745, 520);
    const vs = 1.0 + 0.35 * sin(t * 28) + 0.4 * hit;
    ctx.scale(vs, vs);
    ctx.strokeStyle = '#ff2a22'; ctx.lineWidth = 14; ctx.lineCap = 'round';
    for (let r = 0; r < 4; r++) {
      ctx.rotate(PI / 2);
      ctx.beginPath(); ctx.moveTo(16, 48); ctx.quadraticCurveTo(16, 16, 48, 16); ctx.stroke();
    }
    ctx.restore();
    if (hit > 0.08) {
      ctx.save();
      ctx.translate(540, 820);
      ctx.strokeStyle = `rgba(255,255,255,${0.65 * hit})`; ctx.lineWidth = 7;
      for (let i = 0; i < 24; i++) {
        const a = (TAU * i) / 24;
        ctx.beginPath(); ctx.moveTo(cos(a) * 390, sin(a) * 520); ctx.lineTo(cos(a) * 640, sin(a) * 960); ctx.stroke();
      }
      ctx.restore();
    }
  }

  // 3) S08 '인간의 눈으론 어림도 없으니' 동공 3D 월드 좌표 실시간 투영 AR 타겟팅 레티클 (13.35 ~ 14.56s)
  if (t >= 13.35 && t < 14.566) {
    const u = smooth(13.35, 13.85, t);
    const ndc = boy.worldPos(boy.le).project(cam);
    const ex = clamp01(ndc.x * 0.5 + 0.5) * 1080;
    const ey = clamp01(-ndc.y * 0.5 + 0.5) * 1920;
    ctx.save();
    ctx.translate(ex, ey);
    ctx.globalAlpha = 0.88 * u;
    ctx.save();
    ctx.rotate(t * 1.5);
    ctx.strokeStyle = '#38f6ff'; ctx.lineWidth = 6;
    ctx.setLineDash([28, 18]);
    ctx.beginPath(); ctx.arc(0, 0, 205, 0, TAU); ctx.stroke();
    ctx.rotate(-t * 2.8);
    ctx.beginPath(); ctx.arc(0, 0, 138, 0, TAU); ctx.stroke();
    ctx.restore();
    ctx.setLineDash([]);
    ctx.fillStyle = 'rgba(10,14,24,0.82)';
    ctx.beginPath(); ctx.roundRect(-250, -295, 500, 68, 16); ctx.fill();
    ctx.strokeStyle = '#ff564a'; ctx.lineWidth = 4; ctx.stroke();
    ctx.font = '900 34px PretendardBlack'; ctx.fillStyle = '#ff6b5e'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText('육안 식별 불가 (오차 한계 초과)', 0, -261);
    ctx.restore();
  }

  // 4) 전환 화이트/앰버 플래시 펀치
  const flash = 0.55 * pulse(t, 5.994, 0.04) + 0.65 * pulse(t, 8.58, 0.05) + 0.82 * pulse(t, 20.08, 0.048);
  if (flash > 0.01) {
    ctx.fillStyle = `rgba(255,248,225,${min(0.92, flash)})`;
    ctx.fillRect(0, 0, 1080, 1920);
  }

  // 5) 하단 자막 (핵심 키워드 노란색 하이라이트 + 탄력 팝인!)
  let active = SUBS[0];
  for (const s of SUBS) { if (t >= s[0]) active = s; }
  const [st0, fullTxt, hiKey] = active;
  const pop = 1.0 + 0.075 * pulse(t, st0 + 0.045, 0.042);

  ctx.save();
  ctx.translate(540, 1435);
  ctx.scale(pop, pop);
  ctx.font = '900 58px PretendardBlack';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  ctx.lineJoin = 'round';
  const tw = ctx.measureText(fullTxt).width;
  const x0 = -tw / 2;

  ctx.shadowColor = 'rgba(8,6,18,0.78)';
  ctx.shadowOffsetY = 7;
  ctx.shadowBlur = 14;
  ctx.lineWidth = 15;
  ctx.strokeStyle = '#090a10';
  ctx.strokeText(fullTxt, x0, 0);

  ctx.shadowColor = 'transparent';
  ctx.fillStyle = '#ffffff';
  ctx.fillText(fullTxt, x0, 0);

  if (hiKey && fullTxt.includes(hiKey)) {
    const idx = fullTxt.indexOf(hiKey);
    const dx = ctx.measureText(fullTxt.slice(0, idx)).width;
    ctx.fillStyle = '#ffe13b';
    ctx.fillText(hiKey, x0 + dx, 0);
  }
  ctx.restore();

  ctx.restore();
}

const vignette = ctx.createRadialGradient(W * 0.5, H * 0.45, W * 0.28, W * 0.5, H * 0.45, H * 0.66);
vignette.addColorStop(0, 'rgba(10,8,18,0)');
vignette.addColorStop(1, 'rgba(12,6,24,0.42)');

window.frame = function(timeSec) {
  const t = max(0, timeSec);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.fillStyle = '#0e0f17';
  ctx.fillRect(0, 0, W, H);

  if (t >= 16.72 && t < 20.08) {
    render2DBmatCartoon(t);
  } else {
    render3DBeat(t);
    ctx.fillStyle = vignette;
    ctx.fillRect(0, 0, W, H);
    // 시계·홀로그램·완성 안경 컷 소프트 스크린 글로우(Bloom)
    if ((t >= 5.994 && t < 7.732) || (t >= 14.566 && t < 16.72) || t >= 20.08) {
      ctx.save();
      ctx.globalCompositeOperation = 'screen';
      ctx.filter = `blur(${(W * 0.016).toFixed(1)}px)`;
      ctx.globalAlpha = 0.18;
      ctx.drawImage(outCanvas, 0, 0, W, H);
      ctx.restore();
    }
  }

  // 완성 안경 청테이프 히어로 렌즈 시안 플레어 (20.18 ~ 20.80s)
  if (t >= 20.18) {
    const fl = pulse(t, 20.42, 0.16);
    if (fl > 0.02) {
      ctx.save();
      ctx.setTransform(W / 1080, 0, 0, H / 1920, 0, 0);
      ctx.globalCompositeOperation = 'screen';
      ctx.fillStyle = `rgba(90,252,255,${min(0.9, fl)})`;
      ctx.beginPath(); ctx.ellipse(370, 910, 280 * fl, 7, 0, 0, TAU); ctx.fill();
      ctx.beginPath(); ctx.ellipse(710, 895, 280 * fl, 7, 0, 0, TAU); ctx.fill();
      ctx.restore();
    }
  }

  draw2DOverlaysAndSub(t);
  return outCanvas.toDataURL('image/jpeg', 0.95);
};
