// The robot in 3D, its parts list and the poses. robot.json is Nori Robotics' A3 shape, parts.json is what we would buy.
import * as THREE from './lib/three.module.js'

const [ROBOT, PARTS] = await Promise.all(
  ['./robot.json', './parts.json'].map((file) => fetch(file).then((r) => r.json())),
)

const $ = (s) => document.querySelector(s)
const fmt$ = (v) => '$' + v.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })
const fmt$2 = (v) => '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const D = (s) => new Date(s + 'T12:00:00')
const fd = (s) => D(s).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
const rowsByKey = Object.fromEntries(PARTS.rows.map((r) => [r.key, r]))
const last = PARTS.rows.reduce((a, r) => (r.l > a ? r.l : a), '')
const delivered = PARTS.total + PARTS.ship.quoted + PARTS.ship.est
$('#stats').innerHTML = [
  [fmt$2(PARTS.total), 'parts'],
  ['≈' + fmt$2(delivered), 'delivered, before sales tax'],
  ['$1,688', 'Nori A3, before shipping and tax'],
  [fd(last), 'last part arrives (Dec 17 order)'],
]
  .map(([b, s]) => `<div class="stat"><b>${b}</b><span>${s}</span></div>`)
  .join('')

/* ---------- parts table ---------- */
const T0 = D('2026-12-17'),
  T1 = D('2027-01-15'),
  span = T1 - T0
const pct = (s) => Math.max(0, Math.min(100, ((D(s) - T0) / span) * 100))
const sorted = [...PARTS.rows].sort((a, b) => (a.l < b.l ? -1 : a.l > b.l ? 1 : a.e < b.e ? -1 : 1))
$('#partsSub').textContent =
  `${PARTS.rows.length} line items, sorted by latest arrival. Orange marks the last arrivals.`
let h = `<thead><tr><th>Part</th><th>Qty</th><th style="text-align:right">Cost</th><th>Where</th><th>Arrives</th><th><div class="axis"><span>Dec 17</span><span>Dec 25</span><span>Jan 1</span><span>Jan 8</span><span>Jan 15</span></div></th></tr></thead><tbody>`
for (const r of sorted) {
  const late = r.l >= '2027-01-08'
  const sup = r.url ? `<a href="${r.url}" target="_blank" rel="noopener">${r.sup}</a>` : r.sup
  const when = r.e === r.l ? fd(r.e) : `${fd(r.e)} – ${fd(r.l)}`
  h += `<tr class="row" data-key="${r.key}"><td><div class="partInfo"><div><b>${r.item}</b><div class="note">${r.part}${r.note ? ' · ' + r.note : ''}</div></div></div></td><td class="num">${r.qty}</td><td class="num">${fmt$2(r.total)}</td><td>${sup}<div class="note">${r.src}</div></td><td class="when">${when}</td><td><div class="bar"><i class="${late ? 'late' : ''}" style="left:${pct(r.e)}%;width:max(4px,${pct(r.l) - pct(r.e)}%)"></i></div></td></tr>`
}
h += `</tbody><tfoot><tr><td>Parts</td><td></td><td class="num">${fmt$2(PARTS.total)}</td><td colspan="3"></td></tr>
<tr><td>Shipping</td><td></td><td class="num">≈${fmt$2(PARTS.ship.quoted + PARTS.ship.est)}</td><td colspan="3" style="font-weight:400;color:var(--mut)">WowRobo quoted $60 for 22 servos last time. about $20 more is my estimate for PiShop and Walmart sellers</td></tr>
<tr><td>Delivered, before sales tax</td><td></td><td class="num">≈${fmt$2(delivered)}</td><td colspan="3" style="font-weight:400;color:var(--mut)">Nori A3: $1,688 before shipping and tax. Last part ${fd(last)}, two days inside the month.</td></tr></tfoot>`
$('#parts').innerHTML = h

/* ---------- three.js scene ---------- */
const viewer = $('#viewer')
const embedded = document.body.classList.contains('preview')
let renderer
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
} catch {
  $('#loading').textContent = '3D needs WebGL'
  throw Error('WebGL is not available')
}
renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFShadowMap
renderer.outputColorSpace = THREE.SRGBColorSpace
renderer.toneMapping = THREE.ACESFilmicToneMapping
renderer.toneMappingExposure = 1.05
viewer.prepend(renderer.domElement)
const scene = new THREE.Scene()
const env = new Float32Array(128 * 64 * 4)
for (let i = 0; i < 64; i++)
  for (let j = 0; j < 128; j++) {
    const v = i / 64,
      u = j / 128
    let a = v < 0.46 ? 0.12 : v < 0.63 ? 0.042 : v < 0.76 ? 0.135 : 0.67
    if ((v > 0.64 && v < 0.77 && u > 0.21 && u < 0.53) || (u > 0.86 && u < 0.91 && v > 0.37 && v < 0.65))
      a = 3.5
    if ((u > 0.32 && u < 0.5 && v > 0.57 && v < 0.62) || (u > 0.6 && u < 0.74 && v > 0.56 && v < 0.59))
      a = 0.84
    env.set([a * 0.96, a, a * 1.05, 1], (i * 128 + j) * 4)
  }
const skyLight = new THREE.DataTexture(env, 128, 64, THREE.RGBAFormat, THREE.FloatType)
skyLight.mapping = THREE.EquirectangularReflectionMapping
skyLight.needsUpdate = true
scene.environment = skyLight
const camera = new THREE.PerspectiveCamera(32, 1, 0.02, 50)
scene.add(new THREE.HemisphereLight(0xffffff, 0xb9b4a8, 1.05))
const key = new THREE.DirectionalLight(0xffffff, 1.9)
key.position.set(1.6, 3.2, 2.2)
key.castShadow = true
key.shadow.mapSize.set(2048, 2048)
Object.assign(key.shadow.camera, { left: -1.2, right: 1.2, top: 1.2, bottom: -1.2, near: 0.5, far: 8 })
key.shadow.bias = -0.0004
key.shadow.normalBias = 0.02
scene.add(key)
const fill = new THREE.DirectionalLight(0xfff3e6, 0.55)
fill.position.set(-2, 1.5, -1.5)
scene.add(fill)
const ground = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), new THREE.ShadowMaterial({ opacity: 0.18 }))
ground.rotation.x = -Math.PI / 2
ground.receiveShadow = true
scene.add(ground)
const grid = new THREE.GridHelper(4, 40, 0xdddcd7, 0xe2e1dc)
grid.position.y = 0.0005
scene.add(grid)

