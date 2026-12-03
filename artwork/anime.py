"""Skies painted like an animated film: cel-shaded towers of cumulus, a sun with flares and
rays, and the things of an ordinary afternoon: power lines, rooftops, petals, falling stars.

A look's `glass` tuple is the palette: middle of the sky, silhouettes, lit windows, petals.
Options: wires, town, petals, meteors, moon."""
import numpy as np

from fields import blur, fbm, linear, smoothstep
from scenes import Canvas, mix


def sky(c):
    """Three stops, deep at the top: the sky of a summer film."""
    top, middle, bottom = linear(c.look.sky[0]), c.pal[0], c.horizon_color
    t = np.clip(c.v / .95, 0, 1)[..., None]
    upper = mix(top, middle, np.clip(t / .55, 0, 1) ** 1.3)
    return mix(upper, bottom, np.clip((t - .55) / .45, 0, 1) ** 1.1)


def sun(c, image):
    """Disc, halo, soft rays and an anamorphic streak with two ghosts."""
    d = np.hypot(c.u - c.sun_x, c.v - c.sun_y)
    angle = np.arctan2(c.v - c.sun_y, c.u - c.sun_x)
    rays = (.5 + .5 * np.sin(angle * 22 + 3 * np.sin(angle * 5))) ** 6 * np.exp(-d / .55)
    strength = .35 if c.look.dark else .8
    image = image + c.sun_color * (rays * (.06 if c.look.dark else .18) * strength)[..., None]
    image = c.glow(image, c.sun_x, c.sun_y, c.sun_color, .5, .35 * strength)
    image = c.glow(image, c.sun_x, c.sun_y, c.sun_color, .12, .9 * strength)
    if c.has("moon"):
        disc, _ = c.disc(c.sun_x, c.sun_y, .07)
        crater = smoothstep(.55, .75, fbm(c.rng, c.u * 9, c.v * 9, 4, 1))
        return mix(image, c.sun_color * (1.05 - crater * .12)[..., None], disc[..., None])
    disc, _ = c.disc(c.sun_x, c.sun_y, .045)
    image = mix(image, c.sun_color * 1.6, disc[..., None])
    streak = np.exp(-((c.v - c.sun_y) / .0035) ** 2) * np.exp(-np.abs(c.u - c.sun_x) / .7)
    image = image + c.sun_color * (streak * .6 * strength)[..., None]
    cx, cy = c.aspect / 2, .5
    for t, r, a in ((.6, .03, .10), (1.35, .06, .07), (1.7, .018, .12)):
        gx, gy = c.sun_x + (cx - c.sun_x) * t, c.sun_y + (cy - c.sun_y) * t
        ring, dg = c.disc(gx, gy, r)
        image = image + c.sun_color * ((ring * .5 + np.exp(-((dg - r) / .004) ** 2)) * a * strength)[..., None]
    return image


