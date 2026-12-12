#version 440
// Flow~ "Flow mode" surface shader.
//   panel = 0  -> full-window animated gradient backdrop (soft colour blobs, eclipse ring, ribs, film grain)
//   panel = 1  -> rounded glass panel with an animated gradient rim + outer glow (needs `padPx` of room)
// One shader draws every glowing surface in the UI, so the whole look stays consistent.

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;        // seconds, shared clock
    float intensity;   // colour strength inside the surface
    float grain;       // film grain amount
    float ring;        // eclipse ring / orb strength
    float ribs;        // vertical slit strength
    float pulse;       // audio level 0..1
    float radiusPx;    // corner radius (panel)
    float rim;         // border + outer glow strength (panel)
    float panel;       // 0 = backdrop, 1 = glass panel
    float padPx;       // room around the panel for the outer glow
    float seed;        // per-instance phase so panels do not move in lockstep
    float fillA;       // glass opacity (panel)
    float arcA;        // crescent / aurora arc strength (backdrop)
    float meshA;       // soft colour-blob strength (backdrop)
    float pad0;
    vec2 sizePx;       // item size in pixels
    vec2 pointer;      // mouse position 0..1
    vec4 base;
    vec4 c0;
    vec4 c1;
    vec4 c2;
    vec4 c3;
    vec4 c4;
} ubuf;

