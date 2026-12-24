import math
import random
import sys

import pygame

# ====== edit ======
MESSAGE = ["some things take time", "to bloom"]
HANDLE = "@bloom._py"
RED = (230, 30, 70)
# =========================

W, H, FPS, DURATION = 1440, 1920, 30, 15  # W width
CX = W // 2
SPREAD = 1.4  # flower spacing


def X(x):
    return CX + (x - 540) * SPREAD
CW, CH = 18, 26  # character field size
BG = (10, 12, 18)

pygame.init()
FONT = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew", 28, bold=True)
BIG = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew", 60, bold=True)
canvas = pygame.Surface((W, H))
cache = {}

random.seed(7)
stars = [(random.randrange(W), random.randrange(H), random.random() * 6) for _ in range(90)]
petals = [(random.randrange(W), random.random(), random.uniform(90, 190), random.random() * 6)
          for _ in range(35)]


def put(ch, x, y, color):
    color = tuple(max(0, min(255, int(c))) for c in color)
    key = (ch, color)
    if key not in cache:
        cache[key] = FONT.render(ch, True, color)
    canvas.blit(cache[key], (x - CW // 2, y - CH // 2))


def ease(t, start, end):
    p = max(0.0, min(1.0, (t - start) / (end - start)))
    return p * p * (3 - 2 * p)


def line(a, b, ch, color):
    steps = int(math.dist(a, b) // CW) + 1
    for i in range(steps + 1):
        p = i / steps
        put(ch, a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p, color)


def envelope(t):
    appear = ease(t, 0, 1.2)
    opening = ease(t, 2.0, 3.3)
    leave = ease(t, 3.6, 5.2)
    if leave >= 1:
        return
    color = [b + (c - b) * appear * (1 - leave) for b, c in zip(BG, (240, 220, 190))]
    cx, cy = W // 2, 1000 + leave * 800
    left, right, top, bottom = cx - 330, cx + 330, cy - 200, cy + 220
    line((left, top), (right, top), "=", color)
    line((left, bottom), (right, bottom), "=", color)
    line((left, top), (left, bottom), "|", color)
    line((right, top), (right, bottom), "|", color)
    line((left, bottom), (cx, cy + 20), "/", color)
    line((right, bottom), (cx, cy + 20), "\\", color)
    tip = (cx, cy + 40 - opening * 480)  # head of cover
    line((left, top), tip, "*", color)
    line((right, top), tip, "*", color)
    if opening < 0.3:  
        for i in range(40):
            a = i / 40 * math.tau
            hx = 16 * math.sin(a) ** 3
            hy = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
            put("@", cx + hx * 4, cy + 30 - hy * 4, RED)


SMALL = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew", 19, bold=True)
SW, SH = 11, 15
small_cache = {}


def dot(ch, x, y, color):
    color = tuple(max(0, min(255, int(c))) for c in color)
    key = (ch, color)
    if key not in small_cache:
        small_cache[key] = SMALL.render(ch, True, color)
    canvas.blit(small_cache[key], (x - SW // 2, y - SH // 2))


def mix(a, b, p):
    return [m + (n - m) * p for m, n in zip(a, b)]


def blade(x0, y0, angle, length, width, bend, shade):
    """Petal or leaf: shade returns the character and color based on the point's position"""
    if length < 8:
        return
    dx, dy = math.cos(angle), math.sin(angle)
    reach = width + abs(bend)
    xs = (x0, x0 + dx * length)
    ys = (y0, y0 + dy * length)
    for y in range(int((min(ys) - reach) // SH) * SH, int(max(ys) + reach) + 1, SH):
        for x in range(int((min(xs) - reach) // SW) * SW, int(max(xs) + reach) + 1, SW):
            u = ((x - x0) * dx + (y - y0) * dy) / length
            if not 0 < u < 1:
                continue
            v = -(x - x0) * dy + (y - y0) * dx - bend * u * u
            half = width * math.sin(math.pi * u ** 0.85) ** 0.8
            if half > 1 and abs(v) <= half:
                ch, color = shade(u, v / half, x, y)
                dot(ch, x, y, color)


NOW = 0


def petal_shade(dim):
    def shade(u, v, x, y):
        color = mix((150, 20, 100), (240, 95, 185), min(1, u * 1.6))
        ch = "%"
        if abs(v) > 0.76:  # Light edges
            color, ch = (255, 185, 230), "@"
        elif abs(v) < 0.1 and u < 0.85:  # Central vein
            color, ch = (255, 220, 240), "|"
        elif u < 0.55 and (x * 7 + y * 13) % 17 == 0:  
            color, ch = (110, 0, 60), "•"
        elif abs(v) > 0.45:
            ch = "#"
        if u < 0.2:
            color = mix((190, 210, 90), color, u / 0.2)
        wave = max(0, 1 - abs((x + y) - (NOW * 700 % 2600)) / 90)
        color = mix(color, (255, 250, 255), wave * 0.8)
        pygame.draw.rect(canvas, (int(70 * dim), int(8 * dim), int(46 * dim)),
                         (x - SW // 2, y - SH // 2, SW, SH))
        return ch, [c * dim for c in color]
    return shade


def leaf_shade(u, v, x, y):
    if abs(v) < 0.14:
        return "-", (125, 185, 120)
    return ("&" if v < 0 else "="), ((55, 125, 75) if v < 0 else (30, 88, 55))


def flower(cx, cy, size, opening, turn, dim, t):
    if opening <= 0:
        return
    grow = 0.35 + 0.65 * opening
    sway = 0.02 * math.sin(t * 2 + cx)
    for i in (1, 3, 5, 0, 2, 4):  # The three back ones, then the front ones
        front = i % 2 == 0
        final = -math.pi / 2 + turn + i * math.tau / 6
        closed = -math.pi / 2 + (i - 2.5) * 0.11
        diff = (final - closed + math.pi) % math.tau - math.pi
        blade(cx, cy, closed + diff * opening + sway,
              size * grow * (1.0 if front else 0.92),
              size * (0.1 + (0.2 if front else 0.13) * opening),
              size * 0.13 * opening * (1 if i < 3 else -1),
              petal_shade(dim * (1.0 if front else 0.75)))
    out = max(0, (opening - 0.55) / 0.45)  
    for k in range(6):
        a = -math.pi / 2 + turn + (k - 2.5) * 0.36 + sway * 2
        reach = size * (0.42 + 0.06 * (k % 2)) * out
        for j in range(1, int(reach // 10) + 1):
            p = j * 10 / reach
            dot(".", cx + math.cos(a) * j * 10, cy + math.sin(a) * j * 10 + 30 * p * p,
                (225, 245, 150))
        if reach > 20:
            ex, ey = cx + math.cos(a) * reach, cy + math.sin(a) * reach + 30
            for o in (-9, 0, 9):
                dot("@", ex + o, ey, (235, 120, 25))


def bud(x, y, angle, length, grow, green):
    def shade(u, v, px, py):
        color = mix((190, 50, 130), (245, 140, 200), u)
        if green:
            color = mix((110, 170, 60), (220, 245, 120), u)
        line_here = abs(abs(v) - 0.35) < 0.13
        light = 0.65 if line_here else 1.1 - 0.3 * abs(v)
        return ("|" if line_here else "#"), [c * light for c in color]
    blade(x, y, angle, length * grow, length * 0.17 * grow, 12, shade)


def stalk(a, b, grow):
    if grow <= 0:
        return
    steps = int(math.dist(a, b) * grow // 10) + 1
    total = math.dist(a, b) / 10
    for i in range(steps + 1):
        p = min(1, i / total)
        x, y = mix(a, b, p)
        dot("|", x, y, (75, 145, 70))
        dot("|", x + 8, y, (45, 105, 55))


def stem(t):
    grow = ease(t, 3.8, 6.8)
    stalk((CX, 1460), (CX, 330), grow)
    for y, angle, length, bend in (
            (1420, -2.85, 420, 110), (1410, -0.3, 430, -110), (1250, -2.65, 470, 120),
            (1230, -0.5, 450, -130), (1040, -2.8, 420, 100), (1010, -0.3, 400, -100),
            (820, -2.3, 300, 60), (600, -0.75, 340, 70), (1330, -1.95, 330, -50)):
        start = 4.0 + (1460 - y) / 500
        blade(CX, y, angle, length * 1.3 * ease(t, start, start + 1.6), 40, bend, leaf_shade)


def lily(t):
    shown = ease(t, 5.6, 7.0)
    stalk((X(540), 600), (X(545), 420), shown)
    bud(X(545), 440, -1.55, 190, shown, True)
    bud(X(540), 540, -1.3, 210, ease(t, 5.9, 7.3), True)
    stalk((X(540), 760), (X(400), 560), shown)
    bud(X(405), 575, -1.95, 240, ease(t, 6.1, 7.6), False)
    stalk((X(540), 800), (X(270), 660), shown)
    stalk((X(540), 760), (X(805), 590), shown)
    flower(X(270), 660, 280, ease(t, 7.0, 9.4), -0.35, 0.65, t)
    flower(X(805), 590, 275, ease(t, 7.5, 9.9), 0.45, 0.65, t)
    bud(X(650), 700, -1.35, 190, ease(t, 6.8, 8.0), False)
    stalk((X(540), 980), (X(525), 900), shown)
    flower(X(540), 965, 460, ease(t, 7.8, 11.2), 0.12, 1.0, t)


def extras(t):
    for x, y, phase in stars:
        v = 50 + 40 * math.sin(t * 2 + phase)
        put(".", x, y, (v, v, v + 30))
    for x, delay, speed, phase in petals:
        age = t - 10.0 - delay * 3
        if age > 0:
            y = 500 + age * speed * 1.6
            if y < H:
                put("o" if phase > 3 else "*", x + math.sin(age * 2 + phase) * 45, y,
                    (240, 80 + phase * 12, 120))


def texts(t):
    typed = int(max(0, t - 10.2) * 14)
    for i, text in enumerate(MESSAGE):
        part = text[:typed]
        typed = max(0, typed - len(text))
        if part:
            img = BIG.render(part, True, (245, 235, 235))
            full = BIG.size(text)[0]
            canvas.blit(img, ((W - full) // 2, 1500 + i * 80))
    if t > 12.5:
        img = FONT.render(HANDLE, True, (130, 130, 150))
        canvas.blit(img, ((W - img.get_width()) // 2, 1690))


random.seed(21)
glitter = [(random.randrange(60, W - 60), random.randrange(150, 1380), random.random() * 6,
            random.uniform(2, 4.5)) for _ in range(55)]
flies = [(random.randrange(40, W - 40), random.random() * 1300, random.uniform(60, 150),
          random.random() * 6) for _ in range(45)]

glow = pygame.Surface((1080, 1080))
for r in range(540, 0, -12):
    k = (1 - r / 540) ** 1.6
    pygame.draw.circle(glow, (int(85 * k), int(14 * k), int(60 * k)), (540, 540), r)


def aura(t):
    power = ease(t, 7.0, 11.0) * (0.85 + 0.15 * math.sin(t * 3))
    if power > 0:
        g = glow.copy()
        g.set_alpha(int(255 * power))
        canvas.blit(g, (CX - 540, 320), special_flags=pygame.BLEND_RGB_ADD)


def twinkle(x, y, size, color):
    if size < 2:
        return
    thin = size * 0.18
    pygame.draw.polygon(canvas, color, [
        (x, y - size), (x + thin, y - thin), (x + size, y), (x + thin, y + thin),
        (x, y + size), (x - thin, y + thin), (x - size, y), (x - thin, y - thin)])


def burst(t, start, cx, cy):
    age = t - start
    if not 0 < age < 1.6:
        return
    fade = 1 - age / 1.6
    reach = 620 * (1 - (1 - age / 1.6) ** 3)
    for i in range(48):
        a = i / 48 * math.tau + (i % 3) * 0.1
        r = reach * (0.55 + 0.15 * (i % 4))
        twinkle(cx + math.cos(a) * r, cy + math.sin(a) * r + 90 * age * age,
                22 * fade, (255, 215, 150) if i % 2 else (255, 150, 215))


def sparkles(t):
    show = ease(t, 6.5, 9.0)
    for x, y, phase, speed in glitter:
        pulse = max(0, math.sin(t * speed + phase)) ** 6
        twinkle(x, y, 30 * pulse * show, (255, 235, 250))
    for x, y, speed, phase in flies:
        yy = (y - t * speed) % 1400 + 80
        xx = x + math.sin(t * 1.5 + phase) * 30
        r = 2 + 2 * math.sin(t * 4 + phase)
        pygame.draw.circle(canvas, (255, 200, 120), (xx, yy), max(1, r * show + 1))
    burst(t, 2.8, CX, 950)
    burst(t, 9.6, CX, 900)


def draw(t):
    canvas.fill(BG)
    global NOW
    NOW = t
    aura(t)
    extras(t)
    stem(t)
    lily(t)
    sparkles(t)
    envelope(t)
    texts(t)


def save_video():
    import imageio.v2 as imageio

    with imageio.get_writer("reel_wide.mp4", fps=FPS, codec="libx264", quality=8,
                            macro_block_size=8) as video:
        for frame in range(FPS * DURATION):
            draw(frame / FPS)
            video.append_data(pygame.surfarray.array3d(canvas).swapaxes(0, 1))
            if frame % FPS == 0:
                print(f"{frame // FPS}/{DURATION} s")
    print("Done: reel_wide.mp4")


def preview():
    height = int(pygame.display.Info().current_h * 0.92)
    screen = pygame.display.set_mode((height * W // H, height))
    pygame.display.set_caption("bloom | R = replay, ESC = exit")
    clock = pygame.time.Clock()
    start = pygame.time.get_ticks()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
                start = pygame.time.get_ticks()
        draw((pygame.time.get_ticks() - start) / 1000)
        pygame.transform.smoothscale(canvas, screen.get_size(), screen)
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    if "save" in sys.argv:
        save_video()
    else:
        preview()
    pygame.quit()