def tower(c, image, cx, base, width, height, noise):
    """One cumulus: overlapping puffs melted into a single shape with a flat base, then
    shaded in three flat tones, with a rim of light on the side that faces the sun."""
    puffs = []
    rows = max(3, int(height / (width * .13)))
    for row in range(rows):
        t = row / (rows - 1)
        span = width * .5 * (.35 + .65 * np.sqrt(max(0., 1 - t ** 1.6)))
        r = width * (.21 - .07 * t)
        count = max(2, int(span * 2 / r * 1.05))
        for i in range(count):
            x = cx - span + 2 * span * (i + c.rng.uniform(.2, .8)) / count + t * width * .06
            puffs.append((x, base - r * .55 - t * (height - r) + c.rng.uniform(-.25, .25) * r,
                          r * c.rng.uniform(.75, 1.15)))
    xa, xb = (int(np.clip(x * c.height, 0, c.width)) for x in (cx - width * .8, cx + width * .8))
    ya, yb = (int(np.clip(y * c.height, 0, c.height)) for y in (base - height - width * .2, base + .01))
    if xb - xa < 3 or yb - ya < 3:
        return image
    box = np.s_[ya:yb, xa:xb]
    u, v = c.u[box], c.v[box]
    density = np.zeros_like(u)
    for x, y, r in puffs:
        # Metaballs: every puff stays round and only the gaps between them fill in,
        # which gives the bumpy outline of a cumulus
        density += np.clip(1 - ((u - x) ** 2 + (v - y) ** 2) / (r * r), 0, None) ** 2
    # A solid core, so the gaps between puffs never show the sky through the cloud
    core = ((u - cx - width * .03) / (width * .36)) ** 2 + ((v - (base - height * .45)) / (height * .42)) ** 2
    density += np.clip(1 - core, 0, None) * .6
    density += (noise[box] - .5) * .12
    cover = smoothstep(.23, .27, density) * smoothstep(base + c.px * 2, base - c.px * 2, v)
    # The shape as a height field: its slope gives the normal for the flat light
    height_field = blur(np.sqrt(np.clip(density - .25, 0, None)), max(3., width * .035 * c.height))
    gy, gx = np.gradient(height_field, c.px)
    nx, ny, nz = -gx * .05, -gy * .05, np.ones_like(gx)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / length, ny / length, nz / length
    lx, ly = c.sun_x - cx, c.sun_y - (base - height * .5)
    lz = .55
    ln = np.sqrt(lx * lx + ly * ly + lz * lz)
    light = (nx * lx + ny * ly + nz * lz) / ln
    light += .18 * np.clip((base - height * .6 - v) / (height * .4), 0, 1)       # tops catch the most light
    light -= .25 * np.clip((v - (base - height * .35)) / (height * .35), 0, 1)   # the base sits in its own shade
    shadow, middle, lit = c.cloud
    tone = mix(shadow, middle, smoothstep(.36, .4, light)[..., None])
    tone = mix(tone, lit, smoothstep(.72, .76, light)[..., None])
    edge = smoothstep(.5, .27, density) * cover
    facing = np.clip((-(gx * lx + gy * ly)) / (np.hypot(gx, gy) * np.hypot(lx, ly) + 1e-6), 0, 1)
    tone = tone + c.sun_color * (smoothstep(.3, .6, edge * facing) * .8)[..., None]
    image[box] = mix(image[box], tone, cover[..., None])
    return image


def strata(c, image, y, length, thickness):
    """A flat streak of far cloud, lit along its top edge."""
    x = c.rng.uniform(-.2, c.aspect)
    dx = (c.u - x - length / 2) / (length / 2)
    shape = np.clip(1 - dx * dx, 0, 1) * thickness
    dy = c.v - y
    body = smoothstep(c.px, -c.px, np.abs(dy) - shape)
    edge = smoothstep(.0, -.003, dy + shape * .4) * body
    image = mix(image, c.cloud[1], (body * .85)[..., None])
    return mix(image, c.cloud[2], (edge * .8)[..., None])


def wires(c, image):
    """Two utility poles and the lines sagging between them."""
    mask = np.zeros((c.height, c.width), np.float32)
    poles = ((c.aspect * .84, .2, .011), (c.aspect * .28, .52, .005))
    for x, top, w in poles:
        c.segment(mask, x, 1.1, x, top, w, w * .8)
        for arm in (0, .045):
            c.segment(mask, x - w * 9, top + arm + .02, x + w * 7, top + arm + .02, w * .45, w * .45)
    for k in range(4):
        (x0, y0, _), (x1, y1, _) = poles
        y0, y1 = y0 + .022 + k * .016, y1 + .022 + k * .006
        sag = .05 + k * .01
        points = 40
        for i in range(points):
            t0, t1 = i / points, (i + 1) / points
            p = [(x1 + (x0 - x1) * t, y1 + (y0 - y1) * t + sag * 4 * t * (1 - t)) for t in (t0, t1)]
            c.segment(mask, p[0][0], p[0][1], p[1][0], p[1][1], .0011, .0011)
        # and on to poles off screen on either side
        c.segment(mask, x0, y0, c.aspect + .3, y0 + .12 + k * .01, .0013, .0016)
        c.segment(mask, x1, y1, -.3, y1 + .02, .0009, .0008)
    return mix(image, c.pal[1], mask[..., None])


