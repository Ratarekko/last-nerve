import pygame

from engine import assets, audio, theme
from engine.tween import lerp


def draw_text(surf, s, pos, size=22, color=theme.INK, bold=False, anchor="topleft", outlined=False):
    img = assets.text_outlined(s, size, color, bold) if outlined else assets.text(s, size, color, bold)
    r = img.get_rect(**{anchor: pos})
    surf.blit(img, r)
    return r


def fit_size(s, max_w, size, bold=False, minimum=11):
    while size > minimum and assets.text_size(s, size, bold)[0] > max_w:
        size -= 1
    return size


def fit_wrapped(s, rect, size, bold=False, line_gap=2, minimum=11):
    rect = pygame.Rect(rect)
    while size > minimum:
        lines = assets.wrap(s, size, rect.width, bold)
        lh = assets.font(size, bold).get_linesize() + line_gap
        if lh * len(lines) <= rect.height and all(assets.text_size(x, size, bold)[0] <= rect.width for x in lines):
            break
        size -= 1
    return size


def draw_wrapped(surf, s, rect, size=20, color=theme.INK, bold=False, align="left", line_gap=2, valign="top",
                 fit=True):
    rect = pygame.Rect(rect)
    if fit and rect.height > 0:
        size = fit_wrapped(s, rect, size, bold, line_gap)
    lines = assets.wrap(s, size, rect.width, bold)
    lh = assets.font(size, bold).get_linesize() + line_gap
    total = lh * len(lines)
    y = rect.y if valign == "top" else rect.centery - total // 2
    for line in lines:
        img = assets.text(line, size, color, bold)
        if align == "center":
            r = img.get_rect(midtop=(rect.centerx, y))
        else:
            r = img.get_rect(topleft=(rect.x, y))
        surf.blit(img, r)
        y += lh
    return total


_shadows = {}
SHADOW_BLUR = 7


