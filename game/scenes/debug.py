import pygame

from engine import audio, theme, ui
from engine.scene import Scene
from game.combat.cards import Card
from game.scenes.common import CardPickScene


class DebugScene(Scene):
    is_overlay = True

    def __init__(self, app, battle_scene):
        super().__init__(app)
        self.bs = battle_scene
        run = app.run
        cx = theme.WIDTH // 2
        items = [
            ("+20 нервів", self.heal),
            ("+100 ₴", self.money),
            ("Додати карту в колоду", self.add_card),
            ("Додати випадкову річ", self.add_relic),
        ]
        if battle_scene:
            items += [("Перемогти в бою", self.win), ("Карту в руку", self.card_to_hand)]
        else:
            items += [("Перейти до боса", self.to_boss)]
        self.widgets = []
        for i, (text, fn) in enumerate(items):
            self.widgets.append(ui.Button((cx - 160, 150 + i * 62, 320, 50), text, fn, "dark", 20))
        self.widgets.append(ui.Button((cx - 160, 150 + len(items) * 62 + 10, 320, 50), "Закрити (F1)",
                                      lambda: app.pop(), "paper", 20, hotkey=pygame.K_F1))
        self.run = run

    def heal(self):
        self.run.max_nerves = max(self.run.max_nerves, self.run.nerves + 20)
        self.run.heal(20)
        if self.bs:
            p = self.bs.battle.player
            p.max_hp = max(p.max_hp, p.hp + 20)
            p.hp += 20
        audio.play("heal")

    def money(self):
        self.run.gain_money(100)
        audio.play("coin")

    def _all_cards(self):
        return [Card(c) for c in sorted(self.run.content.cards.values(), key=lambda c: (c["type"], c["name"]))]

    def add_card(self):
        cards = self._all_cards()
        self.app.push(CardPickScene(self.app, "Додати карту в колоду", cards,
                                    lambda i: self.run.add_card(cards[i].id)))

    def card_to_hand(self):
        cards = self._all_cards()
        self.app.push(CardPickScene(self.app, "Карту в руку", cards,
                                    lambda i: self.bs.battle.add_card(cards[i].id, "hand")))

    def add_relic(self):
        rid = self.run.random_relic()
        if rid:
            self.run.add_relic(rid)
            audio.play("reward")

    def win(self):
        b = self.bs.battle
        for e in b.alive_enemies:
            e.phase = len(e.phases) - 1
            b.deal_progress(e, e.hp + e.block)
        self.app.pop()

    def to_boss(self):
        last = self.run.map["layers"][-2]
        self.run.position = last[0]["id"]
        self.run.visited.append(last[0]["id"])
        self.app.pop()

    def draw(self, surf):
        ui.veil(surf, 200, (10, 10, 20))
        ui.draw_text(surf, "Режим налагодження", (theme.WIDTH // 2, 90), 36, theme.ACCENT, True, "center", True)
        self.draw_widgets(surf)
