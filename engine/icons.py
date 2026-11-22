import math

import pygame

from engine import assets, theme

_cache = {}


class _Pen:
    def __init__(self, surf, size, color):
        self.surf = surf
        self.s = size / 100.0
        self.c = color
        self.w = max(2, int(size / 14))

    def p(self, x, y):
        return (x * self.s, y * self.s)

    def pts(self, *xy):
        return [self.p(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]

    def line(self, *xy, c=None, w=None):
        pygame.draw.lines(self.surf, c or self.c, False, self.pts(*xy), w or self.w)

    def poly(self, *xy, c=None, fill=None, w=None):
        pts = self.pts(*xy)
        if fill:
            pygame.draw.polygon(self.surf, fill, pts)
        pygame.draw.polygon(self.surf, c or self.c, pts, w or self.w)

    def rect(self, x, y, w, h, c=None, fill=None, r=6, width=None):
        rr = pygame.Rect(*self.p(x, y), w * self.s, h * self.s)
        if fill:
            pygame.draw.rect(self.surf, fill, rr, border_radius=int(r * self.s))
        pygame.draw.rect(self.surf, c or self.c, rr, width or self.w, border_radius=int(r * self.s))

    def circle(self, x, y, r, c=None, fill=None, width=None):
        if fill:
            pygame.draw.circle(self.surf, fill, self.p(x, y), r * self.s)
        pygame.draw.circle(self.surf, c or self.c, self.p(x, y), r * self.s, width or self.w)

    def dot(self, x, y, r, c=None):
        pygame.draw.circle(self.surf, c or self.c, self.p(x, y), r * self.s)

    def arc(self, x, y, r, a0, a1, c=None, w=None):
        rr = pygame.Rect(0, 0, 2 * r * self.s, 2 * r * self.s)
        rr.center = self.p(x, y)
        pygame.draw.arc(self.surf, c or self.c, rr, math.radians(a0), math.radians(a1), w or self.w)

    def text(self, s, x, y, size, c=None):
        img = assets.text(s, max(8, int(size * self.s)), c or self.c, True)
        self.surf.blit(img, img.get_rect(center=self.p(x, y)))


W = theme.WHITE
PAPER = theme.PAPER_LIGHT


def _book(p):
    p.poly(14, 22, 50, 30, 86, 22, 86, 80, 50, 88, 14, 80, fill=PAPER)
    p.line(50, 30, 50, 88)
    for y in (42, 54, 66):
        p.line(22, y - 4, 42, y, w=max(1, p.w // 2))
        p.line(58, y, 78, y - 4, w=max(1, p.w // 2))


def _shield(p):
    p.poly(50, 10, 84, 22, 80, 58, 50, 90, 20, 58, 16, 22, fill=(170, 205, 240))
    p.line(50, 22, 50, 78)
    p.line(28, 40, 72, 40)


def _coffee(p):
    p.rect(20, 34, 48, 52, fill=PAPER, r=8)
    p.arc(70, 58, 14, -90, 90)
    for x in (32, 46):
        p.line(x, 26, x - 4, 18, x, 10, w=max(1, p.w - 1))
    p.rect(26, 50, 36, 10, fill=(140, 90, 60), r=2)


def _moon(p):
    p.circle(50, 50, 34, fill=(250, 220, 120))
    p.dot(64, 40, 30, c=(60, 64, 96))
    p.dot(76, 22, 3)
    p.dot(84, 46, 2)
    p.dot(70, 72, 3)


def _scroll(p):
    p.rect(24, 16, 52, 68, fill=PAPER, r=6)
    for y in (30, 42, 54, 66):
        p.line(32, y, 68, y, w=max(1, p.w // 2))
    p.text("!", 74, 74, 34, c=theme.BAD)


def _search(p):
    p.circle(42, 42, 24, fill=(210, 230, 250))
    p.line(60, 60, 84, 84, w=p.w + 3)


def _group(p):
    for x, y, r in ((30, 40, 11), (70, 40, 11), (50, 32, 13)):
        p.circle(x, y, r, fill=PAPER)
    p.arc(30, 78, 18, 0, 180)
    p.arc(70, 78, 18, 0, 180)
    p.arc(50, 74, 22, 0, 180)


def _chat(p):
    p.rect(12, 18, 56, 40, fill=PAPER, r=12)
    p.poly(24, 56, 22, 70, 38, 58, fill=PAPER)
    p.rect(40, 46, 48, 34, fill=(210, 230, 250), r=10)
    p.text("?", 40, 38, 30)


def _wind(p):
    p.line(10, 36, 60, 36)
    p.arc(60, 26, 10, -90, 90)
    p.line(10, 54, 74, 54)
    p.arc(74, 44, 10, -90, 90)
    p.line(10, 72, 50, 72)
    p.arc(50, 82, 10, -90, 90)


def _cloud(p):
    for x, y, r in ((34, 54, 18), (54, 44, 22), (72, 56, 15)):
        p.dot(x, y, r, c=(190, 186, 200))
    p.rect(20, 54, 66, 18, fill=(190, 186, 200), r=9)
    p.text("z", 54, 56, 26, c=theme.INK)


def _zzz(p):
    p.text("Z", 34, 66, 46)
    p.text("Z", 60, 42, 32)
    p.text("Z", 78, 22, 22)


def _bulb(p):
    p.circle(50, 40, 26, fill=(255, 226, 120))
    p.rect(38, 66, 24, 18, fill=(180, 180, 190), r=3)
    p.line(44, 50, 50, 40, 56, 50)
    for a in (200, 240, 300, 340):
        x, y = 50 + math.cos(math.radians(a)) * 36, 40 + math.sin(math.radians(a)) * 36
        x2, y2 = 50 + math.cos(math.radians(a)) * 44, 40 + math.sin(math.radians(a)) * 44
        p.line(x, y, x2, y2, w=max(1, p.w - 1))


def _brain(p):
    for x, y, r in ((36, 40, 18), (62, 38, 20), (40, 62, 18), (64, 62, 18)):
        p.circle(x, y, r, fill=(240, 170, 180))
    p.line(50, 24, 50, 78)


def _bolt(p):
    p.poly(56, 8, 22, 54, 46, 54, 38, 92, 78, 40, 52, 40, 62, 8, fill=(255, 210, 70))


def _clock(p):
    p.circle(50, 52, 34, fill=PAPER)
    p.line(50, 52, 50, 30)
    p.line(50, 52, 66, 60)
    p.line(32, 14, 22, 24)
    p.line(68, 14, 78, 24)


def _pen(p):
    p.poly(26, 84, 22, 78, 66, 22, 78, 34, 34, 80, fill=(250, 210, 120))
    p.line(22, 78, 16, 90, 28, 84)


def _laptop(p):
    p.rect(20, 20, 60, 42, fill=(170, 205, 240), r=4)
    p.poly(10, 72, 90, 72, 84, 62, 16, 62, fill=(190, 190, 200))


def _code(p):
    p.line(34, 28, 14, 50, 34, 72, w=p.w + 1)
    p.line(66, 28, 86, 50, 66, 72, w=p.w + 1)
    p.line(56, 22, 44, 78)


def _keyboard(p):
    p.rect(8, 28, 84, 46, fill=(200, 200, 210), r=6)
    for row, y in enumerate((36, 48)):
        for i in range(6):
            p.rect(14 + i * 12.5 + row * 4, y, 9, 8, r=2, width=max(1, p.w // 2))
    p.rect(26, 60, 48, 8, r=2, width=max(1, p.w // 2))


def _coin(p):
    p.circle(50, 50, 34, fill=(250, 210, 90))
    p.circle(50, 50, 24, width=max(1, p.w // 2))
    p.text("₴", 50, 52, 38)


def _chart(p):
    p.line(14, 14, 14, 86, 88, 86)
    for i, h in enumerate((24, 40, 56)):
        p.rect(24 + i * 20, 82 - h, 14, h, fill=(120, 200, 140), r=2)
    p.line(22, 54, 46, 36, 64, 40, 86, 16, c=theme.BAD)


def _calculator(p):
    p.rect(22, 10, 56, 80, fill=(200, 200, 210), r=8)
    p.rect(30, 18, 40, 18, fill=(180, 220, 180), r=3)
    for r in range(3):
        for c in range(3):
            p.rect(30 + c * 14, 44 + r * 14, 10, 10, r=2, width=max(1, p.w // 2))


def _heart(p):
    p.dot(34, 38, 18, c=theme.NERVES)
    p.dot(66, 38, 18, c=theme.NERVES)
    p.poly(17, 44, 83, 44, 50, 84, c=theme.NERVES, fill=theme.NERVES)
    p.arc(34, 38, 18, 20, 200, c=theme.INK)
    p.arc(66, 38, 18, -20, 160, c=theme.INK)
    p.line(17, 44, 50, 84, 83, 44)


def _star(p):
    pts = []
    for i in range(10):
        r = 40 if i % 2 == 0 else 17
        a = math.radians(-90 + i * 36)
        pts += [50 + math.cos(a) * r, 52 + math.sin(a) * r]
    p.poly(*pts, fill=(255, 214, 90))


def _flame(p):
    p.poly(50, 8, 74, 44, 76, 66, 64, 86, 36, 86, 24, 66, 28, 44, 40, 54, fill=(250, 140, 70))
    p.poly(50, 46, 62, 66, 56, 84, 44, 84, 38, 68, fill=(255, 220, 110))


def _eye(p):
    p.poly(8, 50, 30, 30, 50, 24, 70, 30, 92, 50, 70, 70, 50, 76, 30, 70, fill=PAPER)
    p.circle(50, 50, 16, fill=(110, 160, 220))
    p.dot(50, 50, 6)


def _stack(p):
    for i, y in enumerate((60, 46, 32, 18)):
        p.rect(18 + (i % 2) * 6, y, 60, 18, fill=PAPER, r=3)


def _target(p):
    p.circle(50, 50, 36, fill=PAPER)
    p.circle(50, 50, 22, fill=(240, 150, 140))
    p.dot(50, 50, 8)


def _exclaim(p):
    p.poly(50, 8, 92, 86, 8, 86, fill=(255, 200, 90))
    p.line(50, 34, 50, 62, w=p.w + 2)
    p.dot(50, 74, 4)


def _arrow_up(p):
    p.poly(50, 10, 84, 50, 62, 50, 62, 88, 38, 88, 38, 50, 16, 50, fill=(240, 120, 100))


def _ruler(p):
    p.poly(10, 70, 70, 10, 90, 30, 30, 90, fill=(250, 220, 130))
    for i in range(1, 6):
        x, y = 10 + i * 10, 70 - i * 10
        p.line(x, y, x + 7, y + 7, w=max(1, p.w // 2))


def _mug(p):
    p.rect(22, 22, 44, 64, fill=(220, 120, 110), r=8)
    p.arc(68, 52, 14, -90, 90)
    p.line(28, 40, 60, 40, c=PAPER)
    p.line(34, 16, 34, 8, w=max(1, p.w - 1))
    p.line(52, 16, 52, 8, w=max(1, p.w - 1))


def _notebook(p):
    p.rect(22, 12, 58, 78, fill=(120, 170, 220), r=6)
    for y in (22, 36, 50, 64, 78):
        p.circle(22, y, 5, fill=PAPER)
    p.rect(36, 26, 34, 14, fill=PAPER, r=2)


def _battery(p):
    p.rect(14, 30, 64, 40, fill=PAPER, r=6)
    p.rect(78, 42, 8, 16, fill=theme.INK, r=2)
    p.rect(20, 36, 36, 28, fill=theme.GOOD, r=3)


def _headphones(p):
    p.arc(50, 56, 34, 0, 180, w=p.w + 2)
    p.rect(12, 54, 18, 30, fill=(90, 90, 110), r=6)
    p.rect(70, 54, 18, 30, fill=(90, 90, 110), r=6)


def _gradebook(p):
    p.rect(18, 14, 64, 74, fill=(120, 80, 60), r=6)
    p.rect(26, 26, 48, 22, fill=PAPER, r=3)
    p.text("5", 50, 38, 22)
    p.line(26, 62, 74, 62, c=(230, 200, 120))


def _idcard(p):
    p.rect(8, 22, 84, 56, fill=(170, 210, 240), r=8)
    p.rect(16, 32, 26, 34, fill=PAPER, r=4)
    p.circle(29, 44, 7)
    for y in (38, 50, 62):
        p.line(50, y, 82, y, w=max(1, p.w // 2))


def _duck(p):
    p.circle(44, 60, 26, fill=(255, 214, 80))
    p.circle(62, 34, 16, fill=(255, 214, 80))
    p.poly(74, 34, 90, 38, 74, 42, fill=(240, 140, 60))
    p.dot(64, 30, 3)


def _blanket(p):
    p.poly(10, 30, 90, 30, 84, 80, 16, 80, fill=(200, 120, 140))
    for x in (30, 50, 70):
        p.line(x, 30, x - 2, 80, c=(240, 200, 210))
    p.line(12, 50, 88, 50, c=(240, 200, 210))


def _dumbbell(p):
    p.line(24, 50, 76, 50, w=p.w + 2)
    for x in (14, 70):
        p.rect(x, 30, 16, 40, fill=(110, 110, 130), r=4)


def _planner(p):
    p.rect(18, 18, 64, 70, fill=PAPER, r=6)
    p.rect(18, 18, 64, 18, fill=theme.BAD, r=6)
    for r in range(3):
        for c in range(3):
            p.rect(26 + c * 18, 44 + r * 14, 12, 9, r=2, width=max(1, p.w // 2))


def _hoodie(p):
    p.poly(30, 18, 70, 18, 90, 40, 80, 50, 72, 44, 72, 88, 28, 88, 28, 44, 20, 50, 10, 40,
           fill=(110, 130, 170))
    p.arc(50, 22, 14, 180, 360)
    p.rect(38, 62, 24, 16, r=4, width=max(1, p.w // 2))


def _bed(p):
    p.rect(10, 50, 80, 24, fill=(170, 200, 230), r=6)
    p.rect(14, 38, 26, 14, fill=PAPER, r=6)
    p.line(10, 74, 10, 86)
    p.line(90, 74, 90, 86)
    p.text("z", 72, 30, 22)


def _food(p):
    p.poly(14, 56, 86, 56, 76, 84, 24, 84, fill=(230, 170, 90))
    p.arc(50, 56, 34, 0, 180)
    p.rect(30, 30, 40, 12, fill=(120, 200, 120), r=4)


def _question(p):
    p.circle(50, 50, 38, fill=(250, 230, 160))
    p.text("?", 50, 52, 60)


def _crown(p):
    p.poly(12, 76, 16, 30, 34, 52, 50, 20, 66, 52, 84, 30, 88, 76, fill=(250, 210, 80))
    p.line(12, 76, 88, 76)


def _chains(p):
    p.circle(36, 50, 18, width=p.w + 2)
    p.circle(64, 50, 18, width=p.w + 2)


def _skull_paper(p):
    p.rect(20, 14, 60, 74, fill=PAPER, r=6)
    p.line(30, 34, 44, 42)
    p.line(70, 34, 56, 42)
    p.dot(38, 46, 5)
    p.dot(62, 46, 5)
    p.line(34, 70, 42, 64, 50, 70, 58, 64, 66, 70)


def _check(p):
    p.line(16, 52, 40, 76, 86, 24, w=p.w + 3)


def _phone(p):
    p.rect(28, 8, 44, 84, fill=(70, 70, 90), r=8)
    p.rect(33, 16, 34, 60, fill=(170, 210, 240), r=3)
    p.dot(50, 84, 3, c=W)


def _webcam(p):
    p.circle(50, 42, 30, fill=(70, 70, 90))
    p.circle(50, 42, 14, fill=(150, 200, 240))
    p.dot(50, 42, 5)
    p.dot(70, 22, 4, c=(220, 70, 70))
    p.poly(36, 70, 64, 70, 72, 90, 28, 90, fill=(190, 190, 200))


def _video(p):
    p.rect(10, 22, 80, 56, fill=(170, 205, 240), r=8)
    p.poly(42, 36, 42, 64, 66, 50, fill=W)


def _music(p):
    p.line(34, 74, 34, 22, 78, 14, 78, 64)
    p.dot(26, 74, 10)
    p.dot(70, 66, 10)


def _mask(p):
    p.circle(50, 50, 36, fill=(200, 190, 220))
    p.arc(36, 44, 8, 0, 180)
    p.arc(64, 44, 8, 0, 180)
    p.arc(50, 76, 14, 20, 160)


def _umbrella(p):
    p.poly(10, 50, 50, 14, 90, 50, fill=(120, 170, 220))
    p.line(50, 50, 50, 82)
    p.arc(42, 82, 8, 180, 360)


def _repeat(p):
    p.arc(50, 50, 30, 30, 300, w=p.w + 1)
    p.poly(76, 26, 86, 50, 64, 46, fill=theme.INK)


def _trash(p):
    p.rect(26, 28, 48, 60, fill=PAPER, r=4)
    p.line(18, 24, 82, 24)
    p.line(40, 16, 60, 16)
    for x in (38, 50, 62):
        p.line(x, 38, x, 78, w=max(1, p.w // 2))


def _upgrade(p):
    p.poly(50, 12, 82, 46, 62, 46, 62, 86, 38, 86, 38, 46, 18, 46, fill=(120, 200, 140))


def _bag(p):
    p.rect(18, 30, 64, 58, fill=(170, 120, 80), r=10)
    p.arc(50, 30, 16, 0, 180)
    p.rect(30, 50, 40, 18, fill=(200, 150, 100), r=4)


def _deck(p):
    p.rect(30, 14, 48, 64, fill=(214, 98, 78), r=6)
    p.rect(22, 22, 48, 64, fill=PAPER, r=6)


def _discard(p):
    p.rect(22, 22, 48, 64, fill=(200, 190, 180), r=6)
    p.line(30, 34, 62, 74, c=theme.BAD)
    p.line(62, 34, 30, 74, c=theme.BAD)


def _energy(p):
    p.circle(50, 50, 42, fill=theme.ENERGY)
    p.poly(54, 18, 32, 54, 48, 54, 42, 84, 70, 44, 54, 44, 60, 18, fill=PAPER)


def _plagiarism(p):
    p.rect(14, 12, 46, 62, fill=PAPER, r=4)
    p.circle(60, 58, 20, fill=(210, 230, 250))
    p.line(74, 72, 90, 88, w=p.w + 2)
    p.text("%", 60, 59, 22)


def _stamp(p):
    p.rect(30, 12, 40, 30, fill=(160, 110, 80), r=8)
    p.rect(18, 42, 64, 16, fill=(140, 90, 70), r=4)
    p.rect(14, 64, 72, 22, c=theme.BAD, r=4)
    p.text("OK", 50, 75, 18, c=theme.BAD)


ICONS = {
    "book": _book, "shield": _shield, "coffee": _coffee, "moon": _moon, "scroll": _scroll,
    "search": _search, "group": _group, "chat": _chat, "wind": _wind, "cloud": _cloud,
    "zzz": _zzz, "bulb": _bulb, "brain": _brain, "bolt": _bolt, "clock": _clock, "pen": _pen,
    "laptop": _laptop, "code": _code, "keyboard": _keyboard, "coin": _coin, "chart": _chart,
    "calculator": _calculator, "heart": _heart, "star": _star, "flame": _flame, "eye": _eye,
    "stack": _stack, "target": _target, "exclaim": _exclaim, "arrow_up": _arrow_up,
    "ruler": _ruler, "mug": _mug, "notebook": _notebook, "battery": _battery,
    "headphones": _headphones, "gradebook": _gradebook, "idcard": _idcard, "duck": _duck,
    "blanket": _blanket, "dumbbell": _dumbbell, "planner": _planner, "hoodie": _hoodie,
    "bed": _bed, "food": _food, "question": _question, "crown": _crown, "skull": _skull_paper, "chains": _chains,
    "check": _check, "phone": _phone, "music": _music, "mask": _mask, "umbrella": _umbrella,
    "repeat": _repeat, "trash": _trash, "upgrade": _upgrade, "bag": _bag, "deck": _deck,
    "discard": _discard, "webcam": _webcam, "video": _video, "energy": _energy, "plagiarism": _plagiarism, "stamp": _stamp,
}


def get(name, size, color=theme.INK):
    key = (name, size, color)
    img = _cache.get(key)
    if img is None:
        override = assets.image(f"icons/{name}.png") if color == theme.INK else None
        if override is not None:
            k = size / max(override.get_width(), override.get_height())
            img = pygame.Surface((size, size), pygame.SRCALPHA)
            scaled = pygame.transform.smoothscale(
                override, (max(1, round(override.get_width() * k)), max(1, round(override.get_height() * k))))
            img.blit(scaled, scaled.get_rect(center=(size // 2, size // 2)))
        else:
            big = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            ICONS.get(name, _question)(_Pen(big, size * 2, color))
            img = pygame.transform.smoothscale(big, (size, size))
        _cache[key] = img
    return img


def draw(surf, name, center, size, color=theme.INK):
    img = get(name, int(size), color)
    surf.blit(img, img.get_rect(center=(int(center[0]), int(center[1]))))
