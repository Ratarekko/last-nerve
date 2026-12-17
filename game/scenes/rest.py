import random

import pygame

from engine import audio, icons, theme, ui
from engine.scene import Scene
from game import art, flow
from game.scenes.common import CardPickScene, TopBar
from game.text import nerves


SLEEP_LINES = [
    "Ти чудово виспався. Світ знову здається не таким страшним.",
    "Дванадцять годин сну. Сусід перевіряв, чи ти живий.",
    "Снився екзамен, але ти його склав. Хороший знак!",
    "Будильник дзвонив п'ять разів. Ти переміг.",
]


class RestScene(Scene):
    music = "map"

    def __init__(self, app):
        super().__init__(app)
        self.run = app.run
        self.topbar = TopBar(self, self.run)
        heal = self.run.rest_heal_amount()
        can_up = bool(self.run.upgradable_indices())
        self.sleep_btn = ui.Button((330, 470, 280, 70), "Виспатися", self.sleep, "good", 26,
                                   sub=f"+{nerves(heal)}")
        self.prep_btn = ui.Button((670, 470, 280, 70), "Підготуватися", self.prepare, "primary", 26,
                                  sub="покращити карту (усі копії)", enabled=can_up)
        self.leave_btn = ui.Button((theme.WIDTH // 2 - 110, 620, 220, 50), "Далі", lambda: flow.to_map(app),
                                   "paper", 22)
        self.leave_btn.visible = False
        self.widgets = [self.topbar, self.sleep_btn, self.prep_btn, self.leave_btn]
        self.done_text = None

    def finish(self, text):
        self.done_text = text
        self.sleep_btn.visible = self.prep_btn.visible = False
        self.leave_btn.visible = True

    def sleep(self):
        healed = self.run.heal(self.run.rest_heal_amount())
        audio.play("heal")
        self.fx.text((theme.WIDTH // 2, 330), f"+{healed}", theme.GOOD, 48)
        self.finish(random.choice(SLEEP_LINES))

    def prepare(self):
        idx = self.run.upgradable_indices()
        cards = self.run.deck_cards
        allowed = set(idx)

        def pick(i):
            n = self.run.upgrade_card(i)
            audio.play("reward")
            copies = f" Покращено копій: {n}." if n > 1 else ""
            self.finish(f"Ти ретельно підготувався: «{self.run.deck_cards[i].name}».{copies}")
        self.app.push(CardPickScene(self.app, "Яку карту покращити?", cards, pick,
                                    filter_fn=lambda i: i in allowed, preview_upgrade=True))

    def draw(self, surf):
        surf.blit(art.notebook_background(), (0, 0))
        ui.draw_text(surf, "Гуртожиток", (theme.WIDTH // 2, 110), 46, theme.INK, True, "center")
        room = pygame.Rect(theme.WIDTH // 2 - 260, 160, 520, 270)
        ui.panel(surf, room, (200, 214, 232), theme.INK, 12)
        pygame.draw.rect(surf, (150, 120, 90), (room.x, room.bottom - 60, room.w, 60))
        win = pygame.Rect(room.right - 150, room.y + 30, 110, 110)
        pygame.draw.rect(surf, (40, 50, 90), win)
        pygame.draw.circle(surf, (250, 230, 150), (win.x + 70, win.y + 36), 16)
        pygame.draw.circle(surf, (40, 50, 90), (win.x + 78, win.y + 30), 14)
        pygame.draw.rect(surf, theme.PAPER_LIGHT, win, 6)
        icons.draw(surf, "bed", (room.x + 150, room.bottom - 80), 170)
        icons.draw(surf, "laptop", (room.right - 120, room.bottom - 92), 70)
        ui.draw_text(surf, "z", (room.x + 220 + (self.time * 20) % 30, room.y + 80 - (self.time * 15) % 40), 30,
                     theme.INK_SOFT, True)
        if self.done_text:
            ui.draw_wrapped(surf, self.done_text, (theme.WIDTH // 2 - 340, 470, 680, 80), 24, theme.INK, True,
                            "center")
        self.draw_widgets(surf)
        self.fx.draw(surf)
        self.draw_tooltip(surf)
