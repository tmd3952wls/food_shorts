// 타이포 오버레이용 Three.js 3D 오브제 레이어 (투명 알파, 1080x1920, 프레임 단위 결정적 렌더)
//
// make_typo_subs.py 가 연 페이지 안에서 import 된다. window.seekToFrame(f) 이 GSAP 자막과 함께 render3D(f) 를 부른다.
// - 실시간 시계(Clock/rAF) 없음: 스프링은 dt=1/120 (프레임당 4 서브스텝) 고정 적분 테이블을 미리 계산해 두고 조회만 한다.
// - 후처리는 직접 짠 멀티패스: 장면 → 발광 파츠만 따로(선택 블룸) → 문턱값 → 5단 밉 가우시안 →
//   알파 보존 합성(빛줄기·색수차·톤매핑·sRGB). 결과는 premultiplied 로 캔버스에 쓰고,
//   알파 = max(물체 알파, 빛 세기) 로 잡아서 Flow 원본 위에 검은 테두리 없이 '빛만 더해지게' 한다.
import * as THREE from 'three';

const W = 1080, H = 1920, FPS = 30;
const COLORS = { y: 0xF59E0B, r: 0xEF4444, c: 0x38BDF8 };
const SPRING = { k: 320, c: 22, m: 1.0, v0: 19 };      // v0 = 등장 임펄스 (오버슈트 약 15%)
const ROT = { k: 260, c: 10, m: 1.0, w0: 2.6 };         // 충격 회전 (rad/s)
const BLOOM = { radius: 0.45, threshold: 0.65, base: 0.8, peak: 1.1 };
const CA_MAX = 0.0035, CA_MIN = 0.0008;
const RAY_F = 11;                                        // 빛줄기 길이 (프레임)
const SUB = 4, DT = 1 / 120;

// ---------- 결정적 스프링 테이블 ----------
function springTable(x0, tgt, v0, P, frames) {
  let x = x0, v = v0;
  const xs = [], vs = [];
  for (let f = 0; f < frames; f++) {
    for (let s = 0; s < SUB; s++) {
      const a = (P.k * (tgt - x) - P.c * v) / P.m;
      v += a * DT; x += v * DT;
    }
    xs.push(x); vs.push(v);
  }
  return { xs, vs };
}
const TBL_N = 90;
const T_SCALE = springTable(0, 1, SPRING.v0, SPRING, TBL_N);          // 크기 0 → 1
const T_Y = springTable(1, 0, 0, SPRING, TBL_N);                      // 아래 오프셋 1 → 0 (×70px)
const T_ROT = springTable(0, 0, ROT.w0, ROT, TBL_N);                  // 충격 회전
const tb = (T, t, key = 'xs') => T[key][Math.min(Math.max(t, 0), TBL_N - 1)];
const V0 = Math.abs(T_SCALE.vs[0]);

const sstep = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
function hash(i) { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }

// ---------- 재질 ----------
function glassMat(rimHex, opacity = 0.8) {
  const m = new THREE.MeshPhysicalMaterial({
    color: 0x0a0c12, roughness: 0.18, metalness: 0.75, clearcoat: 1.0, clearcoatRoughness: 0.06,
    transparent: true, opacity, envMapIntensity: 1.35,
  });
  const rim = new THREE.Color(rimHex);
  m.userData.base = opacity;
  m.userData.rim = { value: rim.clone().multiplyScalar(1.0) };
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uRim = m.userData.rim;
    sh.uniforms.uRimPow = { value: 3.0 };
    sh.uniforms.uRimStr = { value: 2.6 };
    sh.fragmentShader = 'uniform vec3 uRim; uniform float uRimPow; uniform float uRimStr;\n' +
      sh.fragmentShader.replace('#include <lights_fragment_begin>',
        '#include <lights_fragment_begin>\n' +
        'totalEmissiveRadiance += uRim * pow(1.0 - saturate(dot(geometryNormal, geometryViewDir)), uRimPow) * uRimStr;');
  };
  m.customProgramCacheKey = () => 'rimglass';
  return m;
}
// 선택 블룸용: 몸통은 심선(프레넬)만 빛으로 남기고 나머지는 0 (가산, 깊이 안 씀 → 안쪽 코어 빛은 비쳐 보임)
function rimGlowMat(rimHex) {
  return new THREE.ShaderMaterial({
    uniforms: { uRim: { value: new THREE.Color(rimHex) }, uOp: { value: 1 } },
    vertexShader: `varying vec3 vN; varying vec3 vV;
      void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); vN = normalize(normalMatrix*normal); vV = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 uRim; uniform float uOp; varying vec3 vN; varying vec3 vV;
      void main(){ float fr = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 3.0);
        gl_FragColor = vec4(uRim * fr * 3.2 * uOp, 1.0); }`,
    blending: THREE.AdditiveBlending, depthWrite: false, transparent: true,
  });
}
function coreMat(hex, k = 3.0) {
  const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(hex).multiplyScalar(k), transparent: true, toneMapped: false });
  m.userData.base = 1; m.userData.col = new THREE.Color(hex); m.userData.k = k;
  return m;
}

