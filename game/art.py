import math
import random

import pygame

from engine import assets, icons, theme, ui

_card_cache = {}
_bg_cache = {}


def _fit_size(text, max_w, start, bold=True, minimum=11):
    size = start
    while size > minimum and assets.text_size(text, size, bold)[0] > max_w:
        size -= 1
    return size


def render_card(card, w=150, desc=None, playable=True, glow=None):
    desc = desc if desc is not None else card.description()
    key = (card.id, card.upgraded, desc, w, playable, glow, card.cost)
    img = _card_cache.get(key)
    if img is not None:
        return img
    if len(_card_cache) > 400:
        _card_cache.clear()
    k = w / 150.0
    h = int(w * 1.4)
    pad = int(10 * k)
    surf = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
    r = pygame.Rect(pad, pad, w, h)
    color = theme.CARD_COLORS.get(card.type, (150, 150, 150))
    if glow:
        for i in range(pad, 0, -2):
            a = int(90 * (1 - i / pad))
            pygame.draw.rect(surf, (*glow, a), r.inflate(i * 2, i * 2), border_radius=int(14 * k) + i)
    # м'яка тінь і папір
    sh = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    pygame.draw.rect(sh, (0, 0, 0, 90), r.move(0, int(4 * k)), border_radius=int(12 * k))
    surf.blit(_blur(sh, max(2, int(4 * k))), (0, 0))
    pygame.draw.rect(surf, theme.PAPER_LIGHT, r, border_radius=int(12 * k))
    # шапка
    head = pygame.Rect(r.x, r.y, w, int(38 * k))
    pygame.draw.rect(surf, color, head, border_top_left_radius=int(12 * k), border_top_right_radius=int(12 * k))
    name_color = (210, 255, 200) if card.upgraded else theme.WHITE
    max_w = w - int(44 * k)
    size = _fit_size(card.name, max_w, int(18 * k), minimum=int(14 * k))
    name_lines = [card.name]
    if assets.text_size(card.name, size, True)[0] > max_w:
        size = int(14 * k)
        lines = assets.wrap(card.name, size, max_w, True)
        if len(lines) <= 2 and all(assets.text_size(x, size, True)[0] <= max_w for x in lines):
            name_lines = lines
        else:
            size = _fit_size(card.name, max_w, int(14 * k), minimum=8)
    lh = assets.font(size, True).get_linesize() - int(3 * k)
    y0 = head.centery - lh * (len(name_lines) - 1) / 2
    for i, line in enumerate(name_lines):
        t = assets.text_outlined(line, size, name_color, True, (40, 30, 40), 1)
        surf.blit(t, t.get_rect(center=(r.centerx + int(10 * k), y0 + i * lh)))
    # ілюстрація
    art = pygame.Rect(r.x + int(10 * k), head.bottom + int(6 * k), w - int(20 * k), int(68 * k))
    tint = tuple(int(c * 0.35 + 255 * 0.65) for c in color)
    pygame.draw.rect(surf, tint, art, border_radius=int(8 * k))
    surf.set_clip(art)
    for i in range(0, art.w, int(12 * k) or 1):
        pygame.draw.line(surf, tuple(max(0, c - 12) for c in tint), (art.x + i, art.bottom - 1),
                         (art.x + i + int(20 * k), art.y), 1)
    surf.set_clip(None)
    pygame.draw.rect(surf, theme.INK, art, max(1, int(2 * k)), border_radius=int(8 * k))
    icons.draw(surf, card.icon, art.center, int(56 * k))
    # тип і рідкість
    label = theme.CARD_TYPE_NAMES.get(card.type, "")
    rc = theme.RARITY_COLORS.get(card.rarity, (160, 160, 160))
    lt = assets.text(label, max(9, int(12 * k)), theme.INK_SOFT, True)
    pill = lt.get_rect(center=(r.centerx, art.bottom + int(12 * k))).inflate(int(14 * k), int(4 * k))
    pygame.draw.rect(surf, theme.PAPER, pill, border_radius=pill.h // 2)
    pygame.draw.rect(surf, rc, pill, max(1, int(2 * k)), border_radius=pill.h // 2)
    surf.blit(lt, lt.get_rect(center=pill.center))
    # опис на «лінованому» аркуші
    body = pygame.Rect(r.x + int(8 * k), pill.bottom + int(4 * k), w - int(16 * k), r.bottom - pill.bottom - int(12 * k))
    for y in range(body.y + int(16 * k), body.bottom, int(16 * k) or 1):
        pygame.draw.line(surf, theme.LINE_BLUE, (body.x, y), (body.right, y), 1)
    fs = int(15 * k)
    fs = ui.fit_wrapped(desc, body.inflate(-4, 0), fs, line_gap=0, minimum=8)
    ui.draw_wrapped(surf, desc, body, fs, theme.INK, False, "center", 0, "center", fit=False)
    # рамка
    border = (60, 140, 70) if card.upgraded else theme.INK
    pygame.draw.rect(surf, border, r, max(2, int(3 * k)), border_radius=int(12 * k))
    # вартість
    if not card.unplayable:
        c = (r.x + int(14 * k), r.y + int(14 * k))
        rad = int(17 * k)
        pygame.draw.circle(surf, theme.ENERGY if playable else (180, 170, 150), c, rad)
        pygame.draw.circle(surf, theme.INK, c, rad, max(2, int(3 * k)))
        ct = assets.text(str(card.cost), int(22 * k), theme.INK, True)
        surf.blit(ct, ct.get_rect(center=(c[0], c[1] + 1)))
    if not playable:
        veil = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(veil, (60, 60, 70, 70), veil.get_rect(), border_radius=int(12 * k))
        surf.blit(veil, r)
    _card_cache[key] = surf
    return surf


def draw_card(surf, card, center, w=150, angle=0.0, desc=None, playable=True, glow=None, alpha=255):
    img = render_card(card, int(w), desc, playable, glow)
    if angle:
        img = pygame.transform.rotozoom(img, angle, 1.0)
    if alpha < 255:
        img = img.copy()
        img.set_alpha(alpha)
    rect = img.get_rect(center=(int(center[0]), int(center[1])))
    surf.blit(img, rect)
    return rect


SS = 2   # спрайти малюються вдвічі більшими і зменшуються – так краї гладкі
_sprite_cache = {}


def _darker(c, d=30):
    return tuple(max(0, v - d) for v in c[:3])


def _lighter(c, d=30):
    return tuple(min(255, v + d) for v in c[:3])


def _blur(surf, radius, edges=False):
    """Швидке гаусове розмиття: розмивається зменшена копія, потім плавно збільшується.
    Пряме розмиття великим радіусом у pygame-ce повільне (десятки мс на спрайт).
    edges=True продовжує крайові пікселі (віньєтки), інакше за межами – прозоро."""
    scale = max(1, round(radius / 2))
    if scale == 1:
        return pygame.transform.gaussian_blur(surf, max(1, int(radius)), edges)
    w, h = surf.get_size()
    small = pygame.transform.smoothscale(surf, (max(1, w // scale), max(1, h // scale)))
    return pygame.transform.smoothscale(pygame.transform.gaussian_blur(small, 2, edges), (w, h))


def _drop_shadow(dst, rect, radius, offset, alpha, blur):
    """М'яка тінь під прямокутником (рама, плакат, сторінка)."""
    rect = pygame.Rect(rect)
    m = blur * 2
    sh = pygame.Surface((rect.w + 2 * m, rect.h + 2 * m), pygame.SRCALPHA)
    pygame.draw.rect(sh, (0, 0, 0, alpha), (m, m, rect.w, rect.h), border_radius=radius)
    dst.blit(_blur(sh, blur), (rect.x + offset[0] - m, rect.y + offset[1] - m))


def _shade(layer, strength=1.0):
    """Об'єм спрайта при світлі зверху-зліва: легкий градієнт по всій фігурі, м'яка тінь
    уздовж нижнього-правого краю силуету і відблиск уздовж верхнього-лівого."""
    w, h = layer.get_size()
    g = pygame.Surface((2, 2), 0, 32)
    for (x, y), v in {(0, 0): 255, (1, 0): int(255 - 14 * strength), (0, 1): int(255 - 18 * strength),
                      (1, 1): int(255 - 34 * strength)}.items():
        g.set_at((x, y), (v, v, min(255, v + 6)))
    layer.blit(pygame.transform.smoothscale(g, (w, h)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    mask = pygame.mask.from_surface(layer, 8)
    inside = mask.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(255, 255, 255, 0))
    d = max(3, int(min(w, h) * 0.035))
    # зовнішність силуету, зсунута до світла, накриває протилежний край зсередини
    for shift, color, alpha in (((-d, -d), (30, 22, 40), 120), ((d, d), (255, 250, 236), 80)):
        rim = pygame.Surface((w, h), pygame.SRCALPHA)
        rim.fill((*color, 0))
        rim.blit(mask.to_surface(setcolor=(*color, 0), unsetcolor=(*color, 255)), shift)
        rim = _blur(rim, d * 1.4)
        rim.fill((255, 255, 255, int(alpha * min(1.0, strength))), special_flags=pygame.BLEND_RGBA_MULT)
        rim.blit(inside, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        layer.blit(rim, (0, 0))


def _soft_shadow(w, h, alpha=80):
    """Тінь під ногами: темніше ядро в точці контакту і широка розмита напівтінь."""
    key = ("shadow", w, h, alpha)
    sh = _sprite_cache.get(key)
    if sh is None:
        m = h
        sh = pygame.Surface((w + 2 * m, h + 2 * m), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, alpha), (m, m, w, h))
        core = pygame.Rect(0, 0, w * 0.62, h * 0.55)
        core.center = (m + w // 2, m + h // 2)
        pygame.draw.ellipse(sh, (0, 0, 0, min(255, int(alpha * 1.7))), core)
        sh = _blur(sh, h * 0.4)
        _sprite_cache[key] = sh
    return sh


def _eye(surf, x, y, r, look, k, blink, ink=theme.INK):
    if blink:
        pygame.draw.line(surf, ink, (x - r, y), (x + r, y), max(2, int(3 * k)))
        return
    pygame.draw.ellipse(surf, theme.WHITE, (x - r, y - r * 1.15, r * 2, r * 2.3))
    pygame.draw.ellipse(surf, ink, (x - r, y - r * 1.15, r * 2, r * 2.3), max(1, int(2 * k)))
    px = x + look * r * 0.35
    pygame.draw.circle(surf, ink, (px, y + r * 0.15), r * 0.55)
    pygame.draw.circle(surf, theme.WHITE, (px - r * 0.2, y - r * 0.15), max(1, r * 0.18))


def _face(surf, cx, cy, k, blink=False, mood="angry", tier="normal", look=-1):
    ink = theme.INK
    lw = max(2, int(3 * k))
    ex = 14 * k
    for side in (-1, 1):
        x = cx + side * ex
        _eye(surf, x, cy, 8 * k, look, k, blink)
        if mood == "worried":   # брови будиночком
            pygame.draw.line(surf, ink, (x - 8 * k, cy - (10 if side > 0 else 15) * k),
                             (x + 8 * k, cy - (15 if side > 0 else 10) * k), lw)
        else:
            tilt = 6 if tier != "normal" else 4
            pygame.draw.line(surf, ink, (x - 9 * k, cy - (12 + (tilt if side < 0 else 0)) * k),
                             (x + 9 * k, cy - (12 + (tilt if side > 0 else 0)) * k), lw + (1 if tier == "boss" else 0))
    if tier == "normal" and mood != "worried":   # рум'янець злості
        for side in (-1, 1):
            blush = pygame.Surface((int(12 * k), int(7 * k)), pygame.SRCALPHA)
            pygame.draw.ellipse(blush, (230, 110, 110, 90), blush.get_rect())
            surf.blit(blush, blush.get_rect(center=(cx + side * 22 * k, cy + 12 * k)))
    m = cy + 18 * k
    if mood == "worried":
        pts = [(cx - 10 * k + i * 4 * k, m + (2 if i % 2 else -1) * k) for i in range(6)]
        pygame.draw.lines(surf, ink, False, pts, lw)
        drop = [(cx + 30 * k, cy - 14 * k), (cx + 26 * k, cy - 4 * k), (cx + 34 * k, cy - 4 * k)]
        pygame.draw.polygon(surf, (140, 200, 240), drop)
        pygame.draw.circle(surf, (140, 200, 240), (cx + 30 * k, cy - 3 * k), 4 * k)
    elif tier == "normal":
        pts = [(cx - 12 * k, m + 3 * k), (cx - 6 * k, m - 2 * k), (cx, m + 3 * k), (cx + 6 * k, m - 2 * k),
               (cx + 12 * k, m + 3 * k)]
        pygame.draw.lines(surf, ink, False, pts, lw)
    else:   # оскал: еліта з іклами, бос – повний рот зубів
        mouth = pygame.Rect(cx - 15 * k, m - 5 * k, 30 * k, 12 * k)
        pygame.draw.rect(surf, (90, 40, 50), mouth, border_radius=int(5 * k))
        if tier == "boss":
            for i in range(5):
                tx = mouth.x + 3 * k + i * 5.4 * k
                pygame.draw.polygon(surf, theme.WHITE, [(tx, mouth.y), (tx + 5 * k, mouth.y), (tx + 2.5 * k, mouth.y + 5 * k)])
        else:
            for tx in (mouth.x + 4 * k, mouth.right - 9 * k):
                pygame.draw.polygon(surf, theme.WHITE, [(tx, mouth.y), (tx + 5 * k, mouth.y), (tx + 2.5 * k, mouth.y + 6 * k)])
        pygame.draw.rect(surf, ink, mouth, max(1, int(2 * k)), border_radius=int(5 * k))


def _enemy_body(layer, art, body, k):
    """Тіло ворога-документа. Повертає висоту, на якій малювати обличчя."""
    shape = art.get("shape", "sheet")
    color = tuple(art.get("color", [240, 235, 220]))
    W, H = body.w, body.h
    ink = theme.INK
    lw = max(2, int(3 * k))
    face_y = body.y + H * 0.42

    def outline_rect(r, c, rad=8):
        pygame.draw.rect(layer, c, r, border_radius=int(rad * k))
        pygame.draw.rect(layer, ink, r, lw, border_radius=int(rad * k))

    if shape in ("sheet", "checklist", "exam"):
        pts = [(body.x, body.y), (body.right - 26 * k, body.y), (body.right, body.y + 26 * k),
               (body.right, body.bottom), (body.x, body.bottom)]
        pygame.draw.polygon(layer, color, pts)
        pygame.draw.polygon(layer, ink, pts, lw)
        fold = [(body.right - 26 * k, body.y), (body.right - 26 * k, body.y + 26 * k), (body.right, body.y + 26 * k)]
        pygame.draw.polygon(layer, _darker(color), fold)
        pygame.draw.polygon(layer, ink, fold, lw)
        for i in range(5):
            y = body.y + H * 0.66 + i * 9 * k
            if y < body.bottom - 6 * k:
                pygame.draw.line(layer, theme.LINE_BLUE, (body.x + 10 * k, y), (body.right - 10 * k, y), max(1, int(2 * k)))
        if shape == "checklist":
            for i in range(3):
                y = body.y + H * 0.68 + i * 13 * k
                bx = pygame.Rect(body.x + 10 * k, y, 9 * k, 9 * k)
                pygame.draw.rect(layer, ink, bx, max(1, int(2 * k)))
                if i == 1:
                    pygame.draw.line(layer, theme.BAD, bx.topleft, bx.bottomright, max(2, int(2 * k)))
        if shape == "exam":
            sym = art.get("symbol", "?")
            st = assets.text(sym, int(64 * k), _darker(color, 70), True)
            layer.blit(st, st.get_rect(center=(body.centerx, body.y + H * 0.78)))
            ht = assets.text("ЕКЗАМЕН" if sym == "∫" else "МОДУЛЬНА", int(14 * k), ink, True)
            layer.blit(ht, ht.get_rect(center=(body.centerx - 8 * k, body.y + 14 * k)))
    elif shape == "binder":
        outline_rect(body, color, 10)
        spine = pygame.Rect(body.x, body.y, 18 * k, H)
        pygame.draw.rect(layer, _darker(color, 40), spine, border_radius=int(8 * k))
        for i in range(3):
            c = (spine.centerx, body.y + H * (0.25 + i * 0.25))
            pygame.draw.circle(layer, theme.PAPER, c, 5 * k)
            pygame.draw.circle(layer, ink, c, 5 * k, max(1, int(2 * k)))
        outline_rect(pygame.Rect(body.x + 30 * k, body.y + H * 0.68, W - 44 * k, 24 * k), theme.PAPER, 4)
    elif shape == "stack":
        for i in range(3, 0, -1):
            outline_rect(body.move(i * 6 * k, -i * 6 * k), _darker(color, i * 12), 4)
        outline_rect(body, color, 4)
        for i in range(4):
            y = body.y + H * 0.66 + i * 9 * k
            pygame.draw.line(layer, theme.LINE_BLUE, (body.x + 10 * k, y), (body.right - 10 * k, y), max(1, int(2 * k)))
    elif shape == "clock":
        c = body.center
        rad = min(W, H) * 0.5
        for side in (-1, 1):
            bell = (c[0] + side * rad * 0.6, c[1] - rad * 0.85)
            pygame.draw.circle(layer, (200, 200, 210), bell, rad * 0.3)
            pygame.draw.circle(layer, ink, bell, rad * 0.3, lw)
        pygame.draw.circle(layer, color, c, rad)
        pygame.draw.circle(layer, theme.PAPER_LIGHT, c, rad * 0.78)
        pygame.draw.circle(layer, ink, c, rad, lw)
        for i in range(12):
            a = i * math.pi / 6
            pygame.draw.line(layer, ink, (c[0] + math.cos(a) * rad * 0.66, c[1] + math.sin(a) * rad * 0.66),
                             (c[0] + math.cos(a) * rad * 0.74, c[1] + math.sin(a) * rad * 0.74), max(1, int(2 * k)))
        face_y = c[1] - 4 * k
    elif shape == "bubble":
        r = pygame.Rect(body.x, body.y + H * 0.15, W, H * 0.6)
        pygame.draw.ellipse(layer, color, r)
        pygame.draw.ellipse(layer, ink, r, lw)
        tail = [(r.centerx - 10 * k, r.bottom - 6 * k), (r.centerx - 22 * k, r.bottom + 20 * k), (r.centerx + 8 * k, r.bottom - 4 * k)]
        pygame.draw.polygon(layer, color, tail)
        pygame.draw.lines(layer, ink, False, tail, lw)
        q = assets.text(art.get("symbol", "?"), int(30 * k), ink, True)
        layer.blit(q, q.get_rect(center=(r.right - 18 * k, r.y + 18 * k)))
        face_y = r.centery
    elif shape == "screen":
        scr = pygame.Rect(body.x, body.y + H * 0.08, W, H * 0.66)
        outline_rect(scr, (60, 64, 80), 8)
        inner = scr.inflate(-12 * k, -12 * k)
        pygame.draw.rect(layer, color, inner, border_radius=int(4 * k))
        tile_w = inner.w / 4
        for i in range(4):
            tile = pygame.Rect(inner.x + i * tile_w + 2 * k, inner.bottom - 18 * k, tile_w - 4 * k, 15 * k)
            pygame.draw.rect(layer, (40, 44, 58) if i % 2 else (90, 110, 140), tile, border_radius=int(2 * k))
            if i % 2:
                pygame.draw.circle(layer, (200, 90, 90), tile.center, 4 * k, max(1, int(2 * k)))
        pygame.draw.circle(layer, (220, 70, 70), (inner.right - 10 * k, inner.y + 10 * k), 4 * k)
        base = [(body.x - 10 * k, body.bottom), (body.right + 10 * k, body.bottom),
                (scr.right, scr.bottom + 4 * k), (scr.x, scr.bottom + 4 * k)]
        pygame.draw.polygon(layer, (190, 190, 200), base)
        pygame.draw.polygon(layer, ink, base, lw)
        face_y = inner.y + inner.h * 0.38
    elif shape == "book":
        outline_rect(body, color, 6)
        pygame.draw.rect(layer, theme.PAPER_LIGHT, (body.right - 10 * k, body.y + 6 * k, 6 * k, H - 12 * k))
        gold = (230, 200, 110)
        pygame.draw.rect(layer, gold, body.inflate(-16 * k, -16 * k), max(1, int(2 * k)), border_radius=int(4 * k))
        st = assets.text(art.get("symbol", ""), int(40 * k), gold, True)
        layer.blit(st, st.get_rect(center=(body.centerx, body.y + H * 0.78)))
    elif shape == "calendar":
        outline_rect(body, theme.PAPER_LIGHT, 8)
        top = pygame.Rect(body.x, body.y, W, 30 * k)
        pygame.draw.rect(layer, color, top, border_top_left_radius=int(8 * k), border_top_right_radius=int(8 * k))
        pygame.draw.rect(layer, ink, top, lw, border_top_left_radius=int(8 * k), border_top_right_radius=int(8 * k))
        for i in range(2):
            pygame.draw.circle(layer, ink, (body.x + W * (0.3 + 0.4 * i), body.y), 5 * k)
        num = assets.text("31", int(30 * k), theme.BAD, True)
        layer.blit(num, num.get_rect(center=(body.centerx, body.y + H * 0.8)))
        face_y = body.y + H * 0.48
    elif shape == "stamp":
        outline_rect(pygame.Rect(body.centerx - W * 0.2, body.y, W * 0.4, H * 0.3), (150, 100, 80), 12)
        base = pygame.Rect(body.x, body.y + H * 0.28, W, H * 0.72)
        outline_rect(base, color, 8)
        pygame.draw.rect(layer, theme.BAD, (base.x + 6 * k, base.bottom - 20 * k, base.w - 12 * k, 14 * k),
                         max(1, int(2 * k)), border_radius=int(3 * k))
        face_y = base.y + base.h * 0.38
    elif shape == "magnifier":
        c = (body.centerx, body.y + H * 0.38)
        rad = W * 0.42
        pygame.draw.line(layer, (120, 90, 70), (c[0] + rad * 0.6, c[1] + rad * 0.6), (body.right - 4 * k, body.bottom - 4 * k), int(14 * k))
        pygame.draw.circle(layer, color, c, rad)
        pygame.draw.circle(layer, (230, 240, 250), (c[0] - rad * 0.35, c[1] - rad * 0.35), rad * 0.2)
        pygame.draw.circle(layer, ink, c, rad, int(6 * k))
        face_y = c[1]
    else:
        outline_rect(body, color)
    if art.get("horns"):
        for side in (-1, 1):
            x = body.centerx + side * W * 0.3
            horn = [(x - 8 * k, body.y + 4 * k), (x + side * 6 * k, body.y - 20 * k), (x + 8 * k, body.y + 4 * k)]
            pygame.draw.polygon(layer, (110, 56, 66), horn)
            pygame.draw.polygon(layer, ink, horn, max(2, int(2 * k)))
    return face_y


def _enemy_sprite(enemy, blink, mood):
    art = enemy.data.get("art", {})
    tier = enemy.data.get("tier", "normal")
    key = ("enemy", enemy.data["id"], blink, mood)
    hit = _sprite_cache.get(key)
    if hit:
        return hit
    s = art.get("size", 1.0)
    W, H, pad = int(110 * s), int(140 * s), 40
    k = s * SS
    layer = pygame.Surface(((W + pad * 2) * SS, (H + pad * 2) * SS), pygame.SRCALPHA)
    body = pygame.Rect(pad * SS, pad * SS, W * SS, H * SS)
    face_y = _enemy_body(layer, art, body, k)
    _shade(layer, 1.2 if tier == "boss" else 1.0)
    _face(layer, body.centerx, face_y, k, blink, mood, "elite" if tier == "minion" else tier)
    sprite = pygame.transform.smoothscale(layer, (W + pad * 2, H + pad * 2))
    hit = (sprite, pygame.mask.from_surface(sprite), (body.centerx / SS, body.centery / SS))
    _sprite_cache[key] = hit
    return hit


def draw_enemy(surf, enemy, bottom_center, t, flash=0.0, alpha=255):
    art = enemy.data.get("art", {})
    s = art.get("size", 1.0)
    W, H, pad = int(110 * s), int(140 * s), 40
    bob = math.sin(t * 2.2 + enemy.uid) * 4
    blink = (t + enemy.uid * 0.7) % 4.0 < 0.12
    mood = "worried" if enemy.max_hp and enemy.hp / enemy.max_hp < 0.35 else "angry"
    sprite, mask, center = _enemy_sprite(enemy, blink, mood)
    img = sprite
    if art.get("shape") == "clock":
        img = sprite.copy()
        a = t * 3
        rad = min(W, H) * 0.5
        pygame.draw.line(img, theme.BAD, (center[0] + math.cos(a) * rad * 0.56, center[1] + math.sin(a) * rad * 0.56),
                         (center[0] + math.cos(a) * rad * 0.76, center[1] + math.sin(a) * rad * 0.76), 4)
    if flash > 0:
        img = img.copy() if img is sprite else img
        img.blit(mask.to_surface(setcolor=(255, 255, 255, int(200 * flash)), unsetcolor=(0, 0, 0, 0)), (0, 0))
        w, h = img.get_size()
        img = pygame.transform.smoothscale(img, (int(w * (1 + 0.08 * flash)), int(h * (1 - 0.06 * flash))))
    if alpha < 255:
        img = img.copy() if img is sprite else img
        img.set_alpha(alpha)
    x, y = bottom_center
    sh = _soft_shadow(int(W * 1.1), 22, int(90 * alpha / 255))
    surf.blit(sh, sh.get_rect(center=(x, y + 4)))
    surf.blit(img, img.get_rect(midbottom=(x, y + pad + bob)))
    return pygame.Rect(x - W // 2, y - H + bob, W, H)


# ================================================================ студент
STUDENT = {
    "programmer": {"top": (78, 116, 178), "pants": (58, 66, 98), "hair": (70, 48, 38), "shoe": (226, 84, 76),
                   "bag": (214, 120, 60), "glasses": True},
    "economist": {"top": (62, 118, 86), "pants": (70, 64, 78), "hair": (46, 36, 34), "shoe": (110, 70, 50),
                  "bag": (150, 96, 64), "glasses": False},
}


def _student_legs(look):
    key = ("legs", tuple(look.items()))
    hit = _sprite_cache.get(key)
    if hit:
        return hit
    S = SS
    ink = theme.INK
    layer = pygame.Surface((200 * S, 90 * S), pygame.SRCALPHA)
    for dx in (-24, 6):
        leg = pygame.Rect((100 + dx) * S, 0, 20 * S, 76 * S)
        pygame.draw.rect(layer, look["pants"], leg, border_radius=7 * S)
        pygame.draw.rect(layer, _darker(look["pants"], 18), (leg.x + 12 * S, leg.y, 8 * S, leg.h), border_radius=6 * S)
        pygame.draw.rect(layer, ink, leg, 3 * S, border_radius=7 * S)
        shoe = pygame.Rect((100 + dx - 5) * S, 68 * S, 30 * S, 14 * S)
        pygame.draw.rect(layer, theme.PAPER_LIGHT if look["shoe"] != (110, 70, 50) else look["shoe"], shoe,
                         border_radius=6 * S)
        pygame.draw.line(layer, look["shoe"], (shoe.x + 6 * S, shoe.y + 5 * S), (shoe.right - 6 * S, shoe.y + 5 * S), 3 * S)
        pygame.draw.rect(layer, ink, shoe, 3 * S, border_radius=6 * S)
    _shade(layer, 0.8)
    out = pygame.transform.smoothscale(layer, (200, 90))
    _sprite_cache[key] = out
    return out


def _student_top(character, mood, blink):
    key = ("student", character, mood, blink)
    hit = _sprite_cache.get(key)
    if hit:
        return hit
    look = STUDENT.get(character, STUDENT["programmer"])
    S = SS
    ink = theme.INK
    lw = 3 * S
    skin, skin_dark = (242, 204, 174), (222, 176, 146)
    layer = pygame.Surface((200 * S, 210 * S), pygame.SRCALPHA)

    def R(x, y, w, h):
        return pygame.Rect(x * S, y * S, w * S, h * S)

    def P(x, y):
        return (x * S, y * S)

    cx = 100
    top, top_dark = look["top"], _darker(look["top"], 28)
    # рюкзак за спиною
    bag = R(cx - 66, 92, 42, 78)
    pygame.draw.rect(layer, look["bag"], bag, border_radius=14 * S)
    pygame.draw.rect(layer, _darker(look["bag"], 30), R(cx - 62, 128, 34, 30), border_radius=8 * S)
    pygame.draw.rect(layer, ink, bag, lw, border_radius=14 * S)
    if character == "programmer":   # капюшон за шиєю
        pygame.draw.ellipse(layer, top_dark, R(cx - 34, 74, 70, 40))
        pygame.draw.ellipse(layer, ink, R(cx - 34, 74, 70, 40), lw)
    # тулуб
    body = R(cx - 42, 88, 84, 112)
    pygame.draw.rect(layer, top, body, border_radius=24 * S)
    pygame.draw.rect(layer, top_dark, R(cx + 16, 92, 24, 104), border_radius=14 * S)
    if character == "programmer":
        pygame.draw.rect(layer, top_dark, R(cx - 24, 150, 48, 26), border_radius=10 * S)    # кишеня-кенгуру
        pygame.draw.rect(layer, ink, R(cx - 24, 150, 48, 26), 2 * S, border_radius=10 * S)
        for dx in (-9, 9):   # шнурки
            pygame.draw.line(layer, theme.PAPER_LIGHT, P(cx + dx, 96), P(cx + dx * 1.2, 126), 2 * S)
            pygame.draw.circle(layer, theme.PAPER_LIGHT, P(cx + dx * 1.2, 127), 2.5 * S)
    else:   # піджак, сорочка, краватка
        pygame.draw.polygon(layer, theme.PAPER_LIGHT, [P(cx - 16, 90), P(cx + 16, 90), P(cx, 136)])
        pygame.draw.polygon(layer, (196, 64, 64), [P(cx - 5, 96), P(cx + 5, 96), P(cx + 7, 130), P(cx, 140), P(cx - 7, 130)])
        pygame.draw.polygon(layer, ink, [P(cx - 5, 96), P(cx + 5, 96), P(cx + 7, 130), P(cx, 140), P(cx - 7, 130)], 2 * S)
        for side in (-1, 1):
            pygame.draw.line(layer, ink, P(cx + side * 16, 90), P(cx, 136), 2 * S)
        for i in range(2):
            pygame.draw.circle(layer, ink, P(cx + 4, 154 + i * 16), 2.5 * S)
    pygame.draw.rect(layer, ink, body, lw, border_radius=24 * S)
    # ліва рука вздовж тіла
    arm = R(cx - 52, 100, 22, 70)
    pygame.draw.rect(layer, top, arm, border_radius=11 * S)
    pygame.draw.rect(layer, ink, arm, lw, border_radius=11 * S)
    pygame.draw.circle(layer, skin, P(cx - 41, 172), 10 * S)
    pygame.draw.circle(layer, ink, P(cx - 41, 172), 10 * S, lw)
    # права рука тримає ноутбук / папку
    item = R(cx + 24, 126, 44, 34) if character == "programmer" else R(cx + 28, 116, 34, 46)
    if character == "programmer":
        pygame.draw.rect(layer, (176, 182, 196), item, border_radius=5 * S)
        pygame.draw.rect(layer, (138, 146, 164), item.inflate(-10 * S, -10 * S), border_radius=3 * S)
        pygame.draw.circle(layer, theme.PAPER_LIGHT, item.center, 4 * S)
    else:
        pygame.draw.rect(layer, (214, 170, 92), item, border_radius=4 * S)
        st = assets.text("₴", 26 * S, _darker((214, 170, 92), 70), True)
        layer.blit(st, st.get_rect(center=item.center))
    pygame.draw.rect(layer, ink, item, lw, border_radius=5 * S)
    sleeve = R(cx + 28, 98, 22, 50)
    pygame.draw.rect(layer, top_dark, sleeve, border_radius=11 * S)
    pygame.draw.rect(layer, ink, sleeve, lw, border_radius=11 * S)
    pygame.draw.circle(layer, skin, P(cx + 44, 146), 10 * S)
    pygame.draw.circle(layer, ink, P(cx + 44, 146), 10 * S, lw)
    if character == "programmer":   # навушники на шиї
        pygame.draw.arc(layer, (60, 62, 74), R(cx - 26, 70, 56, 40), math.pi, 2 * math.pi, 5 * S)
        for dx in (-26, 24):
            pygame.draw.rect(layer, (60, 62, 74), R(cx + dx - 2, 84, 10, 16), border_radius=4 * S)
            pygame.draw.rect(layer, ink, R(cx + dx - 2, 84, 10, 16), 2 * S, border_radius=4 * S)
    # голова
    hc = (cx + 4, 46)
    pygame.draw.circle(layer, skin, P(*hc), 38 * S)
    pygame.draw.circle(layer, skin_dark, P(hc[0] + 8, hc[1] + 6), 28 * S)
    pygame.draw.circle(layer, skin, P(hc[0] - 3, hc[1] - 2), 30 * S)
    pygame.draw.circle(layer, skin, P(hc[0] - 36, hc[1] + 4), 8 * S)    # вухо
    pygame.draw.circle(layer, ink, P(hc[0] - 36, hc[1] + 4), 8 * S, 2 * S)
    pygame.draw.circle(layer, ink, P(*hc), 38 * S, lw)
    hair = look["hair"]
    if character == "programmer":   # скуйовджене волосся
        pts = [(-40, 4), (-38, -22), (-28, -36), (-10, -44), (6, -42), (24, -38), (38, -24), (42, -6), (30, -14),
               (20, -6), (14, -18), (4, -10), (-6, -20), (-16, -10), (-26, -16), (-30, -2)]
    else:   # акуратний проділ
        pts = [(-40, 4), (-40, -20), (-30, -36), (-8, -44), (16, -42), (34, -32), (42, -12), (40, -2), (28, -18),
               (6, -24), (-14, -22), (-28, -12)]
    poly = [P(hc[0] + x, hc[1] + y) for x, y in pts]
    pygame.draw.polygon(layer, hair, poly)
    pygame.draw.polygon(layer, ink, poly, lw)
    pygame.draw.arc(layer, _lighter(hair, 50), R(hc[0] - 22, hc[1] - 40, 30, 18), math.pi * 0.2, math.pi * 0.8, 3 * S)
    # обличчя: дивиться праворуч, на завдання
    for dx in (8, 26):
        e = (hc[0] + dx, hc[1] + 4)
        if mood == "hurt":
            pygame.draw.lines(layer, ink, False, [P(e[0] - 5, e[1] - 4), P(e[0] + 4, e[1]), P(e[0] - 5, e[1] + 4)], lw)
        else:
            _eye(layer, e[0] * S, e[1] * S, 6 * S, 1, S, blink)
        brow_y = e[1] - (12 if mood in ("panic", "hurt") else 10)
        tilt = 3 if mood in ("panic", "tired") else 0
        pygame.draw.line(layer, ink, P(e[0] - 6, brow_y + (0 if dx == 8 else tilt)),
                         P(e[0] + 6, brow_y + (tilt if dx == 8 else 0)), lw)
        bags = (176, 120, 140) if mood != "ok" else (206, 160, 166)
        pygame.draw.arc(layer, bags, R(e[0] - 6, e[1] + 6, 12, 7), math.pi, 2 * math.pi, 2 * S)
    if look["glasses"]:
        for dx in (8, 26):
            pygame.draw.circle(layer, ink, P(hc[0] + dx, hc[1] + 4), 10 * S, 2 * S)
        pygame.draw.line(layer, ink, P(hc[0] + 18, hc[1] + 3), P(hc[0] + 16, hc[1] + 3), 2 * S)
        pygame.draw.line(layer, ink, P(hc[0] - 2, hc[1] + 2), P(hc[0] - 32, hc[1] - 2), 2 * S)
    mouth = (hc[0] + 17, hc[1] + 24)
    if mood == "ok":
        pygame.draw.arc(layer, ink, R(mouth[0] - 8, mouth[1] - 6, 16, 10), math.pi * 1.1, math.pi * 1.9, lw)
    elif mood == "tired":
        pygame.draw.line(layer, ink, P(mouth[0] - 6, mouth[1]), P(mouth[0] + 6, mouth[1] + 1), lw)
    else:
        pygame.draw.ellipse(layer, (110, 50, 60), R(mouth[0] - 6, mouth[1] - 4, 12, 11))
        pygame.draw.ellipse(layer, ink, R(mouth[0] - 6, mouth[1] - 4, 12, 11), 2 * S)
    if mood in ("panic", "hurt"):
        for (dx, dy) in ((-30, -26), (42, -18)):
            d = (hc[0] + dx, hc[1] + dy)
            pygame.draw.polygon(layer, (140, 200, 240), [P(d[0], d[1] - 8), P(d[0] - 4, d[1]), P(d[0] + 4, d[1])])
            pygame.draw.circle(layer, (140, 200, 240), P(d[0], d[1] + 1), 4 * S)
    _shade(layer, 0.9)
    out = pygame.transform.smoothscale(layer, (200, 210))
    hit = (out, pygame.mask.from_surface(out))
    _sprite_cache[key] = hit
    return hit


def student_portrait(character, diameter, bg):
    """Голова і плечі студента в крузі – для екрана вибору спеціальності."""
    key = ("portrait", character, diameter, bg)
    hit = _sprite_cache.get(key)
    if hit:
        return hit
    top, _ = _student_top(character, "ok", False)
    crop = top.subsurface(pygame.Rect(22, 0, 164, 164)).copy()
    d = diameter * SS
    layer = pygame.Surface((d, d), pygame.SRCALPHA)
    pygame.draw.circle(layer, bg, (d // 2, d // 2), d // 2)
    face = pygame.transform.smoothscale(crop, (int(d * 1.0), int(d * 1.0)))
    layer.blit(face, face.get_rect(midtop=(d // 2 + d * 0.02, d * 0.1)))
    mask = pygame.Surface((d, d), pygame.SRCALPHA)
    pygame.draw.circle(mask, (255, 255, 255, 255), (d // 2, d // 2), d // 2)
    layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.circle(layer, theme.INK, (d // 2, d // 2), d // 2, 3 * SS)
    out = pygame.transform.smoothscale(layer, (diameter, diameter))
    _sprite_cache[key] = out
    return out


def draw_student(surf, bottom_center, t, flash=0.0, character="programmer", nerves=1.0):
    x, y = bottom_center
    breathe = math.sin(t * 2.0) * 2
    blink = (t % 5.0) < 0.12
    if flash > 0.4:
        mood = "hurt"
    else:
        mood = "ok" if nerves > 0.6 else "tired" if nerves > 0.3 else "panic"
    look = STUDENT.get(character, STUDENT["programmer"])
    legs = _student_legs(look)
    top, mask = _student_top(character, mood, blink)
    sh = _soft_shadow(140, 24, 90)
    surf.blit(sh, sh.get_rect(center=(x, y + 2)))
    surf.blit(legs, legs.get_rect(midbottom=(x, y + 4)))
    img = top
    if flash > 0:
        img = top.copy()
        img.blit(mask.to_surface(setcolor=(255, 80, 80, int(180 * flash)), unsetcolor=(0, 0, 0, 0)), (0, 0))
    surf.blit(img, img.get_rect(midbottom=(x, y - 66 + breathe)))
    return pygame.Rect(x - 60, y - 270, 120, 270)


def _chalk_grain():
    """Плитка шуму: множенням на неї текст стає зернистим, як крейда."""
    tile = _sprite_cache.get("chalk_grain")
    if tile is None:
        rng = random.Random(11)
        tile = pygame.Surface((96, 96), pygame.SRCALPHA)
        levels = (255, 255, 255, 235, 210, 170, 120, 60)
        for x in range(96):
            for y in range(96):
                tile.set_at((x, y), (255, 255, 255, rng.choice(levels)))
        _sprite_cache["chalk_grain"] = tile
    return tile


def _chalk_text(text, size, rng, alpha, color=theme.CHALK_DIM, bold=False, tilt=3.0):
    img = assets.text(text, size, color, bold).copy()
    grain = _chalk_grain()
    gw, gh = grain.get_size()
    ox, oy = rng.randrange(gw), rng.randrange(gh)
    for x in range(-ox, img.get_width(), gw):
        for y in range(-oy, img.get_height(), gh):
            img.blit(grain, (x, y), special_flags=pygame.BLEND_RGBA_MULT)
    if tilt:
        img = pygame.transform.rotozoom(img, rng.uniform(-tilt, tilt), 1.0)
    img.set_alpha(alpha)
    return img


def _chalk_scribbles(surf, rect, rng, n=12, avoid=(), scale=1):
    formulas = ["∫ f(x) dx", "lim x→∞", "E = mc²", "a² + b² = c²", "∑ 1/n²", "sin²x + cos²x = 1",
                "Δ = b² − 4ac", "f'(x) = 0", "dy/dx", "π ≈ 3.14", "log₂ n", "n! = n·(n−1)!", "y = kx + b"]
    rng.shuffle(formulas)
    taken = [pygame.Rect(a) for a in avoid]
    placed = 0
    for i in range(n * 3):
        if placed >= n:
            break
        s = formulas[i % len(formulas)]
        img = _chalk_text(s, rng.randint(18, 28) * scale, rng, rng.randint(90, 150))
        for _ in range(40):
            mx, my = 10 * scale, 8 * scale
            x = rng.randint(rect.x + mx, max(rect.x + mx + 1, rect.right - img.get_width() - mx))
            y = rng.randint(rect.y + my, max(rect.y + my + 1, rect.bottom - img.get_height() - my))
            r = pygame.Rect(x, y, img.get_width(), img.get_height())
            if (rect.contains(r)
                    and not any(r.inflate(24 * scale, 12 * scale).colliderect(t) for t in taken)):
                surf.blit(img, r)
                taken.append(r)
                placed += 1
                break


CHAPTER_THEMES = {
    1: {"wall": (214, 196, 168), "board": theme.BOARD, "floor": (150, 110, 80),
        "poster": ("ВИЩА МАТЕМАТИКА", ["∫ x dx = x²/2", "(xⁿ)' = nxⁿ⁻¹", "sin' x = cos x"], (250, 236, 200))},
    2: {"wall": (186, 204, 190), "board": (46, 70, 64), "floor": (130, 110, 92),
        "poster": ("ТИХО! ОНЛАЙН-ПАРА", ["увімкни мікрофон", "вимкни камеру?", "НІ"], (226, 238, 250))},
    3: {"wall": (176, 150, 128), "board": (52, 60, 72), "floor": (120, 88, 66),
        "poster": ("КУРСОВА", ["Вступ – 3 с.", "Розділ 1 – ???", "Висновки – завтра"], (246, 230, 210))},
    4: {"wall": (150, 160, 182), "board": (40, 52, 80), "floor": (96, 84, 96),
        "poster": ("ЗАХИСТ ДИПЛОМА", ["доповідь – 10 хв", "питання – ∞", "оцінка – ?"], (236, 232, 246))},
}


def _gradient_rect(s, rect, top, bottom):
    for i in range(rect.h):
        k = i / max(1, rect.h - 1)
        c = tuple(int(a + (b - a) * k) for a, b in zip(top, bottom))
        pygame.draw.line(s, c, (rect.x, rect.y + i), (rect.right - 1, rect.y + i))


def battle_background(chapter=1, boss=False):
    key = ("battle", chapter, boss)
    if key in _bg_cache:
        return _bg_cache[key]
    th = CHAPTER_THEMES.get(chapter, CHAPTER_THEMES[1])
    S = SS
    W, H = theme.WIDTH * S, theme.HEIGHT * S
    s = pygame.Surface((W, H))
    ink = theme.INK
    wall = th["wall"]

    def R(x, y, w, h):
        return pygame.Rect(int(x * S), int(y * S), int(w * S), int(h * S))

    def P(x, y):
        return (int(x * S), int(y * S))

    # стіна: світліша вгорі, внизу дерев'яні панелі
    _gradient_rect(s, R(0, 0, theme.WIDTH, 372), _lighter(wall, 14), wall)
    for x in range(0, theme.WIDTH, 40):
        pygame.draw.line(s, _darker(wall, 8), P(x, 0), P(x, 372), S)
    _gradient_rect(s, R(0, 372, theme.WIDTH, 38), _darker(wall, 34), _darker(wall, 48))
    for x in range(20, theme.WIDTH, 120):
        panel = R(x, 380, 100, 20)
        pygame.draw.rect(s, _darker(wall, 42), panel, border_radius=4 * S)
        pygame.draw.rect(s, _darker(wall, 60), panel, S, border_radius=4 * S)
    pygame.draw.rect(s, _lighter(wall, 20), R(0, 368, theme.WIDTH, 6))
    pygame.draw.line(s, ink, P(0, 374), P(theme.WIDTH, 374), 2 * S)
    # вікна: небо, хмари, підвіконня
    rng = random.Random(chapter * 7 + boss)
    for wx in (40, 1100):
        win = R(wx, 84, 140, 190)
        _gradient_rect(s, win, (150, 196, 236), (214, 234, 248))
        for _ in range(2):
            cx, cy = wx + rng.randint(20, 120), 84 + rng.randint(30, 120)
            for dx, r in ((-14, 12), (0, 17), (15, 12)):
                pygame.draw.circle(s, (250, 252, 255), P(cx + dx, cy), r * S)
        pygame.draw.rect(s, theme.PAPER_LIGHT, win, 10 * S)
        pygame.draw.line(s, theme.PAPER_LIGHT, win.midtop, win.midbottom, 8 * S)
        pygame.draw.line(s, theme.PAPER_LIGHT, win.midleft, win.midright, 8 * S)
        pygame.draw.rect(s, ink, win, 3 * S)
        sill = R(wx - 10, 272, 160, 12)
        _drop_shadow(s, sill, 3 * S, (0, 5 * S), 70, 5 * S)
        pygame.draw.rect(s, theme.PAPER, sill, border_radius=3 * S)
        pygame.draw.rect(s, ink, sill, 2 * S, border_radius=3 * S)
    # дошка: м'яка тінь рами на стіні, рама, затінені краї, сліди ганчірки, крейда, полиця
    board = R(240, 74, 800, 220)
    frame = board.inflate(28 * S, 28 * S)
    _drop_shadow(s, frame, 10 * S, (4 * S, 10 * S), 90, 12 * S)
    pygame.draw.rect(s, (120, 86, 54), frame, border_radius=10 * S)
    pygame.draw.rect(s, (150, 110, 72), frame.inflate(-8 * S, -8 * S), 3 * S, border_radius=8 * S)
    pygame.draw.rect(s, ink, frame, 3 * S, border_radius=10 * S)
    pygame.draw.rect(s, th["board"], board)
    dust = pygame.Surface(board.size, pygame.SRCALPHA)
    dust.fill((*theme.CHALK, 0))
    for _ in range(7):   # сліди ганчірки: широкі розмиті мазки, без чітких країв
        r = pygame.Rect(0, 0, rng.randint(180, 360) * S, rng.randint(24, 46) * S)
        r.center = (rng.randint(0, board.w), rng.randint(0, board.h))
        pygame.draw.ellipse(dust, (*theme.CHALK, rng.randint(9, 16)), r)
    for _ in range(3):
        r = pygame.Rect(0, 0, rng.randint(260, 420) * S, rng.randint(90, 160) * S)
        r.center = (rng.randint(0, board.w), rng.randint(0, board.h))
        a0 = rng.uniform(0.2, 2.2)
        pygame.draw.arc(dust, (*theme.CHALK, 12), r, a0, a0 + 1.3, 20 * S)
    s.blit(_blur(dust, 14 * S), board)
    vign = pygame.Surface(board.size, pygame.SRCALPHA)
    pygame.draw.rect(vign, (0, 0, 0, 110), vign.get_rect(), 10 * S)
    s.blit(_blur(vign, 16 * S, edges=True), board)
    center = pygame.Rect(0, 0, 300 * S, 90 * S)
    center.center = P(640, 184)
    behind_student = R(170, 74, 170, 240)    # формули за головою студента обрізаються
    _chalk_scribbles(s, board.inflate(-12 * S, -8 * S), rng, 9,
                     avoid=[behind_student] + ([center] if boss else []), scale=S)
    if boss:
        t = _chalk_text("СЕСІЯ", 64 * S, rng, 170, theme.CHALK, True, tilt=0)
        s.blit(t, t.get_rect(center=board.center))
    tray = R(226, 304, 828, 12)
    _drop_shadow(s, tray, 3 * S, (0, 6 * S), 80, 5 * S)
    pygame.draw.rect(s, (120, 86, 54), tray, border_radius=3 * S)
    pygame.draw.rect(s, ink, tray, 2 * S, border_radius=3 * S)
    for i, col in enumerate((theme.CHALK, (250, 226, 120), (240, 170, 180))):
        pygame.draw.rect(s, col, R(300 + i * 30, 299, 22, 6), border_radius=3 * S)
    eraser = R(900, 294, 60, 12)
    pygame.draw.rect(s, (90, 70, 60), eraser, border_radius=3 * S)
    pygame.draw.rect(s, (220, 220, 214), R(900, 302, 60, 4))
    pygame.draw.rect(s, ink, eraser, 2 * S, border_radius=3 * S)
    # плакат під лівим вікном – свій для кожної глави
    title, lines, paper = th["poster"]
    poster = R(36, 290, 150, 78)
    _drop_shadow(s, poster, 4 * S, (3 * S, 5 * S), 100, 5 * S)
    pygame.draw.rect(s, paper, poster, border_radius=4 * S)
    pygame.draw.rect(s, ink, poster, 2 * S, border_radius=4 * S)
    pygame.draw.circle(s, (210, 70, 70), P(111, 296), 4 * S)
    tt = assets.text(title, _fit_size(title, 136, 13) * S, ink, True)
    s.blit(tt, tt.get_rect(midtop=P(111, 302)))
    for i, line in enumerate(lines):
        lt = assets.text(line, 12 * S, theme.INK_SOFT, False)
        s.blit(lt, lt.get_rect(midtop=P(111, 320 + i * 15)))
    # підлога: дошки в перспективі
    floor = th["floor"]
    _gradient_rect(s, R(0, 410, theme.WIDTH, theme.HEIGHT - 410), _darker(floor, 10), _lighter(floor, 6))
    vx = theme.WIDTH / 2
    for i, x in enumerate(range(-600, theme.WIDTH + 600, 110)):
        top_x = vx + (x - vx) * 0.55
        poly = [P(top_x, 410), P(top_x + 60, 410), P(x + 110, theme.HEIGHT), P(x, theme.HEIGHT)]
        if i % 2:
            pygame.draw.polygon(s, _darker(floor, 8), poly)
        pygame.draw.line(s, _darker(floor, 26), P(top_x, 410), P(x, theme.HEIGHT), S)
    pygame.draw.rect(s, _darker(wall, 70), R(0, 404, theme.WIDTH, 8))
    pygame.draw.line(s, ink, P(0, 412), P(theme.WIDTH, 412), 3 * S)
    # світло з вікон: розмиті промені, що згасають донизу, і відбиток рами вікна на підлозі
    q = 4   # світло малюється в чверть розміру – після розмиття деталі однаково не видно
    sun = (255, 246, 214)

    def Q(x, y):
        return (int(x * S / q), int(y * S / q))

    shafts = pygame.Surface((W // q, H // q), pygame.SRCALPHA)
    shafts.fill((*sun, 0))
    patch = shafts.copy()
    for wx in (40, 1100):
        d = 1 if wx < 600 else -1
        pygame.draw.polygon(shafts, (*sun, 46), [Q(wx + 14, 96), Q(wx + 126, 96),
                                                 Q(wx + 126 + d * 230, 560), Q(wx + 14 + d * 170, 560)])
        # шибки 2×2, спроєктовані на підлогу: низ вікна падає біля стіни, верх – ближче до глядача
        for col in range(2):
            for row in range(2):
                x0, x1 = wx + 12 + col * 62, wx + 66 + col * 62
                y0, y1 = 96 + row * 88, 176 + row * 88

                def floor_pt(x, y):
                    return Q(x + d * (60 + (274 - y) * 0.75), 418 + (274 - y) * 0.62)

                pygame.draw.polygon(patch, (*sun, 40), [floor_pt(x0, y1), floor_pt(x1, y1),
                                                        floor_pt(x1, y0), floor_pt(x0, y0)])
    fade = pygame.Surface((1, 2), pygame.SRCALPHA)
    fade.set_at((0, 0), (255, 255, 255, 255))
    fade.set_at((0, 1), (255, 255, 255, 0))
    shafts.blit(pygame.transform.smoothscale(fade, shafts.get_size()), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    light = _blur(shafts, 14)
    light.blit(_blur(patch, 3), (0, 0))
    s.blit(pygame.transform.smoothscale(light, (W, H)), (0, 0))
    # затемнення країв і низу під руку з картами
    shade = pygame.Surface((W, H), pygame.SRCALPHA)
    for i in range(220 * S):
        pygame.draw.line(shade, (20, 16, 20, int(130 * i / (220 * S))), (0, H - 220 * S + i), (W, H - 220 * S + i))
    s.blit(shade, (0, 0))
    edge = pygame.Surface((W // q, H // q), pygame.SRCALPHA)
    pygame.draw.rect(edge, (0, 0, 0, 110), edge.get_rect(), 22)
    s.blit(pygame.transform.smoothscale(_blur(edge, 26, edges=True), (W, H)), (0, 0))
    out = pygame.transform.smoothscale(s, (theme.WIDTH, theme.HEIGHT))
    _bg_cache[key] = out
    return out


def notebook_background():
    if "notebook" in _bg_cache:
        return _bg_cache["notebook"]
    s = pygame.Surface((theme.WIDTH, theme.HEIGHT))
    s.fill(theme.DESK)
    for y in range(0, theme.HEIGHT, 26):
        pygame.draw.line(s, theme.DESK_DARK, (0, y), (theme.WIDTH, y + 8), 2)
    page = pygame.Rect(30, 70, theme.WIDTH - 60, theme.HEIGHT - 90)
    _drop_shadow(s, page, 10, (0, 8), 110, 10)
    pygame.draw.rect(s, theme.PAPER_LIGHT, page, border_radius=10)
    for x in range(page.x, page.right, 22):
        pygame.draw.line(s, (214, 226, 238), (x, page.y), (x, page.bottom), 1)
    for y in range(page.y, page.bottom, 22):
        pygame.draw.line(s, (214, 226, 238), (page.x, y), (page.right, y), 1)
    pygame.draw.line(s, theme.MARGIN_RED, (page.x + 60, page.y), (page.x + 60, page.bottom), 2)
    pygame.draw.rect(s, theme.INK, page, 3, border_radius=10)
    _bg_cache["notebook"] = s
    return s


def board_background():
    if "board" in _bg_cache:
        return _bg_cache["board"]
    s = pygame.Surface((theme.WIDTH, theme.HEIGHT))
    s.fill((110, 80, 50))
    board = pygame.Rect(24, 24, theme.WIDTH - 48, theme.HEIGHT - 48)
    pygame.draw.rect(s, theme.BOARD, board)
    rng = random.Random(3)
    for _ in range(3000):
        x, y = rng.randint(board.x, board.right - 1), rng.randint(board.y, board.bottom - 1)
        s.set_at((x, y), theme.BOARD_LIGHT)
    _chalk_scribbles(s, board, rng, 14, avoid=[(340, 60, 600, 640)])
    pygame.draw.rect(s, theme.INK, board, 4)
    _bg_cache["board"] = s
    return s


def story_illustration(kind, w=560, h=300):
    key = ("story", kind, w, h)
    if key in _bg_cache:
        return _bg_cache[key]
    s = pygame.Surface((w, h))
    sky = {"university": (150, 200, 235), "library": (90, 70, 60), "hall": (60, 70, 110), "remote": (70, 80, 120),
           "victory": (250, 210, 140)}.get(kind, (150, 200, 235))
    for y in range(h):
        k = y / h
        s.fill(tuple(int(c * (1 - 0.3 * k)) for c in sky), (0, y, w, 1))
    rng = random.Random(kind)
    if kind in ("university", "victory"):
        pygame.draw.circle(s, (255, 230, 150), (w - 80, 60), 34)
        build = pygame.Rect(w // 2 - 170, 90, 340, 170)
        pygame.draw.rect(s, (230, 210, 180), build)
        pygame.draw.polygon(s, (200, 120, 100), [(build.x - 20, build.y), (build.centerx, build.y - 60), (build.right + 20, build.y)])
        pygame.draw.polygon(s, theme.INK, [(build.x - 20, build.y), (build.centerx, build.y - 60), (build.right + 20, build.y)], 3)
        for i in range(6):
            pygame.draw.rect(s, (245, 240, 230), (build.x + 20 + i * 54, build.y + 20, 20, 150))
            pygame.draw.rect(s, theme.INK, (build.x + 20 + i * 54, build.y + 20, 20, 150), 2)
        pygame.draw.rect(s, theme.INK, build, 3)
        pygame.draw.rect(s, (110, 80, 60), (build.centerx - 24, build.bottom - 60, 48, 60))
        pygame.draw.rect(s, (110, 170, 90), (0, h - 40, w, 40))
        for _ in range(8):
            x = rng.randint(10, w - 10)
            pygame.draw.circle(s, (80, 140, 70), (x, h - 44), rng.randint(14, 24))
    elif kind == "library":
        for i in range(5):
            shelf = pygame.Rect(20 + i * 108, 30, 96, h - 60)
            pygame.draw.rect(s, (120, 80, 50), shelf)
            for row in range(5):
                y = shelf.y + 8 + row * 46
                x = shelf.x + 6
                while x < shelf.right - 10:
                    bw = rng.randint(8, 16)
                    col = rng.choice([(180, 60, 60), (60, 100, 160), (70, 140, 90), (200, 170, 80), (130, 90, 150)])
                    pygame.draw.rect(s, col, (x, y + rng.randint(0, 8), bw, 36))
                    x += bw + 2
                pygame.draw.line(s, (80, 50, 30), (shelf.x, y + 40), (shelf.right, y + 40), 4)
        pygame.draw.circle(s, (255, 220, 140), (w // 2, 40), 20)
    elif kind == "remote":
        win = pygame.Rect(30, 30, 150, 120)
        pygame.draw.rect(s, (30, 36, 70), win)
        for _ in range(14):
            pygame.draw.circle(s, (240, 240, 200), (rng.randint(win.x + 6, win.right - 6), rng.randint(win.y + 6, win.bottom - 6)), 2)
        pygame.draw.circle(s, (250, 240, 190), (win.right - 30, win.y + 30), 14)
        pygame.draw.rect(s, (230, 220, 200), win, 8)
        pygame.draw.line(s, (230, 220, 200), win.midtop, win.midbottom, 6)
        pygame.draw.rect(s, (110, 80, 60), (0, h - 60, w, 60))
        bed = pygame.Rect(20, h - 120, 200, 70)
        pygame.draw.rect(s, (90, 120, 170), bed, border_radius=10)
        pygame.draw.rect(s, (240, 240, 240), (bed.x + 10, bed.y - 14, 60, 30), border_radius=10)
        pygame.draw.rect(s, theme.INK, bed, 3, border_radius=10)
        desk = pygame.Rect(250, h - 110, 290, 18)
        pygame.draw.rect(s, (150, 110, 80), desk)
        pygame.draw.rect(s, (150, 110, 80), (desk.x + 10, desk.bottom, 14, 60))
        pygame.draw.rect(s, (150, 110, 80), (desk.right - 24, desk.bottom, 14, 60))
        scr = pygame.Rect(desk.x + 50, desk.y - 130, 200, 124)
        pygame.draw.rect(s, (50, 54, 70), scr, border_radius=8)
        grid = scr.inflate(-14, -14)
        for i in range(3):
            for j in range(3):
                tile = pygame.Rect(grid.x + i * grid.w / 3 + 2, grid.y + j * grid.h / 3 + 2, grid.w / 3 - 4, grid.h / 3 - 4)
                on = (i + j) % 3 == 0
                pygame.draw.rect(s, (110, 150, 200) if on else (30, 34, 46), tile, border_radius=3)
                if on:
                    pygame.draw.circle(s, (240, 210, 180), (tile.centerx, tile.centery + 2), 8)
                else:
                    pygame.draw.circle(s, (200, 90, 90), tile.center, 6, 2)
        pygame.draw.polygon(s, (190, 190, 200), [(scr.x - 16, desk.y), (scr.right + 16, desk.y), (scr.right, scr.bottom), (scr.x, scr.bottom)])
        pygame.draw.rect(s, theme.INK, scr, 3, border_radius=8)
        mug = pygame.Rect(desk.right - 50, desk.y - 30, 24, 30)
        pygame.draw.rect(s, (220, 120, 90), mug, border_radius=4)
        pygame.draw.rect(s, theme.INK, mug, 2, border_radius=4)
    elif kind == "hall":
        pygame.draw.rect(s, (120, 90, 70), (0, h - 70, w, 70))
        table = pygame.Rect(60, h - 130, w - 120, 50)
        pygame.draw.rect(s, (140, 40, 50), table)
        pygame.draw.rect(s, theme.INK, table, 3)
        for i in range(4):
            x = 120 + i * 110
            pygame.draw.circle(s, (230, 200, 170), (x, h - 160), 20)
            pygame.draw.rect(s, (50, 50, 70), (x - 24, h - 140, 48, 30), border_radius=8)
        pygame.draw.rect(s, (240, 240, 240), (w // 2 - 90, 20, 180, 110))
        pygame.draw.rect(s, theme.INK, (w // 2 - 90, 20, 180, 110), 3)
        t = assets.text("ДИПЛОМ", 26, theme.INK, True)
        s.blit(t, t.get_rect(center=(w // 2, 75)))
    if kind == "victory":
        for _ in range(40):
            pygame.draw.circle(s, rng.choice([(232, 150, 58), (98, 170, 108), (84, 146, 210)]),
                               (rng.randint(0, w), rng.randint(0, h // 2)), 4)
    pygame.draw.rect(s, theme.INK, s.get_rect(), 4)
    _bg_cache[key] = s
    return s
