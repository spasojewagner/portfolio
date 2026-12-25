import '@fontsource-variable/sofia-sans'
import '@fontsource-variable/sofia-sans-extra-condensed'
import './style.css'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import Lenis from 'lenis'
import { view } from './view'

gsap.registerPlugin(ScrollTrigger)
const root = document.documentElement
const $ = <T extends Element = HTMLElement>(s: string) => document.querySelector<T>(s)!
const each = <T extends Element = HTMLElement>(s: string, f: (el: T, i: number) => void) => document.querySelectorAll<T>(s).forEach(f)
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
const clamp = gsap.utils.clamp(0, 1)
const ramp = (a: number, b: number, v: number) => clamp((v - a) / (b - a))
const smooth = gsap.parseEase('sine.inOut')

// ---- the landscape behind the page is a pure function of how far each section has scrolled
const at = { hero: 0, about: 0, gate: 0, work: 0, end: 0 }
let invalidate = () => {}
function compose() {
  const { hero, about, gate, work, end } = at
  view.fly = smooth(hero)
  view.land = smooth(ramp(.02, .78, end))
  view.map = end ? 1 - ramp(.06, .72, end) : ramp(.5, .97, hero)
  view.sun = end ? 1 : .05 + .8 * hero
  const day = gate > .5 // the letter covers the whole screen here, so nobody sees the switch
  view.paper = day ? 1 : 0
  view.turn = -.25 * about + .5 * work
  view.along = -500 * about + 2300 * work
  view.across = 260 * about - 500 * work
  root.classList.toggle('day', day); root.classList.toggle('closing', end > .8)
  invalidate()
}
const follow = (trigger: string, key: keyof typeof at, start = 'top top', end = 'bottom bottom', endTrigger = trigger) =>
  ScrollTrigger.create({ trigger, start, end, endTrigger, onUpdate: s => { at[key] = s.progress; compose() }, onRefresh: s => { at[key] = s.progress; compose() } })

const canvas = $<HTMLCanvasElement>('#land')
// Opaque, unlike the canvas three would ask for, so the page does not show through soft tree edges.
// Without a graphics card the scene would crawl, so the still pictures stay instead; ?software runs it anyway, for npm run check.
const gl = canvas.getContext('webgl2', { alpha: false, antialias: true, powerPreference: 'high-performance' })
function drawnByProcessor(g: WebGL2RenderingContext) {
  const name = g.getParameter(g.RENDERER), more = name === 'WebKit WebGL' && g.getExtension('WEBGL_debug_renderer_info') // Chrome hides the name here, Firefox gives it right away
  return /swiftshader|llvmpipe|basic render/i.test(more ? g.getParameter(more.UNMASKED_RENDERER_WEBGL) : name)
}
const flat = () => { root.classList.remove('gl'); root.classList.add('flat'); ScrollTrigger.refresh() }
async function start() {
  if (!gl || drawnByProcessor(gl) && !location.search.includes('software')) return flat()
  const light = matchMedia('(max-width: 800px)').matches ? 'light-1k.avif' : 'light.avif' // fetched while the scene's code is still on its way
  for (const [as, file] of [['fetch', 'terrain.bin'], ['image', light]]) document.head.append(Object.assign(document.createElement('link'), { rel: 'preload', as, href: `/scene/${file}`, crossOrigin: 'anonymous' }))
  try { invalidate = (await (await import('./scene')).createScene(canvas, gl)).invalidate; root.classList.add('gl') } catch (e) { console.warn('Keeping the still pictures.', e); flat() }
}
const ready = start()
canvas.addEventListener('webglcontextlost', flat)

// ---- arrival: the signature finishes, a hole opens in the dark, the name rises out of the mist
if (still) { view.rise = 1; ready.then(() => invalidate()) } else {
  const after = (ms: number) => new Promise(done => setTimeout(done, ms))
  // on a slow line the hole opens onto the still picture, and the scene takes over when it arrives
  Promise.all([Promise.race([ready, after(4000)]), after(1500)]).then(() => gsap.timeline()
    .to('.intro path', { opacity: 0, duration: .35 })
    .to('.intro', { '--hole': `${Math.hypot(innerWidth, innerHeight) * .62}px`, duration: 1.25, ease: 'power3.inOut' }, .1)
    .set('.intro', { display: 'none' })
    .to(view, { rise: 1, duration: 2.4, ease: 'power2.out' }, .55)
    .from('.hero .hiker', { opacity: 0, duration: .9 }, .5)
    .from('.bough', { opacity: 0, scale: 1.12, duration: 1.6, ease: 'power2.out' }, .5)
    .from('.hero .lede > *', { opacity: 0, y: 26, duration: .9, stagger: .09, ease: 'power3.out' }, 1.35))
}

