import {
  BufferAttribute, BufferGeometry, CanvasTexture, CatmullRomCurve3, DataTexture, DataUtils, HalfFloatType, InstancedBufferAttribute, InstancedBufferGeometry, LinearFilter,
  LinearMipmapLinearFilter, Matrix4, Mesh, PerspectiveCamera, PlaneGeometry, RedFormat, RepeatWrapping, Scene, ShaderMaterial, TextureLoader, Vector3, WebGLRenderer,
} from 'three'
import { view } from './view'
import { landFrag, landVert, nameFrag, nameVert, skyFrag, skyVert, treeFrag, treeVert } from './shaders'

const SIZE = 9000, N = 512
const A = new Vector3(.822, 0, .569), P = new Vector3(.569, 0, -.822) // from Kablar to Ovcar, and along the river
/** Metres towards Ovcar, metres along the river, altitude. */
const at = (a: number, p: number, y: number) => new Vector3().addScaledVector(A, a).addScaledVector(P, p).setY(y)

const eye = new CatmullRomCurve3([at(-1240, 60, 705), at(-760, 60, 640), at(-60, 75, 560), at(420, 160, 900), at(300, 120, 2500), at(-900, -200, 5200)], false, 'centripetal')
const aim = new CatmullRomCurve3([at(900, 40, 560), at(900, 60, 530), at(1500, 260, 470), at(1700, 500, 420), at(700, 200, 300), at(0, 0, 280)], false, 'centripetal')

