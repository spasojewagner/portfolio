"""Packs terrain.c output for the browser: python pack.py <out dir> <public dir>"""
import sys, gzip, numpy as np, cv2
from PIL import Image
src, dst = sys.argv[1:3]
N, M = 2048, 512
h = np.fromfile(f'{src}/height.f32', np.float32).reshape(N, N)
small = cv2.resize(cv2.GaussianBlur(cv2.medianBlur(h, 5), (0, 0), 1.6), (M, M), interpolation=cv2.INTER_AREA)
q = np.clip(np.round(small * 2), 0, 65535).astype(np.int32)              # half-metre steps
d = np.diff(q, axis=1, prepend=0); d[1:, 0] = np.diff(q[:, 0])            # deltas along each row compress well
b = d.astype('<i2').tobytes(); b = b[0::2] + b[1::2]                      # low bytes, then high bytes
with open(f'{dst}/terrain.bin', 'wb') as f: f.write(gzip.compress(b, 9, mtime=0))
rgb = np.fromfile(f'{src}/light.rgb', np.uint8).reshape(N, N, 3)
Image.fromarray(rgb).save(f'{dst}/light.avif', quality=54, subsampling='4:4:4', speed=3)
Image.fromarray(cv2.resize(rgb, (1024, 1024), interpolation=cv2.INTER_AREA)).save(f'{dst}/light-1k.avif', quality=54, subsampling='4:4:4', speed=3)
