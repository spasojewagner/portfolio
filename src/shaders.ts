// Shared by the sky, the terrain and the name standing in the gorge.
const air = /* glsl */ `
uniform vec3 uSunDir; uniform float uSun, uMap, uPaper, uTime; uniform sampler2D uNoise;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p) { vec2 f = fract(p); return texture2D(uNoise, (floor(p) + f * f * (3. - 2. * f) + .5) / 256.).r; } // one filtered read of random dots
vec3 sky(vec3 d) {
  float up = max(d.y, 0.), toward = max(dot(normalize(d.xz), normalize(uSunDir.xz)), 0.), mu = max(dot(d, uSunDir), 0.);
  vec3 zenith = mix(vec3(.004, .017, .027), vec3(.036, .135, .225), uSun);
  vec3 rim = mix(vec3(.030, .078, .100), vec3(.200, .310, .345), uSun);
  vec3 glow = mix(vec3(.95, .34, .14), vec3(1.12, .52, .185), uSun);
  vec3 c = mix(rim, zenith, 1. - exp(-up * mix(7., 4.5, uSun)));
  c += glow * exp(-up * mix(16., 7., uSun)) * pow(toward, 5.) * mix(.60, .75, uSun);
  return c + glow * (pow(mu, 24.) * .22 + pow(mu, 260.) * .7) * (.15 + uSun);
}
// Haze everywhere plus a layer of mist lying on the river, integrated along the view ray.
float layer(float y0, float y1, float len, float base, float falloff, float density) {
  float k = (y1 - y0) / falloff, a = exp(-(y0 - base) / falloff);
  return density * len * a * (abs(k) < 1e-3 ? 1. : (1. - exp(-k)) / k);
}
vec4 mist(vec3 cam, vec3 p) {
  vec3 v = p - cam; float len = length(v); vec3 d = v / len;
  float drift = vnoise(p.xz / 420. + vec2(uTime * .012, 0.)) * .65 + vnoise(p.xz / 130. - vec2(uTime * .02, uTime * .01)) * .35;
  float t = layer(cam.y, p.y, len, 280., 900., mix(.000085, .00006, uSun)) + layer(cam.y, p.y, len, 280., 62., .0034) * smoothstep(.12, .85, drift) * 1.5;
  vec3 c = sky(normalize(vec3(d.x, max(d.y, 0.) + mix(.10, .03, uSun), d.z)));
  return vec4(c * mix(1.15, 1., uSun), 1. - exp(-t));
}
vec3 film(vec3 c) { c *= 1.25; c = (c * (2.51 * c + .03)) / (c * (2.43 * c + .59) + .14); return pow(clamp(c, 0., 1.), vec3(1. / 2.2)); }
vec3 ground() { return mix(vec3(.031, .090, .110), vec3(.898, .929, .922), uPaper); } // --ink, --mist
`

export const skyVert = /* glsl */ `varying vec3 vDir; uniform mat4 uUnproject; uniform vec3 uCam;
void main() { gl_Position = vec4(position.xy, 1., 1.); vec4 w = uUnproject * vec4(position.xy, 1., 1.); vDir = w.xyz / w.w - uCam; }`

export const skyFrag = /* glsl */ `varying vec3 vDir; ${air}
void main() {
  vec3 d = normalize(vDir), c = sky(d);
  float az = atan(d.x, -d.z);
  for (int i = 3; i > 0; i--) { // ridges beyond the edge of the terrain
    float f = float(i), e = .004 + f * .0075 + .016 * vnoise(vec2(az * (5. + 4. * f), f * 9.)) + .006 * vnoise(vec2(az * 31., f));
    c = mix(c, mix(c, vec3(.018, .045, .055) + uSun * vec3(.10, .14, .15), .62 - f * .13), smoothstep(e + .0012, e - .0012, d.y));
  }
  vec2 g = vec2(az * 90., d.y * 110.), cell = floor(g); float s = hash(cell); vec2 o = fract(g) - .2 - .6 * vec2(hash(cell + 3.), hash(cell + 7.));
  c += vec3(.85, .93, 1.) * step(.93, s) * smoothstep(.09, 0., length(o)) * (.35 + .65 * hash(cell + 11.)) * (.7 + .3 * sin(uTime * (1. + s * 2.) + s * 90.)) * smoothstep(.06, .4, d.y) * pow(1. - uSun, 3.);
  c += vec3(9., 6.2, 3.4) * smoothstep(.99962, .99978, dot(d, uSunDir));
  gl_FragColor = vec4(mix(film(c), ground(), smoothstep(.25, .8, uMap)), 1.);
}`