def town(c, image):
    """Rooftops along the bottom edge; windows lit when the look is dark."""
    top = np.full(c.width, 2.0, np.float32)
    windows = np.zeros((c.height, c.width), np.float32)
    x = -.05
    while x < c.aspect + .05:
        w = c.rng.uniform(.05, .14)
        h = c.rng.uniform(.06, .17)
        roof = c.rng.random() < .55
        cols = slice(max(0, int(x * c.height)), min(c.width, int((x + w) * c.height)))
        xs = c.x[cols]
        edge = 1 - h + (np.abs(xs - x - w / 2) / (w / 2)) * .035 - .035 if roof else np.full(xs.shape, 1 - h)
        top[cols] = np.minimum(top[cols], edge)
        if c.look.dark:
            cell = .016
            i = np.floor((c.u[:, cols] - x) / cell)
            j = np.floor(c.v[:, cols] / cell)
            on = (np.mod(i, 2) == 1) & (np.mod(j, 2) == 1) & (c.v[:, cols] > 1 - h + .04)
            lucky = ((i * 7.3 + j * 13.1 + x * 97) % 1) < .35
            windows[:, cols] = np.maximum(windows[:, cols], (on & lucky).astype(np.float32))
        x += w * c.rng.uniform(.75, 1.0)
    body = c.below(top)
    image = mix(image, c.pal[1], body[..., None])
    if c.look.dark:
        lit = windows * body
        image = mix(image, c.pal[2], lit[..., None])
        image = image + c.pal[2] * (blur(lit, 6 * c.k) * .8)[..., None]
    return image


def petals(c, image, count):
    """Cherry petals on the wind; the nearest are large and out of focus."""
    near = np.zeros((c.height, c.width), np.float32)
    far = np.zeros_like(near)
    for _ in range(count):
        depth = c.rng.random()
        size = (.004 + .016 * depth ** 3)
        x, y = c.rng.uniform(0, c.aspect), c.rng.uniform(0, 1)
        angle = c.rng.uniform(0, np.pi)
        r = size * 1.3
        xa, xb = (int(np.clip(t * c.height, 0, c.width)) for t in (x - r, x + r))
        ya, yb = (int(np.clip(t * c.height, 0, c.height)) for t in (y - r, y + r))
        if xa >= xb or ya >= yb:
            continue
        box = np.s_[ya:yb, xa:xb]
        du, dv = c.u[box] - x, c.v[box] - y
        a = du * np.cos(angle) + dv * np.sin(angle)
        b = -du * np.sin(angle) + dv * np.cos(angle)
        shape = (a / size) ** 2 + (b / (size * .55)) ** 2
        notch = np.hypot(a - size, b) < size * .28
        petal = smoothstep(1.05, .9, shape) * ~notch
        target = near if depth > .8 else far
        target[box] = np.maximum(target[box], petal * (.6 + .4 * depth))
    soft = blur(near, 5 * c.k)
    colour = c.pal[3]
    image = mix(image, colour, np.clip(far, 0, 1)[..., None])
    image = mix(image, mix(colour, c.cloud[2], .3), np.clip(soft * .85, 0, 1)[..., None])
    return image


def meteors(c, image, count):
    mask = np.zeros((c.height, c.width), np.float32)
    for _ in range(count):
        x, y = c.rng.uniform(.1, c.aspect - .1), c.rng.uniform(.05, .45)
        length = c.rng.uniform(.12, .35)
        c.segment(mask, x, y, x + length * .8, y - length * .5, .0025, .0002)
    glow = blur(mask, 4 * c.k)
    return image + c.pal[3] * (mask * 1.2 + glow * .8)[..., None]


def anime(look, size):
    c = Canvas(look, size)
    image = sky(c)
    if look.stars:
        image = c.stars(image, .9990, 1.1)
    if c.has("meteors"):
        image = meteors(c, image, 6)
    image = sun(c, image)
    for _ in range(4):
        image = strata(c, image, c.rng.uniform(.55, .78), c.rng.uniform(.3, .9), c.rng.uniform(.003, .01))
    noise = fbm(c.rng, c.u * 3, c.v * 3, 5, 2)
    # One tower that fills the sky, its neighbours, and small clouds far away
    image = tower(c, image, c.aspect * c.rng.uniform(.3, .45), .86, .62, .72, noise)
    image = tower(c, image, c.aspect * c.rng.uniform(.75, .95), .8, .34, .32, noise)
    for _ in range(4):
        image = tower(c, image, c.rng.uniform(0, c.aspect), c.rng.uniform(.6, .76), c.rng.uniform(.08, .16),
                      c.rng.uniform(.05, .1), noise)
    # Haze toward the horizon, then the town in front of it
    image = mix(image, c.horizon_color, (smoothstep(.6, 1.0, c.v) * .35)[..., None])
    if c.has("town"):
        image = town(c, image)
    if c.has("wires"):
        image = wires(c, image)
    if c.has("petals"):
        image = petals(c, image, 260)
    # A little bloom, the way film light spills
    bright = np.clip(image.max(axis=2) - .75, 0, None)
    image = image + blur(bright, 22 * c.k)[..., None] * c.sun_color * .6
    return c.finish(image)


RENDER = {"anime": anime}
