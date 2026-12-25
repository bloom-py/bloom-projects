import math
import random
import sys

import numpy as np
import pygame

# ====== edit ======
IMAGE = str(__import__("pathlib").Path(__file__).with_name("festive.jpg"))
REEL = False         # True = 1080x1920 camera pan, False = full wide picture
MESSAGE = "zoom in... it is all symbols"
# ==================

FPS, DURATION = 30, 14
W, H = 1248, 832     # all positions below are measured on this size
TAU = math.tau

pygame.init()
base = pygame.transform.smoothscale(pygame.image.load(IMAGE), (W, H))
photo = pygame.surfarray.array3d(base).swapaxes(0, 1).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def polygon_mask(*polygons):
    s = pygame.Surface((W, H))
    for points in polygons:
        pygame.draw.polygon(s, (255, 255, 255), points)
    return pygame.surfarray.array3d(s)[:, :, 0].T > 0


# water, sky and the sleeping cat
water = polygon_mask([(262, 512), (640, 512), (610, 545), (560, 562), (552, 602),
                      (445, 620), (385, 598), (265, 578)])
cat = polygon_mask([(825, 700), (850, 655), (915, 630), (990, 635), (1035, 690), (1000, 728), (880, 725)])
r, g, b = photo[..., 0], photo[..., 1], photo[..., 2]
sky = (yy < 340) & (b > r + 8) & (r + g + b < 300)
# every small warm light in the picture will twinkle
lights = (r > 205) & (g > 140) & (b < 165) & ~cat & ~((xx < 450) & (yy > 560))
light_phase = (xx[lights] // 9 * 1.7 + yy[lights] // 9 * 2.3)

firelight = sum(np.exp(-(((xx - x) / 120) ** 2 + ((yy - y) / 100) ** 2))
                for x, y in ((143, 310), (410, 660), (1075, 668)))
firelight = firelight[..., None] * np.array([30, 16, 3], np.float32)

random.seed(8)
snow = [(random.uniform(0, W), random.random(), random.choice([1, 1, 1, 2, 3]), random.random() * 6)
        for _ in range(260)]
rockets = [(i * DURATION / 12, x, y, color) for i, (x, y, color) in enumerate([
    (690, 90, (255, 170, 60)), (575, 140, (255, 60, 90)), (1008, 105, (90, 160, 255)),
    (487, 232, (255, 150, 70)), (380, 110, (190, 100, 255)), (640, 210, (255, 220, 120))] * 2)]


def animate_photo(t):
    w = t / DURATION * TAU
    frame = photo.copy()
    y, x = yy[water], xx[water]
    sx = np.clip(x + 4 * np.sin(y * 0.35 - w * 9) + 2 * np.sin(y * 0.11 + w * 5), 0, W - 1).astype(int)
    sy = np.clip(y + 1.5 * np.sin(x * 0.05 + w * 7), 0, H - 1).astype(int)
    frame[water] = photo[sy, sx]
    y, x = yy[cat], xx[cat]  # breathing
    lift = 3 * math.sin(w * 5) * np.clip((730 - y) / 90, 0, 1)
    frame[cat] = photo[np.clip(y + lift, 0, H - 1).astype(int), x.astype(int)]
    flicker = 0.55 * math.sin(w * 23) + 0.3 * math.sin(w * 41 + 1) + 0.15 * math.sin(w * 67)
    frame += firelight * flicker
    frame[lights] *= (0.95 + 0.4 * np.sin(w * 14 + light_phase))[:, None]
    return np.clip(frame, 0, 255).astype(np.uint8)


def soft(layer, factor=4):
    small = pygame.transform.smoothscale(layer, (W // factor, H // factor))
    return pygame.transform.smoothscale(small, (W, H))


def add(scene, layer):
    scene.blit(layer, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def fire(t, scene):
    w = t / DURATION * TAU
    for start, x, y, color in rockets:
        age = (t - start) % DURATION
        if age >= 2:
            continue
        fade, spread = 1 - age / 2, 75 * (1 - (1 - min(1, age)) ** 3)
        for i in range(30):
            a = i / 30 * TAU
            for k in range(6):
                reach = spread * (1 - k * 0.1) * (1 if i % 2 else 0.7)
                px = int(x + math.cos(a) * reach)
                py = int(y + math.sin(a) * reach + 28 * age * age)
                if 0 <= px < W and 0 <= py < H and sky[py, px]:
                    f = fade * (1 - k / 7)
                    pygame.draw.circle(scene, [min(255, int(c * f + 40 * f)) for c in color],
                                       (px, py), 3 if k == 0 else 2)
    layer = pygame.Surface((W, H))
    pulse = 0.8 + 0.2 * math.sin(w * 10)
    pygame.draw.circle(layer, (int(90 * pulse), int(65 * pulse), 10), (862, 45), 40)
    for x, y in ((410, 646), (1075, 662), (143, 308)):  # candle, lantern, street lamp
        beat = math.sin(w * 29 + x) + 0.5 * math.sin(w * 47 + y)
        pygame.draw.circle(layer, (int(60 + 16 * beat), int(34 + 9 * beat), 4), (x, y), 24)
    add(scene, soft(layer, 6))
    for i in range(22):  # golden sparkles around the tree
        a = i * 2.4 + w * (1 if i % 2 else -1)
        x = 862 + math.cos(a) * (130 + i * 5)
        y = 360 + math.sin(a) * (200 + i * 3)
        s = 11 * max(0, math.sin(w * 12 + i * 1.7)) ** 3
        if s > 2:
            k = s * 0.2
            pygame.draw.polygon(scene, (255, 235, 170), [
                (x, y - s), (x + k, y - k), (x + s, y), (x + k, y + k),
                (x, y + s), (x - k, y + k), (x - s, y), (x - k, y - k)])


def steam(t, scene):
    w = t / DURATION * TAU
    layer = pygame.Surface((W, H))
    for cx, cy in ((205, 620), (318, 632)):
        for strand in range(2):
            for i in range(50):
                p = (i / 50 + t / DURATION * 4 + strand * 0.5) % 1
                x = cx - 9 + strand * 18 + math.sin(p * 7 - w * 7 + strand * 2) * 18 * p
                v = int(85 * math.sin(p * math.pi))
                pygame.draw.circle(layer, (v, v, v), (x, cy - p * 105), 3 + p * 8)
    add(scene, soft(layer, 6))
    font = pygame.font.SysFont("georgia", 26, bold=True)
    for i, letter in enumerate("zzZ"):  # the cat is dreaming
        p = (t / DURATION * 4 + i / 3) % 1
        img = font.render(letter, True, (255, 240, 215))
        img.set_alpha(int(255 * math.sin(p * math.pi)))
        scene.blit(img, (860 + p * 45 + math.sin(p * 7) * 6, 640 - p * 80))


def snowfall(t, scene):
    for x, start, speed, phase in snow:
        y = (start + t / DURATION * speed) % 1 * H
        px = x + math.sin(t / DURATION * TAU * 3 + phase) * 11
        pygame.draw.circle(scene, (235, 242, 255), (px, y), 1 if speed < 3 else 2)


# ====== symbols ======
CW, CH = 6, 8           # smaller = closer to the real picture
RAMP = ".':-=+*#%@"     # from dark to bright
GAIN = 1.4              # overall brightness


def glyph_masks():
    font = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew", 9, bold=True)
    masks = []
    for ch in RAMP:
        cell = pygame.Surface((CW, CH))
        img = font.render(ch, True, (255, 255, 255))
        cell.blit(img, img.get_rect(center=(CW // 2, CH // 2)))
        masks.append(pygame.surfarray.array3d(cell)[:, :, 0].T / 255.0)
    return np.array(masks, np.float32)


GLYPHS = glyph_masks()


def to_symbols(surface):
    img = pygame.surfarray.array3d(surface).swapaxes(0, 1).astype(np.float32)
    rows, cols = img.shape[0] // CH, img.shape[1] // CW
    cells = img[:rows * CH, :cols * CW].reshape(rows, CH, cols, CW, 3).mean(axis=(1, 3))
    light = np.clip(cells.mean(axis=2) / 160, 0, 1) ** 0.7
    masks = GLYPHS[(light * (len(RAMP) - 1)).astype(int)]        # rows, cols, CH, CW
    out = cells[:, None, :, None, :] * (0.45 + 1.25 * masks.swapaxes(1, 2)[..., None])
    out = np.clip(out * GAIN, 0, 255).astype(np.uint8).reshape(rows * CH, cols * CW, 3)
    full = pygame.Surface(surface.get_size())
    full.blit(pygame.surfarray.make_surface(out.swapaxes(0, 1)), (0, 0))
    return full


def ease(t, a, b):
    p = max(0.0, min(1.0, (t - a) / (b - a)))
    return p * p * (3 - 2 * p)


# ====== zoom timing (seconds) ======
ZOOM = 4.5
CAT, TREE = (930, 675), (862, 300)   # the two places we dive into


def symbols_frame(t):
    scene = pygame.surfarray.make_surface(animate_photo(t).swapaxes(0, 1))
    fire(t, scene)
    steam(t, scene)
    snowfall(t, scene)
    return to_symbols(scene)


def render(t):  # used for the exported video
    image = symbols_frame(t)
    amount = ease(t, 5.0, 7.0) - ease(t, 11.0, 13.6)
    if amount <= 0.001:
        return image
    move = ease(t, 8.5, 10.5)  # glide from the cat up to the tree
    fx = CAT[0] + (TREE[0] - CAT[0]) * move
    fy = CAT[1] + (TREE[1] - CAT[1]) * move
    zoom = ZOOM ** amount
    cw, ch = W / zoom, H / zoom
    x = max(0, min(W - cw, fx - cw / 2))
    y = max(0, min(H - ch, fy - ch / 2))
    return pygame.transform.scale(image.subsurface((int(x), int(y), int(cw), int(ch))), (W, H))


def save_video():
    import imageio.v2 as imageio

    with imageio.get_writer("festive_symbols.mp4", fps=FPS, codec="libx264", quality=8,
                            macro_block_size=8) as video:
        for frame in range(FPS * DURATION):
            video.append_data(pygame.surfarray.array3d(render(frame / FPS)).swapaxes(0, 1))
            if frame % FPS == 0:
                print(f"{frame // FPS}/{DURATION} s")
    print("Done: festive_symbols.mp4")


def preview():
    info = pygame.display.Info()
    k = min(info.current_w * 0.9 / W, info.current_h * 0.85 / H)
    sw, sh = int(W * k), int(H * k)
    screen = pygame.display.set_mode((sw, sh))
    pygame.display.set_caption("hover to zoom | H = hide cursor, ESC = exit")
    clock = pygame.time.Clock()
    inside, amount, fx, fy, cursor = False, 0.0, W / 2, H / 2, True
    while True:
        dt = clock.tick(FPS) / 1000
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_h:
                cursor = not cursor
                pygame.mouse.set_visible(cursor)
            if e.type in (pygame.WINDOWENTER, pygame.MOUSEMOTION):
                inside = True
            if e.type == pygame.WINDOWLEAVE:
                inside = False

        # glide smoothly: zoom in while the mouse is here, zoom out when it leaves
        amount += ((1 if inside else 0) - amount) * min(1, dt * 2.5)
        if inside:
            mx, my = pygame.mouse.get_pos()
            fx += (mx / sw * W - fx) * min(1, dt * 4)
            fy += (my / sh * H - fy) * min(1, dt * 4)

        image = symbols_frame(pygame.time.get_ticks() / 1000 % DURATION)
        zoom = ZOOM ** amount
        cw, ch = W / zoom, H / zoom
        x = max(0, min(W - cw, fx - cw / 2))
        y = max(0, min(H - ch, fy - ch / 2))
        part = image.subsurface((int(x), int(y), int(cw), int(ch)))
        pygame.transform.scale(part, (sw, sh), screen)
        pygame.display.flip()


if __name__ == "__main__":
    if "save" in sys.argv:
        save_video()
    else:
        preview()
    pygame.quit()