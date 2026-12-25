// The mountain in "Experience and education": a ridge that climbs through the five stops to a summit.
// Shares the noise and the erosion with the gorge.
// gcc -O3 -march=native -ffast-math mountain.c -o mountain -lm && ./mountain out/
#define main gorge
#include "terrain.c"
#undef main
// height of the crest by distance along the page, 0 to 1 between the page margins; the stops are at .012, .212, .412, .612 and .812
static const float U[] = {-.20f, -.06f, .012f, .060f, .115f, .160f, .212f, .250f, .300f, .345f, .412f, .452f, .500f, .545f, .575f, .612f, .652f, .695f, .745f, .775f, .812f, .845f, .880f, .915f, .945f, .975f, 1.01f, 1.06f, 1.20f},
                   Z[] = {.02f, .07f, .165f, .125f, .195f, .175f, .345f, .285f, .345f, .325f, .525f, .455f, .495f, .565f, .545f, .695f, .620f, .665f, .745f, .735f, .865f, .805f, .905f, 1.00f, .905f, .790f, .735f, .560f, .30f};
static float crest(float u) {
  int i = 0; while (i < (int)(sizeof U / 4) - 2 && u > U[i + 1]) i++;
  float t = cl((u - U[i]) / (U[i + 1] - U[i]), 0, 1); return Z[i] + (Z[i + 1] - Z[i]) * (.55f * t + .45f * t * t * (3 - 2 * t));
}
int main(int argc, char **argv) {
  static float a[512 * 512], b[1024 * 1024]; const float unit = SIZE / 3.45f; // metres in one chart height; the map is 1.12 pages wide
  for (int j = 0; j < 512; j++) for (int i = 0; i < 512; i++) {
    float x = i / 511.f * 3.45f, y = 1.05f - j / 511.f * 3.45f;               // y grows away from the viewer, the crest runs near 0
    float bend = .10f * fbm(x * 1.7f, 3, 3) + .05f * noise(x * 5, 8), d = y - bend, s = fabsf(d);
    float side = ss(.02f, .5f, s), u = (x + .34f * side * fbm(x * 1.6f + 4, y * 1.6f, 4)) / 3.45f * 1.12f - .06f, r = crest(u);
    float reach = d < 0 ? .40f + 1.35f * r : .30f + .8f * r, fall = powf(cl(1 - s / reach, 0, 1), 1.22f);
    float rough = ridged(x * 2.1f + 5, y * 2.1f + 2, 6) - .42f, g = r * fall + (.05f + .30f * r) * rough * ss(.0f, .34f, s) * (.25f + fall);
    g += .012f * r * (noise(x * 38, y * 38) + .6f * noise(x * 77, y * 77)) + .05f * fbm(x * 2.4f, y * 2.4f, 4) * side;
    a[j * 512 + i] = (WATER + 40 + unit * fmaxf(g, -.02f)) / 1000;
  }
  erode(a, 512, 260000, 3, .8f); resize(a, 512, b, 1024);
  for (int i = 0; i < 1024 * 1024; i++) b[i] += .012f * fbm((i % 1024) / 14.f, (i / 1024) / 14.f, 4) * cl(b[i], .2f, 1.5f);
  erode(b, 1024, 800000, 3, .8f); resize(b, 1024, h, N);
  for (int i = 0; i < N * N; i++) h[i] += .0045f * fbm((i % N) / 8.f, (i / N) / 8.f, 3) * cl(h[i], .2f, 1.5f);
  erode(h, N, 900000, 2, .6f);
  for (int i = 0; i < N * N; i++) h[i] = (h[i] * 1000 - WATER - 40) / unit;
  char path[512]; sprintf(path, "%s/mountain.f32", argc > 1 ? argv[1] : "."); FILE *f = fopen(path, "wb"); fwrite(h, 4, N * N, f); fclose(f);
  return 0;
}
