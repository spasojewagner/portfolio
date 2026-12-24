"""Four tree sprites (two spruces, two broadleaf crowns): L = shading, A = coverage. python trees.py <public dir>"""
import sys, numpy as np, cv2
from PIL import Image
rng = np.random.default_rng(4); S = 4; W, H = 128, 256
def soft(cx, cy, rx, ry, ang, shade, L, A):
    cv2.ellipse(A, (int(cx * S), int(cy * S)), (max(1, int(rx * S)), max(1, int(ry * S))), ang, 0, 360, 255, -1, cv2.LINE_AA)
    cv2.ellipse(L, (int(cx * S), int(cy * S)), (max(1, int(rx * S)), max(1, int(ry * S))), ang, 0, 360, float(shade), -1, cv2.LINE_AA)
def spruce(lean):
    L, A = np.zeros((H * S, W * S), np.float32), np.zeros((H * S, W * S), np.uint8)
    cv2.line(A, (64 * S, 252 * S), (int((64 + lean) * S), 14 * S), 255, 3 * S); cv2.line(L, (64 * S, 252 * S), (int((64 + lean) * S), 14 * S), .25, 3 * S)
    for y in np.arange(10, 236, 2.2):
        t = (y - 8) / 228; half = 4 + 50 * t ** .82 * rng.uniform(.72, 1.05); x0 = 64 + lean * (1 - t)
        for side in (-1, 1):
            n = max(2, int(half / 2.2))
            for k in range(n):
                f = (k + rng.uniform(0, 1)) / n
                soft(x0 + side * half * f, y + 13 * f * t + rng.uniform(-1.5, 1.5), 3.2 * (1.15 - .6 * f), 1.7, side * 24, .34 + .42 * f + .2 * (1 - t) + rng.uniform(-.13, .13), L, A)
    return L, A
def crown(seed):
    r = np.random.default_rng(seed); L, A = np.zeros((H * S, W * S), np.float32), np.zeros((H * S, W * S), np.uint8)
    cv2.line(A, (64 * S, 252 * S), (64 * S, 150 * S), 255, 6 * S); cv2.line(L, (64 * S, 252 * S), (64 * S, 150 * S), .2, 6 * S)
    lobes = [(64 + r.uniform(-24, 24), r.uniform(74, 190), r.uniform(20, 32)) for _ in range(13)] + [(64, 120, 36), (64, 170, 38)]
    leaves = []
    for cx, cy, rad in lobes:
        for _ in range(int(rad * rad * .75)):
            a, q = r.uniform(0, 6.283), rad * np.sqrt(r.uniform(0, 1.1)); x, y = cx + q * np.cos(a), cy + q * .92 * np.sin(a)
            leaves.append((r.uniform(), x, y, .30 + .42 * (.5 - .5 * (y - cy) / rad) + .18 * (1 - y / 230) + r.uniform(-.14, .14)))
    for _, x, y, s in sorted(leaves): soft(np.clip(x, 5, 123), y, r.uniform(1.5, 3.2), r.uniform(1.2, 2.2), r.uniform(0, 180), s, L, A)
    return L, A
tiles = [spruce(0), spruce(4), crown(2), crown(9)]
L = np.hstack([cv2.resize(l, (W, H), interpolation=cv2.INTER_AREA) for l, _ in tiles]); A = np.hstack([cv2.resize(a, (W, H), interpolation=cv2.INTER_AREA) for _, a in tiles])
fill = L.copy(); m = (A > 40).astype(np.float32)                       # bleed colour outwards so mipmaps have no dark rims
for _ in range(24):
    b = cv2.blur(fill * m, (5, 5)); w = cv2.blur(m, (5, 5)); fill = np.where(m > 0, fill, b / np.maximum(w, 1e-3)); m = np.maximum(m, (w > 0).astype(np.float32))
Image.merge('LA', [Image.fromarray(np.uint8(np.clip(fill, 0, 1) * 255)), Image.fromarray(A)]).convert('RGBA').save(f'{sys.argv[1]}/trees.webp', quality=88, method=6)
