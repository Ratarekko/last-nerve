import pygame

from engine import theme, ui
from engine.scene import Scene
from game.scenes.common import CardGrid


class DeckView(Scene):
    is_overlay = True

    def __init__(self, app, cards, title, sort=True):
        super().__init__(app)
        order = {"study": 0, "defense": 1, "skill": 2, "curse": 3}
        if sort:
            cards = sorted(cards, key=lambda c: (order.get(c.type, 9), c.cost, c.name))
        self.title = title
        self.count = len(cards)
        self.grid = CardGrid((80, 100, theme.WIDTH - 160, theme.HEIGHT - 190), cards, None, 140)
        self.widgets = [self.grid,
                        ui.Button((theme.WIDTH // 2 - 100, theme.HEIGHT - 76, 200, 50), "Закрити",
                                  lambda: app.pop(), "paper", 22, hotkey=pygame.K_ESCAPE)]

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_d, pygame.K_f):
            self.app.pop()
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
            self.app.pop()
            return True
        return super().handle_event(e)

    def draw(self, surf):
        ui.veil(surf, 215)
        ui.draw_text(surf, f"{self.title} ({self.count})", (theme.WIDTH // 2, 50), 36, theme.CHALK, True,
                     "center", outlined=True)
        if self.count == 0:
            ui.draw_text(surf, "Тут поки порожньо", (theme.WIDTH // 2, theme.HEIGHT // 2), 26, theme.CHALK_DIM,
                         False, "center")
        self.draw_widgets(surf)