// ---- the sheep keeps to the active section
const links = [...document.querySelectorAll<HTMLAnchorElement>('.nav a')], sheep = $('.sheep'), mark = $('.mark')
function hop(a: HTMLElement, quick = still) {
  const x = a.offsetLeft + a.offsetWidth / 2, lean = 14 * Math.sign(x - Number(gsap.getProperty(sheep, 'x')))
  if (quick) { gsap.set(mark, { x: a.offsetLeft, width: a.offsetWidth }); gsap.set(sheep, { x }); return }
  gsap.killTweensOf([mark, sheep])
  gsap.timeline()
    .to(mark, { x: a.offsetLeft, width: a.offsetWidth, duration: .5, ease: 'power3.inOut' }, 0)
    .to(sheep, { scaleY: .74, scaleX: 1.16, duration: .1 }, 0)
    .to(sheep, { x, duration: .46, ease: 'sine.inOut' }, .1)
    .to(sheep, { y: -32, rotation: lean, scaleY: 1.1, scaleX: .94, duration: .23, ease: 'power2.out' }, .1)
    .to(sheep, { y: 0, rotation: 0, duration: .23, ease: 'power2.in' }, .33)
    .to(sheep, { scaleY: .8, scaleX: 1.12, duration: .07 }, .56)
    .to(sheep, { scaleY: 1, scaleX: 1, duration: .4, ease: 'elastic.out(1, .45)' }, .63)
}
const current = () => links.find(l => l.hasAttribute('aria-current'))!
function activate(i: number) {
  if (links[i] === current()) return
  links.forEach((l, k) => k === i ? l.setAttribute('aria-current', 'true') : l.removeAttribute('aria-current')); hop(links[i])
}
document.fonts.ready.then(() => hop(current(), true)); addEventListener('resize', () => hop(current(), true))
sheep.addEventListener('click', () => hop(current()))

// ---- folders behave as tabs
const tabs = [...document.querySelectorAll<HTMLButtonElement>('.folder')]
function open(tab: HTMLButtonElement) {
  tabs.forEach(t => { const on = t === tab; t.setAttribute('aria-selected', String(on)); t.tabIndex = on ? 0 : -1; $(`#${t.getAttribute('aria-controls')}`).hidden = !on })
  ScrollTrigger.refresh()
}
tabs.forEach((t, i) => {
  t.addEventListener('click', () => open(t))
  t.addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; open(n); n.focus() } })
})
tabs.forEach(t => { $(`#${t.getAttribute('aria-controls')}`).hidden = t.ariaSelected !== 'true' })