// URDF is z-up, three is y-up
const world = new THREE.Group()
world.rotation.x = -Math.PI / 2
scene.add(world)

function b64(s, T) {
  const bin = atob(s)
  const u = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i)
  return new T(u.buffer)
}
const geoCache = {}
function geom(name) {
  if (geoCache[name]) return geoCache[name]
  const m = ROBOT.meshes[name]
  const q = b64(m.p, Uint16Array),
    n = b64(m.n, Int8Array),
    idx = b64(m.i, m.i32 ? Uint32Array : Uint16Array)
  const pos = new Float32Array(q.length),
    nor = new Float32Array(n.length)
  for (let i = 0; i < q.length; i++) {
    const a = i % 3
    pos[i] = m.mn[a] + (q[i] / 65535) * m.sc[a]
  }
  for (let i = 0; i < n.length; i++) nor[i] = n[i] / 127
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3))
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3))
  g.setIndex(new THREE.BufferAttribute(idx, 1))
  g.computeBoundingSphere()
  return (geoCache[name] = g)
}
const MAT = {
  nori_shell: { c: 0xc9cacc, r: 0.42 },
  nori_chassis: { c: 0x1d1f21, r: 0.6 },
  nori_arm_plastic: { c: 0x232527, r: 0.7 },
  nori_tyre: { c: 0x111213, r: 0.9 },
  nori_sensor: { c: 0x2a2c30, r: 0.5 },
  nori_screen: { c: 0x0b0d12, r: 0.25 },
  nori_lift_metal: { c: 0x9a9ca1, r: 0.32, m: 0.9 },
  red: { c: 0xd62828, r: 0.4 },
  metal: { c: 0xb5b8bd, r: 0.3, m: 0.9 },
  bat: { c: 0x3b6fb6, r: 0.55 },
  pcb: { c: 0x1f7a4d, r: 0.6 },
  motor: { c: 0x8c8f94, r: 0.35, m: 0.7 },
  servo: { c: 0x2b4c7e, r: 0.55 },
  gear: { c: 0xe8590c, r: 0.6 },
  dark: { c: 0x2b2b2e, r: 0.6 },
}
const allMeshes = []
const matOf = {}
function material(k) {
  const d = MAT[k] || MAT.nori_chassis
  return new THREE.MeshStandardMaterial({ color: d.c, roughness: d.r, metalness: d.m || 0 })
}
function addMesh(parent, geo, matKey, part, opts = {}) {
  const mesh = new THREE.Mesh(geo, material(matKey))
  mesh.castShadow = true
  mesh.receiveShadow = true
  mesh.userData = {
    part,
    matKey,
    inner: !!opts.inner,
    shell: !!opts.shell,
    base: mesh.material.color.getHex(),
  }
  if (opts.inner) mesh.visible = false
  parent.add(mesh)
  allMeshes.push(mesh)
  return mesh
}
function rpyQuat(r) {
  return new THREE.Quaternion().setFromEuler(new THREE.Euler(r[0], r[1], r[2], 'ZYX'))
}

/* part ids for each A3 mesh */
function partFor(link, meshName) {
  if (/^base__shell/.test(meshName)) return 'baseShell'
  if (/^base__chassis/.test(meshName)) return 'chassis'
  if (/wheel__tyre/.test(meshName) && !/caster/.test(meshName)) return 'wheels'
  if (/caster/.test(meshName)) return 'casters'
  if (/^torso_shell__shell/.test(meshName)) return 'torsoTop'
  if (/^torso_shell/.test(meshName)) return 'torsoLow'
  if (/^neck/.test(meshName)) return 'neck'
  if (/^head__screen/.test(meshName)) return 'screen'
  if (/^head__sensor/.test(meshName)) return 'headcam'
  if (/^head__/.test(meshName)) return 'head'
  if (/^lidar/.test(meshName)) return 'lidar'
  const m = meshName.match(/^(left|right)_(.*)__arm_plastic/)
  if (m) return 'arm:' + m[2]
  return 'chassis'
}
const linkObj = {}
for (const [name, vis] of Object.entries(ROBOT.links)) {
  const g = new THREE.Group()
  g.name = name
  linkObj[name] = g
  for (const v of vis) {
    let mesh
    if (
      name.startsWith('lift_') ||
      [
        'torso_shell_link',
        'head_link',
        'base_link',
        'neck_link',
        'overhead_camera_optical_frame',
        'front_camera_optical_frame',
      ].includes(name)
    )
      continue // replaced by our drawer-slide lift below
    if (v.type === 'mesh') {
      const shell = /shell/.test(v.mesh)
      mesh = addMesh(g, geom(v.mesh), v.mat, partFor(name, v.mesh), { shell })
    } else if (v.type === 'box') {
      mesh = addMesh(g, new THREE.BoxGeometry(...v.size), v.mat, 'chassis')
    } else if (v.type === 'cyl') {
      mesh = addMesh(
        g,
        new THREE.CylinderGeometry(v.r, v.r, v.l, 20).rotateX(Math.PI / 2),
        'nori_sensor',
        'cams',
      )
    }
    if (mesh) {
      mesh.position.set(...v.xyz)
      mesh.quaternion.copy(rpyQuat(v.rpy))
    }
  }
}
const joints = {}
const jstate = {}
const childSet = new Set()
for (const j of ROBOT.joints) {
  const origin = new THREE.Group()
  origin.position.set(...j.xyz)
  origin.quaternion.copy(rpyQuat(j.rpy))
  const pivot = new THREE.Group()
  origin.add(pivot)
  pivot.add(linkObj[j.child])
  linkObj[j.parent].add(origin)
  childSet.add(j.child)
  joints[j.name] = { ...j, pivot, axis: new THREE.Vector3(...j.axis).normalize() }
  jstate[j.name] = 0
}
const rootName = Object.keys(linkObj).find((n) => !childSet.has(n))
world.add(linkObj[rootName])
function applyJoints() {
  for (const j of Object.values(joints)) {
    let v = jstate[j.name]
    if (j.mimic) v = jstate[j.mimic.j] * j.mimic.k + j.mimic.o
    if (j.type === 'prismatic') j.pivot.position.copy(j.axis).multiplyScalar(v)
    else if (j.type === 'revolute' || j.type === 'continuous')
      j.pivot.quaternion.setFromAxisAngle(j.axis, v)
  }
}