// The mist changes slowly over the ground, so it is worked out per vertex. On a laptop GPU that halves the cost of a frame.
export const landVert = /* glsl */ `varying vec3 vP; varying vec2 vUv; varying vec4 vMist; ${air}
void main() { vP = position; vUv = uv; vMist = uMap < 1. ? mist(cameraPosition, vP) : vec4(0.); gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`

export const landFrag = /* glsl */ `varying vec3 vP; varying vec2 vUv; varying vec4 vMist; uniform sampler2D uLight, uHeight; ${air}
float height(vec2 uv) { // bicubic, so contours stay smooth between samples
  vec2 s = vec2(textureSize(uHeight, 0)), p = uv * s - .5, f = fract(p); p -= f;
  vec2 f2 = f * f, f3 = f2 * f, w0 = (1. - 3. * f + 3. * f2 - f3) / 6., w1 = (4. - 6. * f2 + 3. * f3) / 6., w2 = (1. + 3. * f + 3. * f2 - 3. * f3) / 6., w3 = f3 / 6.;
  vec2 a = w0 + w1, b = w2 + w3, x = (p + w1 / a - .5) / s, y = (p + w3 / b + 1.5) / s;
  return mix(mix(texture2D(uHeight, y).r, texture2D(uHeight, vec2(x.x, y.y)).r, a.x), mix(texture2D(uHeight, vec2(y.x, x.y)).r, texture2D(uHeight, x).r, a.x), a.y) * 1000.;
}
float contour(float h, float step_, float px) {
  float f = h / step_, w = max(fwidth(f), 1e-4);
  return (1. - smoothstep(px - .5, px + .7, abs(fract(f - .5) - .5) / w)) * (1. - smoothstep(.3, .7, w));
}
void main() {
  vec3 l = texture2D(uLight, vUv).rgb, view = vP - cameraPosition, c = vec3(0.); float dist = length(view), h = uMap > 0. ? height(vUv) : vP.y;
  float sun = l.r * l.r, open = l.g, al = l.b, water = 1. - smoothstep(280., 281.5, h);
  if (uMap < 1.) {
    float rock = smoothstep(.44, .66, al), grain = vnoise(vP.xz / 9. + vP.y / 13.) * .6 + vnoise(vP.zx / 3.7 - vP.y / 4.1) * .4, layers = rock > 0. ? vnoise(vec2(h / 5.5 + 2. * vnoise(vP.xz / 60.), vP.x / 70.)) : 0.;
    vec3 tint = mix(mix(vec3(.125, .150, .080), vec3(.040, .062, .050) * (al * 3.6), smoothstep(.11, .20, al)), vec3(.40, .385, .36), rock);
    tint *= mix(.62 + .76 * grain, .55 + .55 * grain + .35 * layers, rock);
    c = tint * (sun * vec3(6.0, 3.5, 1.7) * uSun + open * open * mix(vec3(.075, .165, .215), vec3(.55, .72, .84), uSun));
    if (water > 0.) {
      vec3 r = reflect(view / dist, normalize(vec3(vnoise(vP.xz / 7. + uTime * .3) - .5, 26., vnoise(vP.zx / 6. - uTime * .25) - .5)));
      c = mix(c, sky(vec3(r.x, abs(r.y) + .02, r.z)) * mix(.45, .95, open * open), water);
    }
    c = film(mix(c, vMist.rgb, vMist.a));
  }
  if (uMap > 0.) {
    vec3 bg = ground(), ink = mix(vec3(.56, .75, .79), vec3(.07, .24, .28), uPaper);
    float line = max(contour(h, 20., .35) * .34, contour(h, 100., .75) * .75) * (1. - water), relief = (sun - .22) * .10 + (open - .8) * .10;
    vec3 map = mix(bg + relief * mix(.55, .8, uPaper), ink, line * mix(.34, .30, uPaper) * exp(-pow(dist / 9500., 4.)));
    map = mix(map, mix(vec3(.075, .175, .205), vec3(.80, .868, .872), uPaper), water);
    vec2 edge = smoothstep(vec2(0.), vec2(.12), vUv) * smoothstep(vec2(0.), vec2(.12), 1. - vUv);
    map = mix(bg, map, edge.x * edge.y);
    float level = mix(230., 1240., uMap), front = smoothstep(level + 14., level - 14., h); // the map rises out of the river
    c = mix(c, map, front);
    c += vec3(.75, .93, .95) * (1. - smoothstep(0., 9., abs(h - level))) * (1. - uMap) * .7;
  }
  gl_FragColor = vec4(c, 1.);
}`

