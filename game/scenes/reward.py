import pygame

from engine import audio, icons, theme, ui
from engine.scene import Scene
from game import art, flow
from game.combat.cards import Card
from game.scenes.common import TopBar


class CardChoice:

    def __init__(self, cards, center_y, on_pick, center_x=theme.WIDTH // 2):
        self.cards = cards
        self.cy = center_y
        self.on_pick = on_pick
        self.hover = None
        self.picked = None
        n = len(cards)
        self.xs = [center_x + (i - (n - 1) / 2) * 220 for i in range(n)]
        self.sizes = [170.0] * n

    def handle_event(self, e):
        if self.picked is None and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.hover is not None:
            self.picked = self.hover
            audio.play("reward")
            self.on_pick(self.cards[self.hover])
            return True
        return False

    def update(self, dt, mouse):
        self.hover = None
        for i, x in enumerate(self.xs):
            if self.picked is None and abs(mouse[0] - x) < 90 and abs(mouse[1] - self.cy) < 125:
                self.hover = i
            target = 200 if i == self.hover or i == self.picked else 170
            self.sizes[i] += (target - self.sizes[i]) * min(1, dt * 12)

    def draw(self, surf):
        for i, c in enumerate(self.cards):
            alpha = 255 if self.picked is None or self.picked == i else 70
            glow = theme.GOOD if self.picked == i else (theme.ACCENT if i == self.hover else None)
            art.draw_card(surf, c, (self.xs[i], self.cy), self.sizes[i], glow=glow, alpha=alpha)


class RewardScene(Scene):
    music = "map"

    def __init__(self, app, rewards, kind):
        super().__init__(app)
        self.run = app.run
        self.kind = kind
        self.rewards = rewards
        self.topbar = TopBar(self, self.run)
        if rewards["relic"]:
            self.run.add_relic(rewards["relic"])
        cards = [Card(self.run.content.cards[cid]) for cid in rewards["cards"]]
        self.choice = CardChoice(cards, 470, self.take_card)
        self.next_btn = ui.Button((theme.WIDTH // 2 - 120, 640, 240, 54), "Пропустити карту", self.next, "paper", 22,
                                  hotkey=pygame.K_RETURN)
        self.widgets = [self.topbar, self.choice, self.next_btn]
        self.timer.after(0.2, lambda: audio.play("coin"))
        self.relic_rect = None

    def take_card(self, card):
        self.run.add_card(card.id)
        self.fx.burst((self.choice.xs[self.choice.picked], 470), theme.GOOD, 30, 300)
        self.next_btn.text = "Далі"
        self.next_btn.style = "good"

    def next(self):
        if self.kind == "boss":
            flow.after_boss(self.app)
        else:
            flow.to_map(self.app)

    def update(self, dt):
        super().update(dt)
        if self.relic_rect and self.relic_rect.collidepoint(self.mouse):
            r = self.run.content.relics[self.rewards["relic"]]
            self.tooltip = (r["name"], r["desc"])

    def draw(self, surf):
        surf.blit(art.notebook_background(), (0, 0))
        title = {"battle": "Пару закрито!", "elite": "Модульну складено!", "boss": "Іспит складено!"}[self.kind]
        ui.draw_text(surf, title, (theme.WIDTH // 2, 108), 44, theme.INK, True, "center")
        x = theme.WIDTH // 2 - 300
        items = [("coin", f"Стипендія: +{self.rewards['money']} ₴")]
        if self.rewards["healed"]:
            items.append(("heart", f"Відновлено нервів: +{self.rewards['healed']}"))
        y = 160
        for icon, text in items:
            icons.draw(surf, icon, (x + 20, y + 16), 34)
            ui.draw_text(surf, text, (x + 50, y + 2), 24, theme.INK, True)
            y += 44
        self.relic_rect = None
        if self.rewards["relic"]:
            r = self.run.content.relics[self.rewards["relic"]]
            box = pygame.Rect(theme.WIDTH // 2 + 10, 158, 330, 80)
            ui.panel(surf, box, theme.PAPER_LIGHT, theme.ACCENT, 12, True, 3)
            icons.draw(surf, r["icon"], (box.x + 40, box.centery), 54)
            ui.draw_text(surf, "Нова річ: " + r["name"], (box.x + 78, box.y + 10), 19, theme.INK, True)
            ui.draw_wrapped(surf, r["desc"], (box.x + 78, box.y + 36, box.w - 88, 40), 15, theme.INK_SOFT)
            self.relic_rect = box
        ui.draw_text(surf, "Обери карту до колоди:", (theme.WIDTH // 2, 300), 24, theme.INK_SOFT, True, "center")
        self.choice.draw(surf)
        self.next_btn.draw(surf)
        self.fx.draw(surf)
        self.topbar.draw(surf)
        self.draw_tooltip(surf)