/* A3 FORM */
// Local link dimensions below are in millimetres. The source mechanism uses metres.
{
  const V = THREE.Vector3
  const colors = {
    porcelain: [0xe5e3da, 0.33, 0.12],
    pearl: [0xf5f3ec, 0.26, 0.15],
    alloy: [0x8b9295, 0.28, 0.6],
    ash: [0x3e4244, 0.42, 0.23],
    ink: [0x16191d, 0.42, 0.18],
    glass: [0x090e14, 0.115, 0.33],
    rubber: [0x141618, 0.78, 0.02],
    lens: [0x142c46, 0.1, 0.57],
    ember: [0xff5427, 0.28, 0.14],
    light: [0xdefff9, 0.2, 0, 0x8df9ff, 1.65],
    led: [0xc5fbff, 0.18, 0.06, 0x68ffff, 0.8],
    indigo: [0x527baf, 0.13, 0.7],
  }
  const mm = (x) => x * 0.001
  function shape(g, geo, key, x, y, z, part, opts = {}) {
    const [c, r, m, e, intensity] = colors[key]
    const a = addMesh(g, geo, key, part, { shell: !e && key !== 'rubber', ...opts })
    Object.assign(a.material, { roughness: r, metalness: m, name: key })
    a.material.color.setHex(c)
    a.userData.base = c
    if (e) {
      a.material.emissive.setHex(e)
      a.material.emissiveIntensity = intensity
      a.userData.matKey = '_face'
    }
    a.position.set(mm(x), mm(y), mm(z))
    a.name = part + '_' + key
    return a
  }
  // Sections are superellipses perpendicular to the selected axis.
  function loft(g, axis, rows, key, x, y, z, part, n = 72) {
    const pts = [],
      indices = []
    for (let i = 0; i < rows.length; i++) {
      const [d, a, b, k = 3.3, ox = 0, oy = 0] = rows[i]
      for (let j = 0; j < n; j++) {
        const angle = (2 * Math.PI * j) / n,
          p = (v) => Math.sign(v) * Math.pow(Math.abs(v), 2 / k)
        const u = a * p(Math.cos(angle)) + ox,
          v = b * p(Math.sin(angle)) + oy
        pts.push(...(axis === 'x' ? [d, u, v] : axis === 'y' ? [v, d, u] : [u, v, d]).map(mm))
        if (i) {
          const l = (i - 1) * n + j,
            r = (i - 1) * n + ((j + 1) % n)
          indices.push(l, r, r + n, l, r + n, l + n)
        }
      }
    }
    const last = (rows.length - 1) * n
    for (let i = 1; i < n - 1; i++) indices.push(0, i + 1, i, last, last + i, last + i + 1)
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3))
    geo.setIndex(indices)
    geo.computeVertexNormals()
    return shape(g, geo, key, x, y, z, part)
  }
  function disk(g, key, x, y, z, rad, len, part, ax = 'x') {
    const geo = new THREE.CylinderGeometry(mm(rad), mm(rad), mm(len), 48)
    if (ax === 'x') geo.rotateZ(Math.PI / 2)
    if (ax === 'z') geo.rotateX(Math.PI / 2)
    return shape(g, geo, key, x, y, z, part)
  }
  const body = linkObj.torso_shell_link,
    head = linkObj.head_link,
    base = linkObj.base_link
  // Continuous ceramic helmet and inset smoked-glass visor.
  loft(
    head,
    'x',
    [
      [-69, 10, 5],
      [-68, 45, 22],
      [-64, 73, 37],
      [-53, 94, 53],
      [-38, 104, 61],
      [-16, 112, 66],
      [9, 114, 67],
      [35, 114, 66],
      [54, 112, 64],
      [63, 110, 62],
      [67, 107, 59],
    ],
    'pearl',
    7,
    0,
    23,
    'head',
  )
  loft(
    head,
    'x',
    [
      [0, 107, 59],
      [1, 109, 60],
      [4, 109, 60],
      [6, 108, 59],
      [7, 107, 58],
    ],
    'alloy',
    74,
    0,
    23,
    'head',
  )
  loft(
    head,
    'x',
    [
      [0, 107, 58],
      [3, 107, 58],
      [8, 105, 57],
      [14, 100, 54],
      [19, 91, 50],
      [23, 80, 45],
      [26, 66, 39],
      [28, 51, 31],
      [30, 28, 18],
      [30.6, 3, 2],
    ],
    'glass',
    81,
    0,
    23,
    'screen',
  )
  for (const side of [-1, 1]) {
    const eye = loft(
      head,
      'x',
      [
        [-5, 8, 18, 2.7],
        [-1, 9, 19, 2.7],
        [0, 8.6, 18.5, 2.7],
        [0.6, 7.5, 17.5, 2.7],
      ],
      'light',
      112,
      side * 34,
      23,
      'screen',
      36,
    )
    eye.rotation.z = side * 0.072
    eye.name = side < 0 ? 'Eye.R' : 'Eye.L'
    disk(head, 'alloy', 5, side * 111, 23, 28, 7, 'head', 'y')
    disk(head, 'ink', 5, side * 115, 23, 23.5, 3, 'head', 'y')
    disk(head, 'ember', 5, side * 117, 23, 19.5, 2, 'head', 'y')
    disk(head, 'porcelain', 5, side * 119, 23, 17, 5, 'head', 'y')
    for (let j = -3; j <= 3; j++) disk(head, 'ink', j * 5 + 6, side * 111.8, -8.2, 1.24, 1.5, 'head', 'y')
  }
  disk(head, 'alloy', 106, 0, 66, 5, 3, 'headcam')
  disk(head, 'lens', 108, 0, 66, 4, 2, 'headcam')
  disk(head, 'indigo', 109, 0, 66, 2, 1, 'headcam')
  disk(linkObj.neck_link, 'ash', 0, 0, 40, 42, 81, 'neck', 'z')
  for (let i = 0; i < 6; i++) disk(linkObj.neck_link, 'rubber', 0, 0, 32 + i * 6, 48, 4.6, 'neck', 'z')
  loft(
    body,
    'z',
    [
      [-120, 29, 60],
      [-118, 43, 79],
      [-106, 55, 98],
      [-89, 60, 108],
      [-57, 66, 118],
      [15, 70, 130],
      [66, 68, 130],
      [98, 58, 110],
      [109, 52, 86],
      [112, 47, 74],
    ],
    'ink',
    0,
    0,
    0,
    'torsoLow',
  )
  loft(
    body,
    'z',
    [
      [-102, 56, 105],
      [-98, 62, 109],
      [-84, 66, 115],
      [-31, 72, 128],
      [20, 75, 134],
      [52, 75, 134],
      [70, 73, 130],
      [93, 68, 119],
      [107, 59, 95],
      [111, 53, 76],
      [112, 51, 65],
    ],
    'porcelain',
    0,
    0,
    0,
    'torsoTop',
  )
  loft(
    body,
    'x',
    [
      [0, 66, 30],
      [20, 67, 33],
      [26, 65, 31],
      [29, 62, 28],
      [30, 60, 27],
    ],
    'ink',
    52,
    0,
    28,
    'torsoLow',
  )
  loft(
    body,
    'x',
    [
      [0, 62, 28],
      [4, 60, 26],
      [5, 59, 24],
    ],
    'glass',
    81,
    0,
    28,
    'torsoLow',
  )
  for (const [x, r, w, c] of [
    [87, 32, 7, 'alloy'],
    [90, 29, 8, 'ink'],
    [94, 26, 4, 'ember'],
    [96, 24, 4, 'ash'],
    [98, 21, 3, 'glass'],
    [99, 17, 2, 'lens'],
    [100, 12, 1, 'indigo'],
    [101, 9, 1, 'glass'],
  ])
    disk(body, c, x, 0, 28, r, w, 'projector')
  for (const s of [-1, 1]) {
    disk(body, 'alloy', 86, 46 * s, 28, 7, 2, 'cams')
    disk(body, 'lens', 87, 46 * s, 28, 5, 2, 'cams')
  }
  disk(body, 'led', 102, 4, 34, 2.1, 1, 'projector').name = 'ProjectorLight'
  for (let r = 0; r < 3; r++)
    for (let j = -8; j <= 8; j++)
      disk(body, 'ash', 72 - r * 0.28 - Math.pow(j / 8, 4) * 0.65, j * 4.9, -27 - r * 4, 1.25, 3, 'micspk')
  for (const side of [-1, 1]) {
    const f = side > 0 ? 'left_' : 'right_'
    for (const [joint, a, b, d] of [
      ['shoulder_roll', 45, 26, 92],
      ['elbow_pitch', 26, 46, 90],
      ['bicep_yaw', 24, 30, 58],
      ['forearm_yaw', 24, 29, 45],
    ]) {
      const link = linkObj[f + joint + '_link'],
        part = 'arm:' + joint
      loft(
        link,
        'z',
        [
          [-d - 6, a * 0.81, b * 0.8],
          [-d - 3, a * 0.94, b * 0.94, 4.5],
          [-d, a, b, 4.7],
          [-24, a + 2, b + 1, 4.8],
          [-13, a, b, 4.4],
          [-5, a * 0.95, b * 0.88],
          [2, a * 0.8, b * 0.76],
        ],
        joint.includes('yaw') ? 'ash' : 'pearl',
        0,
        0,
        0,
        part,
        42,
      )
      loft(
        link,
        'z',
        [
          [-d - 9, a * 0.9, b * 0.91],
          [-d - 6, a * 0.92, b * 0.93],
        ],
        'alloy',
        0,
        0,
        0,
        part,
        40,
      )
    }
    const wheel = linkObj[f + 'wheel_link']
    disk(wheel, 'rubber', 0, 0, 0, 73, 46, 'wheels', 'y')
    disk(wheel, 'alloy', 0, side * 24, 0, 58, 10, 'wheels', 'y')
    disk(wheel, 'ink', 0, side * 29, 0, 54, 5, 'wheels', 'y')
    disk(wheel, 'porcelain', 0, side * 32, 0, 45, 4, 'wheels', 'y')
    disk(wheel, 'ash', 0, side * 35, 0, 23, 5, 'wheels', 'y')
    disk(wheel, 'ember', 0, side * 38, 0, 7, 2, 'wheels', 'y')
  }
  loft(
    base,
    'z',
    [
      [-27, 173, 106],
      [-22, 196, 119],
      [-15, 203, 124],
      [21, 206, 125],
      [25, 204, 123],
    ],
    'rubber',
    -136,
    0,
    0,
    'chassis',
  )
  loft(
    base,
    'z',
    [
      [2, 201, 121],
      [7, 209, 126],
      [18, 213, 128],
      [32, 215, 128],
      [72, 215, 127],
      [92, 213, 125],
      [111, 207, 121],
      [121, 196, 115],
      [125, 186, 107],
    ],
    'pearl',
    -136,
    0,
    0,
    'baseShell',
  )
  loft(
    base,
    'z',
    [
      [123, 181, 106],
      [127, 176, 103],
      [129, 166, 99],
    ],
    'ash',
    -136,
    0,
    0,
    'baseShell',
  )
  loft(
    base,
    'x',
    [
      [0, 82, 18],
      [9, 72, 19],
      [15, 68, 18],
      [19, 60, 16],
      [21, 47, 13],
    ],
    'glass',
    62,
    0,
    54,
    'chassis',
  )
  loft(
    base,
    'x',
    [
      [0, 36, 2],
      [2, 36, 2],
    ],
    'led',
    83,
    0,
    54,
    'chassis',
  )
}