// ---------- 절차적 오브제 ----------
function roundedTriangle(side, r) {
  const R = side / Math.sqrt(3);
  const pts = [0, 1, 2].map(i => new THREE.Vector2(Math.cos(Math.PI / 2 + i * 2 * Math.PI / 3) * R,
                                                   Math.sin(Math.PI / 2 + i * 2 * Math.PI / 3) * R));
  const sh = new THREE.Shape();
  for (let i = 0; i < 3; i++) {
    const p = pts[i], a = pts[(i + 2) % 3], b = pts[(i + 1) % 3];
    const pa = a.clone().sub(p).normalize().multiplyScalar(r), pb = b.clone().sub(p).normalize().multiplyScalar(r);
    const s0 = p.clone().add(pa), s1 = p.clone().add(pb);
    if (i === 0) sh.moveTo(s0.x, s0.y); else sh.lineTo(s0.x, s0.y);
    sh.quadraticCurveTo(p.x, p.y, s1.x, s1.y);
  }
  sh.closePath();
  return sh;
}

function buildWarning(col) {
  const g = new THREE.Group(), body = new THREE.Group();
  const geo = new THREE.ExtrudeGeometry(roundedTriangle(186, 26), {
    depth: 24, bevelEnabled: true, bevelThickness: 9, bevelSize: 8, bevelSegments: 5, curveSegments: 10 });
  geo.center();
  const m = new THREE.Mesh(geo, glassMat(col, 0.84)); m.userData.body = true; body.add(m);
  const cm = coreMat(col, 6.5);
  const bar = new THREE.Mesh(new THREE.CapsuleGeometry(9.5, 44, 6, 16), cm); bar.position.set(0, 2, 26);
  const dot = new THREE.Mesh(new THREE.SphereGeometry(11, 24, 16), cm); dot.position.set(0, -44, 26);
  body.add(bar, dot);
  g.add(body);
  g.userData = { body, cores: [cm], R: 108 };
  return g;
}

function buildSnow(col) {
  const g = new THREE.Group(), body = new THREE.Group();
  const gm = glassMat(col, 0.8), cm = coreMat(col, 5.0);
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(28, 28, 20, 6), gm); hub.rotation.x = Math.PI / 2; hub.userData.body = true;
  body.add(hub);
  const hubCore = new THREE.Mesh(new THREE.CylinderGeometry(12, 12, 22, 6), cm); hubCore.rotation.x = Math.PI / 2; body.add(hubCore);
  for (let i = 0; i < 6; i++) {
    const arm = new THREE.Group(); arm.rotation.z = i * Math.PI / 3;
    const bar = new THREE.Mesh(new THREE.BoxGeometry(17, 100, 15), gm); bar.position.y = 72; bar.userData.body = true; arm.add(bar);
    const fil = new THREE.Mesh(new THREE.BoxGeometry(3.5, 92, 3.5), cm); fil.position.set(0, 72, 9); arm.add(fil);
    const tip = new THREE.Mesh(new THREE.OctahedronGeometry(15), gm); tip.position.y = 128; tip.scale.set(0.8, 1.25, 0.6);
    tip.userData.body = true; arm.add(tip);
    for (const [d, L] of [[60, 40], [92, 30]]) {
      for (const s of [-1, 1]) {
        const br = new THREE.Mesh(new THREE.BoxGeometry(11, L, 11), gm);
        br.position.set(s * Math.sin(Math.PI / 4) * L / 2, d + Math.cos(Math.PI / 4) * L / 2, 0);
        br.rotation.z = -s * Math.PI / 4; br.userData.body = true; arm.add(br);
      }
    }
    body.add(arm);
  }
  body.scale.setScalar(0.74); body.userData.k0 = 0.74;
  g.add(body);
  g.userData = { body, cores: [cm], R: 104 };
  return g;
}

