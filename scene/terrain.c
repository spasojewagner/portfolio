// Terrain for the opening scene: a gorge shaped after Ovcar-Kablar, where the West Morava meanders
// between Kablar (889 m) and Ovcar (985 m). Not survey data: the peaks sit at their real distance and
// bearing, everything else is noise, a sine-generated meander and hydraulic erosion.
// gcc -O3 -march=native -ffast-math terrain.c -o terrain -lm && ./terrain out/
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define N 2048
#define SIZE 9000.f                 // metres across, x = east, y = north
#define WATER 280.f
#define KX -1285.f
#define KY 890.f                    // Kablar; Ovcar mirrors it through the origin
static const float AX = .822f, AY = -.569f, PX = .569f, PY = .822f; // towards Ovcar, along the river

static uint32_t rs = 7;
static float rnd(void) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return (rs >> 8) / 16777216.f; }
static float cl(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static float ss(float a, float b, float v) { v = cl((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }
static float smin(float a, float b, float k) { float h = cl(.5f + .5f * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h); }

static float grad(int x, int y, float dx, float dy) {
  uint32_t h = x * 374761393u + y * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
  float a = (h & 65535) * (6.2831853f / 65536); return cosf(a) * dx + sinf(a) * dy;
}
static float noise(float x, float y) {
  int X = floorf(x), Y = floorf(y); float fx = x - X, fy = y - Y;
  float u = fx * fx * fx * (fx * (fx * 6 - 15) + 10), v = fy * fy * fy * (fy * (fy * 6 - 15) + 10);
  float a = grad(X, Y, fx, fy), b = grad(X + 1, Y, fx - 1, fy), c = grad(X, Y + 1, fx, fy - 1), d = grad(X + 1, Y + 1, fx - 1, fy - 1);
  return 1.5f * (a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v);
}
static float fbm(float x, float y, int o) { float s = 0, a = .5f; while (o--) { s += a * noise(x, y); x = x * 2.03f + 17; y = y * 2.03f - 9; a *= .5f; } return s; }
static float ridged(float x, float y, int o) { float s = 0, a = .5f, p = 1; while (o--) { float n = 1 - fabsf(noise(x, y)); n *= n; s += a * n * p; p = n; x = x * 2.03f + 31; y = y * 2.03f + 7; a *= .5f; } return s; }

static float rx[4000], ry[4000]; static int rn;
static void river(void) {           // Langbein-Leopold meander: heading swings as a sine of arc length
  float x = 0, y = 0, lat = 0, mx = 0, my = 0; int c = 0;
  for (float t = -11000; t < 11000 && rn < 4000; t += 10) {
    float w = 1.70f * (1 - .55f * ss(3400, 7600, fabsf(t))), th = w * sinf(t * 6.2831853f / 2900 + .3f * sinf(t * .0006f));
    x += 10 * (cosf(th) * PX + sinf(th) * AX); y += 10 * (cosf(th) * PY + sinf(th) * AY);
    if (fabsf(t) < 5) mx = x, my = y;                                   // apex of the bend below Kablar
    if (fabsf(t) < 2900) lat += x * AX + y * AY, c++;
    rx[rn] = x; ry[rn++] = y;
  }
  float along = mx * PX + my * PY; lat /= c;                            // centre the bends between the two peaks
  for (int i = 0; i < rn; i++) { rx[i] -= lat * AX + along * PX; ry[i] -= lat * AY + along * PY; }
}

static float h[N * N], dist[N * N], tmp[N * N];
static float at(const float *f, int n, float x, float y) {
  x = cl(x, 0, n - 1.001f); y = cl(y, 0, n - 1.001f); int X = x, Y = y; float u = x - X, v = y - Y; const float *p = f + Y * n + X;
  return (p[0] * (1 - u) + p[1] * u) * (1 - v) + (p[n] * (1 - u) + p[n + 1] * u) * v;
}
static void erode(float *m, int n, int drops, int R, float str) { // droplets that reach the river leave with their load
  float bw[169]; int k = 0; float sum = 0;
  for (int j = -R; j <= R; j++) for (int i = -R; i <= R; i++) { float w = fmaxf(0, R + .5f - sqrtf(i * i + j * j)); bw[k++] = w; sum += w; }
  for (int i = 0; i < k; i++) bw[i] /= sum;
  while (drops--) {
    float x = rnd() * (n - 2 * R - 3) + R + 1, y = rnd() * (n - 2 * R - 3) + R + 1, dx = 0, dy = 0, vel = 1, water = 1, sed = 0;
    for (int s = 0; s < 90; s++) {
      int X = x, Y = y; float u = x - X, v = y - Y, *p = m + Y * n + X, a = p[0], b = p[1], c = p[n], d = p[n + 1];
      float gx = (b - a) * (1 - v) + (d - c) * v, gy = (c - a) * (1 - u) + (d - b) * u, h0 = a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v;
      if (h0 * 1000 < WATER + 2) break;
      dx = dx * .08f - gx * .92f; dy = dy * .08f - gy * .92f; float l = sqrtf(dx * dx + dy * dy); if (l < 1e-9f) break; dx /= l; dy /= l;
      x += dx; y += dy; if (x < R + 1 || y < R + 1 || x > n - R - 3 || y > n - R - 3) break;
      float dh = at(m, n, x, y) - h0, cap = fmaxf(-dh, .0004f) * vel * water * 5.f;
      if (sed > cap || dh > 0) {
        float q = fminf(dh > 0 ? fminf(dh, sed) : (sed - cap) * .1f, .0008f); sed -= q; // bounded, or loaded droplets build spikes
        p[0] += q * (1 - u) * (1 - v); p[1] += q * u * (1 - v); p[n] += q * (1 - u) * v; p[n + 1] += q * u * v;
      } else {
        float q = fminf(fminf((cap - sed) * .3f * str, -dh), .003f); k = 0;
        for (int j = -R; j <= R; j++) for (int i = -R; i <= R; i++) m[(Y + j) * n + X + i] -= q * bw[k++];
        sed += q;
      }
      vel = sqrtf(fmaxf(0, vel * vel - dh * 4)); water *= .985f;
    }
  }
}
static void resize(const float *a, int n, float *b, int m) { for (int y = 0; y < m; y++) for (int x = 0; x < m; x++) b[y * m + x] = at(a, n, x * (n - 1.f) / (m - 1), y * (n - 1.f) / (m - 1)); }

static float valley(float x, float y, float d) { return WATER - 9 + 20 * ss(48, 105, d) + .56f * powf(fmaxf(0, d - 90), 1.085f) * (1 + .6f * fbm(x / 420, y / 420 + 5, 4)); }
static void carve(float *m, int n) {
  for (int i = 0; i < n * n; i++) {
    float u = (i % n) / (n - 1.f), v = (i / n) / (n - 1.f), x = (u - .5f) * SIZE, y = (.5f - v) * SIZE;
    m[i] = smin(m[i], valley(x, y, at(dist, N, u * (N - 1), v * (N - 1))) * 1.03f / 1000, .02f);
  }
}
static float shape(float x, float y, float d) {
  float wx = x + 260 * fbm(x / 1500, y / 1500 + 40, 4), wy = y + 260 * fbm(x / 1500 + 80, y / 1500, 4);
  float r = ridged(wx / 2100 + 3, wy / 2100 + 8, 6);
  float g = 360 + 430 * r + 90 * fbm(x / 900, y / 900, 4) - 170 * ss(1200, 4600, x * .8f + y * .6f);
  g += 105 * fbm(wx / 460 + 11, wy / 460, 4) + 60 * (ridged(wx / 520, wy / 520 + 21, 4) - .4f);
  float kx = wx - KX, ky = wy - KY, ox = wx + KX, oy = wy + KY;
  float dk = sqrtf(kx * kx * .42f + ky * ky * 1.15f), o = sqrtf(ox * ox * .62f + oy * oy * .95f);
  g += (960 - g) * .95f * expf(-powf(dk / 720, 1.5f));
  g += (1130 - g) * .95f * expf(-powf(o / 1010, 1.3f));
  g += (r - .45f) * 210 * expf(-powf(fminf(dk, o) / 1500, 2));
  float vx = x + 1130 * AX - 60 * PX, vy = y + 1130 * AY - 60 * PY; // open space in front of the viewpoint
  g -= 330 * expf(-(vx * vx + vy * vy) / (2 * 230.f * 230));
  return smin(g, valley(x, y, d), 95);
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : "."; char path[512]; river();
  static float a[512 * 512], b[1024 * 1024];
  for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) {
    float px = (x / (N - 1.f) - .5f) * SIZE, py = (.5f - y / (N - 1.f)) * SIZE, m = 1e12f;
    for (int i = 0; i < rn; i++) { float ex = rx[i] - px, ey = ry[i] - py, q = ex * ex + ey * ey; m = q < m ? q : m; }
    dist[y * N + x] = sqrtf(m) + 16 * noise(px / 260, py / 260) + 6 * noise(px / 70, py / 70); // uneven banks
  }
  for (int y = 0; y < 512; y++) for (int x = 0; x < 512; x++) {
    float px = (x / 511.f - .5f) * SIZE, py = (.5f - y / 511.f) * SIZE;
    a[y * 512 + x] = shape(px, py, at(dist, N, x * 2047 / 511.f, y * 2047 / 511.f)) / 1000;
  }
  erode(a, 512, 420000, 3, 1); carve(a, 512); resize(a, 512, b, 1024);
  for (int i = 0; i < 1024 * 1024; i++) b[i] += .007f * fbm((i % 1024) / 16.f, (i / 1024) / 16.f, 4);
  erode(b, 1024, 1100000, 3, .9f); carve(b, 1024); resize(b, 1024, h, N);
  for (int i = 0; i < N * N; i++) h[i] += .0022f * fbm((i % N) / 9.f, (i / N) / 9.f, 3);
  erode(h, N, 900000, 2, .6f);
  for (int i = 0; i < N * N; i++) { float w = WATER - 9 + 26 * ss(48, 105, dist[i]) + 2.2f * fmaxf(0, dist[i] - 95); h[i] = fmaxf(WATER - 12, smin(h[i] * 1000, w, 6)); }

  // baked light: R direct sun with soft shadow, G open sky, B albedo
  float cell = SIZE / (N - 1); uint8_t *px = malloc(N * N * 3);
  for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) {
    int i = y * N + x; float e = 1.0f; // gradient in metres per metre
    float gx = (at(h, N, x + e, y) - at(h, N, x - e, y)) / (2 * e * cell), gy = (at(h, N, x, y - e) - at(h, N, x, y + e)) / (2 * e * cell);
    float inv = 1 / sqrtf(gx * gx + gy * gy + 1), nx = -gx * inv, ny = -gy * inv, slope = sqrtf(gx * gx + gy * gy), sun = 0, sky = 0;
    for (int s = 0; s < 6; s++) { // sun over Ovcar, 9 to 16 degrees up
      float el = (9 + 1.4f * s) * .01745f, az = (s % 3 - 1) * .045f, ca = cosf(az), sa = sinf(az), sx = AX * ca - AY * sa, sy = AY * ca + AX * sa, t = tanf(el), lit = 1;
      for (float q = 2; q < 420; q *= 1.09f) { float o = at(h, N, x + sx * q, y - sy * q) - h[i] - q * cell * t; lit = fminf(lit, 1 - o / (q * cell * .035f)); if (lit <= 0) { lit = 0; break; } }
      sun += fminf(lit, 1) * fmaxf(0, (nx * sx + ny * sy) * cosf(el) + inv * sinf(el));
    }
    for (int k = 0; k < 12; k++) { float a0 = k * .5236f + .2f, cx = cosf(a0), cy = sinf(a0), m = 0; for (float q = 1.5f; q < 110; q *= 1.5f) m = fmaxf(m, (at(h, N, x + cx * q, y + cy * q) - h[i]) / (q * cell)); sky += 1 / (1 + m * m); }
    float X = x * cell, Y = y * cell, rock = ss(1.18f, 1.62f, slope + .5f * fbm(X / 60, Y / 60, 3) + .25f * fbm(X / 260 + 4, Y / 260, 3)), mead = ss(.12f, .3f, fbm(X / 420 + 9, Y / 420, 5) + .06f) * ss(.42f, .2f, slope);
    float c1 = noise(X / 11, Y / 11), c2 = noise(X / 23 + 7, Y / 23), canopy = .5f + .32f * c1 + .28f * c2;
    float al = .22f + .16f * canopy; al += (.06f + .04f * c2 - al) * mead; al += (.84f + .12f * c1 - al) * rock; // below .12 meadow, .2 to .4 forest, above .6 rock
    float tex = 1 + (1 - rock) * (1 - mead) * .5f * (canopy - .5f);
    px[i * 3] = 255 * cl(sqrtf(sun / 6 * tex), 0, 1); px[i * 3 + 1] = 255 * cl(sky / 12 * (.8f + .2f * inv) * tex, 0, 1); px[i * 3 + 2] = 255 * cl(al, 0, 1);
  }
  FILE *f;
  sprintf(path, "%s/height.f32", dir); f = fopen(path, "wb"); fwrite(h, 4, N * N, f); fclose(f);
  sprintf(path, "%s/light.rgb", dir); f = fopen(path, "wb"); fwrite(px, 3, N * N, f); fclose(f);
  float lo = 1e9, hi = -1e9; for (int i = 0; i < N * N; i++) { lo = fminf(lo, h[i]); hi = fmaxf(hi, h[i]); }
  int kx = (KX / SIZE + .5f) * (N - 1), ky = (.5f - KY / SIZE) * (N - 1);
  printf("height %.0f..%.0f  kablar %.0f  ovcar %.0f\n", lo, hi, h[ky * N + kx], h[(N - 1 - ky) * N + N - 1 - kx]);
  return 0;
}