/* END FORM */
/* ---------- our drawer-slide lift (replaces the A3's steel mast) ---------- */
// slides are 711 mm long; bottom 25 mm above the floor = -0.0512 in base_link; lift links sit at z=0.3527
const L0 = -0.0512 - 0.35272764,
  SL = 0.711
function box(parent, sx, sy, sz, x, y, z, mat, part, opts) {
  const m = addMesh(parent, new THREE.BoxGeometry(sx, sy, sz), mat, part, opts)
  m.position.set(x, y, z)
  return m
}
// outer slide members + printed black cover, fixed to the base
box(linkObj.lift_bottom_link, 0.054, 0.078, SL, 0, 0, L0 + SL / 2, 'nori_chassis', 'lift', { shell: true })
// middle members (move half as far), two rails
for (const s of [-1, 1])
  box(linkObj.lift_middle_link, 0.045, 0.011, SL, 0, s * 0.031, L0 + SL / 2, 'metal', 'lift')
// inner members (move the full travel), carry the chest
for (const s of [-1, 1])
  box(linkObj.lift_top_link, 0.04, 0.008, SL, 0, s * 0.024, L0 + SL / 2, 'metal', 'lift')

/* ---------- our parts inside (shown with "See inside") ---------- */
const B = linkObj.base_link,
  TS = linkObj.torso_shell_link