function buildPressure(col, burst) {
  const g = new THREE.Group(), body = new THREE.Group();
  const gm = glassMat(col, 0.8), cm = coreMat(col, 6.0), rm = coreMat(col, 4.2);
  const sph = new THREE.Mesh(new THREE.SphereGeometry(66, 64, 48), gm); sph.userData.body = true; body.add(sph);
  const core = new THREE.Mesh(new THREE.IcosahedronGeometry(22, 3), cm); body.add(core);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(67.5, 2.2, 10, 128), rm); ring.rotation.set(1.15, 0.25, 0); body.add(ring);
  const ring2 = new THREE.Mesh(new THREE.TorusGeometry(67.5, 1.4, 8, 128), rm); ring2.rotation.set(0.2, 1.25, 0); body.add(ring2);
  g.add(body);
  const extra = { body, cores: [cm, rm], core, R: 66 };
  if (burst) {
    const wm = coreMat(col, 4.0);
    const wave = new THREE.Mesh(new THREE.TorusGeometry(1, 0.05, 12, 160), wm); wave.rotation.x = 1.33; wave.visible = false;
    const wm2 = coreMat(0xffffff, 1.6);
    const wave2 = new THREE.Mesh(new THREE.TorusGeometry(1, 0.025, 8, 160), wm2); wave2.rotation.x = 1.33; wave2.visible = false;
    g.add(wave, wave2);
    const sparks = [];
    const sm = coreMat(col, 6.0);
    for (let i = 0; i < 22; i++) {
      const s = new THREE.Mesh(new THREE.SphereGeometry(4.2, 10, 8), sm); s.visible = false;
      // 아래쪽(자막 방향)으로는 튀지 않게: 위쪽 반원 + 옆으로 약간
      const ang = (12 + 156 * hash(i + 3)) * Math.PI / 180;
      s.userData = { ang, sp: 560 + 420 * hash(i + 41), z: (hash(i + 77) - 0.5) * 140, sz: 0.7 + 0.8 * hash(i + 9) };
      g.add(s); sparks.push(s);
    }
    Object.assign(extra, { wave, wave2, sparks, wm, wm2, sm });
  }
  g.userData = extra;
  return g;
}

// 온도/수치 게이지 링: 유리 링 + 칸칸이 켜지는 발광 눈금 + 스프링으로 흔들리며 멈추는 바늘
function buildGauge(col) {
  const g = new THREE.Group(), body = new THREE.Group();
  const gm = glassMat(col, 0.82), cm = coreMat(col, 6.0), nm = coreMat(0xffffff, 2.2);
  const dim = new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(0.18), transparent: true, opacity: 0.55 });
  dim.userData.base = 0.55;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(72, 13, 28, 120), gm); ring.userData.body = true; body.add(ring);
  const disc = new THREE.Mesh(new THREE.CircleGeometry(60, 64), new THREE.MeshPhysicalMaterial({ color: 0x07080c,
    roughness: 0.25, metalness: 0.6, clearcoat: 1, transparent: true, opacity: 0.72 }));
  disc.material.userData.base = 0.72; disc.position.z = -6; body.add(disc);
  const N = 24, A0 = 225 * Math.PI / 180, SW = 270 * Math.PI / 180, segs = [];
  for (let k = 0; k < N; k++) {
    const sg = new THREE.Mesh(new THREE.TorusGeometry(50, 4.2, 8, 6, SW / N * 0.72), dim);
    sg.rotation.z = A0 - (k + 1) * SW / N + SW / N * 0.14; sg.position.z = 4; body.add(sg); segs.push(sg);
  }
  const needle = new THREE.Group();
  const nb = new THREE.Mesh(new THREE.BoxGeometry(5, 50, 4), nm); nb.position.y = 22; needle.add(nb);
  needle.position.z = 9; body.add(needle);
  const hub = new THREE.Mesh(new THREE.SphereGeometry(10, 20, 14), cm); hub.position.z = 9; body.add(hub);
  g.add(body);
  g.userData = { body, cores: [cm, nm], R: 85,
    update: (t) => {
      const fill = 0.82 * tb(T_SCALE, t - 2);                 // 바늘·눈금은 2프레임 늦게 스프링으로 차오름
      const lit = Math.round(fill * N);
      segs.forEach((sg, k) => sg.material = k < lit ? cm : dim);
      needle.rotation.z = (A0 - fill * SW) - Math.PI / 2;
    } };
  return g;
}