export const nameVert = /* glsl */ `varying vec3 vP; varying vec2 vUv;
void main() { vUv = uv; vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`

export const nameFrag = /* glsl */ `varying vec3 vP; varying vec2 vUv; uniform sampler2D uText; uniform float uRise; ${air}
void main() {
  float a = texture2D(uText, vUv).a; if (a < .01) discard;
  vec4 m = mist(cameraPosition, vP);
  vec3 c = mix(vec3(.80, .90, .92), vec3(1.10, .98, .84), uSun);
  gl_FragColor = vec4(film(mix(c, m.rgb, m.a * .5)), a * smoothstep(uRise - 90., uRise, 1000. - vP.y) * (1. - m.a * .55) * smoothstep(-.05, .42, vUv.y + .22 * vnoise(vP.xz / 55. + uTime * .05) - .08) * (1. - smoothstep(0., .5, uMap)));
}`

// Trees read their height, light and whether they may stand at all from the same maps as the ground.
export const treeVert = /* glsl */ `attribute vec4 aTree; varying vec3 vTint, vBack; varying vec4 vMist; varying vec2 vUv; uniform sampler2D uLight, uHeight; ${air}
void main() {
  vec2 at = aTree.xy / 9000. + .5; vec3 l = texture2D(uLight, at).rgb; float h = texture2D(uHeight, at).r * 1000.;
  float size = aTree.z * step(.15, l.b) * step(l.b, .46) * step(285., h) * (uMap > 0. ? smoothstep(0., 40., h - mix(230., 1240., uMap)) : 1.);
  vec3 base = vec3(aTree.x, h - size * .05, aTree.y), side = normalize(vec3(cameraPosition.z - base.z, 0., base.x - cameraPosition.x));
  vec3 p = base + (side * position.x * .5 + vec3(0., position.y, 0.)) * size;
  vUv = vec2((position.x + .5 + floor(aTree.w * 4.)) / 4., position.y);
  float light = l.r * l.r * uSun; vec3 sky_ = l.g * l.g * mix(vec3(.075, .165, .215), vec3(.42, .56, .64), uSun), warm = vec3(6.0, 3.5, 1.7);
  vec3 leaf = mix(vec3(.040, .070, .062), vec3(.095, .092, .042), fract(aTree.w * 37.)) * step(.5, aTree.w) + vec3(.026, .052, .050) * step(aTree.w, .5);
  vTint = leaf * (light * warm + sky_ * 1.5); vBack = leaf * warm * light * pow(max(dot(normalize(p - cameraPosition), uSunDir), 0.), 3.);
  vMist = mist(cameraPosition, p); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
}`
export const treeFrag = /* glsl */ `varying vec3 vTint, vBack; varying vec4 vMist; varying vec2 vUv; uniform sampler2D uTree; ${air}
void main() {
  vec4 t = texture2D(uTree, vUv); float a = (t.a - .45) / max(fwidth(t.a), 1e-3) + .5; if (a < .02) discard;
  gl_FragColor = vec4(film(mix(vTint * (.25 + 1.6 * t.r) + vBack * t.r * t.r * 1.6, vMist.rgb, vMist.a)), min(a, 1.));
}`