box(B, 0.17, 0.181, 0.077, -0.02, 0, 0.0525, 'bat', 'bat', { inner: true })
box(B, 0.17, 0.181, 0.077, -0.249, -0.03, 0.0525, 'bat', 'bat', { inner: true })
// lift motor beside the rear battery
;(function () {
  const g = new THREE.Group()
  g.position.set(-0.235, 0.09, 0.04)
  B.add(g)
  box(g, 0.058, 0.04, 0.046, 0, 0, 0, 'motor', 'liftmotor', { inner: true })
  const mot = addMesh(
    g,
    new THREE.CylinderGeometry(0.018, 0.018, 0.06, 20).rotateZ(Math.PI / 2),
    'motor',
    'liftmotor',
    { inner: true },
  )
  mot.position.set(0.058, 0, 0)
  const drum = addMesh(g, new THREE.CylinderGeometry(0.012, 0.012, 0.03, 20), 'gear', 'liftmotor', {
    inner: true,
  })
  drum.position.set(0, 0, 0.03)
})()
// wheel servos
for (const s of [-1, 1])
  box(B, 0.045, 0.0247, 0.035, 0, s * 0.107, 0.015, 'servo', 'wheelservo', { inner: true })
// boards and power in the chest
box(TS, 0.056, 0.085, 0.02, -0.035, 0.04, 0.08, 'pcb', 'pi', { inner: true })
box(TS, 0.021, 0.051, 0.006, -0.035, -0.06, 0.08, 'pcb', 'pi', { inner: true })
box(TS, 0.04, 0.06, 0.025, -0.035, 0.05, -0.02, 'pcb', 'power', { inner: true })
box(TS, 0.045, 0.045, 0.045, -0.035, -0.055, 0.0, 'motor', 'power', { inner: true })
box(TS, 0.03, 0.06, 0.02, -0.035, 0.0, -0.075, 'pcb', 'power', { inner: true })
const mic = addMesh(TS, new THREE.CylinderGeometry(0.045, 0.045, 0.03, 32), 'dark', 'micspk', {
  inner: true,
})
mic.position.set(0.02, 0, 0.2)
mic.rotation.z = Math.PI / 2
// emergency stop on top of the base (always visible)
;(function () {
  const g = new THREE.Group()
  g.position.set(-0.285, -0.075, 0.124)
  B.add(g)
  const a = addMesh(
    g,
    new THREE.CylinderGeometry(0.014, 0.014, 0.01, 24).rotateX(Math.PI / 2),
    'dark',
    'estop',
  )
  a.position.z = 0.005
  const b = addMesh(
    g,
    new THREE.CylinderGeometry(0.019, 0.017, 0.012, 28).rotateX(Math.PI / 2),
    'red',
    'estop',
  )
  b.position.z = 0.016
})()
// servos at each arm joint: geared pairs where the A3 uses its big 95 kg.cm servo
const SERVO_AT = {
  shoulder_pitch: 2,
  shoulder_roll: 2,
  bicep_yaw: 1,
  elbow_pitch: 2,
  forearm_yaw: 1,
  wrist_pitch: 1,
  wrist_roll: 1,
  gripper: 1,
}
for (const side of ['left', 'right'])
  for (const [jn, n] of Object.entries(SERVO_AT)) {
    const j = joints[`${side}_${jn}_joint`]
    const par = linkObj[j.parent]
    const g = new THREE.Group()
    g.position.set(...j.xyz)
    g.quaternion.copy(rpyQuat(j.rpy))
    par.add(g)
    const ax = new THREE.Vector3(...j.axis)
    const s = 0.75 // drawn a little smaller so they read as inside the covers
    for (let k = 0; k < n; k++) {
      const m = box(g, 0.045 * s, 0.025 * s, 0.035 * s, 0, 0, 0, 'servo', 'servo:' + jn, { inner: true })
      const off = n === 2 ? (k ? 1 : -1) * 0.016 : 0
      const perp = Math.abs(ax.z) > 0.5 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 0, 1)
      m.position.copy(perp.multiplyScalar(off))
    }
    if (n === 2 || jn === 'bicep_yaw') {
      const gear = addMesh(g, new THREE.CylinderGeometry(0.026, 0.026, 0.008, 40), 'gear', 'servo:' + jn, {
        inner: true,
      })
      const q = new THREE.Quaternion().setFromUnitVectors(
        new THREE.Vector3(0, 1, 0),
        ax.clone().normalize(),
      )
      gear.quaternion.copy(q)
    }
  }