async function heights() {
  const res = await fetch('/scene/terrain.bin')
  const raw = new Uint8Array(await new Response(res.body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer())
  const h = new Float32Array(N * N)
  for (let j = 0, i = 0; j < N; j++) for (let k = 0; k < N; k++, i++) {
    const d = ((raw[i] | raw[i + N * N] << 8) << 16) >> 16
    h[i] = (k ? h[i - 1] : j ? h[i - N] : 0) + d / 2
  }
  return h
}

export async function createScene(canvas: HTMLCanvasElement) {
  const small = matchMedia('(max-width: 800px)').matches
  // three always asks for a see-through canvas; an opaque one keeps the page from showing through soft tree edges
  const context = canvas.getContext('webgl2', { alpha: false, antialias: true, powerPreference: 'high-performance' }) ?? undefined
  const renderer = new WebGLRenderer({ canvas, context })
  const scene = new Scene(), camera = new PerspectiveCamera(38, 1, 4, 16000)
  const load = (f: string) => new TextureLoader().loadAsync(`/scene/${f}`)
  const [h, light, tree] = await Promise.all([heights(), load(small ? 'light-1k.avif' : 'light.avif'), load('trees.webp'), document.fonts.load('900 100px "Sofia Sans Extra Condensed Variable"', 'MARKOĆ')])

  light.flipY = false; light.anisotropy = 8; light.minFilter = LinearMipmapLinearFilter
  const heightMap = new DataTexture(Uint16Array.from(h, v => DataUtils.toHalfFloat(v / 1000)), N, N, RedFormat, HalfFloatType)
  heightMap.minFilter = heightMap.magFilter = LinearFilter; heightMap.needsUpdate = true

  const noise = new DataTexture(Uint8Array.from({ length: 65536 }, () => Math.random() * 256), 256, 256, RedFormat)
  noise.wrapS = noise.wrapT = RepeatWrapping; noise.minFilter = noise.magFilter = LinearFilter; noise.needsUpdate = true

  const air = { uNoise: { value: noise }, uSunDir: { value: new Vector3() }, uSun: { value: 0 }, uMap: { value: 0 }, uPaper: { value: 0 }, uTime: { value: 0 } }
  const land = { ...air, uLight: { value: light }, uHeight: { value: heightMap } }
  const heaven = { ...air, uUnproject: { value: new Matrix4() }, uCam: { value: camera.position } }
  const skyMesh = new Mesh(new PlaneGeometry(2, 2), new ShaderMaterial({ uniforms: heaven, vertexShader: skyVert, fragmentShader: skyFrag, depthWrite: false }))
  skyMesh.frustumCulled = false; skyMesh.renderOrder = 1 // last, so it is only painted where no mountain stands
  scene.add(skyMesh, new Mesh(terrain(h, small), new ShaderMaterial({ uniforms: land, vertexShader: landVert, fragmentShader: landFrag })))

  const trees = new Mesh(forest(small ? 24 : 13), new ShaderMaterial({ uniforms: { ...land, uTree: { value: tree } }, vertexShader: treeVert, fragmentShader: treeFrag, alphaToCoverage: true }))
  trees.frustumCulled = false; scene.add(trees)

  // Two kilometre-wide signs stand in the gorge: the name at the start, an invitation at the end.
  const signs = [sign('.hero', 'MARKO', 'SPASOJEVIĆ', .84, .9, 40), sign('.finale', 'LET’S', 'TALK', .62, .5, 200)]
  function sign(stage: string, first: string, last: string, width: number, tallWidth: number, along: number) {
    const uText = { value: null as CanvasTexture | null }, uRise = { value: 0 }
    const mesh = new Mesh(new PlaneGeometry(1, 1), new ShaderMaterial({ uniforms: { ...air, uText, uRise }, vertexShader: nameVert, fragmentShader: nameFrag, transparent: true, depthWrite: false }))
    scene.add(mesh)
    return { mesh, uRise, draw(tall: boolean) {
      const c = document.createElement('canvas'), g = c.getContext('2d')!, font = (px: number) => `900 ${px}px "Sofia Sans Extra Condensed Variable"`
      g.font = font(100)
      const [a, b] = [first, last].map(s => g.measureText(s).width / 100), gap = .74, em = (tall ? Math.max(a, b) : a + gap + b) + .04, base = 1.0, lead = .78
      const px = Math.floor(Math.min(small ? 2048 : 4096, renderer.capabilities.maxTextureSize) / em)
      c.width = em * px; c.height = (base + (tall ? lead : 0) + .22) * px
      g.font = font(px); g.fillStyle = '#fff'
      g.fillText(first, .02 * px, base * px); g.fillText(last, (tall ? .02 : a + gap + .02) * px, (base + (tall ? lead : 0)) * px)
      uText.value?.dispose(); uText.value = new CanvasTexture(c); uText.value.anisotropy = 8
      const wide = 2 * 1470 * Math.tan(camera.fov * Math.PI / 360) * camera.aspect * (tall ? tallWidth : width), high = wide * c.height / c.width // seen from 1470 m away
      // stacked lines grow upwards from a fixed baseline, so the hiker's head never reaches the first one
      const spot = at(230, tall ? 40 : along, tall ? 640 - .22 * wide / em + high / 2 : 610)
      mesh.scale.set(wide, high, 1); mesh.position.copy(spot); mesh.lookAt(at(-1240, 60, spot.y)); mesh.updateMatrixWorld()
      // where the gap between the words lands on screen, so the page can stand the hiker in it
      rest(); const x = mesh.localToWorld(new Vector3((a + gap / 2 + .02) / em - .5, 0, 0)).project(camera).x
      document.querySelector<HTMLElement>(stage)?.style.setProperty('--gap', tall ? '50%' : `${(x + 1) * 50}%`)
    } }
  }

  const look = new Vector3(), low = new Vector3(), pan = new Vector3(), ease = { mx: 0, my: 0 }
  const place = () => { camera.up.set(0, 1, 0); camera.lookAt(look); camera.rotateZ(view.turn * view.map); camera.updateMatrixWorld() }
  function rest() { eye.getPoint(0, camera.position); aim.getPoint(0, look); camera.up.set(0, 1, 0); camera.lookAt(look); camera.updateMatrixWorld() }

  const SOFT = .8, sharp = () => Math.min(devicePixelRatio, small ? 1.5 : 1.75, Math.sqrt(4.2e6 / (innerWidth * innerHeight))) // never more than about 1440p
  let dirty = true, on = true, ratio = sharp(), last = 0, drawn = 0
  const invalidate = () => { dirty = true }
  let size = ''
  function resize() {
    const w = innerWidth, h_ = canvas.clientHeight || innerHeight, tall = matchMedia('(max-aspect-ratio: 9/10)').matches
    if (size === (size = `${w} ${h_}`)) return // phones fire this whenever the address bar moves
    ratio = Math.min(ratio, sharp()); renderer.setPixelRatio(ratio); renderer.setSize(w, h_, false)
    camera.aspect = w / h_; camera.fov = tall ? 50 : 38; camera.updateProjectionMatrix()
    signs.forEach(s => s.draw(tall)); invalidate()
  }

  function render(time: number) {
    const { fly, land: down, map } = view
    air.uTime.value = time; air.uSun.value = view.sun; air.uMap.value = map; air.uPaper.value = view.paper
    signs.forEach(s => { s.uRise.value = 670 - 640 * view.rise })
    signs[0].mesh.visible = !down && map < .5; signs[1].mesh.visible = down > .4 && map < .5; trees.visible = map < 1
    const up = (-1 + 14 * view.sun) * Math.PI / 180
    air.uSunDir.value.copy(A).multiplyScalar(Math.cos(up)).setY(Math.sin(up))
    ease.mx += (view.mx - ease.mx) * .06; ease.my += (view.my - ease.my) * .06
    eye.getPoint(down ? 1 : fly, camera.position); aim.getPoint(down ? 1 : fly, look)
    if (down) { camera.position.lerp(eye.getPoint(0, low), down); look.lerp(aim.getPoint(0, low), down) }
    pan.set(0, 0, 0).addScaledVector(P, view.along).addScaledVector(A, view.across).multiplyScalar(map); camera.position.add(pan); look.add(pan)
    const sway = 26 + 64 * map
    camera.position.addScaledVector(P, -ease.mx * sway).y += -ease.my * sway * .5
    place()
    heaven.uUnproject.value.copy(camera.matrixWorld).multiply(camera.projectionMatrixInverse)
    renderer.render(scene, camera)
  }

  // A smaller picture helps a slow GPU. When frames are late for another reason (battery saver, a throttled tab) it does not,
  // so it is tried, timed against the sharp one, and dropped again if it made no difference.
  let trial = 0, frames = 0, sum = 0, first = 0, best = 0
  function pace(gap: number) {
    if (trial > 2 || gap > 200 || view.rise < 1) return
    sum += gap; if (++frames < 45) return
    const mean = sum / frames; frames = sum = 0
    if (!trial) { if (mean < 21 || ratio <= SOFT) return; first = mean; ratio = SOFT; trial = 1 }
    else if (trial === 1) { const helped = mean < first * .85; best = mean; ratio = helped ? (sharp() + SOFT) / 2 : sharp(); trial = helped ? 2 : 3 }
    else { if (mean > best * 1.15) ratio = SOFT; trial = 3 }
    renderer.setPixelRatio(ratio); dirty = true
  }

  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches // then the mist and the stars hold still too
  const swaying = () => !calm && Math.abs(view.mx - ease.mx) + Math.abs(view.my - ease.my) > .002
  addEventListener('resize', resize); resize()
  await renderer.compileAsync(scene, camera); render(0) // shaders and textures reach the GPU while the signature is still being drawn
  renderer.setAnimationLoop(ms => {
    const gap = ms - last; last = ms
    // the mist drifts so slowly that 30 frames a second are enough while nobody scrolls
    if (!on || !(dirty || swaying() || !calm && view.map < 1 && ms - drawn > 30)) return
    pace(gap); dirty = false; drawn = ms; render(ms / 1000)
  })
  document.addEventListener('visibilitychange', () => { on = !document.hidden; invalidate() })
  return { invalidate, render, renderer }
}

/** A grid that is fine over the gorge and three times coarser towards the edges, where nothing comes close to the camera. */
function terrain(h: Float32Array, small: boolean) {
  const step = small ? 2 : 1, line = [0]
  while (line.at(-1)! < N - 1) { const i = line.at(-1)!; line.push(Math.min(N - 1, i + (i > N * .27 && i < N * .76 ? step : step * 3))) }
  const n = line.length, pos = new Float32Array(n * n * 3), uv = new Float32Array(n * n * 2), index = new Uint32Array((n - 1) ** 2 * 6)
  for (let j = 0, i = 0, q = 0; j < n; j++) for (let k = 0; k < n; k++, i++) {
    const u = line[k] / (N - 1), v = line[j] / (N - 1)
    pos.set([(u - .5) * SIZE, h[line[j] * N + line[k]], (v - .5) * SIZE], i * 3); uv.set([u, v], i * 2)
    if (j < n - 1 && k < n - 1) { index.set([i, i + n, i + 1, i + 1, i + n, i + n + 1], q); q += 6 }
  }
  const g = new BufferGeometry()
  g.setAttribute('position', new BufferAttribute(pos, 3)); g.setAttribute('uv', new BufferAttribute(uv, 2)); g.setIndex(new BufferAttribute(index, 1))
  return g
}

/** One tree every `gap` metres (jittered) around the gorge; the shader removes those on rock, meadow and water. */
function forest(gap: number) {
  const g = new InstancedBufferGeometry(), list: number[] = []
  let s = 1; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647
  for (let a = -1500; a < 2300; a += gap) for (let p = -1900; p < 1900; p += gap) {
    const q = at(a + rnd() * gap, p + rnd() * gap, 0); list.push(q.x, q.z, 13 + 12 * rnd() * rnd(), rnd())
  }
  const quad = new PlaneGeometry(1, 1).translate(0, .5, 0)
  g.setIndex(quad.getIndex()); g.setAttribute('position', quad.getAttribute('position')); g.setAttribute('aTree', new InstancedBufferAttribute(new Float32Array(list), 4))
  return g
}