float hash(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float vnoise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
               mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float sdRoundBox(vec2 p, vec2 b, float r) {
    vec2 q = abs(p) - b + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

// Smoothly walk round the 5 palette colours, x in [0,1) wraps.
vec3 pal(float x) {
    x = fract(x) * 5.0;
    float f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    float i = floor(x);
    vec3 a = ubuf.c0.rgb;
    vec3 b = ubuf.c1.rgb;
    if (i > 0.5 && i < 1.5)      { a = ubuf.c1.rgb; b = ubuf.c2.rgb; }
    else if (i > 1.5 && i < 2.5) { a = ubuf.c2.rgb; b = ubuf.c3.rgb; }
    else if (i > 2.5 && i < 3.5) { a = ubuf.c3.rgb; b = ubuf.c4.rgb; }
    else if (i > 3.5)            { a = ubuf.c4.rgb; b = ubuf.c0.rgb; }
    return mix(a, b, f);
}

void main() {
    vec2 uv = qt_TexCoord0;
    vec2 px = uv * ubuf.sizePx;
    float t = ubuf.time + ubuf.seed;
    bool isPanel = ubuf.panel > 0.5;

    vec2 inner = isPanel ? max(ubuf.sizePx - 2.0 * ubuf.padPx, vec2(1.0)) : ubuf.sizePx;
    vec2 c = px - ubuf.sizePx * 0.5;                       // pixels from the centre

    float d = 0.0;
    float cover = 1.0;
    if (isPanel) {
        d = sdRoundBox(c, inner * 0.5, ubuf.radiusPx);     // < 0 inside the glass
        cover = 1.0 - smoothstep(-0.8, 0.8, d);
    }

    // Colour field in "height units": x is squeezed on very wide panels so the blobs still spread.
    float aspect = min(inner.x / inner.y, isPanel ? 2.4 : 3.0);
    vec2 g = (c / inner.y);
    if (isPanel) g.x = (c.x / inner.x) * aspect;
    g += (ubuf.pointer - 0.5) * 0.05;
    vec2 g0 = g;                                  // un-warped copy for shapes that must stay round

    // soft domain warp = the "liquid" movement (calmer inside small panels)
    float warp = isPanel ? 0.22 : 0.80;
    vec2 w = vec2(vnoise(g * 1.5 + vec2(t * 0.050, 1.7)),
                  vnoise(g * 1.5 + vec2(6.2, t * 0.045))) - 0.5;
    g += w * warp;
    g += (isPanel ? 0.03 : 0.07) * vec2(sin(g.y * 2.3 + t * 0.31), cos(g.x * 2.0 - t * 0.27));

    float a2 = aspect * 0.5;
    vec3 col = vec3(0.0);

    // -- soft colour mesh (the "blur gradient" look) --
    float meshK = isPanel ? 1.0 : ubuf.meshA;
    if (meshK > 0.001) {
        vec2 q0 = g - vec2(-0.55 * a2 + 0.14 * sin(t * 0.21),  0.10 + 0.18 * cos(t * 0.17));
        vec2 q1 = g - vec2( 0.35 * a2 + 0.16 * cos(t * 0.19), -0.18 + 0.20 * sin(t * 0.23));
        vec2 q2 = g - vec2(-0.05 * a2 + 0.20 * sin(t * 0.13 + 1.0), 0.32 + 0.12 * cos(t * 0.29));
        vec2 q3 = g - vec2( 0.62 * a2 + 0.10 * cos(t * 0.27),  0.20 + 0.16 * sin(t * 0.15 + 2.0));
        vec2 q4 = g - vec2(-0.30 * a2 + 0.12 * sin(t * 0.25 + 3.0), -0.36 + 0.10 * cos(t * 0.20));
        float sc = isPanel ? 1.0 : 1.6;                       // smaller blobs on the backdrop = more dark space
        vec3 m = vec3(0.0);
        m += ubuf.c0.rgb * exp(-dot(q0, q0) / (0.200 * sc)) * 0.95;
        m += ubuf.c1.rgb * exp(-dot(q1, q1) / (0.170 * sc)) * 0.95;
        m += ubuf.c2.rgb * exp(-dot(q2, q2) / (0.120 * sc)) * 0.80;
        m += ubuf.c3.rgb * exp(-dot(q3, q3) / (0.150 * sc)) * 0.85;
        m += ubuf.c4.rgb * exp(-dot(q4, q4) / (0.110 * sc)) * 0.75;
        col += m * meshK;
    }

    // -- aurora crescent: a glowing arc around a dark void, orange hugging the void -> magenta -> blue --
    if (!isPanel && ubuf.arcA > 0.001) {
        vec2 ac = vec2(0.30 * a2 + 0.05 * sin(t * 0.11), 0.03 + 0.04 * cos(t * 0.13));
        vec2 r = g0 + 0.5 * (g - g0) - ac;
        float L = length(r);
        float R = 0.60 + 0.025 * sin(t * 0.19) + 0.03 * ubuf.pulse;
        float s = (L - R) / 0.34;
        float prof = (s < 0.0) ? exp(-s * s * 55.0) : exp(-s * 2.4);      // hard edge inside, long soft tail outside
        float an = atan(r.y, r.x);
        float cres = 0.30 + 0.70 * pow(0.5 + 0.5 * cos(an + 0.7 + 0.35 * sin(t * 0.14)), 1.5);
        vec3 bc = mix(ubuf.c1.rgb, ubuf.c0.rgb, smoothstep(-0.05, 0.28, s));
        bc = mix(bc, ubuf.c2.rgb, smoothstep(0.30, 0.95, s));
        bc = mix(bc, ubuf.c3.rgb, 0.25 * smoothstep(0.6, 1.2, s));
        col += bc * prof * cres * 1.15 * ubuf.arcA;
    }

    // -- eclipse orb (backdrop only): glowing rim, dark top fading into blue and lilac, breathes with the music --
    if (!isPanel && ubuf.ring > 0.001) {
        vec2 rc = g0 + 0.015 * (g - g0) - vec2(0.0, -0.02);
        float R = 0.30 + 0.025 * ubuf.pulse + 0.006 * sin(t * 0.5);
        float L = length(rc);
        float dr = L - R;
        float body = 1.0 - smoothstep(-0.012, 0.012, dr);
        float vy = clamp(rc.y / R * 0.5 + 0.5, 0.0, 1.0);          // 0 top ... 1 bottom
        vec3 inside = mix(vec3(0.0), ubuf.c1.rgb * 0.85, smoothstep(0.10, 0.40, vy));
        inside = mix(inside, ubuf.c2.rgb * 0.9, smoothstep(0.38, 0.62, vy));
        inside = mix(inside, ubuf.c3.rgb, smoothstep(0.58, 0.95, vy));
        float rimBand = exp(-dr * dr * 2200.0);
        float halo = exp(-max(dr, 0.0) * 13.0) * step(0.0, dr);
        float ang = atan(rc.y, rc.x);
        float hot = 0.55 + 0.45 * sin(ang + t * 0.35);
        vec3 ringCol = mix(ubuf.c0.rgb, ubuf.c4.rgb, rimBand * 0.75 * hot);
        col = mix(col, inside * (0.95 + 0.25 * ubuf.pulse), body * ubuf.ring * 0.92);
        col += ringCol * (rimBand * 1.6 + halo * 0.32) * ubuf.ring * (0.8 + 0.5 * ubuf.pulse);
    }

    col *= isPanel ? ubuf.intensity : max(ubuf.intensity, 0.0);

    // vertical slits (backdrop) - the "frequency" look
    if (ubuf.ribs > 0.001) {
        float xr = (uv.x * ubuf.sizePx.x) / 46.0 + 0.4 * w.x;
        float id = floor(xr);
        float f = fract(xr);
        float rb = hash(vec2(id, 7.0));
        float slit = 1.0 - smoothstep(0.0, 0.05 + 0.04 * rb, f);
        col *= 1.0 - ubuf.ribs * (0.45 * slit * (0.4 + rb));
        col += ubuf.ribs * 0.06 * smoothstep(0.92, 1.0, f) * (0.3 + rb) * pal(uv.y * 0.6 + t * 0.02);
    }

    // soft tone-map: bright cores go creamy white like a real light source
    col = 1.0 - exp(-col * 1.35);
    vec3 baseC = ubuf.base.rgb;
    vec3 rgb = baseC + col * (1.0 - baseC);

    float gs_ = isPanel ? 1.0 : 1.6;
    float n = hash(floor(px / gs_) + vec2(fract(t * 9.7) * 311.0, fract(t * 5.3) * 173.0)) - 0.5;
    rgb += n * ubuf.grain;

    if (!isPanel) {
        fragColor = vec4(clamp(rgb, 0.0, 1.0), 1.0) * ubuf.qt_Opacity;
        return;
    }

    // ---- glass panel ----
    float fillA = ubuf.fillA;
    vec4 glass = vec4(clamp(rgb, 0.0, 1.0) * fillA, fillA) * cover;

    float ang = atan(c.y, c.x);
    float run = ang / 6.2831853 + t * 0.045 + ubuf.seed * 0.1;
    vec3 rimCol = pal(run);
    float flow = 0.55 + 0.45 * sin(ang * 2.0 - t * 0.9 + ubuf.seed);

    float inEdge = exp(-pow(d + 0.6, 2.0) / 1.6) * step(d, 0.9);            // crisp 1px light line
    float inSoft = exp(-pow(d + 1.0, 2.0) / 60.0) * step(d, 0.0);           // inner bloom
    float outer = exp(-max(d, 0.0) / max(ubuf.padPx * 0.30, 1.0));
    outer *= (1.0 - smoothstep(0.0, ubuf.padPx, max(d, 0.0))) * smoothstep(-0.5, 1.0, d);   // only OUTSIDE the glass

    vec3 emit = rimCol * (inEdge * 0.42 * flow + inSoft * 0.07 + outer * 0.07 * (0.6 + 0.4 * flow)) * ubuf.rim;
    // keep the glow out of the glass interior's alpha: it is light, so add it with alpha 0 contribution
    vec4 outc = glass;
    outc.rgb += emit * (1.0 - 0.0);
    fragColor = outc * ubuf.qt_Opacity;
}