/* ---------- part descriptions ---------- */
const ARMTXT = {
  shoulder_pitch: [
    'Shoulder, forward swing',
    'Two STS3215 servos through printed 2:1 gears: 108 kg·cm on paper, where the A3 uses one 95 kg·cm STS3095. Last time this joint had a single small servo; that was too weak.',
    ['servos', 'servos5', 'filblack'],
  ],
  shoulder_roll: [
    'Shoulder, sideways lift',
    'Two STS3215 servos through printed 2:1 gears, 108 kg·cm (A3: one 95 kg·cm STS3095). Turns about 27% slower than the A3.',
    ['servos', 'filblack'],
  ],
  bicep_yaw: [
    'Upper arm twist',
    'One STS3215 through printed 2:1 gears, 54 kg·cm (A3: one 50 kg·cm STS3250).',
    ['servos', 'filblack'],
  ],
  elbow_pitch: [
    'Elbow',
    'Two STS3215 servos through printed 2:1 gears, 108 kg·cm (A3: one 95 kg·cm STS3095).',
    ['servos', 'filblack'],
  ],
  forearm_yaw: ['Forearm twist', 'One STS3215, the same servo the A3 uses here.', ['servos', 'filblack']],
  wrist_pitch: ['Wrist bend', 'One STS3215, same as the A3.', ['servos', 'filblack', 'cams3']],
  wrist_roll: [
    'Wrist roll and camera',
    "One STS3215, same as the A3. The wrist camera sits in the A3's camera spot.",
    ['servos', 'filblack', 'cams3', 'cam4'],
  ],
  gripper: [
    'Gripper',
    'One STS3215 drives the geared fingers, same as the A3. Fingers in black PLA.',
    ['servos', 'filblack'],
  ],
  gripper_idler: [
    'Gripper',
    'One STS3215 drives the geared fingers, same as the A3.',
    ['servos', 'filblack'],
  ],
}
const INFO = {
  baseShell: [
    'Base cover',
    'Printed in grey PLA to the A3\'s shape. It\'s 40 × 25 cm, so it prints in 4–6 pieces on a normal printer. Inside: two flat batteries, the lift motor and the wheel servos (turn on "See inside").',
    ['filgrey', 'plate'],
  ],
  chassis: [
    'Base frame and column cover',
    "Plywood plate and steel angle inside, with a black printed cover over the fixed part of the lift, like the A3's black column.",
    ['plate', 'filblack', 'screws'],
  ],
  wheels: [
    'Drive wheels',
    "6 in rubber cart wheels on printed hubs, each turned by one STS3215 servo. Same 15 cm size as the A3's wheels.",
    ['wheels', 'servos'],
  ],
  casters: [
    'Casters',
    "2 in swivel casters, the same 5 cm size as the A3's. The 4-pack has two spares.",
    ['casters'],
  ],
  lift: [
    'Lift: drawer slides',
    "Two 28 in full-extension slides give 70 cm of travel, the same as the A3. A self-locking worm motor in the base winds a steel cable. When lowered, the slide tops hide in the chest and head; when raised, you see a black column then the steel slides, much like the A3's mast.",
    ['slides', 'liftmotor', 'liftdriver', 'cable', 'bearings', 'filblack'],
  ],
  projector: [
    'Chest projector',
    'Concept optical module. Projector hardware, power and cooling are outside the base estimate.',
    [],
  ],
  torsoTop: ['Upper chest', 'Rounded front shell and a perforated speaker grille.', ['filgrey', 'micspk']],
  torsoLow: [
    'Lower chest and shoulders',
    'Black PLA. Inside: the Raspberry Pi 5, Pico, servo adapters, 5 V supply, diode bridge and the emergency-stop relay.',
    ['filblack', 'pi', 'pico', 'cooler', 'adapters', 'conv5v', 'diode', 'relay', 'hub', 'sd', 'fuses'],
  ],
  neck: ['Neck', 'Black PLA.', ['filblack']],
  head: [
    'Head',
    'Curved pearl shell with an inset smoked visor. The lift slides tuck into a pocket at the rear.',
    ['filgrey', 'filblack'],
  ],
  screen: [
    'Face',
    'A 7 in display sits behind the curved visor. The $30 tablet from last time sold out and was 2 cm too wide for this head.',
    ['screen'],
  ],
  headcam: ['Overhead camera', "720p USB camera in the A3's overhead camera spot.", ['cams3']],
  cams: [
    'Camera',
    "720p USB camera in one of the A3's four camera spots: chest, overhead and both wrists.",
    ['cams3', 'cam4'],
  ],
  lidar: [
    'Lidar',
    "LDROBOT STL-06N, 12 m range at 10 scans a second. Smaller than the A3's lidar, same spot.",
    ['lidar', 'imu'],
  ],
  estop: [
    'Emergency stop',
    'Red latching button; cuts power to the servos, wheels and lift through a 40 A relay.',
    ['estop', 'relay'],
  ],
  bat: [
    'Batteries',
    "Two flat 12 V 20 Ah LiFePO4 packs, 512 Wh together (A3: 432 Wh). They lie flat because the A3's base is only 11 cm tall inside; last time's 50 Ah block was 21 cm tall.",
    ['bat', 'charger', 'fuses'],
  ],
  liftmotor: [
    'Lift motor',
    '5840-555 self-locking worm motor with encoder and a cable drum, beside the rear battery.',
    ['liftmotor', 'liftdriver', 'cable'],
  ],
  wheelservo: ['Wheel servos', 'One STS3215 per wheel.', ['servos']],
  pi: [
    'Computer',
    'Raspberry Pi 5 (1 GB) with cooler, and a Pico for the lift and motion sensor.',
    ['pi', 'cooler', 'pico', 'imu', 'sd', 'hub'],
  ],
  power: [
    'Power and servo boards',
    '5 V supply, diode bridge for the servo voltage, servo bus adapters and the lift motor driver.',
    ['conv5v', 'diode', 'adapters', 'liftdriver', 'relay'],
  ],
  micspk: [
    'Microphone and speaker',
    'USB conference microphone with speaker, behind the upper chest.',
    ['micspk'],
  ],
}
function infoFor(part) {
  if (part.startsWith('arm:')) return ARMTXT[part.slice(4)] || ['Arm', 'Black PLA.', ['filblack', 'servos']]
  if (part.startsWith('servo:')) {
    const a = ARMTXT[part.slice(6)]
    return a ? [a[0] + ' servos', a[1], a[2]] : ['Servo', '', ['servos']]
  }
  return INFO[part] || ['Part', '', []]
}
const rowKeysFor = (p) => infoFor(p)[2]

/* ---------- selection ---------- */
let selected = null
function highlight(pred) {
  for (const m of allMeshes) {
    if (m.userData.matKey === '_face') continue
    const on = pred && pred(m)
    m.material.emissive && m.material.emissive.setHex(on ? 0xd9480f : 0x000000)
    if (m.material.emissiveIntensity !== undefined) m.material.emissiveIntensity = on ? 0.55 : 0
  }
}
function select(part, fromRow) {
  selected = part
  highlight(
    part ? (m) => m.userData.part === part || (part.startsWith('arm:') && m.userData.part === part) : null,
  )
  document.querySelectorAll('tr.row').forEach((tr) => tr.classList.remove('hl'))
  if (!part) {
    $('#sel').innerHTML =
      '<h3>Click a part</h3><p style="color:var(--mut)">Or click a row in the parts list below.</p>'
    return
  }
  const [t, txt, keys] = infoFor(part)
  const rel = keys.map((k) => rowsByKey[k]).filter(Boolean)
  rel.forEach((r) => document.querySelector(`tr.row[data-key="${r.key}"]`)?.classList.add('hl'))
  $('#sel').innerHTML =
    `<h2>Selected</h2><h3>${t}</h3><p>${txt}</p>${rel.length ? `<div class="rel">${rel.map((r) => `<div><span>${r.item} <span class="tag">${fmt$2(r.total)}</span></span><span>${r.e === r.l ? fd(r.e) : fd(r.e) + '–' + fd(r.l)}</span></div>`).join('')}</div>` : ''}`
}
const ROWPART = {
  servos: 'arm:shoulder_pitch',
  servos5: 'arm:shoulder_pitch',
  adapters: 'power',
  slides: 'lift',
  liftmotor: 'liftmotor',
  liftdriver: 'power',
  cable: 'lift',
  screen: 'screen',
  micspk: 'micspk',
  pi: 'pi',
  pico: 'pi',
  cooler: 'pi',
  sd: 'pi',
  lidar: 'lidar',
  imu: 'pi',
  cams3: 'cams',
  cam4: 'cams',
  bat: 'bat',
  charger: 'bat',
  diode: 'power',
  conv5v: 'power',
  estop: 'estop',
  relay: 'estop',
  hub: 'pi',
  wheels: 'wheels',
  casters: 'casters',
  filblack: 'torsoLow',
  filgrey: 'baseShell',
  bearings: 'lift',
  screws: 'chassis',
  servocables: 'arm:elbow_pitch',
  plate: 'chassis',
  fuses: 'bat',
}
const INNER_PARTS = new Set(['bat', 'liftmotor', 'wheelservo', 'pi', 'power', 'micspk'])
document.querySelectorAll('tr.row').forEach((tr) =>
  tr.addEventListener('click', (event) => {
    if (event.target.closest('a')) return
    const k = tr.dataset.key
    let p = ROWPART[k]
    if (k === 'servos' || k === 'servos5') {
      setXray(true)
      selectServos()
      viewer.scrollIntoView({ behavior: 'smooth', block: 'center' })
      markRow(k)
      return
    }
    if (INNER_PARTS.has(p)) setXray(true)
    select(p, true)
    markRow(k)
    viewer.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }),
)
function markRow(k) {
  document.querySelector(`tr.row[data-key="${k}"]`)?.classList.add('hl')
}
function selectServos() {
  selected = 'servos'
  highlight((m) => m.userData.part.startsWith('servo:') || m.userData.part === 'wheelservo')
  document.querySelectorAll('tr.row').forEach((tr) => tr.classList.remove('hl'))
  $('#sel').innerHTML =
    `<h2>Selected</h2><h3>Servos: 24 of one model</h3><p>All Feetech STS3215. Per arm: two each at the shoulder's forward swing, shoulder's sideways lift and elbow, each pair through printed 2:1 gears (orange); one geared at the upper-arm twist; one each at the forearm, wrist bend, wrist roll and gripper. Plus one per wheel. The A3 uses three servo models; we use one cheap one and gear it up.</p>`
}