// ---------- 후처리 셰이더 ----------
const VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const FS_THRESH = `uniform sampler2D tIn; uniform vec2 uTexel; uniform float uThr; varying vec2 vUv;
  void main(){ vec3 c = 0.25*( texture2D(tIn, vUv+uTexel*vec2(-0.5,-0.5)).rgb + texture2D(tIn, vUv+uTexel*vec2(0.5,-0.5)).rgb
                              + texture2D(tIn, vUv+uTexel*vec2(-0.5,0.5)).rgb + texture2D(tIn, vUv+uTexel*vec2(0.5,0.5)).rgb );
    float l = dot(c, vec3(0.2126,0.7152,0.0722)); float knee = 0.25;
    float soft = clamp(l - uThr + knee, 0.0, 2.0*knee); soft = soft*soft/(4.0*knee+1e-4);
    float w = max(soft, l - uThr) / max(l, 1e-4);
    gl_FragColor = vec4(c * w, 1.0); }`;
const FS_BLUR = `uniform sampler2D tIn; uniform vec2 uDir; uniform int uR; varying vec2 vUv;
  float g(float x, float s){ return exp(-0.5*x*x/(s*s)); }
  void main(){ float s = float(uR); vec3 acc = texture2D(tIn, vUv).rgb; float ws = 1.0;
    for (int i = 1; i <= 11; i++){ if (i > uR) break; float w = g(float(i), s);
      acc += w*(texture2D(tIn, vUv + uDir*float(i)).rgb + texture2D(tIn, vUv - uDir*float(i)).rgb); ws += 2.0*w; }
    gl_FragColor = vec4(acc/ws, 1.0); }`;
const FS_BLOOMSUM = `uniform sampler2D t0; uniform sampler2D t1; uniform sampler2D t2; uniform sampler2D t3; uniform sampler2D t4;
  uniform float uF[5]; varying vec2 vUv;
  void main(){ vec3 c = uF[0]*texture2D(t0,vUv).rgb + uF[1]*texture2D(t1,vUv).rgb + uF[2]*texture2D(t2,vUv).rgb
                      + uF[3]*texture2D(t3,vUv).rgb + uF[4]*texture2D(t4,vUv).rgb; gl_FragColor = vec4(c, 1.0); }`;
const FS_FINAL = `uniform sampler2D tScene; uniform sampler2D tBloom; uniform float uStrength;
  uniform vec2 uC; uniform float uCA; uniform float uRay; uniform float uRayLen; uniform vec3 uRayCol; uniform float uCoreR;
  varying vec2 vUv;
  vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
  vec3 toSRGB(vec3 c){ return mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4)) - 0.055, step(0.0031308, c)); }
  void main(){
    vec2 d = vUv - uC; float dl = length(d*vec2(0.5625,1.0)); vec2 dir = dl > 1e-5 ? normalize(d) : vec2(0.0);
    vec2 o = dir * uCA;
    vec4 sR = texture2D(tScene, vUv + o), sG = texture2D(tScene, vUv), sB = texture2D(tScene, vUv - o);
    vec3 C = vec3(sR.r, sG.g, sB.b); float A = sG.a;
    vec3 st = C / max(A, 1e-3); C = A > 1e-3 ? aces(st * 1.1) * A : C;                    // 물체: 톤매핑 (premultiplied 유지)
    vec3 G = vec3(texture2D(tBloom, vUv + o).r, texture2D(tBloom, vUv).g, texture2D(tBloom, vUv - o).b) * uStrength;
    if (uRay > 0.0) {                                                     // 코어 뒤 방사형 빛줄기 + 가로 스트릭
      vec2 q = d*vec2(0.5625,1.0); float r = length(q); float an = atan(q.y, q.x);
      float n = 0.5 + 0.5*sin(an*11.0 + 0.7)*sin(an*7.0 + 2.1); n = pow(n, 5.0) + 0.35*pow(0.5+0.5*sin(an*23.0+1.3), 12.0);
      float rays = n * smoothstep(uCoreR*0.7, uCoreR*1.25, r) * exp(-max(r - uCoreR, 0.0) / uRayLen);
      float streak = exp(-abs(q.y)/0.0035) * exp(-abs(q.x)/(uRayLen*1.6));
      vec3 L = mix(uRayCol, vec3(1.0), 0.35) * uRay * (rays*1.7 + streak*1.1);
      G += L * (1.0 - 0.85*A);                                            // 물체 앞으로는 거의 안 덮음 (뒤에서 뻗어 나옴)
    }
    vec3 T = C + G;
    float a = clamp(max(A, max(T.r, max(T.g, T.b))), 0.0, 1.0);             // 알파 보존: 빛 세기만큼 알파 확장
    vec3 s = clamp(T / max(a, 1e-4), 0.0, 1.0);
    gl_FragColor = vec4(toSRGB(s) * a, a);                                // premultiplied sRGB
  }`;

