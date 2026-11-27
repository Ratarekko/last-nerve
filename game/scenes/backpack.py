import pygame

from engine import assets, icons, theme, ui
from engine.scene import Scene

RARITY = {"starter": "Стартова", "common": "Звичайна", "uncommon": "Незвичайна", "rare": "Рідкісна"}


class BackpackScene(Scene):
    is_overlay = True
    COLS = 3

    def __init__(self, app, run):
        super().__init__(app)
        self.run = run
        self.widgets = [ui.Button((theme.WIDTH // 2 - 100, theme.HEIGHT - 70, 200, 50), "Закрити",
                                  lambda: app.pop(), "good", 22, hotkey=pygame.K_ESCAPE)]

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_r:
            self.app.pop()
            return True
        return super().handle_event(e)

    def draw(self, surf):
        ui.veil(surf, 220)
        icons.draw(surf, "bag", (theme.WIDTH // 2 - 130, 46), 48)
        ui.draw_text(surf, f"Рюкзак ({len(self.run.relics)})", (theme.WIDTH // 2 + 20, 46), 38, theme.CHALK,
                     True, "center", True)
        if not self.run.relics:
            ui.draw_text(surf, "Поки що тут лише крихти від пиріжка", (theme.WIDTH // 2, 300), 24,
                         theme.CHALK_DIM, False, "center")
        gap = 14
        w = (theme.WIDTH - 80 - gap * (self.COLS - 1)) // self.COLS
        rows = max(1, (len(self.run.relics) + self.COLS - 1) // self.COLS)
        h = min(118, (theme.HEIGHT - 190 - gap * (rows - 1)) // rows)
        for i, rid in enumerate(self.run.relics):
            r = self.run.content.relics[rid]
            col, row = i % self.COLS, i // self.COLS
            box = pygame.Rect(40 + col * (w + gap), 90 + row * (h + gap), w, h)
            ui.panel(surf, box, theme.PAPER_LIGHT, theme.INK, 12, True, 2)
            icons.draw(surf, r["icon"], (box.x + 42, box.centery), min(64, h - 16))
            tx = box.x + 84
            ui.draw_text(surf, r["name"], (tx, box.y + 8), 19, theme.INK, True)
            ui.draw_text(surf, RARITY.get(r.get("rarity"), ""), (box.right - 10, box.y + 11), 13, theme.INK_SOFT,
                         True, "topright")
            text = r["desc"] + ("\n" + r["flavor"] if r.get("flavor") else "")
            y = box.y + 34
            for k, line in enumerate(assets.wrap(text, 15, box.right - tx - 10)):
                if y + 18 > box.bottom - 4:
                    break
                color = theme.INK if k < len(assets.wrap(r["desc"], 15, box.right - tx - 10)) else (120, 100, 80)
                surf.blit(assets.text(line, 15, color), (tx, y))
                y += 18
        self.draw_widgets(surf)