/* ---------- see inside ---------- */
let xray = false
function setXray(on) {
  xray = on
  $('#xray').classList.toggle('on', on)
  $('#xray').textContent = on ? 'Hide inside' : 'See inside'
  for (const m of allMeshes) {
    if (m.userData.inner) {
      m.visible = on
      continue
    }
    if (m.userData.matKey === '_face') continue
    const mat = m.material
    if (on) {
      mat.transparent = true
      mat.opacity = m.userData.shell ? 0.13 : 0.32
      mat.depthWrite = false
    } else {
      mat.transparent = false
      mat.opacity = 1
      mat.depthWrite = true
    }
    mat.needsUpdate = true
  }
}
$('#xray').onclick = () => setXray(!xray)

/* ---------- poses ---------- */
const POSES = {
  'Arms down': {
    l: { shoulder_roll: 1.45, shoulder_pitch: 0.2, elbow_pitch: 1.35, wrist_pitch: 0.2 },
    lift: 0,
  },
  'T-pose': { l: {}, lift: 0 },
  'Table: grab a mug': {
    l: { shoulder_roll: 1.45, shoulder_pitch: 1.0, elbow_pitch: 0.55, wrist_pitch: 0.3, gripper: 0.6 },
    lift: 300,
  },
  'Floor pickup': {
    l: { shoulder_roll: 1.45, shoulder_pitch: 0.45, elbow_pitch: 0.15, wrist_pitch: 0.9, gripper: 0.6 },
    lift: 0,
  },
  'High shelf': {
    l: { shoulder_roll: 1.45, shoulder_pitch: 2.25, elbow_pitch: 0.15, wrist_pitch: -0.25, gripper: 0.6 },
    lift: 700,
  },
  Wave: {
    l: { shoulder_roll: 1.45, shoulder_pitch: 0.2, elbow_pitch: 1.35, wrist_pitch: 0.2 },
    r: { shoulder_roll: -0.35, shoulder_pitch: 0, elbow_pitch: -1.3, wrist_pitch: 0 },
    lift: 200,
  },
}
// right side mirrors the left; signs found by trying them on the model
const MIRROR = {
  shoulder_pitch: 1,
  shoulder_roll: -1,
  bicep_yaw: -1,
  elbow_pitch: 1,
  forearm_yaw: -1,
  wrist_pitch: 1,
  wrist_roll: -1,
  gripper: 1,
}
let anim = null
function setPose(name) {
  const p = POSES[name]
  const target = {}
  for (const jn of Object.keys(joints))
    if (joints[jn].type !== 'fixed' && !joints[jn].mimic && !/wheel|lift/.test(jn)) target[jn] = 0
  for (const [k, v] of Object.entries(p.l || {})) {
    target['left_' + k + '_joint'] = v
    target['right_' + k + '_joint'] = v * (MIRROR[k] ?? 1)
  }
  for (const [k, v] of Object.entries(p.r || {})) target['right_' + k + '_joint'] = v
  target.lift_extension_joint = (p.lift || 0) / 1000
  const from = { ...jstate }
  const t0 = performance.now()
  anim = (t) => {
    const u = Math.min(1, (t - t0) / 900),
      e = u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2
    for (const k in target) jstate[k] = from[k] + (target[k] - from[k]) * e
    $('#lift').value = Math.round(jstate.lift_extension_joint * 1000)
    liftLabel()
    if (u >= 1) anim = null
  }
  document
    .querySelectorAll('#poses button')
    .forEach((b) => b.classList.toggle('on', b.textContent === name))
}
$('#poses').innerHTML = Object.keys(POSES)
  .map((n) => `<button>${n}</button>`)
  .join('')
document.querySelectorAll('#poses button').forEach((b) => (b.onclick = () => setPose(b.textContent)))
function liftLabel() {
  const mm = +$('#lift').value
  const sh = Math.round((0.0762 + 0.35272764 + 0.09118 + mm / 1000) * 100)
  $('#liftOut').textContent = `${mm} mm · shoulders ${sh} cm`
}
$('#lift').oninput = () => {
  jstate.lift_extension_joint = $('#lift').value / 1000
  anim = null
  liftLabel()
}

