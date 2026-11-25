import math

import pygame

from engine import assets, audio, icons, theme, ui
from engine.scene import Scene
from game import art
from game.map.generator import NODE_NAMES, all_nodes
from game.run.state import CHAPTERS
from game.scenes.common import TopBar, draw_node_icon

NODE_DESC = {
    "battle": "Звичайна пара: бій з 1–3 завданнями. Нагорода – стипендія і нова карта. "
              "Чесно, нудно, передбачувано.",
    "elite": "Модульна: складний бій. Нагорода – більше стипендії, карта і річ у рюкзак. "
             "Викладач уже потирає руки.",
    "event": "Прогул: замість пари – випадкова пригода. Може бути і кайфово, і дуже-дуже не кайфово.",
    "rest": "Гуртожиток: виспатися (відновити нерви) або підготуватися (покращити карту – всі її копії).",
    "boss": "Фінальне випробування глави. Залікова тремтить у кишені.",
}
LANE_LABELS = (("На пару", 0.2), ("Прогул", 0.8))


class MapScene(Scene):
    music = "map"
    AREA = pygame.Rect(150, 96, 1080, 580)

    def __init__(self, app, preview=False):
        super().__init__(app)
        self.run = app.run
        self.preview = preview
        self.is_overlay = preview
        self.topbar = TopBar(self, self.run)
        self.hover = None
        self.appear = 0.0
        self.shop_btn = ui.Button((theme.WIDTH - 286, 632, 256, 60), "Буфет", self.open_shop, "good", 24,
                                  sub="їжа, карти, послуги", hotkey=pygame.K_b,
                                  tooltip=("Буфет (B)", "Відкритий завжди між вузлами. Асортимент оновлюється "
                                                         "після кожного бою."))
        self.view = self.run.chapter   # глава, яку зараз показано
        self.prev_btn = ui.Button((110, 66, 40, 40), "◀", lambda: self.flip(-1), "paper", 18,
                                  tooltip=("Попередня глава (←)", "Подивитися, як ти її проходив."))
        self.next_btn = ui.Button((0, 66, 40, 40), "▶", lambda: self.flip(1), "paper", 18,
                                  tooltip=("Наступна глава (→)", "Подивитися, що чекає попереду."))
        self.widgets = [self.topbar, self.prev_btn, self.next_btn]
        if not preview:
            self.widgets.append(self.shop_btn)
        if preview:
            self.widgets.append(ui.Button((theme.WIDTH // 2 - 100, theme.HEIGHT - 70, 200, 48), "Закрити",
                                          lambda: app.pop(), "paper", 20, hotkey=pygame.K_ESCAPE))

    def flip(self, d):
        self.view = max(1, min(CHAPTERS, self.view + d))

    def shown(self):
        return self.run.chapter_map(self.view)

    @property
    def viewing_current(self):
        return self.view == self.run.chapter

    def open_shop(self):
        from game.scenes.shop import ShopScene
        self.app.push(ShopScene(self.app))

    def on_resume(self):
        self.app.saves.save_run(self.run)

    def node_pos(self, n):
        return (int(self.AREA.x + n["x"] * self.AREA.w), int(self.AREA.y + n["y"] * self.AREA.h))

    def handle_event(self, e):
        if super().handle_event(e):
            return True
        if self.preview:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_m:
                self.app.pop()
            return False
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.flip(1 if e.key == pygame.K_RIGHT else -1)
                return True
            if e.key == pygame.K_ESCAPE:
                from game.scenes.menus import PauseScene
                self.app.push(PauseScene(self.app))
                return True
            if e.key == pygame.K_F1:
                from game.scenes.debug import DebugScene
                self.app.push(DebugScene(self.app, None))
                return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.hover and self.viewing_current:
            if self.hover in self.run.available_nodes():
                audio.play("click")
                node = self.run.move_to(self.hover)
                from game import flow
                flow.enter_node(self.app, node)
                return True
        return False

    def update(self, dt):
        super().update(dt)
        self.appear = min(1.0, self.appear + dt * 2)
        self.hover = None
        self.prev_btn.visible = self.view > 1
        self.next_btn.visible = self.view < CHAPTERS
        nodes = all_nodes(self.shown()[0])
        for nid, n in nodes.items():
            x, y = self.node_pos(n)
            r = 34 if n["type"] == "boss" else 24
            if math.hypot(self.mouse[0] - x, self.mouse[1] - y) < r + 6:
                self.hover = nid
                self.tooltip = (NODE_NAMES[n["type"]], NODE_DESC[n["type"]])

    def draw(self, surf):
        if self.preview:
            ui.veil(surf, 160)
        surf.blit(art.notebook_background(), (0, 0))
        run = self.run
        cmap, visited_list = self.shown()
        nodes = all_nodes(cmap)
        current = self.viewing_current
        position = run.position if current else None
        avail = set(run.available_nodes()) if current and not self.preview else set()
        visited = set(visited_list)
        # доріжки
        for label, ly in LANE_LABELS:
            y = int(self.AREA.y + ly * self.AREA.h)
            ui.draw_text(surf, label, (100, y), 17, theme.INK_SOFT, True, "midleft")
        # ребра: розвилки розходяться і знову сходяться
        taken = set(zip(visited_list, visited_list[1:]))
        layers = cmap["layers"]
        for n in nodes.values():
            hot = n["id"] == position or (position is None and current and n["layer"] == 0)
            base = (120, 120, 140) if hot and not self.preview else (190, 190, 200)
            for nid in n["next"]:
                t = (n["id"], nid) in taken
                self._dashed(surf, self.node_pos(n), self.node_pos(nodes[nid]), theme.BAD if t else base,
                             4 if t else 3, solid=t)
        for a, b in taken:   # стрибки в легкому режимі – не по ребрах
            if b not in nodes[a]["next"]:
                self._dashed(surf, self.node_pos(nodes[a]), self.node_pos(nodes[b]), theme.BAD, 3)
        # вузли
        for nid, n in nodes.items():
            p = self.node_pos(n)
            if nid == position:
                state = "current"
            elif nid in visited:
                state = "visited"
            elif nid in avail:
                state = "available"
            else:
                state = "normal"
            size = 70 if n["type"] == "boss" else 46
            if nid == self.hover and (nid in avail or self.preview):
                size += 8
            draw_node_icon(surf, n["type"], p, size, state, self.time)
        # заголовок, легенда, підказка
        chap = run.content.story["chapters"][str(self.view)]
        tx = 160 if self.view > 1 else 112
        tr = ui.draw_text(surf, f"Глава {self.view}. {chap['title']}", (tx, 68), 30, theme.INK, True)
        self.next_btn.rect.x = tr.right + 12
        if current:
            step = len(run.visited)
            sub = f"Крок {min(step + 1, len(layers))} з {len(layers)}  ·  ←/→ – інші глави"
        elif self.view < run.chapter:
            sub = "Пройдена глава: твій шлях позначено червоним"
        else:
            sub = "Попереду: так виглядатиме ця глава"
        ui.draw_text(surf, sub, (tx + 2, 108), 18, theme.INK_SOFT if current else theme.ACCENT_DARK, current is False)
        lx = 640
        for t in ("battle", "elite", "event", "rest", "boss"):
            draw_node_icon(surf, t, (lx, 92), 26)
            ui.draw_text(surf, NODE_NAMES[t], (lx + 18, 92), 16, theme.INK, False, "midleft")
            lx += 32 + assets.text_size(NODE_NAMES[t], 16)[0] + 14
        self.prev_btn.draw(surf)
        if self.next_btn.visible:
            self.next_btn.draw(surf)
        if not self.preview:
            if not current:
                hint = "Повернутися до поточної глави: ←/→"
            elif run.easy:
                hint = "Легкий режим: можна обрати будь-який непройдений вузол"
            elif len(avail) > 1:
                hint = "Обери, куди йти: на пару чи прогуляти (підсвічені вузли)"
            else:
                hint = "Клікни підсвічений вузол, щоб іти далі"
            ui.draw_text(surf, hint, (110, 662), 18, theme.INK_SOFT, True, "midleft")
            self.shop_btn.draw(surf)
            icons.draw(surf, "food", (self.shop_btn.rect.x + 30, self.shop_btn.rect.centery - 2), 36)
        self.topbar.draw(surf)
        self.draw_tooltip(surf)

    @staticmethod
    def _dashed(surf, p1, p2, color, width, solid=False):
        if solid:
            pygame.draw.line(surf, color, p1, p2, width)
            return
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        dist = math.hypot(dx, dy)
        n = int(dist / 14)
        for i in range(0, n, 2):
            a = i / n
            b = min(1, (i + 1) / n)
            pygame.draw.line(surf, color, (p1[0] + dx * a, p1[1] + dy * a), (p1[0] + dx * b, p1[1] + dy * b), width)
