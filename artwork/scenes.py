"""Scenes drawn as flat layers, back to front: block lands, foggy woods, neon cities, peaks,
seas, dreamscapes and space. A look's `glass` tuple is the scene's palette (listed in each
function) and its `options` switch extras on."""
import numpy as np
from PIL import Image

from fields import blur, fbm, linear, smoothstep

BASE = 1080   # pixel sizes below are given for this height and scaled to the real one
RAINBOW = ("#ff8fa3", "#ffc48a", "#fff1a0", "#a8eeb4", "#9fd2ff", "#c6a8ff")


def mix(a, b, t):
    return a + (b - a) * t


def hash2(i, j, seed):
    """Repeatable noise in 0..1 for integer cells."""
    h = (i.astype(np.int64) * 73856093) ^ (j.astype(np.int64) * 19349663) ^ (seed * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h >> 8) & 0xffff).astype(np.float32) / 65535


class Canvas:
    def __init__(self, look, size):
        self.look = look
        self.width, self.height = size
        self.k = self.height / BASE
        self.px = 1 / self.height
        self.rng = np.random.default_rng(look.seed)
        yy, xx = np.mgrid[0:self.height, 0:self.width].astype(np.float32)
        self.u, self.v = xx / self.height, yy / self.height
        self.aspect = self.width / self.height
        self.x = self.u[0]
        self.pal = [linear(c) for c in look.glass]
        self.sun_x, self.sun_y = look.sun[0] * self.aspect, look.sun[1]
        self.sun_color = linear(look.sun_color)
        self.cloud = [linear(c) for c in look.cloud]
        self.horizon_color = linear(look.sky[1])

    def has(self, option):
        return option in self.look.options

    def sky(self, horizon):
        top = linear(self.look.sky[0])
        return mix(top, self.horizon_color, np.clip(self.v / horizon, 0, 1)[..., None] ** 1.2)

    def glow(self, image, x, y, color, radius, strength):
        d = np.hypot(self.u - x, self.v - y)
        return image + color * (np.exp(-(d / radius) ** 2) * strength)[..., None]

    def stars(self, image, density=.9993, fade=1.3):
        grid = (BASE, round(BASE * self.aspect))
        points = (self.rng.random(grid) > density) * self.rng.random(grid) ** 2
        rows = np.arange(self.height) * BASE // self.height
        cols = np.arange(self.width) * grid[1] // self.width
        points = points[rows][:, cols] * np.clip(1 - self.v * fade, 0, 1)
        return image + blur(points.astype(np.float32), self.k)[..., None] * 5

    def disc(self, cx, cy, r):
        d = np.hypot(self.u - cx, self.v - cy)
        return smoothstep(r + self.px, r - self.px, d), d

    def ridge(self, base, amp, freq, octaves, sharp=False):
        n = fbm(self.rng, self.x, self.x * 0 + self.rng.uniform(0, 50), octaves, freq)
        if sharp:
            n = 1 - np.abs(n * 2 - 1)
        n = (n - n.min()) / (n.max() - n.min() + 1e-6)
        return base - amp * (n - .5) * 2

    def below(self, top):
        """Coverage of everything under a per-column edge."""
        return smoothstep(-self.px, self.px, self.v - top[None, :])

    def segment(self, mask, x0, y0, x1, y1, w0, w1):
        """Draw a tapered line into mask, in picture heights."""
        pad = max(w0, w1) + 2 * self.px
        xa, xb = (int(np.clip(t * self.height, 0, self.width)) for t in (min(x0, x1) - pad, max(x0, x1) + pad))
        ya, yb = (int(np.clip(t * self.height, 0, self.height)) for t in (min(y0, y1) - pad, max(y0, y1) + pad))
        if xa >= xb or ya >= yb:
            return
        box = np.s_[ya:yb, xa:xb]
        du, dv, dx, dy = self.u[box] - x0, self.v[box] - y0, x1 - x0, y1 - y0
        t = np.clip((du * dx + dv * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        d = np.hypot(du - t * dx, dv - t * dy)
        w = w0 + (w1 - w0) * t
        mask[box] = np.maximum(mask[box], smoothstep(w + self.px, w - self.px, d))

    def flakes(self, image, count, color, size=(.6, 3.0), alpha=.9):
        layer = np.zeros((self.height, self.width), np.float32)
        xs = (self.rng.random(count) * self.width).astype(int)
        ys = (self.rng.random(count) * self.height).astype(int)
        layer[ys, xs] = self.rng.uniform(.3, 1, count)
        out = np.zeros_like(layer)
        for radius in size:
            out = np.maximum(out, blur(layer * (self.rng.random(layer.shape) > .5), radius * self.k) * radius * 2)
        return mix(image, color, np.clip(out * alpha, 0, 1)[..., None])

    def finish(self, image):
        image = np.clip(image, 0, 1) ** (1 / 2.2)
        grain = self.rng.normal(0, .004, (self.height, self.width, 1)).astype(np.float32)
        return Image.fromarray((np.clip(image + grain, 0, 1) * 255).astype(np.uint8))


# Blocks ------------------------------------------------------------------------------

def blocks(look, size):
    """A land of square blocks. Palette: grass, dirt, stone, ore, water, trunk, leaves.
    Options: trees, lava (water glows and is opaque)."""
    c = Canvas(look, size)
    image = c.sky(.75)
    if look.stars:
        image = c.stars(image)
    s = .075
    square = np.maximum(np.abs(c.u - c.sun_x), np.abs(c.v - c.sun_y))
    image = c.glow(image, c.sun_x, c.sun_y, c.sun_color, .3, .15 if look.dark else .3)
    image = mix(image, c.sun_color * 1.1, smoothstep(s + c.px, s - c.px, square)[..., None])

    # Distant hills in small hazy blocks
    far = 40
    rows, cols = np.arange(c.height) * far // c.height, np.arange(c.width) * far // c.height
    heights = np.floor((.55 + (fbm(c.rng, np.arange(cols[-1] + 1) / 9, np.zeros(cols[-1] + 1), 3, 1) - .5) * .35) * far)
    hill = (rows[:, None] >= heights[cols][None, :]).astype(np.float32)
    image = mix(image, mix(c.pal[2], c.horizon_color, .6), hill[..., None])

    # The near land, built as a grid of cells
    R = 18
    rows, cols = np.arange(c.height) * R // c.height, np.arange(c.width) * R // c.height
    C = cols[-1] + 1
    top = np.floor(R * (.64 + (fbm(c.rng, np.arange(C) / 7, np.zeros(C), 3, 1) - .5) * .5)).astype(int)
    water = int(R * .72)
    cells = np.zeros((R, C), np.int8)
    ore = c.rng.random((R, C)) > .93
    for x in range(C):
        t = top[x]
        if t > water:
            cells[water:t, x] = 5
        cells[t:, x] = 3
        cells[t + 1:t + 4, x] = 2
        cells[t, x] = 2 if t > water else 1
        cells[t + 4:, x][ore[t + 4:, x]] = 4
    if c.has("trees"):
        x = int(c.rng.integers(2, 6))
        while x < C - 2:
            t = top[x]
            if t <= water and t > 6:
                trunk = int(c.rng.integers(3, 5))
                cells[t - trunk:t, x] = 6
                crown = t - trunk
                for dy, half in ((-2, 1), (-1, 2), (0, 2), (1, 2)):
                    row = crown + dy
                    for dx in range(-half, half + 1):
                        if 0 <= row < R and 0 <= x + dx < C and cells[row, x + dx] == 0:
                            cells[row, x + dx] = 7
            x += int(c.rng.integers(5, 11))
    for _ in range(int(C / 4)):   # flat clouds
        w, cx, cy = int(c.rng.integers(3, 8)), int(c.rng.integers(0, C)), int(c.rng.integers(1, 5))
        for row in range(cy, cy + int(c.rng.integers(1, 3))):
            seg = cells[row, cx:cx + w]
            seg[seg == 0] = 8

    mat = cells[rows[:, None], cols[None, :]]
    trow = (np.arange(c.height) * R * 8 // c.height)
    tcol = (np.arange(c.width) * R * 8 // c.height)
    noise = hash2(trow[:, None], tcol[None, :], look.seed)
    sub_row = (trow % 8)[:, None]
    shade = (.82 + .3 * noise) * np.where((sub_row == 7) | ((tcol % 8)[None, :] == 7), .82, 1)
    colors = [np.zeros(3, np.float32), c.pal[0], c.pal[1], c.pal[2], c.pal[3], c.pal[4], c.pal[5], c.pal[6],
              c.cloud[2]]
    table = np.stack(colors)
    solid = table[mat] * shade[..., None]
    grass = (mat == 1) & ((sub_row < 3) | ((sub_row < 5) & (noise > .55)))
    solid = np.where(((mat == 1) & ~grass)[..., None], c.pal[1] * shade[..., None], solid)
    leaves = mat == 7
    solid = np.where(leaves[..., None], c.pal[6] * (.6 + .6 * noise)[..., None], solid)
    lava = c.has("lava")
    for m, alpha in ((1, 1), (2, 1), (3, 1), (4, 1), (6, 1), (7, 1), (8, .85), (5, 1 if lava else .72)):
        layer = mat == m
        if m == 8:
            colour = np.where((sub_row >= 6)[..., None], c.cloud[1], c.cloud[2])
            image = mix(image, colour, (layer * alpha)[..., None])
        elif m == 5:
            colour = c.pal[4] * (.9 + .25 * noise)[..., None] if lava else c.pal[4] * np.where(sub_row == 0, 1.35, 1)[..., None]
            image = mix(image, colour, (layer * alpha)[..., None])
        else:
            image = np.where(layer[..., None], solid, image)
    if lava:
        glow = blur(((mat == 5) | (mat == 4)).astype(np.float32), 40 * c.k)
        image += c.pal[4] * (glow * .6)[..., None]
    return c.finish(image)


# Foggy woods ---------------------------------------------------------------------------

def tree(c, mask, x, y, angle, length, width, depth):
    x1, y1 = x + np.sin(angle) * length, y - np.cos(angle) * length
    c.segment(mask, x, y, x1, y1, width, width * .65)
    if depth == 0:
        return
    for _ in range(int(c.rng.integers(2, 4))):
        turn = c.rng.uniform(.25, .8) * c.rng.choice([-1, 1])
        tree(c, mask, x1, y1, angle + turn, length * c.rng.uniform(.55, .8), width * .62, depth - 1)


def woods(look, size):
    """Bare trees in rolling fog under a big moon. Palette: silhouette, horizon glow.
    Options: embers."""
    c = Canvas(look, size)
    image = c.sky(.8)
    if look.stars:
        image = c.stars(image)
    moon, d = c.disc(c.sun_x, c.sun_y, .085)
    image = c.glow(image, c.sun_x, c.sun_y, c.sun_color, .35, .35)
    craters = fbm(c.rng, c.u * 3, c.v * 3, 4, 4)
    image = mix(image, c.sun_color * (.85 + .3 * craters)[..., None], moon[..., None])
    image = c.glow(image, c.aspect * c.rng.uniform(.25, .75), .9, c.pal[1], .45, .35)
    for depth in range(3):
        mask = c.below(c.ridge(.82 + .05 * depth, .025 + .01 * depth, 1.5, 3))
        count = (12, 7, 4)[depth]
        for i in range(count):
            x = (i + c.rng.uniform(.1, .9)) / count * c.aspect * 1.05
            height = c.rng.uniform(.25, .4) * (1 + .5 * depth)
            tree(c, mask, x, 1.05, c.rng.normal(0, .08), height * .5, .004 * (1 + 1.6 * depth) * c.rng.uniform(.8, 1.3), 4)
        color = mix(c.pal[0], c.cloud[1], (.6, .3, 0)[depth])
        image = mix(image, color, mask[..., None])
        f = fbm(c.rng, c.u * 1.2 + depth * 3, c.v * 5, 5, 1.5)
        band = np.exp(-((c.v - (.74 + .08 * depth)) / .14) ** 2)
        image = mix(image, c.cloud[1], (smoothstep(.35, .8, f) * band * .55)[..., None])
    image = mix(image, c.cloud[1], (smoothstep(.82, 1.05, c.v) * .45)[..., None])
    if c.has("embers"):
        image = c.flakes(image, int(500 * c.aspect), c.pal[1] * 3, (.6, 1.6))
    return c.finish(image)


# Neon city ----------------------------------------------------------------------------

def skyline(c, base, low, high, wide):
    top = np.full(c.width, base, np.float32)
    x = -.05
    while x < c.aspect:
        w = c.rng.uniform(*wide)
        a, b = int(max(x, 0) * c.height), int(min(x + w, c.aspect) * c.height)
        h = c.rng.uniform(low, high) * c.rng.choice([1, 1, 1.6])
        top[a:b] = base - h
        if c.rng.random() < .25:
            m = (a + b) // 2
            top[m:m + max(1, int(2 * c.k))] = base - h - c.rng.uniform(.03, .08)
        x += w + c.rng.uniform(0, .01)
    return top


def neon(look, size):
    """A skyline at the edge of a glowing grid. Palette: sun bottom, window, window, grid, building.
    Options: rain."""
    c = Canvas(look, size)
    h0 = .64
    image = c.sky(h0)
    if look.stars:
        image = c.stars(image, .9995, 1.8)
    r = .21
    sun, _ = c.disc(c.sun_x, c.sun_y, r)
    t = np.clip((c.v - (c.sun_y - r)) / (2 * r), 0, 1)[..., None]
    below = np.clip((c.v - c.sun_y) / r, 0, 1)
    gaps = (np.mod((c.v - c.sun_y) / .028, 1) < below * .6) & (c.v > c.sun_y)
    image = c.glow(image, c.sun_x, c.sun_y, c.pal[0], .5, .35)
    image = mix(image, mix(c.sun_color, c.pal[0], t) * 1.15, (sun * ~gaps)[..., None])
    for depth, (low, high, wide) in enumerate(((.08, .22, (.04, .09)), (.04, .16, (.03, .07)))):
        top = skyline(c, h0, low, high, wide)
        mask = c.below(top) * (c.v <= h0 + c.px)
        building = mix(c.pal[4], c.horizon_color, .45 if depth == 0 else .0)
        image = mix(image, building, mask[..., None])
        if depth == 1:
            size_x, size_y = .011, .015
            cx, cy = np.floor(c.u / size_x), np.floor(c.v / size_y)
            fx, fy = np.mod(c.u / size_x, 1), np.mod(c.v / size_y, 1)
            lit = hash2(cx, cy, look.seed) > .62
            which = hash2(cx, cy, look.seed + 1) > .5
            window = (fx > .25) & (fx < .75) & (fy > .3) & (fy < .7) & lit & (c.v < top[None, :] - .01)
            colour = np.where(which[..., None], c.pal[1], c.pal[2])
            image = mix(image, colour, (window * mask * .9)[..., None])
    # Floor with a perspective grid
    floor = smoothstep(h0 - c.px, h0 + c.px, c.v)
    depth = np.maximum(c.v - h0, 1e-3)
    image = mix(image, mix(c.horizon_color * .5, c.pal[4] * .6, np.clip(depth / .25, 0, 1)[..., None]), floor[..., None])
    z = .12 / depth
    across = np.abs(np.mod(z + .5, 1) - .5) * depth / .12 * depth   # distance in picture heights
    along = (c.u - c.sun_x) / depth
    side = np.abs(np.mod(along / .9 + .5, 1) - .5) * .9 * depth
    lines = np.maximum(np.exp(-(across / (1.2 * c.px)) ** 2), np.exp(-(side / (1.2 * c.px)) ** 2))
    lines *= np.clip(depth / .04, 0, 1)
    glow_lines = blur(lines.astype(np.float32), 6 * c.k)
    image += c.pal[3] * ((lines * .9 + glow_lines * 1.2) * floor)[..., None]
    image += c.pal[0] * (np.exp(-((c.v - h0) / .01) ** 2) * .5)[..., None]
    if c.has("rain"):
        lane = np.floor((c.u + c.v * .2) * 260)
        offset = hash2(lane, lane * 0, look.seed + 5)
        drop = (np.mod(c.v * 2.2 + offset * 7, 1) < .07) & (hash2(lane, lane * 0 + 3, look.seed) > .6)
        image = mix(image, c.cloud[2], (drop * .22)[..., None])
    return c.finish(image)


# Peaks --------------------------------------------------------------------------------

def peaks(look, size):
    """Ranges of mountains. Palette: one colour per range, far to near.
    Options: snow (caps), snowfall, aurora, dunes (soft sand ridges)."""
    c = Canvas(look, size)
    image = c.sky(.7)
    if look.stars:
        image = c.stars(image)
    if c.has("aurora"):
        for i, colour in enumerate((c.cloud[0], c.cloud[1])):
            curve = .22 + .1 * np.sin(c.x * 2.1 + i * 1.7) + .05 * (fbm(c.rng, c.x, c.x * 0 + i, 3, 2) - .5)
            above = curve[None, :] - c.v
            curtain = smoothstep(0, .02, above) * np.exp(-np.maximum(above, 0) / .14)
            rays = .55 + .45 * fbm(c.rng, c.u * 9, c.v * .3 + i, 3, 3)
            image += colour * (curtain * rays * .55)[..., None]
    sun, _ = c.disc(c.sun_x, c.sun_y, .05)
    image = c.glow(image, c.sun_x, c.sun_y, c.sun_color, .4, .35)
    image = mix(image, c.sun_color, sun[..., None])
    dunes = c.has("dunes")
    count = len(c.pal)
    for i, colour in enumerate(c.pal):
        depth = i / max(count - 1, 1)
        base, amp = .50 + .34 * depth, (.05 if dunes else .14) - .04 * depth
        top = c.ridge(base, amp, (.6 if dunes else 1.0) + .5 * depth, 2 if dunes else 6, sharp=not dunes)
        mask = c.below(top)
        width = max(3, int(.03 * c.height))
        slope = np.gradient(np.convolve(np.pad(top, width, mode="edge"), np.ones(width) / width, "same")[width:-width]) * c.height
        lit = np.clip(.5 - slope * (2.5 if dunes else .8), 0, 1)[None, :]
        below_edge = np.clip((c.v - top[None, :]) / .35, 0, 1)
        lit = .5 + (lit - .5) * np.exp(-np.maximum(c.v - top[None, :], 0) / .06)   # light the faces near the crest
        shade = (.65 + .6 * lit) * (1 - .35 * below_edge)
        body = colour * shade[..., None]
        if c.has("snow"):
            height = np.clip((base - top) / (2 * amp), 0, 1)[None, :]
            depth_snow = height * .09 * (.6 + .8 * fbm(c.rng, c.u * 3, c.v * 3, 3, 3))
            snow = smoothstep(.004, 0, (c.v - top[None, :]) - depth_snow)
            body = mix(body, c.cloud[2] * (.7 + .4 * lit)[..., None], snow[..., None])
        if dunes:
            crest = np.exp(-((c.v - top[None, :]) / .006) ** 2) * .35
            body += (1 - body) * crest[..., None]
        haze = (1 - depth) * (.35 if dunes else .5)
        body = mix(body, c.horizon_color, haze)
        image = mix(image, body, mask[..., None])
        mist = smoothstep(.45, .8, fbm(c.rng, c.u * .8 + i, c.v * 4, 4, 1.5))
        image = mix(image, c.horizon_color, (mist * np.exp(-((c.v - base - .05) / .06) ** 2) * .35)[..., None])
    if c.has("snowfall"):
        image = c.flakes(image, int(2600 * c.aspect), c.cloud[2])
    return c.finish(image)


# Sea ----------------------------------------------------------------------------------

def palm(c, mask, x, lean):
    points, top = 14, .32 + c.rng.uniform(0, .08)
    px, py = x, 1.05
    for i in range(1, points + 1):
        t = i / points
        nx, ny = x + lean * t * t, 1.05 - (1.05 - top) * t
        c.segment(mask, px, py, nx, ny, .014 * (1 - t * .5), .014 * (1 - t * .5))
        px, py = nx, ny
    for k in range(8):
        angle = -np.pi + k * np.pi / 7 + c.rng.uniform(-.15, .15)
        fx, fy = px, py
        length = c.rng.uniform(.16, .24)
        for j in range(1, 9):
            t = j / 8
            nx = px + np.cos(angle) * length * t
            ny = py + np.sin(angle) * length * t * .5 + .12 * t * t
            c.segment(mask, fx, fy, nx, ny, .012 * (1 - t) + .002, .012 * (1 - t) + .001)
            fx, fy = nx, ny


def sea(look, size):
    """Open sea, a sun path and a beach. Palette: sea far, sea near, sand, silhouette.
    Options: palms."""
    c = Canvas(look, size)
    h0 = .58
    image = c.sky(h0)
    if look.stars:
        image = c.stars(image)
    wisps = fbm(c.rng, c.u * .5, c.v * 5, 5, 1.5)
    image = mix(image, c.cloud[2], (smoothstep(.5, .8, wisps) * np.clip(1 - np.abs(c.v - .28) / .25, 0, 1) * .5)[..., None])
    sun, _ = c.disc(c.sun_x, c.sun_y, .055)
    image = c.glow(image, c.sun_x, c.sun_y, c.sun_color, .45, .45)
    image = mix(image, c.sun_color * 1.2, (sun * (c.v < h0))[..., None])
    depth = np.maximum(c.v - h0, 0)
    water = mix(c.pal[0], c.pal[1], np.clip(depth / .35, 0, 1)[..., None] ** .7)
    water = mix(water, c.horizon_color, (np.exp(-depth / .02) * .6)[..., None])
    waves = fbm(c.rng, c.u * 2.5, np.sqrt(depth) * 60, 4, 1)
    water *= (1 + (waves - .5) * .25)[..., None]
    path = np.exp(-((c.u - c.sun_x) / (.03 + depth * .7)) ** 2)
    sparkle = smoothstep(.6, .72, fbm(c.rng, c.u * 25, np.sqrt(depth) * 400, 3, 1))
    water += c.sun_color * (path * (sparkle * .9 + .12))[..., None]
    image = mix(image, water, smoothstep(h0 - c.px, h0 + c.px, c.v)[..., None])
    shore = c.ridge(.88, .04, .8, 2) + .03 * c.x / c.aspect
    sand = c.below(shore)
    grain = fbm(c.rng, c.u * 20, c.v * 20, 3, 2)
    ground = c.pal[2] * (.9 + .2 * grain)[..., None]
    ground = mix(ground * .78, ground, smoothstep(0, .025, c.v - shore[None, :])[..., None])
    image = mix(image, ground, sand[..., None])
    foam = np.exp(-((c.v - shore[None, :] + .003) / .004) ** 2) * (.6 + .4 * grain)
    image = mix(image, c.cloud[2], (foam * .85)[..., None])
    if c.has("palms"):
        mask = np.zeros((c.height, c.width), np.float32)
        palm(c, mask, c.aspect * .05, .10)
        palm(c, mask, c.aspect * .15, .16)
        image = mix(image, c.pal[3], mask[..., None])
    return c.finish(image)


# Dreamscape ---------------------------------------------------------------------------

def puff(c, image, cx, cy, width):
    for _ in range(9):
        r = width * c.rng.uniform(.15, .3)
        x, y = cx + c.rng.uniform(-.5, .5) * width, cy - c.rng.uniform(0, .2) * width
        disc, _ = c.disc(x, y, r)
        disc *= c.v < cy + r * .25
        lit = np.clip((y + r - c.v) / (2 * r), 0, 1)
        image = mix(image, mix(c.cloud[1], c.cloud[2], lit[..., None]), disc[..., None])
    return image


def dream(look, size):
    """A pastel sky over an endless floor. Palette: floor, floor, water, door, bubbles...
    Options: rainbow, pool (tiles under water), door."""
    c = Canvas(look, size)
    h0 = .6
    image = c.sky(h0)
    if look.stars:
        image = c.stars(image, .9996)
    image = c.glow(image, c.sun_x, c.sun_y, c.sun_color, .5, .4)
    if c.has("rainbow"):
        d = np.hypot(c.u - c.aspect * .5, c.v - h0 - .1)
        t = (d - .55) / .12
        index = np.clip(np.floor(t * len(RAINBOW)), 0, len(RAINBOW) - 1).astype(int)
        band = smoothstep(-.05, .05, t) * smoothstep(1.05, .95, t) * (c.v < h0)
        image = mix(image, np.stack([linear(h) for h in RAINBOW])[index], (band * .45)[..., None])
    for _ in range(5):
        image = puff(c, image, c.rng.uniform(0, c.aspect), c.rng.uniform(.18, .48), c.rng.uniform(.18, .34))
    depth = np.maximum(c.v - h0, 1e-3)
    z, side = .25 / depth, (c.u - c.aspect * .5) / depth * .25
    pool = c.has("pool")
    scale = 3.0 if pool else 1.0
    check = (np.floor(side * scale) + np.floor(z * scale)) % 2
    floor = mix(c.pal[0], c.pal[1], check[..., None])
    if pool:
        grout = np.minimum(np.abs(np.mod(side * scale + .5, 1) - .5), np.abs(np.mod(z * scale + .5, 1) - .5))
        floor = mix(c.cloud[2], floor, smoothstep(.01, .05, grout)[..., None])
        caustic = 1 - np.abs(fbm(c.rng, side * 2, z * 2, 4, 1) * 2 - 1)
        floor = mix(floor, c.pal[2], .5) + c.cloud[2] * (smoothstep(.95, .99, caustic) * .3)[..., None]
    floor = mix(floor, c.horizon_color, np.exp(-depth / .05)[..., None])
    image = mix(image, floor, smoothstep(h0 - c.px, h0 + c.px, c.v)[..., None])
    if c.has("door"):
        x0, x1, y0, y1 = c.aspect * .66, c.aspect * .66 + .085, h0 + .02 - .2, h0 + .02
        shadow = (c.v > y1) & (c.v < y1 + .08) & (c.u > x0 + (c.v - y1) * 1.2) & (c.u < x1 + (c.v - y1) * 1.2)
        image = mix(image, image * .7, (shadow * .6)[..., None])
        frame = (c.u > x0) & (c.u < x1) & (c.v > y0) & (c.v < y1)
        inner = (c.u > x0 + .008) & (c.u < x1 - .008) & (c.v > y0 + .008) & (c.v < y1)
        image = mix(image, c.pal[3], frame[..., None].astype(np.float32))
        image = mix(image, c.sun_color * 1.3, inner[..., None].astype(np.float32))
        image = c.glow(image, (x0 + x1) / 2, (y0 + y1) / 2, c.sun_color, .12, .35)
    for i in range(7):
        r = c.rng.uniform(.015, .05)
        bx, by = c.rng.uniform(0, c.aspect), c.rng.uniform(.1, h0 - .05)
        disc, d = c.disc(bx, by, r)
        colour = c.pal[4 + i % max(len(c.pal) - 4, 1)] if len(c.pal) > 4 else c.cloud[2]
        rim = np.exp(-((d / r - .95) / .06) ** 2) * .6
        spot = np.exp(-((c.u - bx + r * .35) ** 2 + (c.v - by + r * .4) ** 2) / (r * .25) ** 2)
        image = mix(image, colour, (disc * .35)[..., None])
        image += (1 - image) * ((rim + spot * .8) * disc)[..., None]
    return c.finish(image)


# Space --------------------------------------------------------------------------------

def space(look, size):
    """Nebula and a planet. Palette: nebula, nebula, planet, planet band, atmosphere.
    Options: rings, eclipse."""
    c = Canvas(look, size)
    image = c.sky(1.0)
    n1 = fbm(c.rng, c.u * 1.2, c.v * 1.2, 6, 1.5)
    n2 = fbm(c.rng, c.u * 1.5 + 4, c.v * 1.5, 6, 1.5)
    image += c.pal[0] * (smoothstep(.45, .85, n1) * .7)[..., None]
    image += c.pal[1] * (smoothstep(.5, .9, n2) * .6)[..., None]
    image = c.stars(image, .9985, 0)
    image = c.stars(image, .99995, 0)
    r = .3
    cx, cy = c.sun_x, c.sun_y
    disc, d = c.disc(cx, cy, r)
    dx, dy = (c.u - cx) / r, (c.v - cy) / r
    nz = np.sqrt(np.clip(1 - dx * dx - dy * dy, 0, 1))
    if c.has("eclipse"):
        image = c.glow(image, cx, cy, c.sun_color, r * 1.25, 1.2)
        ring = np.exp(-((d - r) / .008) ** 2)
        image += c.sun_color * (ring * 1.5)[..., None]
        image = mix(image, c.pal[2] * .05, disc[..., None])
        return c.finish(image)
    light = np.clip(-dx * .6 - dy * .45 + nz * .65, 0, 1)
    bands = np.sin((dy + .08 * fbm(c.rng, c.u * 4, c.v * 12, 4, 2)) * 18) * .5 + .5
    surface = mix(c.pal[2], c.pal[3], (bands * .7)[..., None]) * (.05 + light)[..., None]
    rim = np.exp(-((d - r) / .012) ** 2) * np.clip(-dx * .5 - dy * .5 + .4, 0, 1)
    image = c.glow(image, cx, cy, c.pal[4], r * 1.15, .25)
    if c.has("rings"):
        rx, ry = (c.u - cx), (c.v - cy) * 3.2
        e = np.hypot(rx * .95 + ry * .3, ry * .95 - rx * .3) / r
        ring = smoothstep(1.35, 1.45, e) * smoothstep(2.2, 2.0, e) * (.55 + .45 * np.sin(e * 40))
        back = ring * (ry * .95 - rx * .3 < 0)
        image = mix(image, c.pal[3] * .8, (back * .7)[..., None])
        image = mix(image, surface, disc[..., None])
        image = mix(image, c.pal[3] * .9, ((ring - back) * .8)[..., None])
    else:
        image = mix(image, surface, disc[..., None])
    image += c.pal[4] * (rim * .9)[..., None]
    return c.finish(image)


RENDER = {"blocks": blocks, "woods": woods, "neon": neon, "peaks": peaks, "sea": sea, "dream": dream, "space": space}
