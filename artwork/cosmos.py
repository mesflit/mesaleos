"""Cobalt skies: one blue, white light and the void. Thin orbits and the rings of an
astrolabe, a constellation of small white spheres with marker squares around a few,
an eclipse with a beam of light through it, or a crystal star. Light looks are drawn
like a star chart on white paper.

A look's `glass` tuple is the palette: void, cobalt, mist, light, the crystal's colour.
Options: eclipse, beam, crystal, horizon, chart (light: lines on paper)."""
import numpy as np

from fields import blur, fbm, linear, smoothstep
from scenes import Canvas, mix


class Lines:
    """A mask of hairlines in picture heights, drawn into once and composited once."""

    def __init__(self, c):
        self.c = c
        self.mask = np.zeros((c.height, c.width), np.float32)

    def ellipse(self, cx, cy, a, b, tilt, width, alpha=1., start=0., end=2 * np.pi):
        c = self.c
        pad = max(a, b) + width + 2 * c.px
        box, u, v = self.box(cx - pad, cy - pad, cx + pad, cy + pad)
        if box is None:
            return
        cos, sin = np.cos(tilt), np.sin(tilt)
        x, y = (u - cx) * cos + (v - cy) * sin, -(u - cx) * sin + (v - cy) * cos
        r = np.hypot(x / a, y / b)
        line = smoothstep(width + c.px, width - c.px, np.abs(r - 1) * min(a, b))
        if end - start < 2 * np.pi:
            angle = (np.arctan2(y / b, x / a) - start) % (2 * np.pi)
            line = line * (angle < end - start)
        self.mask[box] = np.maximum(self.mask[box], line * alpha)

    def square(self, cx, cy, half, width, alpha=1.):
        c = self.c
        box, u, v = self.box(cx - half - width * 2, cy - half - width * 2, cx + half + width * 2, cy + half + width * 2)
        if box is None:
            return
        d = np.abs(np.maximum(np.abs(u - cx), np.abs(v - cy)) - half)
        self.mask[box] = np.maximum(self.mask[box], smoothstep(width + c.px, width - c.px, d) * alpha)

    def line(self, x0, y0, x1, y1, width, alpha=1.):
        layer = np.zeros_like(self.mask)
        self.c.segment(layer, x0, y0, x1, y1, width, width)
        self.mask = np.maximum(self.mask, layer * alpha)

    def box(self, x0, y0, x1, y1):
        c = self.c
        xa, xb = (int(np.clip(t * c.height, 0, c.width)) for t in (x0, x1))
        ya, yb = (int(np.clip(t * c.height, 0, c.height)) for t in (y0, y1))
        if xa >= xb or ya >= yb:
            return None, None, None
        box = np.s_[ya:yb, xa:xb]
        return box, c.u[box], c.v[box]


def astrolabe(c, lines, cx, cy, r, w):
    """Concentric rings, a ring of ticks, and a few heavier arcs."""
    for scale, alpha in ((1, 1), (.82, .7), (.64, .5), (.36, .8), (1.16, .35)):
        lines.ellipse(cx, cy, r * scale, r * scale, 0, w, alpha)
    for i in range(120):
        angle = i / 120 * 2 * np.pi
        long = .06 if i % 10 == 0 else .025
        x0, y0 = cx + np.cos(angle) * r, cy + np.sin(angle) * r
        x1, y1 = cx + np.cos(angle) * r * (1 - long), cy + np.sin(angle) * r * (1 - long)
        lines.line(x0, y0, x1, y1, w * .8, .8)
    for i in range(6):
        angle = i / 6 * np.pi + .3
        lines.line(cx + np.cos(angle) * r * .36, cy + np.sin(angle) * r * .36,
                   cx + np.cos(angle) * r * 1.16, cy + np.sin(angle) * r * 1.16, w * .6, .45)
    arcs = np.zeros_like(lines.mask)
    heavy = Lines(c)
    for scale, start, span in ((.9, .4, 1.3), (.72, 3.4, .8), (1.08, 2.1, .5)):
        heavy.ellipse(cx, cy, r * scale, r * scale, 0, w * 6, 1, start, start + span)
    arcs = np.maximum(arcs, heavy.mask)
    return arcs


