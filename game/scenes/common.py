import pygame

from engine import audio, icons, theme, ui
from engine.scene import Scene
from game import art


def relic_tooltip(content, rid):
    r = content.relics[rid]
    return r["name"], r["desc"]


class TopBar:
    H = 56

    def __init__(self, scene, run, show_deck=True):
        self.scene = scene
        self.run = run
        self.show_deck = show_deck
        self.relic_rects = []
        self.bag_rect = pygame.Rect(0, 9, 1, 1)
        self.more_rect = None
        self.deck_rect = pygame.Rect(theme.WIDTH - 170, 8, 76, 40)
        self.menu_rect = pygame.Rect(theme.WIDTH - 86, 8, 76, 40)
        self.info_rect = pygame.Rect(theme.WIDTH - 284, 8, 106, 40)
        self.flash = {}
        self.nerves_override = None

    def open_info(self):
        audio.play("click")
        from game.scenes.encyclopedia import EncyclopediaScene
        self.scene.app.push(EncyclopediaScene(self.scene.app))

    def open_bag(self):
        audio.play("click")
        from game.scenes.backpack import BackpackScene
        self.scene.app.push(BackpackScene(self.scene.app, self.run))

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_h:
            self.open_info()
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
            self.open_bag()
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.bag_rect.collidepoint(e.pos) or (self.more_rect and self.more_rect.collidepoint(e.pos)) or                     any(r.collidepoint(e.pos) for _, r in self.relic_rects):
                self.open_bag()
                return True
            if self.info_rect.collidepoint(e.pos):
                self.open_info()
                return True
            if self.show_deck and self.deck_rect.collidepoint(e.pos):
                audio.play("click")
                from game.scenes.deck_view import DeckView
                self.scene.app.push(DeckView(self.scene.app, self.run.deck_cards, "Твоя колода"))
                return True
            if self.menu_rect.collidepoint(e.pos):
                audio.play("click")
                from game.scenes.menus import PauseScene
                self.scene.app.push(PauseScene(self.scene.app))
                return True
        return False

    def flash_relic(self, rid):
        self.flash[rid] = 1.0

    def update(self, dt, mouse):
        for k in list(self.flash):
            self.flash[k] -= dt * 1.5
            if self.flash[k] <= 0:
                del self.flash[k]
        for rid, r in self.relic_rects:
            if r.collidepoint(mouse):
                self.scene.tooltip = relic_tooltip(self.run.content, rid)
        if self.bag_rect.collidepoint(mouse) or (self.more_rect and self.more_rect.collidepoint(mouse)):
            self.scene.tooltip = ("Рюкзак (R)", f"Речей: {len(self.run.relics)}. Клікни, щоб переглянути всі.")
        if self.deck_rect.collidepoint(mouse) and self.show_deck:
            self.scene.tooltip = ("Колода", "Переглянути всі карти в колоді.")
        if self.menu_rect.collidepoint(mouse):
            self.scene.tooltip = ("Меню", "Пауза, налаштування, вихід (Esc).")
        if self.info_rect.collidepoint(mouse):
            self.scene.tooltip = ("Довідник (H)", "Правила, усі карти, вороги, речі, статуси і події.")

    def draw(self, surf):
        run = self.run
        bar = pygame.Rect(0, 0, theme.WIDTH, self.H)
        pygame.draw.rect(surf, theme.BOARD_DARK, bar)
        pygame.draw.line(surf, theme.INK, (0, self.H), (theme.WIDTH, self.H), 3)
        ch = run.content.characters[run.character]
        icons.draw(surf, ch["icon"], (30, 28), 34, theme.CHALK)
        ui.draw_text(surf, ch["name"], (52, 16), 20, theme.CHALK, True)
        nerves = self.nerves_override if self.nerves_override is not None else run.nerves
        icons.draw(surf, "heart", (200, 28), 30)
        ui.draw_text(surf, f"{nerves}/{run.max_nerves}", (220, 15), 22, (255, 170, 170), True)
        icons.draw(surf, "coin", (330, 28), 30)
        ui.draw_text(surf, f"{run.money} ₴", (350, 15), 22, theme.MONEY, True)
        chap = run.content.story["chapters"][str(run.chapter)]["title"]
        tr = ui.draw_text(surf, f"Глава {run.chapter} · {chap}", (450, 16), 20, theme.CHALK, True)
        # речі
        self.relic_rects = []
        self.more_rect = None
        x = max(680, tr.right + 20)
        self.bag_rect = pygame.Rect(x, 8, 66, 40)
        self._button(surf, self.bag_rect, "bag", str(len(run.relics)))
        x += 74
        limit = self.info_rect.x - 8
        for i, rid in enumerate(run.relics):
            left = len(run.relics) - i
            if x + 38 > limit or (left > 1 and x + 38 + 42 > limit):
                self.more_rect = pygame.Rect(x, 9, 38, 38)
                pygame.draw.rect(surf, theme.BOARD_LIGHT, self.more_rect, border_radius=8)
                pygame.draw.rect(surf, theme.CHALK_DIM, self.more_rect, 2, border_radius=8)
                ui.draw_text(surf, f"+{left}", self.more_rect.center, 17, theme.CHALK, True, "center")
                break
            r = pygame.Rect(x, 9, 38, 38)
            k = self.flash.get(rid, 0)
            pygame.draw.rect(surf, (90, 120, 100) if k <= 0 else (240, 210, 120), r, border_radius=8)
            pygame.draw.rect(surf, theme.CHALK_DIM, r, 2, border_radius=8)
            icons.draw(surf, run.content.relics[rid]["icon"], r.center, 30 + int(8 * k))
            self.relic_rects.append((rid, r))
            x += 42
        if self.show_deck:
            self._button(surf, self.deck_rect, "deck", str(len(run.deck)))
        self._button(surf, self.menu_rect, None, "Меню")
        self._button(surf, self.info_rect, None, "Довідник")

    def _button(self, surf, r, icon, label):
        hover = r.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surf, theme.BOARD_LIGHT if hover else theme.BOARD, r, border_radius=8)
        pygame.draw.rect(surf, theme.CHALK_DIM, r, 2, border_radius=8)
        if icon:
            icons.draw(surf, icon, (r.x + 22, r.centery), 30)
            ui.draw_text(surf, label, (r.x + 46, r.centery), 20, theme.CHALK, True, "midleft")
        else:
            ui.draw_text(surf, label, r.center, 18, theme.CHALK, True, "center")