// ---------- 레이어 ----------
export function init3D(canvas, cues, screens) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, preserveDrawingBuffer: true,
    premultipliedAlpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.setClearColor(0x000000, 0);
  const gl = renderer.getContext();

  const cam = new THREE.PerspectiveCamera(30, W / H, 10, 20000);
  cam.position.set(0, 0, (H / 2) / Math.tan(15 * Math.PI / 180)); cam.lookAt(0, 0, 0);
  const scene = new THREE.Scene();

  // 환경맵: 어두운 방 + 소프트박스 3개 (메탈릭 유리 반사용)
  const env = new THREE.Scene();
  env.add(new THREE.Mesh(new THREE.BoxGeometry(100, 100, 100), new THREE.MeshBasicMaterial({ color: 0x030305, side: THREE.BackSide })));
  const panel = (c, k, pos, rot, s) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(k), side: THREE.DoubleSide }));
    m.position.set(...pos); m.rotation.set(...rot); m.scale.set(...s); env.add(m);
  };
  panel(0xffffff, 5.0, [-12, 38, 20], [Math.PI / 2.4, 0, 0], [46, 22, 1]);
  panel(0xffd9a8, 2.2, [45, 6, 10], [0, -Math.PI / 2, 0], [24, 40, 1]);
  panel(0x9fd2ff, 2.6, [-45, -4, 8], [0, Math.PI / 2, 0], [20, 36, 1]);
  panel(0xffffff, 1.4, [0, -10, 48], [0, Math.PI, 0], [60, 3, 1]);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(env, 0.02).texture;

  // 오브제 생성
  const objs = cues.map((cu, i) => {
    const col = COLORS[cu.color] ?? COLORS.c;
    const g = cu.kind === 'warning' ? buildWarning(col) : cu.kind === 'snow' ? buildSnow(col) : cu.kind === 'gauge' ? buildGauge(col)
            : buildPressure(col, cu.kind === 'burst');
    g.visible = false;
    const glowMats = new Map();
    g.traverse(o => { if (o.isMesh && o.userData.body) { o.userData.mat = o.material; o.userData.glow = rimGlowMat(col); } });
    scene.add(g);
    return { cu, g, col, i };
  });

  // 렌더 타깃
  const RT = (w, h, samples = 0) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat,
    samples, depthBuffer: samples > 0, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const rtScene = RT(W, H, 4), rtGlow = RT(W, H, 4);
  const mips = [], tmp = [];
  for (let i = 0; i < 5; i++) { const w = Math.round(W / 2 ** (i + 1)), h = Math.round(H / 2 ** (i + 1)); mips.push(RT(w, h)); tmp.push(RT(w, h)); }
  const rtBloom = RT(W / 2, H / 2);
  const ocam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  const qscene = new THREE.Scene(); qscene.add(quad);
  const SM = (fs, u) => new THREE.ShaderMaterial({ uniforms: u, vertexShader: VS, fragmentShader: fs, depthTest: false, depthWrite: false });
  const mThr = SM(FS_THRESH, { tIn: { value: null }, uTexel: { value: new THREE.Vector2(1 / W, 1 / H) }, uThr: { value: BLOOM.threshold } });
  const mBlur = SM(FS_BLUR, { tIn: { value: null }, uDir: { value: new THREE.Vector2() }, uR: { value: 3 } });
  const lerpF = f => f + (1.2 - f - f) * BLOOM.radius;   // UnrealBloomPass 와 같은 반경 보간
  const mSum = SM(FS_BLOOMSUM, { t0: { value: mips[0].texture }, t1: { value: mips[1].texture }, t2: { value: mips[2].texture },
    t3: { value: mips[3].texture }, t4: { value: mips[4].texture }, uF: { value: [1.0, 0.8, 0.6, 0.4, 0.2].map(lerpF) } });
  const mFin = SM(FS_FINAL, { tScene: { value: rtScene.texture }, tBloom: { value: rtBloom.texture }, uStrength: { value: BLOOM.base },
    uC: { value: new THREE.Vector2(0.5, 0.5) }, uCA: { value: 0 }, uRay: { value: 0 }, uRayLen: { value: 0.1 },
    uRayCol: { value: new THREE.Color() }, uCoreR: { value: 0.03 } });
  mFin.blending = THREE.NoBlending;
  const pass = (mat, target) => { quad.material = mat; renderer.setRenderTarget(target); renderer.render(qscene, ocam); };

  const v3 = new THREE.Vector3(), box = new THREE.Box3();
  const toPx = (p) => { v3.copy(p).project(cam); return [(v3.x + 1) / 2 * W, (1 - v3.y) / 2 * H]; };

  // 오브제 하나의 프레임 상태 (전부 프레임 번호의 순수 함수)
  function apply(o, f, base) {
    const { cu, g } = o, u = g.userData;
    const t = f - cu.f0;
    if (t < 0 || f >= cu.end) { g.visible = false; return null; }
    g.visible = true; u.body.visible = true;
    let s = tb(T_SCALE, t), yOff = tb(T_Y, t) * 70, th = tb(T_ROT, t);
    const ramp = sstep(8, 22, t);
    const bob = 4 * Math.sin(2 * Math.PI * t / 52) * ramp;
    const wob = (3 * Math.PI / 180) * Math.sin(2 * Math.PI * t / 70 + 0.7) * ramp;
    const sway = (12 * Math.PI / 180) * Math.sin(2 * Math.PI * t / 96 + 0.3) * ramp;
    const spinIn = -0.65 * (1 - tb(T_SCALE, t));                          // 옆으로 돌아 있다가 정면으로 안착
    const ex = sstep(cu.end - 6, cu.end, f + 1);                          // 화면(자막 묶음) 끝나기 전 6프레임 퇴장
    s *= 1 - ex;
    let op = 1, coreK = 1 + 1.6 * Math.exp(-t / 3), extraS = 1;
    let pop = null;
    if (cu.kind === 'inflate') extraS = 1 + 0.2 * sstep(6, 30, t) + 0.025 * Math.sin(2 * Math.PI * t / 18) * sstep(12, 30, t);
    if (cu.kind === 'burst') {
      const tp = f - cu.pop;
      extraS = 1 + 0.32 * sstep(4, cu.pop - cu.f0, t) + (tp < 0 ? 0.03 * Math.sin(t * 1.9) * sstep(6, 14, t) : 0);
      if (tp >= 0) {
        pop = tp;
        extraS *= 1 + 0.3 * (1 - Math.exp(-tp / 1.5));                // 살짝 부풀며 바로 사라지고, 충격파·불꽃이 이어받음
        op = Math.max(0, 1 - tp / 3);
        coreK = tp < 2 ? 2.6 : Math.max(0, 2.6 * (1 - (tp - 2) / 5));
        if (tp > 22) { g.visible = false; return null; }
        if (tp >= 3) u.body.visible = false; else u.body.visible = true;
      }
    }
    g.position.set(base.x, base.y + (-yOff) + bob, 0);
    u.body.scale.setScalar(Math.max(s * extraS, 1e-3) * (u.body.userData.k0 ?? 1));
    g.rotation.set(cu.kind === 'warning' || cu.kind === 'snow' || cu.kind === 'gauge' ? -0.16 : 0.1, sway + spinIn, th + wob);   // 살짝 내려다보는 자세 (윗면 베벨이 보이게)
    if (u.core) u.core.rotation.set(t * 0.05, t * 0.08, 0);
    if (u.update) u.update(t);
    u.body.traverse(m => { if (m.isMesh && m.material.userData.base !== undefined) m.material.opacity = m.material.userData.base * op; });
    for (const cm of u.cores) cm.color.copy(cm.userData.col).multiplyScalar(cm.userData.k * Math.max(coreK, 0.35));
    if (u.wave) {
      const on = pop !== null && pop < 16;
      u.wave.visible = u.wave2.visible = on;
      u.sparks.forEach(sp => sp.visible = pop !== null && pop < 18);
      if (on) {
        const e = 1 - Math.pow(1 - Math.min(pop / 14, 1), 3);
        const R = 70 + 190 * e;
        u.wave.scale.set(R, R, R * 0.9); u.wave2.scale.set(R * 0.92, R * 0.92, R);
        // 사라질 땐 색을 0 으로 내리지 않고 불투명도로 뺌 (색만 내리면 검은 고리가 남음)
        u.wm.opacity = Math.max(0, 1 - pop / 16); u.wm2.opacity = Math.max(0, 1 - pop / 10);
      }
      if (pop !== null && pop < 18) {
        const tt = pop / FPS, drag = 4.2, dist = (1 - Math.exp(-drag * tt)) / drag;
        u.sparks.forEach(sp => {
          const d = sp.userData; const r = 60 + d.sp * dist;
          sp.position.set(Math.cos(d.ang) * r, Math.sin(d.ang) * r, d.z * dist * 3);
          sp.scale.setScalar(d.sz * Math.max(0, 1 - pop / 18));
        });
        u.sm.opacity = Math.max(0, 1 - pop / 18);
      }
    }
    // 빛줄기·색수차·블룸 세기: 등장 순간(그리고 터지는 순간)에만
    const tr = pop !== null ? pop : t;
    let ray = 0, len = 0.05, ca = 0;
    if (tr < RAY_F) {
      ray = tr < 2 ? (tr + 1) / 3 : Math.pow(1 - (tr - 2) / (RAY_F - 2), 2);
      len = tr <= 4 ? 0.04 + 0.05 * (tr / 4) : 0.09 - 0.05 * ((tr - 4) / (RAY_F - 4));
    }
    if (pop === null) {
      if (t >= 1 && t <= 6) ca = CA_MIN + (CA_MAX - CA_MIN) * Math.min(1, Math.abs(tb(T_SCALE, t - 1, 'vs')) / V0);
      else if (t > 6 && t < 10) ca = CA_MIN * (1 - (t - 6) / 4);
    } else {
      if (pop <= 5) ca = CA_MAX * (1 - pop / 6) + CA_MIN * (pop / 6);
      else if (pop < 10) ca = CA_MIN * (1 - (pop - 5) / 5);
    }
    if (ex > 0) { ray = 0; }
    return { t, ray, len, ca, strength: BLOOM.base + (BLOOM.peak - BLOOM.base) * Math.exp(-tr / 4), pop };
  }

  function bboxPx(g) {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    g.updateMatrixWorld(true);
    g.traverse(m => {
      if (!m.isMesh || !m.visible) return;
      let vis = true; for (let p = m.parent; p; p = p.parent) if (!p.visible) { vis = false; break; }
      if (!vis) return;
      if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
      box.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld);
      for (let k = 0; k < 8; k++) {
        const [x, y] = toPx(v3.set(k & 1 ? box.max.x : box.min.x, k & 2 ? box.max.y : box.min.y, k & 4 ? box.max.z : box.min.z));
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      }
    });
    return x0 > x1 ? null : [x0, y0, x1, y1];
  }

  // 배치: 자막 블록 바로 위 (강조어 가운데 x). 전체 수명 동안의 최대 아래쪽 범위를 재서 자막과 14px 띄움
  const placement = [];
  for (const o of objs) {
    const sc = screens[o.cu.screen];
    const wr = sc.words[o.cu.word_idx];
    let cx = (wr.left + wr.right) / 2, cy = sc.top - 140;
    for (let it = 0; it < 3; it++) {
      const base = { x: cx - W / 2, y: H / 2 - cy };
      let below = 0, above = 0, left = 0, right = 0;
      for (let f = o.cu.f0; f < o.cu.end; f++) {
        if (!apply(o, f, base)) continue;
        const b = bboxPx(o.g); if (!b) continue;
        const [px, py] = toPx(v3.set(base.x, base.y, 0));
        below = Math.max(below, b[3] - py); above = Math.max(above, py - b[1]);
        left = Math.max(left, px - b[0]); right = Math.max(right, b[2] - px);
      }
      if (o.cu.at) { cx = o.cu.at[0]; cy = o.cu.at[1]; }            // 큐시트 지정 위치 (얼굴·로고 피함) — 겹침은 QA 가 검사
      else { cy = sc.top - 14 - below; cx = Math.min(Math.max(cx, 24 + left), W - 24 - right); }
      o.ext = { below, above, left, right };
    }
    o.base = { x: cx - W / 2, y: H / 2 - cy };
    o.g.visible = false;
    placement.push({ id: o.i, kind: o.cu.kind, screen: o.cu.screen, cx: Math.round(cx), cy: Math.round(cy),
      top_px: Math.round(cy - o.ext.above), bottom_px: Math.round(cy + o.ext.below), text_top: sc.top });
  }

  let cleared = false;
  function render3D(f) {
    let st = null, act = null;
    for (const o of objs) { const r = apply(o, f, o.base); if (r) { st = r; act = o; } }
    if (!act) {
      if (!cleared) { renderer.setRenderTarget(null); renderer.clear(); cleared = true; }
      return null;
    }
    cleared = false;
    // 1) 장면
    renderer.setRenderTarget(rtScene); renderer.setClearColor(0x000000, 0); renderer.clear(); renderer.render(scene, cam);
    // 2) 발광 파츠만 (몸통 → 심선 전용 재질)
    const prevEnv = scene.environment; scene.environment = null;
    scene.traverse(m => { if (m.isMesh && m.userData.body) { m.userData.glow.uniforms.uOp.value = m.userData.mat.opacity / (m.userData.mat.userData.base || 1); m.material = m.userData.glow; } });
    renderer.setRenderTarget(rtGlow); renderer.clear(); renderer.render(scene, cam);
    scene.traverse(m => { if (m.isMesh && m.userData.body) m.material = m.userData.mat; });
    scene.environment = prevEnv;
    // 3) 문턱값 + 5단 가우시안 밉
    mThr.uniforms.tIn.value = rtGlow.texture; pass(mThr, mips[0]);
    const R = [3, 5, 7, 9, 11];
    for (let i = 0; i < 5; i++) {
      if (i > 0) { mBlur.uniforms.tIn.value = mips[i - 1].texture; mBlur.uniforms.uDir.value.set(0, 0); mBlur.uniforms.uR.value = 0; pass(mBlur, mips[i]); }
      const w = mips[i].width, h = mips[i].height;
      mBlur.uniforms.uR.value = R[i];
      mBlur.uniforms.tIn.value = mips[i].texture; mBlur.uniforms.uDir.value.set(1 / w, 0); pass(mBlur, tmp[i]);
      mBlur.uniforms.tIn.value = tmp[i].texture; mBlur.uniforms.uDir.value.set(0, 1 / h); pass(mBlur, mips[i]);
    }
    pass(mSum, rtBloom);
    // 4) 최종 합성 (알파 보존)
    const [px, py] = toPx(v3.set(act.base.x, act.base.y, 0));
    const u = mFin.uniforms;
    u.uC.value.set(px / W, 1 - py / H); u.uCA.value = st.ca; u.uRay.value = st.ray; u.uRayLen.value = st.len;
    u.uRayCol.value.set(act.col); u.uCoreR.value = 26 / H * (act.g.userData.body.scale.x || 1); u.uStrength.value = st.strength;
    renderer.setRenderTarget(null); renderer.clear(); pass(mFin, null);
    gl.finish();
    const b = bboxPx(act.g);
    return { id: act.i, t: st.t, pop: st.pop, ca: +st.ca.toFixed(5), ray: +st.ray.toFixed(3), strength: +st.strength.toFixed(3),
             scale: +act.g.userData.body.scale.x.toFixed(4), cy: Math.round(py), bbox: b && b.map(Math.round) };
  }

  const activeFrames = [];
  for (const o of objs) for (let f = Math.max(0, o.cu.f0 - 1); f <= o.cu.end; f++) activeFrames.push(f);
  return { render3D, placement, activeFrames, renderer: gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL) };
}
