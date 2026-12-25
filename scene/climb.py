"""Packs the mountain and the hiker for "Experience and education", and prints the ridge he walks on.
python climb.py <night.png> <dawn.png> <folder with 00.png to 16.png> <public/scene>     16 phases of a step, then the pose in which he stands"""
import sys, glob, numpy as np
from PIL import Image
NIGHT, DAWN, STEPS, OUT = sys.argv[1:]; TOP, LOW, EDGE, PAGE = 1.10, -.50, .06, 1.12                 # as in mountain.py: heights in chart heights, the picture is wider than the page by 6% on each side
def save(im, name, q): im.save(f'{OUT}/{name}.avif', quality=q, speed=3); print(name, im.size)

for src, name in ((NIGHT, 'mountain-night'), (DAWN, 'mountain')):
    im = np.array(Image.open(src)); z = TOP - (np.arange(im.shape[0]) + .5) / im.shape[0] * (TOP - LOW); t = np.clip((z + .14) / .40, 0, 1)
    solid = im[..., 3].copy(); im[..., 3] = im[..., 3] * (t * t * (3 - 2 * t))[:, None]; big = Image.fromarray(im)  # the foot fades into the map
    save(big, name, 50); save(big.resize((1200, round(1200 * big.height / big.width)), Image.LANCZOS), name + '-1k', 50)

crest = TOP - (solid > 127).argmax(0) / solid.shape[0] * (TOP - LOW); k = np.exp(-np.linspace(-2.5, 2.5, 25) ** 2 / 2); crest = np.convolve(np.pad(crest, 12, 'edge'), k / k.sum(), 'valid')
at = lambda u: np.interp((u + EDGE) / PAGE, (np.arange(len(crest)) + .5) / len(crest), crest); u = np.linspace(.80, 1, 401); top = u[at(u).argmax()]
print('stops', [round(float(at(s)), 3) for s in (.012, .212, .412, .612, .812)], 'summit', round(float(top), 4))
print('M' + 'L'.join(f'{x * 1000:.1f} {(1 - at(x)) * 300:.1f}' for x in np.linspace(0, top, 141)))

fs = [Image.open(f) for f in sorted(glob.glob(STEPS + '/[01][0-9].png'))]; assert len(fs) == 17
b = np.array([f.getchannel('A').point(lambda a: 255 * (a > 8)).getbbox() for f in fs]); box = (*b[:, :2].min(0), *b[:, 2:].max(0)); w, h = box[2] - box[0], box[3] - box[1]
strip = Image.new('RGBA', (w * 17, h)); [strip.paste(f.crop(box), (i * w, 0)) for i, f in enumerate(fs)]; save(strip, 'climber', 60); metre = fs[0].height / 2.06
print(f'one frame {w}x{h}, hip at {(fs[0].width / 2 - .10 * .885 * metre - box[0]) / w:.3f} of its width, one step is {1.167 * .885 * metre / w:.3f} widths')