def shadow_rect(surf, rect, radius=12, offset=(0, 5), alpha=70):
    """М'яка розмита тінь під панеллю; готові тіні кешуються за розміром."""
    rect = pygame.Rect(rect).move(offset)
    m = SHADOW_BLUR * 2
    key = (rect.w, rect.h, radius, alpha)
    s = _shadows.get(key)
    if s is None:
        if len(_shadows) > 256:
            _shadows.clear()
        w, h = rect.w + 2 * m, rect.h + 2 * m
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(s, (0, 0, 0, min(255, int(alpha * 1.3))), (m, m, rect.w, rect.h), border_radius=radius)
        # розмивається зменшена вчетверо копія: так у десятки разів швидше, а на око – те саме
        small = pygame.transform.smoothscale(s, (max(1, w // 4), max(1, h // 4)))
        s = pygame.transform.smoothscale(pygame.transform.gaussian_blur(small, 2, False), (w, h))
        _shadows[key] = s
    surf.blit(s, (rect.x - m, rect.y - m))


_veils = {}


def veil(surf, alpha=215, color=(20, 22, 30)):
    key = (surf.get_size(), color, alpha)
    layer = _veils.get(key)
    if layer is None:
        layer = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        layer.fill((*color, alpha))
        _veils[key] = layer
    surf.blit(layer, (0, 0))


def panel(surf, rect, color=theme.PAPER, border=theme.INK, radius=14, shadow=True, width=3):
    rect = pygame.Rect(rect)
    if shadow:
        shadow_rect(surf, rect, radius)
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surf, border, rect, width, border_radius=radius)


def lined_paper(surf, rect, radius=10, color=theme.PAPER, lines=True, margin=True, spacing=26):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    clip = surf.get_clip()
    surf.set_clip(rect.inflate(-4, -4))
    if lines:
        for y in range(rect.y + spacing, rect.bottom, spacing):
            pygame.draw.line(surf, theme.LINE_BLUE, (rect.x, y), (rect.right, y), 1)
    if margin:
        pygame.draw.line(surf, theme.MARGIN_RED, (rect.x + 40, rect.y), (rect.x + 40, rect.bottom), 2)
    surf.set_clip(clip)


def bar(surf, rect, value, maximum, color, back=(60, 54, 64), label=True, size=16, extra=None):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, back, rect, border_radius=rect.h // 2)
    if maximum > 0 and value > 0:
        w = max(rect.h, int(rect.w * min(1.0, value / maximum)))
        pygame.draw.rect(surf, color, (rect.x, rect.y, w, rect.h), border_radius=rect.h // 2)
        hl = tuple(min(255, c + 40) for c in color)
        pygame.draw.rect(surf, hl, (rect.x + 4, rect.y + 2, max(0, w - 8), max(2, rect.h // 4)),
                         border_radius=rect.h // 4)
    pygame.draw.rect(surf, theme.INK, rect, 2, border_radius=rect.h // 2)
    if label:
        s = f"{max(0, int(value))}/{int(maximum)}"
        if extra:
            s += extra
        draw_text(surf, s, rect.center, size, theme.WHITE, True, "center", outlined=True)


def draw_tooltip(surf, pos, title, body, width=300, color=theme.PAPER_LIGHT):
    width = max(width, min(460, assets.text_size(title or "", 21, True)[0] + 28))
    lines = assets.wrap(body, 18, width - 24) if body else []
    lh = assets.font(18).get_linesize()
    h = 16 + (30 if title else 0) + lh * len(lines) + 10
    x, y = pos
    x = min(max(8, x + 18), theme.WIDTH - width - 8)
    if y + h > theme.HEIGHT - 8:
        y = theme.HEIGHT - h - 8
    y = max(8, y)
    rect = pygame.Rect(x, y, width, h)
    panel(surf, rect, color, theme.INK, 10, True, 2)
    cy = rect.y + 10
    if title:
        draw_text(surf, title, (rect.x + 12, cy), 21, theme.INK, True)
        cy += 30
    for line in lines:
        surf.blit(assets.text(line, 18, theme.INK_SOFT), (rect.x + 12, cy))
        cy += lh
    return rect


class Button:
    STYLES = {
        "primary": (theme.ACCENT, theme.ACCENT_DARK, theme.WHITE),
        "good": (theme.GOOD, (70, 130, 80), theme.WHITE),
        "bad": (theme.BAD, (160, 60, 58), theme.WHITE),
        "paper": (theme.PAPER, theme.PAPER_DARK, theme.INK),
        "dark": (theme.BOARD_LIGHT, theme.BOARD_DARK, theme.CHALK),
    }

    def __init__(self, rect, text, on_click=None, style="primary", size=24, enabled=True,
                 tooltip=None, hotkey=None, sub=None):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.on_click = on_click
        self.style = style
        self.size = size
        self.enabled = enabled
        self.tooltip = tooltip
        self.hotkey = hotkey
        self.sub = sub
        self.hover = 0.0
        self.hovered = False
        self.visible = True
        self.press = 0.0

    def handle_event(self, e):
        if not self.visible:
            return False
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            return self._click()
        if e.type == pygame.KEYDOWN and self.hotkey is not None and e.key == self.hotkey:
            return self._click()
        return False

    def _click(self):
        if not self.enabled:
            audio.play("error")
            return True
        audio.play("click")
        self.press = 1.0
        if self.on_click:
            self.on_click()
        return True

    def update(self, dt, mouse):
        was = self.hovered
        self.hovered = self.visible and self.rect.collidepoint(mouse)
        if self.hovered and not was and self.enabled:
            audio.play("hover", 0.6)
        target = 1.0 if self.hovered and self.enabled else 0.0
        self.hover = lerp(self.hover, target, min(1.0, dt * 14))
        self.press = max(0.0, self.press - dt * 6)

    def draw(self, surf):
        if not self.visible:
            return
        base, dark, fg = self.STYLES[self.style]
        if not self.enabled:
            base, dark, fg = (170, 165, 160), (130, 125, 120), (235, 232, 228)
        lift = int(self.hover * 3 - self.press * 3)
        r = self.rect.move(0, -lift)
        depth = 5 + lift
        bottom = pygame.Rect(r.x, r.y, r.w, r.h + depth)
        pygame.draw.rect(surf, dark, bottom, border_radius=12)
        pygame.draw.rect(surf, theme.INK, bottom, 3, border_radius=12)
        color = tuple(min(255, int(c + 18 * self.hover)) for c in base)
        pygame.draw.rect(surf, color, r, border_radius=12)
        pygame.draw.rect(surf, theme.INK, r, 3, border_radius=12)
        size = fit_size(self.text, r.w - 16, self.size, True)
        if self.sub:
            draw_text(surf, self.text, (r.centerx, r.centery - 10), size, fg, True, "center")
            draw_text(surf, self.sub, (r.centerx, r.centery + 14), fit_size(self.sub, r.w - 16, 16), fg, False,
                      "center")
        else:
            draw_text(surf, self.text, r.center, size, fg, True, "center")


class Slider:
    def __init__(self, rect, value, on_change, label=""):
        self.rect = pygame.Rect(rect)
        self.value = value
        self.on_change = on_change
        self.label = label
        self.drag = False

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.inflate(20, 20).collidepoint(e.pos):
            self.drag = True
            self._set(e.pos[0])
            return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
            self.drag = False
            audio.play("click")
            return True
        if e.type == pygame.MOUSEMOTION and self.drag:
            self._set(e.pos[0])
            return True
        return False

    def _set(self, x):
        self.value = max(0.0, min(1.0, (x - self.rect.x) / self.rect.w))
        self.on_change(self.value)

    def update(self, dt, mouse):
        pass

    def draw(self, surf):
        draw_text(surf, self.label, (self.rect.x, self.rect.y - 34), 22, theme.INK, True)
        draw_text(surf, f"{int(self.value * 100)}%", (self.rect.right, self.rect.y - 34), 22, theme.INK_SOFT,
                  anchor="topright")
        bar(surf, self.rect, self.value, 1.0, theme.ACCENT, label=False)
        x = self.rect.x + int(self.rect.w * self.value)
        pygame.draw.circle(surf, theme.PAPER_LIGHT, (x, self.rect.centery), 13)
        pygame.draw.circle(surf, theme.INK, (x, self.rect.centery), 13, 3)
