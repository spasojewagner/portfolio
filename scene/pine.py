"""Two out-of-focus spruce boughs that frame the opening shot. python pine.py <public dir>"""
import sys, math, numpy as np, cairocffi as cairo, cv2
from PIL import Image
def bough(seed, W=1100, H=900, blur=1.7):
    r = np.random.default_rng(seed); s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_cap(cairo.LINE_CAP_ROUND)
    def twig(x, y, a, l, w, depth):
        n = max(6, int(l / 9)); pts = [(x, y, a)]
        for i in range(n): a += r.normal(0, .035) + .010 * math.cos(a); x += l / n * math.cos(a); y += l / n * math.sin(a); pts.append((x, y, a))
        c.set_source_rgba(.030, .050, .054, 1)
        for i in range(n): c.set_line_width(w * (1 - .8 * i / n) + .8); c.move_to(*pts[i][:2]); c.line_to(*pts[i + 1][:2]); c.stroke()
        for i in range(n):
            t = i / n; (px, py, pa), (qx, qy, _) = pts[i], pts[i + 1]
            if depth < 2:
                for k in range(8):                                                    # needles, paler where the horizon catches them
                    f = r.uniform(); side = 1 if k % 2 else -1; na = pa + side * r.uniform(.55, 1.05) - side * .25 * t; nl = r.uniform(17, 30) * (1.05 - .5 * t); hot = r.uniform() ** 16
                    c.set_source_rgba(.024 + .40 * hot, .058 + .22 * hot, .066 + .12 * hot, r.uniform(.8, 1)); c.set_line_width(r.uniform(1.1, 1.9)); sx, sy = px + (qx - px) * f, py + (qy - py) * f
                    c.move_to(sx, sy); c.line_to(sx + nl * math.cos(na), sy + nl * math.sin(na)); c.stroke()
            if depth and t > .06:
                for side in (-1, 1):
                    if r.uniform() < (.44 if depth == 2 else .20): twig(px, py, pa + side * r.uniform(.6, .95), l * r.uniform(.30, .50) * (1.12 - t), w * .5, depth - 1)
    twig(-30, 60, .42, 900, 15, 2); twig(-30, 330, .60, 560, 10, 2); twig(210, -40, .95, 420, 8, 1)
    a = np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32); a = cv2.GaussianBlur(a, (0, 0), blur); al = np.maximum(a[..., 3:], 1)
    return Image.fromarray(np.dstack([np.clip(a[..., 2::-1] / al * 255, 0, 255), a[..., 3]]).astype(np.uint8))
bough(5).save(f'{sys.argv[1]}/pine-l.avif', quality=52, speed=3); bough(12, blur=2.6).transpose(Image.FLIP_LEFT_RIGHT).save(f'{sys.argv[1]}/pine-r.avif', quality=50, speed=3)