class CardGrid:

    def __init__(self, rect, cards, on_pick=None, card_w=140, filter_fn=None):
        self.rect = pygame.Rect(rect)
        self.cards = cards
        self.on_pick = on_pick
        self.card_w = card_w
        self.filter_fn = filter_fn
        self.scroll = 0.0
        self.target_scroll = 0.0
        self.hover = None
        self.cols = max(1, self.rect.w // (card_w + 24))
        self.card_h = int(card_w * 1.4)

    def _pos(self, i):
        col, row = i % self.cols, i // self.cols
        gap = (self.rect.w - self.cols * self.card_w) / (self.cols + 1)
        x = self.rect.x + gap + col * (self.card_w + gap) + self.card_w / 2
        y = self.rect.y + 20 + row * (self.card_h + 24) + self.card_h / 2 - self.scroll
        return x, y

    def max_scroll(self):
        rows = (len(self.cards) + self.cols - 1) // self.cols
        return max(0, rows * (self.card_h + 24) + 20 - self.rect.h)

    def handle_event(self, e):
        if e.type == pygame.MOUSEWHEEL:
            self.target_scroll = max(0, min(self.max_scroll(), self.target_scroll - e.y * 60))
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.on_pick and self.hover is not None:
            if self.filter_fn is None or self.filter_fn(self.hover):
                audio.play("click")
                self.on_pick(self.hover)
            else:
                audio.play("error")
            return True
        return False

    def update(self, dt, mouse):
        self.scroll += (self.target_scroll - self.scroll) * min(1, dt * 12)
        self.hover = None
        if not self.rect.collidepoint(mouse):
            return
        for i in range(len(self.cards)):
            x, y = self._pos(i)
            if abs(mouse[0] - x) < self.card_w / 2 and abs(mouse[1] - y) < self.card_h / 2:
                self.hover = i

    def draw(self, surf):
        clip = surf.get_clip()
        surf.set_clip(self.rect)
        for i, c in enumerate(self.cards):
            x, y = self._pos(i)
            if y < self.rect.y - self.card_h or y > self.rect.bottom + self.card_h:
                continue
            ok = self.filter_fn is None or self.filter_fn(i)
            hov = i == self.hover
            w = self.card_w + (12 if hov and ok else 0)
            art.draw_card(surf, c, (x, y), w, playable=ok, glow=theme.ACCENT if hov and ok and self.on_pick else None)
        surf.set_clip(clip)
        if self.max_scroll() > 0:
            k = self.scroll / self.max_scroll()
            track = pygame.Rect(self.rect.right - 8, self.rect.y + 10, 6, self.rect.h - 20)
            pygame.draw.rect(surf, (0, 0, 0, 60), track, border_radius=3)
            th = max(30, track.h * self.rect.h / (self.rect.h + self.max_scroll()))
            pygame.draw.rect(surf, theme.CHALK_DIM, (track.x, track.y + (track.h - th) * k, 6, th), border_radius=3)


class CardPickScene(Scene):
    is_overlay = True

    def __init__(self, app, title, cards, on_pick, filter_fn=None, cancel=True, preview_upgrade=False,
                 subtitle=""):
        super().__init__(app)
        self.title = title
        self.subtitle = subtitle
        self.on_pick = on_pick
        self.preview_upgrade = preview_upgrade
        self.cards = cards
        self.grid = CardGrid((80, 120, theme.WIDTH - 160, theme.HEIGHT - 210), cards, self._pick, 140, filter_fn)
        self.widgets = [self.grid]
        if cancel:
            self.widgets.append(ui.Button((theme.WIDTH // 2 - 100, theme.HEIGHT - 76, 200, 50), "Скасувати",
                                          self._cancel, "paper", 22, hotkey=pygame.K_ESCAPE))
        self.confirm_index = None

    def _cancel(self):
        self.app.pop()

    def _pick(self, i):
        self.app.pop()
        self.on_pick(i)

    def update(self, dt):
        super().update(dt)
        if self.preview_upgrade and self.grid.hover is not None:
            c = self.cards[self.grid.hover]
            if c.can_upgrade:
                self.preview = c.upgraded_copy()
                return
        self.preview = None

    def draw(self, surf):
        ui.veil(surf, 215)
        ui.draw_text(surf, self.title, (theme.WIDTH // 2, 44), 40, theme.CHALK, True, "center", outlined=True)
        if self.subtitle:
            ui.draw_text(surf, self.subtitle, (theme.WIDTH // 2, 88), 20, theme.CHALK_DIM, False, "center")
        self.draw_widgets(surf)
        if getattr(self, "preview", None) is not None:
            mx, my = self.mouse
            x = mx + 170 if mx < theme.WIDTH - 360 else mx - 170
            n = sum(1 for c in self.cards if c.id == self.preview.id and not c.upgraded)
            label = "Після покращення" + (f" (копій: {n})" if n > 1 else "") + ":"
            ui.draw_text(surf, label, (x, max(150, my - 170)), 18, theme.CHALK, True, "center", True)
            art.draw_card(surf, self.preview, (x, max(310, my)), 190, glow=theme.GOOD)
        self.draw_tooltip(surf)


def draw_node_icon(surf, ntype, center, size, state="normal", t=0.0):
    colors = {"battle": (230, 220, 200), "elite": (240, 170, 150), "event": (250, 230, 160),
              "shop": (190, 230, 190), "rest": (190, 210, 240), "boss": (230, 140, 140)}
    icon = {"battle": "book", "elite": "skull", "event": "question", "shop": "food", "rest": "bed",
            "boss": "crown"}[ntype]
    r = size // 2
    x, y = center
    if state == "available":
        pulse = 1 + 0.08 * (1 + __import__("math").sin(t * 5))
        r = int(r * pulse)
        pygame.draw.circle(surf, theme.ACCENT, (x, y), r + 7)
    col = colors[ntype] if state != "locked" else (215, 210, 200)
    pygame.draw.circle(surf, col, (x, y), r)
    pygame.draw.circle(surf, theme.INK, (x, y), r, 3)
    icons.draw(surf, icon, (x, y), int(r * 1.3), theme.INK if state != "locked" else (140, 136, 130))
    if state == "visited":
        pygame.draw.line(surf, theme.BAD, (x - r + 4, y - r + 4), (x + r - 4, y + r - 4), 4)
        pygame.draw.line(surf, theme.BAD, (x + r - 4, y - r + 4), (x - r + 4, y + r - 4), 4)
    if state == "current":
        pygame.draw.circle(surf, theme.GOOD, (x, y), r + 6, 4)

