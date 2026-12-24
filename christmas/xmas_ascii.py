import math
import random
import sys

import numpy as np
import pygame

# ====== edit ======
IMAGE = __file__.replace("xmas_ascii.py", "xmas.jpg")
REEL = False         # True = 1080x1920 camera pan, False = full wide picture
MESSAGE = "zoom in... it is all symbols"
# ==================

FPS, DURATION = 30, 12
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


glass = polygon_mask(
    [(866, 22), (925, 0), (1168, 0), (1168, 432), (925, 413), (910, 503), (866, 500)],
    [(1201, 0), (1248, 0), (1248, 437), (1201, 434)])

# small warm lights already in the tree: they will twinkle
tree = polygon_mask([(662, 0), (765, 105), (835, 330), (875, 500), (700, 550),
                     (450, 500), (460, 440), (535, 290), (585, 100)])
lights = tree & (photo[..., 0] > 185) & (photo[..., 1] > 135) & (photo[..., 2] < 170)
light_phase = (xx[lights] // 7 * 1.7 + yy[lights] // 7 * 2.3)

firelight = np.exp(-(((xx - 185) / 300) ** 2 + ((yy - 500) / 260) ** 2))[..., None]
firelight = firelight * np.array([36, 18, 4], np.float32)

CANDLES = [(80, 260), (259, 266), (396, 264), (74, 596), (373, 548), (71, 680), (648, 692), (694, 694)]

random.seed(3)
snow = [(random.uniform(866, 1248), random.random(), random.choice([1, 1, 2]), random.random() * 6)
        for _ in range(190)]
sparks = [(random.uniform(140, 225), random.random(), random.randrange(4, 9), random.random() * 6)
          for _ in range(35)]


def animate_photo(t):
    w = t / DURATION * TAU
    frame = photo.copy()
    # heat shimmer over the fire
    for row in range(410, 525):
        shift = int(round(2.5 * math.sin(row * 0.18 + w * 16) * (525 - row) / 115))
        frame[row, 115:260] = photo[row, 115 + shift:260 + shift]
    flicker = 0.55 * math.sin(w * 19) + 0.3 * math.sin(w * 37 + 1) + 0.15 * math.sin(w * 61)
    frame += firelight * flicker
    twinkle = np.sin(w * 12 + light_phase)
    frame[lights] *= (0.95 + 0.45 * twinkle)[:, None]
    return np.clip(frame, 0, 255).astype(np.uint8)


def soft(layer, factor=4):
    small = pygame.transform.smoothscale(layer, (W // factor, H // factor))
    return pygame.transform.smoothscale(small, (W, H))


def fire(t, scene):
    w = t / DURATION * TAU
    layer = pygame.Surface((W, H))
    for i in range(10):
        x = 144 + i * 9
        tall = 25 + 50 * abs(math.sin(w * (11 + i % 4) + i * 1.9)) * (1 - abs(i - 4.5) / 8)
        lean = 9 * math.sin(w * 15 + i)
        root = 518 + (i % 3) * 7
        for color, k in (((130, 45, 0), 1.0), ((140, 95, 10), 0.65), ((150, 130, 60), 0.35)):
            pygame.draw.polygon(layer, color, [
                (x - 9 * k, root), (x + lean * k, root - tall * k), (x + 9 * k, root), (x, root + 6)])
    for i, (x, y) in enumerate(CANDLES):  # candle flames and their glow
        beat = math.sin(w * 23 + i * 2) + 0.5 * math.sin(w * 41 + i)
        pygame.draw.circle(layer, (int(55 + 18 * beat), int(32 + 10 * beat), 5), (x, y), 17)
        pygame.draw.ellipse(layer, (200, 150, 60), (x - 3 + beat, y - 9 - beat * 2, 6, 13 + beat * 2))
    scene.blit(soft(layer, 3), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    for x, start, loops, phase in sparks:
        p = (start + t / DURATION * loops) % 1
        px = x + math.sin(p * 9 + phase) * 12
        pygame.draw.circle(scene, (255, int(200 - 120 * p), 60), (px, 525 - p * 125), 2 if p < 0.5 else 1)


def steam(t, scene):
    w = t / DURATION * TAU
    layer = pygame.Surface((W, H))
    for cx, cy in ((130, 633), (783, 709)):
        for strand in range(2):
            for i in range(50):
                p = (i / 50 + t / DURATION * 3 + strand * 0.5) % 1
                x = cx - 8 + strand * 16 + math.sin(p * 7 - w * 6 + strand * 2) * 18 * p
                v = int(75 * math.sin(p * math.pi))
                pygame.draw.circle(layer, (v, v, v), (x, cy - p * 110), 3 + p * 8)
    scene.blit(soft(layer, 6), (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def snowfall(t, scene):
    for x, start, speed, phase in snow:
        y = ((start + t / DURATION * speed) % 1) * 520
        px = x + math.sin(t / DURATION * TAU * 3 + phase) * 9
        if y < H and px < W and glass[int(y), int(px)]:
            pygame.draw.circle(scene, (235, 240, 250), (px, y), speed)


# ====== symbols ======
CW, CH = 8, 10          # smaller = closer to the real picture
RAMP = ".':-=+*#%@"     # from dark to bright
GAIN = 1.25             # overall brightness


def glyph_masks():
    font = pygame.font.SysFont("consolas,menlo,dejavusansmono,couriernew", 12, bold=True)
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
ZOOM = 5                  # how deep we go into the details
IN_START, IN_END = 5.0, 7.0
OUT_START, OUT_END = 9.5, 11.8
FOCUS = (650, 330)        # point of the picture we dive into (the tree)


def dive(image, t, fx, fy):
    amount = ease(t, IN_START, IN_END) - ease(t, OUT_START, OUT_END)
    if amount <= 0.001:
        return image
    zoom = ZOOM ** amount
    w, h = image.get_size()
    cw, ch = int(w / zoom), int(h / zoom)
    x = int(max(0, min(w - cw, fx - cw / 2)))
    y = int(max(0, min(h - ch, fy - ch / 2)))
    return pygame.transform.scale(image.subsurface((x, y, cw, ch)), (w, h))


def render(t):
    scene = pygame.surfarray.make_surface(animate_photo(t).swapaxes(0, 1))
    snowfall(t, scene)
    fire(t, scene)
    steam(t, scene)
    if not REEL:
        return dive(to_symbols(scene), t, *FOCUS)
    crop = 468  # 9:16 slice of the picture
    left = 330
    big = pygame.transform.smoothscale(scene.subsurface((left, 0, crop, H)), (1080, 1920))
    big = dive(to_symbols(big), t, (FOCUS[0] - left) * 1080 / crop, FOCUS[1] * 1920 / H)
    font = pygame.font.SysFont("georgia", 54, italic=True)
    text = font.render(MESSAGE, True, (245, 232, 215), (10, 8, 12))
    big.blit(text, ((1080 - text.get_width()) // 2, 1620))
    return big


def save_video():
    import imageio.v2 as imageio

    with imageio.get_writer("xmas_symbols.mp4", fps=FPS, codec="libx264", quality=8,
                            macro_block_size=8) as video:
        for frame in range(FPS * DURATION):
            video.append_data(pygame.surfarray.array3d(render(frame / FPS)).swapaxes(0, 1))
            if frame % FPS == 0:
                print(f"{frame // FPS}/{DURATION} s")
    print("Done: xmas_symbols.mp4")


def preview():
    size = (1080, 1920) if REEL else (W, H)
    info = pygame.display.Info()
    k = min(info.current_w * 0.9 / size[0], info.current_h * 0.88 / size[1])
    screen = pygame.display.set_mode((int(size[0] * k), int(size[1] * k)))
    clock = pygame.time.Clock()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
        image = render(pygame.time.get_ticks() / 1000 % DURATION)
        pygame.transform.smoothscale(image, screen.get_size(), screen)
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    if "save" in sys.argv:
        save_video()
    else:
        preview()
    pygame.quit()