def spheres(c, image, points, light, shadow):
    """Small shaded balls lit from the upper left."""
    for x, y, r in points:
        pad = r + 3 * c.px
        xa, xb = (int(np.clip(t * c.height, 0, c.width)) for t in (x - pad, x + pad))
        ya, yb = (int(np.clip(t * c.height, 0, c.height)) for t in (y - pad, y + pad))
        if xa >= xb or ya >= yb:
            continue
        box = np.s_[ya:yb, xa:xb]
        dx, dy = (c.u[box] - x) / r, (c.v[box] - y) / r
        d = np.hypot(dx, dy)
        cover = smoothstep(1 + c.px / r, 1 - c.px / r, d)
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        lit = np.clip(-dx * .5 - dy * .6 + nz * .62, 0, 1)
        shade = mix(shadow, light, (lit ** .8)[..., None]) + light * (smoothstep(.75, 1, lit) * .6)[..., None]
        image[box] = mix(image[box], shade, cover[..., None])
    return image


def crystal(c, image, cx, cy, r, colour):
    """A star of sharp shards, dark glass edged with the crystal's colour."""
    shards = np.zeros((c.height, c.width), np.float32)
    edges = np.zeros_like(shards)
    for i in range(14):
        angle = i / 14 * 2 * np.pi + c.rng.uniform(-.12, .12)
        length = r * (1 if i % 2 == 0 else .62) * c.rng.uniform(.8, 1.1)
        width = r * .16
        tip = cx + np.cos(angle) * length, cy + np.sin(angle) * length
        layer = np.zeros_like(shards)
        c.segment(layer, cx, cy, *tip, width, c.px)
        shards = np.maximum(shards, layer)
        side = np.zeros_like(shards)
        c.segment(side, cx + np.cos(angle + .5) * width * .7, cy + np.sin(angle + .5) * width * .7, *tip, c.px * 2.5,
                  c.px * .5)
        edges = np.maximum(edges, side * c.rng.uniform(.6, 1))
    facets = fbm(c.rng, c.u * 40, c.v * 40, 2, 1)
    glass = mix(linear("#07060f"), colour * .35, (facets ** 2 * shards)[..., None])
    image = mix(image, glass, shards[..., None])
    return image + colour * (edges * 1.6 + blur(edges, 6 * c.k) * 1.2)[..., None]


