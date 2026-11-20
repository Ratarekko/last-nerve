"""Схема ігрового циклу для Word-версії GDD.

Запуск: python tools/gdd_cycle.py <файл.png>
"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]
pygame.init()
pygame.display.set_mode((1, 1))
W, H = 1330, 880
s = pygame.Surface((W, H))
s.fill((255, 255, 255))
REG = os.path.join(ROOT, "assets", "fonts", "Rubik-Regular.ttf")
BOLD = os.path.join(ROOT, "assets", "fonts", "Rubik-Bold.ttf")
INK, SOFT, LINE = (20, 20, 24), (80, 80, 84), (196, 196, 186)
BLUE, BLUE_BG = (40, 120, 210), (228, 238, 250)


def font(size, bold=False):
    return pygame.font.Font(BOLD if bold else REG, size)


def text(t, center, size=24, bold=False, color=INK):
    img = font(size, bold).render(t, True, color)
    s.blit(img, img.get_rect(center=center))


def box(rect, title, sub=(), bold=False, final=False):
    r = pygame.Rect(rect)
    pygame.draw.rect(s, BLUE_BG if final else (255, 255, 255), r, border_radius=14)
    pygame.draw.rect(s, BLUE if final else LINE, r, 3, border_radius=14)
    if not sub:
        text(title, r.center, 24, bold or final)
    else:
        top = r.centery - 14 * len(sub)
        text(title, (r.centerx, top), 24, True)
        for i, line in enumerate(sub):
            text(line, (r.centerx, top + 34 + i * 28), 20, False, SOFT)
    return r


def arrow(points):
    pygame.draw.lines(s, LINE, False, points, 3)
    (x1, y1), (x2, y2) = points[-2], points[-1]
    if x1 == x2:
        d = 1 if y2 > y1 else -1
        tri = [(x2, y2), (x2 - 8, y2 - 14 * d), (x2 + 8, y2 - 14 * d)]
    else:
        d = 1 if x2 > x1 else -1
        tri = [(x2, y2), (x2 - 14 * d, y2 - 8), (x2 - 14 * d, y2 + 8)]
    pygame.draw.polygon(s, LINE, tri)


ttl = font(30, True).render("Кожна глава — цикл вузлів, що закінчується босом", True, INK)
s.blit(ttl, (42, 34))
sub = font(22).render("4 глави = 4 курси: математика, дистанційка, курсова, диплом", True, SOFT)
s.blit(sub, (42, 80))

menu = box((37, 140, 265, 84), "Головне меню")
spec = box((341, 140, 265, 84), "Спеціальність")
story = box((645, 140, 265, 84), "Сюжетна вставка")
mapb = box((946, 128, 300, 108), "Карта глави", ("кнопка «Буфет»",))
arrow([(menu.right, menu.centery), (spec.x, spec.centery)])
arrow([(spec.right, spec.centery), (story.x, story.centery)])
arrow([(story.right, story.centery), (mapb.x, story.centery)])

node = box((946, 330, 300, 140), "Розвилка", ("пара: бій, модульна,", "гуртожиток", "або прогул: подія"))
reward = box((946, 560, 300, 84), "Нагорода")
arrow([(1150, mapb.bottom), (1150, node.y)])
arrow([(1096, node.bottom), (1096, reward.y)])
arrow([(reward.right, reward.centery), (1295, reward.centery), (1295, mapb.centery), (mapb.right, mapb.centery)])

boss = box((645, 350, 265, 84), "Бос глави", bold=True)
arrow([(1016, mapb.bottom), (1016, 286), (777, 286), (777, boss.y)])
text("останній крок", (900, 266), 21, False, SOFT)

cx, cy = 777, 590
dia = [(cx, cy - 64), (cx + 113, cy), (cx, cy + 64), (cx - 113, cy)]
pygame.draw.polygon(s, (255, 255, 255), dia)
pygame.draw.polygon(s, LINE, dia, 3)
text("Це глава 4?", (cx, cy), 24)
arrow([(777, boss.bottom), (777, cy - 64)])
arrow([(cx - 113, cy), (583, cy), (583, 268), (707, 268), (707, story.bottom)])
text("ні:", (550, 412), 21, False, SOFT)
text("наступна глава", (488, 442), 21, False, SOFT)
final = box((627, 740, 300, 84), "Диплом: перемога", final=True)
arrow([(777, cy + 64), (777, final.y)])
text("так", (814, 688), 21, False, SOFT)
pygame.image.save(s, OUT)
print("ok", OUT)