$('#copy').addEventListener('click', async e => {
  const b = e.currentTarget as HTMLButtonElement, email = 'markospasojevic758@gmail.com'
  try { await navigator.clipboard.writeText(email); b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy email' }, 1800) } catch { location.href = `mailto:${email}` }
})

// ---- scroll
for (const [i, trigger] of ['.hero', '.about', '.gate', '.finale'].entries()) if (i) ScrollTrigger.create({ trigger, start: 'top 50%', onEnter: () => activate(i), onLeaveBack: () => activate(i - 1) })

// the climb: he walks the ridge, the path behind him lights up and the dawn follows him to the summit
const ridge = $('.walked').getAttribute('d')!.match(/[\d.]+ [\d.]+/g)!.map(p => p.split(' ').map(Number)), climb = $('.climb'), climber = $('.climber'), frames = $('.climber img')
const show = (frame: number) => { frames.style.transform = `translateX(${-frame / 17 * 100}%)` } // sixteen phases of a step, then the pose in which he stands
const rest = gsap.delayedCall(.2, () => show(16))
let was = 0
function walk(p: number) { // returns how far along the page he is, 0 to 1
  const i = p * (ridge.length - 1), k = Math.min(ridge.length - 2, Math.floor(i)), [x, y] = gsap.utils.interpolate(ridge[k], ridge[k + 1], i - k)
  const { width, height } = $('.climb svg').getBoundingClientRect(), left = x / 1000 * width
  climber.style.transform = `translate(${left}px, ${y / 300 * height}px) scaleX(${p < was ? -1 : 1})`
  if (p !== was) { show(Math.floor(left / (climber.offsetWidth * .831) * 16) % 16); rest.restart(true); was = p } // one whole step is .831 of his picture wide, so his feet stay where he puts them
  $('.walked').style.clipPath = `inset(-20px ${100 - p * 100}% -20px -20px)`; climb.style.setProperty('--dawn', `${p * 118 - 9}%`)
  climb.style.setProperty('--stretch', String(height * 1.6 / $('.massif').offsetHeight)) // the painted ridge has to lie under the path whatever the shape of the screen
  return x / 1000
}

if (still) { // no flight and no pinning: the backdrop changes while it is out of sight
  const cut = (trigger: string, on: () => void, off: () => void) => ScrollTrigger.create({ trigger, start: 'top 60%', onEnter: () => { on(); compose() }, onLeaveBack: () => { off(); compose() } })
  cut('.about', () => { at.hero = 1 }, () => { at.hero = 0 })
  cut('.projects', () => { at.gate = 1 }, () => { at.gate = 0 })
  cut('.finale', () => { at.end = 1 }, () => { at.end = 0 })
  each('.climb li', li => li.classList.add('on'))
  ScrollTrigger.create({ trigger: '.climb', onRefresh: () => walk(1) })
  compose()
} else {
  const lenis = new Lenis({ anchors: { duration: 3, easing: gsap.parseEase('power2.inOut') }, lerp: .11 }) // a menu click is a ride through the scene
  lenis.on('scroll', ScrollTrigger.update); gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0)

  follow('.hero', 'hero'); follow('.about', 'about', 'top bottom', 'bottom bottom', '.trail'); follow('.gate', 'gate'); follow('.projects', 'work', 'top bottom', 'bottom bottom', '.off'); follow('.finale', 'end', 'top bottom')

  // walking past the hiker and out between the boughs
  gsap.timeline({ scrollTrigger: { trigger: '.hero', start: 'top top', end: 'bottom bottom', scrub: true }, defaults: { ease: 'none' } })
    .to('.hero .lede', { autoAlpha: 0, y: -70, duration: .09 }, .015)
    .to('.hero .stage', { '--shade': 0, duration: .2 }, .02)
    .to('.hero .hiker', { scale: 3.4, xPercent: -46, yPercent: 176, duration: .34, ease: 'power2.in' }, 0)
    .to('.bough.left', { xPercent: -120, yPercent: -60, scale: 1.8, duration: .26, ease: 'power1.in' }, 0)
    .to('.bough.right', { xPercent: 120, yPercent: -60, scale: 1.8, duration: .26, ease: 'power1.in' }, 0)
    .set({}, {}, 1)

  if (matchMedia('(hover: hover)').matches) addEventListener('pointermove', e => {
    view.mx = e.clientX / innerWidth * 2 - 1; view.my = e.clientY / innerHeight * 2 - 1
    gsap.to(root, { '--mx': view.mx, '--my': view.my, duration: 1.1, ease: 'power3.out', overwrite: 'auto' })
  })

  // portrait: three soft circles trail the pointer and uncover the contour version
  const topo = $('.topo'), box = $('.portrait'), dots = [{ x: 45, y: 28 }, { x: 45, y: 28 }, { x: 45, y: 28 }]
  let touched = -1e4
  const lead = (x: number, y: number, k = 1) => dots.forEach((d, i) => gsap.to(d, { x, y, duration: k * (.18 + i * .28), ease: k > 1 ? 'sine.inOut' : 'power2.out', overwrite: true, onUpdate: () => topo.style.setProperty(`--${'abc'[i]}`, `${d.x}% ${d.y}%`) }))
  $('.about').addEventListener('pointermove', e => { const r = box.getBoundingClientRect(); touched = performance.now(); lead((e.clientX - r.left) / r.width * 100, (e.clientY - r.top) / r.height * 100) })
  let step = 0; const path = [[45, 30], [63, 62], [30, 64], [45, 86], [52, 24]]
  const wander = () => { if (performance.now() - touched > 2200) { const [x, y] = path[step++ % path.length]; lead(x, y, 6) } }
  ScrollTrigger.create({ trigger: '.portrait', start: 'top 85%', end: 'bottom 10%', onToggle: s => s.isActive ? (wander(), gsap.ticker.add(roam)) : gsap.ticker.remove(roam) })
  let next = 0; function roam(t: number) { if (t > next) { next = t + 2.1; wander() } }

  gsap.from('.about h2', { xPercent: -14, ease: 'none', scrollTrigger: { trigger: '.about', start: 'top bottom', end: 'center center', scrub: true } })
  gsap.from('.portrait', { yPercent: 16, scale: .92, ease: 'none', scrollTrigger: { trigger: '.about', start: 'top bottom', end: 'center center', scrub: true } })

  const fit = gsap.matchMedia()
  fit.add('(min-width: 901px)', () => {
    const stops = [...document.querySelectorAll('.climb li')], reach = (s: ScrollTrigger) => { const x = walk(ramp(0, .93, s.progress)); stops.forEach((li, n) => li.classList.toggle('on', x >= .012 + n / stops.length)) }
    ScrollTrigger.create({ trigger: '.trail', start: 'top 25%', end: 'bottom bottom', onUpdate: reach, onRefresh: reach })

    gsap.timeline({ scrollTrigger: { trigger: '.off', start: 'top 45%', end: 'bottom bottom', scrub: true }, defaults: { ease: 'power1.out', duration: .5 } })
      .fromTo('.p2', { z: -3600, x: -260, opacity: 0, rotation: 22 }, { z: 0, x: 0, opacity: 1, rotation: 3 }, 0)
      .fromTo('.p4', { z: -3700, x: 300, opacity: 0, rotation: 24 }, { z: 0, x: 0, opacity: 1, rotation: 3 }, .07)
      .fromTo('.p3', { z: -3900, x: 420, opacity: 0, rotation: -26 }, { z: 0, x: 0, opacity: 1, rotation: -4 }, .14)
      .fromTo('.p1', { z: -4200, y: 160, opacity: 0, rotation: 16 }, { z: 0, y: 0, opacity: 1, rotation: -2 }, .28)
  })
  fit.add('(max-width: 900px)', () => {
    ScrollTrigger.create({ trigger: '.climb', start: 'top 78%', end: 'top 24%', onUpdate: s => walk(s.progress), onRefresh: s => walk(s.progress) })
    each('.climb li', li => ScrollTrigger.create({ trigger: li, start: 'top 72%', onToggle: s => li.classList.toggle('on', s.isActive || s.progress > 0) }))
  })

  // through the stem of the K into daylight; the word is 1257 of the drawing's 1600 units wide, so upright screens start smaller
  const word = $<SVGPathElement>('.gate path'), ax = 1209.3, ay = 451.9
  let base = 1
  const zoom = (p: number) => {
    const z = ramp(.3, .8, p), s = base * Math.exp(z * (4.5 - Math.log(base))), rest = base * (1 - smooth(ramp(0, .5, z)))
    word.setAttribute('transform', `translate(${800 + (ax - 800) * rest} ${450 + (ay - 450) * rest}) rotate(${-9 * Math.sin(z * Math.PI)}) scale(${s}) translate(${-ax} ${-ay})`)
    word.style.opacity = String(1 - ramp(.68, .92, p))
  }
  ScrollTrigger.create({ trigger: '.gate', start: 'top 60%', end: 'bottom bottom', onUpdate: s => zoom(s.progress), onRefresh: s => { const { clientWidth, clientHeight } = $('.gate .stage'); base = Math.min(1, clientWidth / clientHeight * 900 / 1340); zoom(s.progress) } })

  each('.shots img', img => gsap.from(img, { rotationX: 24, scale: .88, y: 70, ease: 'none', scrollTrigger: { trigger: img, start: 'top bottom', end: 'top 38%', scrub: true } }))

  // the closing links are only visible at the end of the shot, so go there when the keyboard reaches them (a frame later, after the browser's own scroll)
  $('.finale').addEventListener('focusin', e => { if ((e.target as Element).matches(':focus-visible')) requestAnimationFrame(() => lenis.scrollTo('#contact', { immediate: true })) })
  gsap.timeline({ scrollTrigger: { trigger: '.finale', start: 'top bottom', end: 'bottom bottom', scrub: true }, defaults: { ease: 'none' } })
    .fromTo('.finale .hiker', { yPercent: 82, scale: 1.5 }, { yPercent: 0, scale: 1, duration: .32, ease: 'power2.out' }, .56)
    .fromTo('.finale .lede', { opacity: 0, y: 50 }, { opacity: 1, y: 0, duration: .12 }, .80)
    .set({}, {}, 1)
}
