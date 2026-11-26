import pygame

from engine import audio, icons, theme, ui
from engine.scene import Scene
from game import art, flow
from game.combat.cards import Card
from game.run import events as run_events
from game.scenes.common import CardPickScene, TopBar
from game.scenes.reward import CardChoice


class EventScene(Scene):
    music = "map"

    def __init__(self, app, event):
        super().__init__(app)
        self.run = app.run
        self.event = event
        self.topbar = TopBar(self, self.run)
        self.result = None
        self.log = []
        self.pending = []
        self.choice_widget = None
        self.buttons = []
        for i, ch in enumerate(event["choices"]):
            ok = run_events.choice_available(self.run, ch)
            b = ui.Button((560, 380 + i * 78, 640, 64), ch["text"], lambda c=ch: self.choose(c),
                          "primary" if ok else "paper", 22, enabled=ok, sub=ch.get("hint"))
            self.buttons.append(b)
        self.next_btn = ui.Button((800, 620, 240, 54), "Далі", self.next, "good", 22, hotkey=pygame.K_RETURN)
        self.next_btn.visible = False
        self.widgets = [self.topbar] + self.buttons + [self.next_btn]

    def choose(self, ch):
        texts, pending, log = run_events.apply_ops(self.run, ch["ops"])
        self.result = " ".join([t for t in [ch.get("result", "")] + texts if t])
        self.log = log
        self.pending = pending
        for b in self.buttons:
            b.visible = False
        audio.play("reward" if log else "click")
        self.next_btn.visible = True
        self.process_pending()

    def process_pending(self):
        if not self.pending:
            return
        kind = self.pending.pop(0)
        run = self.run
        if kind == "remove_card" and run.deck:
            cards = run.deck_cards

            def pick(i):
                rem = run.remove_card(i)
                self.log.append(f"Видалено: «{run.content.cards[rem['id']]['name']}»")
                self.process_pending()
            self.app.push(CardPickScene(self.app, "Обери карту, яку прибрати", cards, pick, cancel=False))
        elif kind == "upgrade_card" and run.upgradable_indices():
            allowed = set(run.upgradable_indices())

            def pick(i):
                n = run.upgrade_card(i)
                self.log.append(f"Покращено: «{run.content.cards[run.deck[i]['id']]['name']}» ×{n}")
                self.process_pending()
            self.app.push(CardPickScene(self.app, "Обери карту для покращення", run.deck_cards, pick,
                                        filter_fn=lambda i: i in allowed, cancel=False, preview_upgrade=True))
        elif kind == "card_reward":
            cards = [Card(run.content.cards[c]) for c in run.card_choices()]

            def pick(card):
                run.add_card(card.id)
                self.log.append(f"Нова карта: «{card.name}»")
                self.choice_widget = None
                self.widgets.remove(cw)
                self.next_btn.visible = True
                self.process_pending()
            cw = CardChoice(cards, 470, pick, center_x=880)
            self.choice_widget = cw
            self.widgets.append(cw)
            self.next_btn.visible = False
        else:
            self.process_pending()

    def next(self):
        if self.run.nerves <= 0:
            flow.finish_run(self.app, False)
        else:
            flow.to_map(self.app)

    def draw(self, surf):
        surf.blit(art.notebook_background(), (0, 0))
        ev = self.event
        ill = pygame.Rect(90, 100, 420, 420)
        ui.panel(surf, ill, (236, 228, 210), theme.INK, 16)
        pygame.draw.circle(surf, (250, 240, 215), ill.center, 150)
        icons.draw(surf, ev.get("icon", "question"), ill.center, 220)
        ui.draw_text(surf, ev["title"], (560, 104), 34, theme.INK, True)
        if self.choice_widget:
            ui.draw_wrapped(surf, self.result or "", (560, 160, 640, 90), 20, theme.INK)
            ui.draw_text(surf, "Обери карту:", (870, 300), 22, theme.INK_SOFT, True, "center")
        else:
            ui.draw_wrapped(surf, ev["text"] if not self.result else self.result, (560, 160, 640, 200), 22,
                            theme.INK, False, "left", 6)
            if self.result:
                y = 320
                for line in self.log:
                    ui.draw_text(surf, "• " + line, (580, y), 22, theme.ACCENT_DARK, True)
                    y += 34
        self.draw_widgets(surf)
        self.draw_tooltip(surf)