def cosmos(look, size):
    c = Canvas(look, size)
    void, cobalt, mist, light = c.pal[:4]
    chart = c.has("chart")
    cx, cy = c.sun_x, c.sun_y
    d = np.hypot(c.u - cx, c.v - cy)

    # The field: void at the edges, cobalt around the light, mist where it is brightest
    if chart:
        image = mix(light, mist, (smoothstep(.2, 1.4, d) * .6)[..., None])
        image = mix(image, cobalt, (np.exp(-(d / .5) ** 2) * .12)[..., None])
    else:
        haze = fbm(c.rng, c.u * 1.6, c.v * 1.6, 5, 1)
        t = np.clip(np.exp(-(d / .62) ** 2) * (.7 + .6 * haze), 0, 1)
        image = mix(void, cobalt, (t ** 1.4)[..., None])
        image = image * (1 - smoothstep(.5, 1.3, d) * .5)[..., None]
        image = mix(image, mist, (np.exp(-(d / .22) ** 2) * .55)[..., None])
        image = c.stars(image, .9988, 0)

    ink = cobalt if chart else light
    lines = Lines(c)
    w = .0009
    # Orbits through the scene, tilted like a system seen from above
    for i in range(5):
        a = c.rng.uniform(.35, .95)
        lines.ellipse(cx, cy, a, a * c.rng.uniform(.2, .45), c.rng.uniform(-.5, .2), w, c.rng.uniform(.35, .7))
    arcs = astrolabe(c, lines, cx + (.45 if chart else -.62) * (c.aspect / 1.78), cy + .08, .3, w) \
        if not c.has("crystal") else np.zeros_like(lines.mask)

    # The constellation: spheres along the orbits, hairlines between neighbours, markers around a few
    points = []
    for _ in range(46):
        angle, a = c.rng.uniform(0, 2 * np.pi), c.rng.uniform(.25, .95)
        x, y = cx + np.cos(angle) * a, cy + np.sin(angle) * a * c.rng.uniform(.25, .5)
        points.append((x, y, c.rng.uniform(.004, .014) * (1 + 1.5 * (c.rng.random() < .1))))
    for i, (x, y, _) in enumerate(points):
        near = sorted(points, key=lambda p: np.hypot(p[0] - x, p[1] - y))[1:3]
        for nx, ny, _ in near:
            if c.rng.random() < .55:
                lines.line(x, y, nx, ny, w * .6, .45)
    for x, y, r in points[:12]:
        lines.square(x, y, r + .01, w * .8, .9)

    image = mix(image, ink, np.clip(lines.mask * (1 if chart else .8), 0, 1)[..., None])
    image = mix(image, cobalt if not chart else mix(cobalt, void, .2), np.clip(arcs, 0, 1)[..., None])

    if c.has("beam"):
        # A shaft of light through the scene, bright at its heart and fringed with cobalt
        angle = -1.1
        across = np.abs(-(c.u - cx) * np.sin(angle) + (c.v - cy) * np.cos(angle))
        along = (c.u - cx) * np.cos(angle) + (c.v - cy) * np.sin(angle)
        fade = np.exp(-np.abs(along) / .9)
        image = image + light * (np.exp(-(across / .006) ** 2) * 2.2 * fade)[..., None]
        image = image + mix(cobalt, light, .4) * (np.exp(-(across / .05) ** 2) * .5 * fade)[..., None]
    if c.has("eclipse"):
        image = c.glow(image, cx, cy, light, .3, .5)
        image = c.glow(image, cx, cy, mist, .09, 1.4)
        disc, _ = c.disc(cx, cy, .07)
        rim = np.exp(-((d - .07) / .004) ** 2)
        surface = mix(void * 1.4, cobalt * .5, smoothstep(.4, .8, fbm(c.rng, c.u * 14, c.v * 14, 4, 1))[..., None] * .5)
        image = mix(image, surface, disc[..., None]) + light * (rim * 2.5)[..., None]
    if c.has("crystal"):
        image = c.glow(image, cx, cy, mist, .4, .25)
        image = crystal(c, image, cx, cy, .2, c.pal[4])
    if c.has("horizon"):
        # A pale plain at the bottom, white under a cobalt night
        ground = smoothstep(.76, .84, c.v + fbm(c.rng, c.u * 2, c.v * 0, 3, 1) * .02)
        plain = mix(mist, light, smoothstep(.8, 1, c.v)[..., None])
        image = mix(image, plain, ground[..., None])
        image = image + light * (np.exp(-((c.v - .79) / .02) ** 2) * .6)[..., None]

    image = spheres(c, image, points, cobalt * .9 + light * .1 if chart else light,
                    mix(cobalt, void, .3) if chart else mix(cobalt, void, .4) * 1.4)

    # Overexposed light spills, and its edges split a little, as through an old lens
    bright = np.clip(image.max(axis=2) - (.85 if chart else .6), 0, None)
    image = image + blur(bright, 26 * c.k)[..., None] * (mist if chart else mix(cobalt, light, .5)) * .9
    shift = max(1, round(2 * c.k))
    image[..., 0] = np.roll(image[..., 0], shift, axis=1)
    image[..., 2] = np.roll(image[..., 2], -shift, axis=1)
    return c.finish(image)


RENDER = {"cosmos": cosmos}