/* ---------- person for scale ---------- */
const person = new THREE.Group()
person.visible = false
scene.add(person)
;(function () {
  const m = new THREE.MeshStandardMaterial({
    color: 0xa9a49a,
    roughness: 0.8,
    transparent: true,
    opacity: 0.55,
  })
  const add = (g, x, y, z) => {
    const o = new THREE.Mesh(g, m)
    o.position.set(x, y, z)
    person.add(o)
  }
  add(new THREE.CapsuleGeometry(0.06, 0.74, 6, 12), -0.09, 0.43, 0)
  add(new THREE.CapsuleGeometry(0.06, 0.74, 6, 12), 0.09, 0.43, 0)
  add(new THREE.CapsuleGeometry(0.17, 0.38, 6, 16), 0, 1.13, 0)
  add(new THREE.SphereGeometry(0.11, 20, 16), 0, 1.59, 0)
  add(new THREE.CapsuleGeometry(0.045, 0.58, 6, 12), -0.25, 1.08, 0)
  add(new THREE.CapsuleGeometry(0.045, 0.58, 6, 12), 0.25, 1.08, 0)
  person.position.set(0.15, 0, -0.75)
})()
$('#person').onclick = () => {
  person.visible = !person.visible
  $('#person').classList.toggle('on', person.visible)
}

/* ---------- camera controls (orbit, zoom, pan) ---------- */
const tgt = new THREE.Vector3(0.02, embedded ? 0.32 : 0.42, 0.0)
let yaw = 1.0,
  pitch = 0.16,
  dist = embedded ? 1.86 : 2.15
function placeCam() {
  camera.position.set(
    tgt.x + dist * Math.cos(pitch) * Math.sin(yaw),
    tgt.y + dist * Math.sin(pitch),
    tgt.z + dist * Math.cos(pitch) * Math.cos(yaw),
  )
  camera.lookAt(tgt)
}
// the robot faces +x in URDF, which is +x in three as well; front view looks from +x
const VIEWS = {
  front: [Math.PI / 2, 0.08],
  side: [0, 0.08],
  back: [-Math.PI / 2, 0.08],
  three: [0.95, 0.2],
}
document.querySelectorAll('[data-view]').forEach(
  (b) =>
    (b.onclick = () => {
      document.querySelectorAll('[data-view]').forEach((btn) => btn.classList.toggle('on', b === btn))
      const v = VIEWS[b.dataset.view]
      camTween(v[0], v[1])
    }),
)
let ctw = null
function camTween(y, p) {
  const y0 = yaw,
    p0 = pitch,
    t0 = performance.now()
  let dy = ((((y - y0 + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) - Math.PI
  ctw = (t) => {
    const u = Math.min(1, (t - t0) / 700),
      e = 1 - Math.pow(1 - u, 3)
    yaw = y0 + dy * e
    pitch = p0 + (p - p0) * e
    if (u >= 1) ctw = null
  }
}
const cvs = renderer.domElement
let drag = null,
  moved = 0
cvs.addEventListener('contextmenu', (e) => e.preventDefault())
cvs.addEventListener('pointerdown', (e) => {
  drag = { x: e.clientX, y: e.clientY, b: e.button, shift: e.shiftKey }
  moved = 0
  cvs.setPointerCapture(e.pointerId)
})
cvs.addEventListener('pointermove', (e) => {
  if (!drag) return
  const dx = e.clientX - drag.x,
    dy = e.clientY - drag.y
  moved += Math.abs(dx) + Math.abs(dy)
  drag.x = e.clientX
  drag.y = e.clientY
  if (drag.b === 2 || drag.shift) {
    const r = new THREE.Vector3().subVectors(camera.position, tgt).normalize()
    const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), r).normalize()
    const up = new THREE.Vector3().crossVectors(r, right)
    tgt.addScaledVector(right, -dx * dist * 0.0011).addScaledVector(up, dy * dist * 0.0011)
  } else {
    yaw -= dx * 0.008
    pitch = Math.max(-0.2, Math.min(1.45, pitch + dy * 0.006))
  }
})
cvs.addEventListener('pointerup', (e) => {
  if (drag && moved < 5) pick(e)
  drag = null
})
cvs.addEventListener('pointercancel', () => {
  drag = null
})
cvs.addEventListener(
  'wheel',
  (e) => {
    if (embedded && !e.ctrlKey) return
    e.preventDefault()
    dist = Math.max(0.6, Math.min(6, dist * Math.exp(e.deltaY * 0.0012)))
  },
  { passive: false },
)
let pinch = null
cvs.addEventListener(
  'touchstart',
  (e) => {
    if (e.touches.length === 2) {
      drag = null
      pinch = Math.hypot(
        e.touches[0].clientX - e.touches[1].clientX,
        e.touches[0].clientY - e.touches[1].clientY,
      )
    }
  },
  { passive: true },
)
cvs.addEventListener(
  'touchmove',
  (e) => {
    if (e.touches.length === 2 && pinch) {
      const d = Math.hypot(
        e.touches[0].clientX - e.touches[1].clientX,
        e.touches[0].clientY - e.touches[1].clientY,
      )
      dist = Math.max(0.6, Math.min(6, (dist * pinch) / d))
      pinch = d
    }
  },
  { passive: true },
)
const ray = new THREE.Raycaster()
function pick(e) {
  const r = cvs.getBoundingClientRect()
  ray.setFromCamera(
    new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, (-(e.clientY - r.top) / r.height) * 2 + 1),
    camera,
  )
  const cand = allMeshes.filter(
    (m) =>
      m.visible && (!xray || m.userData.inner || m.userData.part === 'lift' || m.userData.part === 'estop'),
  )
  const hit = ray.intersectObjects(xray ? cand : allMeshes.filter((m) => m.visible), false)[0]
  if (!hit) {
    select(null)
    return
  }
  const p = hit.object.userData.part
  if (p.startsWith('servo:') || p === 'wheelservo') {
    select(p)
    return
  }
  select(p)
}

function resize() {
  const w = viewer.clientWidth,
    h = viewer.clientHeight
  renderer.setSize(w, h, false)
  camera.aspect = w / h
  camera.updateProjectionMatrix()
}
addEventListener('resize', resize)
resize()
setPose('Arms down')
if (embedded && anim) anim(performance.now() + 1500)
$('#loading').remove()
let visible = true,
  dirty = true
new IntersectionObserver(([entry]) => {
  visible = entry.isIntersecting
  dirty = true
}).observe(viewer)
for (const type of ['pointermove', 'click', 'wheel', 'input', 'resize', 'touchmove', 'pointerup'])
  window.addEventListener(
    type,
    () => {
      dirty = true
    },
    { capture: true, passive: true },
  )
function loop(t) {
  if (visible && (!embedded || dirty || anim || ctw)) {
    if (anim) anim(t)
    if (ctw) ctw(t)
    applyJoints()
    placeCam()
    renderer.render(scene, camera)
    dirty = false
  }
  requestAnimationFrame(loop)
}
requestAnimationFrame(loop)
