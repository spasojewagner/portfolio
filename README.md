# Portfolio

My portfolio: one page with one WebGL scene behind it. You start beside a hiker above the Ovčar-Kablar gorge before dawn, fly through my name, watch the terrain turn into a contour map, and end on the same rock at sunrise.

**Live:** https://marko-spasojevic.vercel.app

Written in TypeScript with Vite and no UI framework. three.js draws the scene, GSAP ScrollTrigger ties it to the scroll position, Lenis smooths the wheel.

## Run it

```bash
npm install
npm run dev
npm run check   # builds the site, then walks through the menu in Chrome on a desktop, a phone and with reduced motion
```

## Where things are

| Path | What it does |
| --- | --- |
| `index.html` | All the text on the page. Edit it there. |
| `src/main.ts` | Scroll, menu, folders. The backdrop is a function of how far each section has scrolled, so jumping anywhere gives the right picture. |
| `src/scene.ts`, `src/shaders.ts` | Terrain, trees, sky, mist, contour lines and the two signs in the gorge. |
| `src/view.ts` | The few numbers the page and the scene share. |
| `scene/` | The generators behind the files in `public/scene`. |

Without WebGL, still pictures take over. With reduced motion there is no flight and nothing moves on its own.

## The landscape

The gorge is modelled, not surveyed. Kablar and Ovčar stand at their real distance, bearing and altitude; the meanders, the erosion and the trees are generated. Seen from Kablar, the sun of the winter solstice rises right behind Ovčar, which is why the last shot looks the way it does.

| Generator | Output |
| --- | --- |
| `scene/terrain.c` | Height map and baked light: a sine-generated meander and hydraulic erosion |
| `scene/pack.py` | `terrain.bin`, `light.avif` and `light-1k.avif` |
| `scene/trees.py`, `scene/pine.py` | Tree sprites and the boughs that frame the first shot |
| `scene/figure.py` | The hiker and his rock, and the steps he takes up the mountain, rendered in Blender |
| `scene/mountain.c`, `scene/mountain.py` | The mountain in the experience section, at night and at dawn |
| `scene/climb.py` | Packs the mountain and the steps, and prints the ridge he walks on |

## Credits

The hiker's body is the [MakeHuman](https://github.com/makehumancommunity/makehuman) base mesh (CC0). The typeface is Sofia Sans (SIL Open Font License). The signature is built from Hershey script strokes.
