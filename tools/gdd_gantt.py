"""Діаграма Ганта для Word-версії GDD — малюється з mermaid-блоку gantt у README.md.

Запуск: python tools/gdd_gantt.py <файл.png>
"""
import os
import re
import sys
from datetime import date, timedelta

os.environ["SDL_VIDEODRIVER"] = "dummy"
import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "assets", "fonts", "Rubik-Regular.ttf")
BOLD = os.path.join(ROOT, "assets", "fonts", "Rubik-Bold.ttf")
INK, SOFT, GRID, LINE = (20, 20, 24), (80, 80, 84), (226, 226, 220), (196, 196, 186)
BAR = (243, 243, 240)
BLUE = (40, 120, 210)


def parse(md_text):
    """Повертає (назва, [(мітка, початок, кінець включно, віха?)]) з першого блоку gantt."""
    m = re.search(r"```mermaid\s*\ngantt\n(.*?)```", md_text, re.S)
    if not m:
        raise SystemExit("README.md: не знайдено блок gantt")
    title, rows = "", []
    for line in m.group(1).splitlines():
        line = line.strip()
        if line.startswith("title "):
            title = line[6:]
        if ":" not in line or line.split()[0] in ("title", "dateFormat", "axisFormat", "section"):
            continue
        label, spec = line.rsplit(":", 1)
        parts = [p.strip() for p in spec.split(",")]
        start = date.fromisoformat(parts[1])
        end_s = parts[2]
        if end_s.endswith("d"):
            days = int(end_s[:-1])
            end = start + timedelta(days=max(days - 1, 0))
        else:
            end = date.fromisoformat(end_s)
        rows.append((label.strip(), start, end, parts[0] == "milestone"))
    # віхи — одразу після етапу, що в них закінчується
    rows.sort(key=lambda r: (r[1], r[3]))
    return title, rows


def render(out_path):
    md = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    title, rows = parse(md)
    first = min(r[1] for r in rows)
    last = max(r[2] for r in rows) + timedelta(days=1)
    span = (last - first).days

    pygame.init()
    pygame.display.set_mode((1, 1))
    W, row_h, top = 1344, 57, 200
    H = top + row_h * len(rows) + 40
    s = pygame.Surface((W, H))
    s.fill((255, 255, 255))

    def font(size, bold=False):
        return pygame.font.Font(BOLD if bold else REG, size)

    def blit(t, pos, size=22, bold=False, color=INK, anchor="midleft"):
        img = font(size, bold).render(t, True, color)
        s.blit(img, img.get_rect(**{anchor: pos}))

    def fmt(d):
        return d.strftime("%d.%m")

    milestones = [r for r in rows if r[3]]
    mvp = next((r for r in milestones if "MVP" in r[0]), None)
    head = f"Реліз 1.0 до {fmt(milestones[-1][1])}"
    if mvp:
        head = f"MVP до {fmt(mvp[1])}, " + head[0].lower() + head[1:]
    blit(head, (42, 42), 30, True)
    blit(title, (42, 78), 21, False, SOFT)

    x0, x1 = 438, 1110
    px = (x1 - x0) / span

    def X(d):
        return round(x0 + (d - first).days * px)

    step = 3 if span > 10 else 1
    axis_y = top - 46
    pygame.draw.line(s, LINE, (x0, axis_y), (x1, axis_y), 2)
    for k in range(0, span + 1, step):
        d = first + timedelta(days=k)
        x = X(d)
        pygame.draw.line(s, GRID, (x, axis_y), (x, H - 30), 1)
        blit(fmt(d), (x, axis_y - 20), 20, False, SOFT, "center")

    for i, (label, start, end, milestone) in enumerate(rows):
        y = top + i * row_h
        final = milestone and i == len(rows) - 1
        pygame.draw.line(s, GRID, (x0, y), (x1, y), 1)
        blit(label, (42, y), 22, final)
        if milestone:
            x = X(start + timedelta(days=1))    # віха — кінець дня
            dia = [(x, y - 14), (x + 14, y), (x, y + 14), (x - 14, y)]
            pygame.draw.polygon(s, BLUE if final else LINE, dia)
            blit(fmt(start), (x + 26, y), 20, final, INK if final else SOFT)
        else:
            r = pygame.Rect(X(start) + 2, y - 13, X(end + timedelta(days=1)) - X(start) - 4, 26)
            pygame.draw.rect(s, BAR, r, border_radius=13)
            pygame.draw.rect(s, LINE, r, 2, border_radius=13)
            blit(f"{fmt(start)}–{fmt(end)}", (r.right + 24, y), 20, False, SOFT)

    pygame.image.save(s, out_path)
    print("ok", out_path)


if __name__ == "__main__":
    render(sys.argv[1])
