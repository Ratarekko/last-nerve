import pygame

from engine import audio, icons, theme, ui
from engine.scene import Scene
from game import art


class EndScene(Scene):
    music = "menu"

    def __init__(self, app, run, won):
        super().__init__(app)
        self.run = run
        self.won = won
        self.widgets = [
            ui.Button((theme.WIDTH // 2 - 250, 640, 240, 54), "Ще раз", self.again, "good", 24),
            ui.Button((theme.WIDTH // 2 + 10, 640, 240, 54), "У головне меню", self.menu, "paper", 24),
        ]
        self.story_i = 0
        self.timer.after(0.3, lambda: audio.play("victory" if won else "defeat"))
        if won:
            self.timer.after(0.5, lambda: self.fx.confetti((0, 0, theme.WIDTH, 10), 160))

    def again(self):
        from game.scenes.menus import CharacterSelectScene, MenuScene
        self.app.reset(MenuScene(self.app), fade=False)
        self.app.push(CharacterSelectScene(self.app), fade=True)

    def menu(self):
        from game.scenes.menus import MenuScene
        self.app.reset(MenuScene(self.app))

    def update(self, dt):
        super().update(dt)
        if self.won and int(self.time) % 4 == 0 and self.time % 4 < dt:
            self.fx.confetti((0, 0, theme.WIDTH, 10), 40)

    def draw(self, surf):
        surf.blit(art.board_background(), (0, 0))
        run = self.run
        if self.won:
            ill = art.story_illustration("victory", 460, 200)
            surf.blit(ill, ill.get_rect(midtop=(theme.WIDTH // 2, 30)))
            ui.draw_text(surf, "Диплом отримано!", (theme.WIDTH // 2, 270), 52, theme.MONEY, True, "center",
                         outlined=True)
            lines = run.content.story["victory"]
            ui.draw_wrapped(surf, " ".join(lines), (theme.WIDTH // 2 - 420, 310, 840, 80), 20, theme.CHALK,
                            False, "center")
        else:
            icons.draw(surf, "skull", (theme.WIDTH // 2, 120), 140)
            ui.draw_text(surf, "Відраховано", (theme.WIDTH // 2, 240), 60, theme.BAD, True, "center", outlined=True)
            ui.draw_wrapped(surf, run.content.story["defeat"], (theme.WIDTH // 2 - 400, 300, 800, 80), 20,
                            theme.CHALK, False, "center")
        box = pygame.Rect(theme.WIDTH // 2 - 330, 400, 660, 210)
        ui.panel(surf, box, theme.PAPER, theme.INK, 14)
        ch = run.content.characters[run.character]["name"]
        t = int(run.playtime())
        stats = [
            ("Спеціальність", ch), ("Дійшов до глави", run.chapter),
            ("Виграно боїв", run.stats["battles"]), ("Зіграно карт", run.stats["cards_played"]),
            ("Прогресу зроблено", run.stats["progress"]), ("Стресу пережито", run.stats["stress"]),
            ("Зароблено стипендії", f"{run.stats['money_earned']} ₴"), ("Час забігу", f"{t // 60} хв {t % 60:02d} с"),
        ]
        for i, (k, v) in enumerate(stats):
            col, row = i % 2, i // 2
            x = box.x + 30 + col * 320
            y = box.y + 22 + row * 44
            ui.draw_text(surf, k, (x, y), 20, theme.INK_SOFT)
            ui.draw_text(surf, str(v), (x + 290, y), 20, theme.INK, True, "topright")
        self.fx.draw(surf)
        self.draw_widgets(surf)
