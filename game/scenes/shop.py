import random

import pygame

from engine import audio, icons, theme, ui
from engine.scene import Scene
from game import art
from game.combat.cards import Card
from game.scenes.common import CardPickScene, TopBar
from game.text import nerves

GREETINGS = [
    "Чого бажаєте? Пиріжки закінчились, але є дещо цікавіше.",
    "Сосиска в тісті – вчорашня, карти – свіжі.",
    "Кава в нас як сесія: гірка, але бадьорить.",
    "Готівкою чи стипендією? Жартую, тільки стипендією.",
    "Тут обідають відмінники. І ті, хто прогулює пари.",
    "Беріть карту, поки викладачі не бачать.",
]


class ShopScene(Scene):
    music = "map"
    PAGE = (110, 1230)

    def __init__(self, app):
        super().__init__(app)
        self.run = app.run
        self.stock = self.run.get_shop()
        self.stock.setdefault("lunch", False)
        self.stock.setdefault("tutor", False)
        self.topbar = TopBar(self, self.run)
        self.cards = [Card(self.run.content.cards[it["id"]], it["id"] in self.run.upgraded_ids
                           and "upgraded" in self.run.content.cards[it["id"]]) for it in self.stock["cards"]]
        left, right = self.PAGE
        mid = (left + right) // 2
        n = len(self.cards)
        self.card_pos = [(int(mid + (i - (n - 1) / 2) * 190), 300) for i in range(n)]
        # нижній ряд: річ, проміжок, три послуги
        w, gap, group_gap = 236, 20, 52
        n_rel = len(self.stock["relics"])
        total = (n_rel + 3) * w + 2 * gap + (group_gap if n_rel else 0) + max(0, n_rel - 1) * gap
        x = mid - total // 2
        self.relic_rects = []
        for _ in range(n_rel):
            self.relic_rects.append(pygame.Rect(x, 482, w, 96))
            x += w + gap
        if n_rel:
            x += group_gap - gap
        self.service_rects = {}
        for k in ("lunch", "tutor", "remove"):
            self.service_rects[k] = pygame.Rect(x, 482, w, 96)
            x += w + gap
        self.hover = None
        self.widgets = [self.topbar,
                        ui.Button((theme.WIDTH - 280, 630, 230, 54), "Піти з буфету", self.leave,
                                  "primary", 22, hotkey=pygame.K_ESCAPE)]
        self.say = random.choice(GREETINGS)

    def leave(self):
        if len(self.app.scenes) > 1:
            self.app.saves.save_run(self.run)
            self.app.pop()
        else:   # вузол «Буфет» зі збереження старої версії
            from game import flow
            flow.to_map(self.app)

    def pay(self, price, poor_text):
        if self.run.money < price:
            audio.play("error")
            self.say = poor_text
            return False
        self.run.money -= price
        return True

    def buy_card(self, i):
        it = self.stock["cards"][i]
        if it["sold"] or not self.pay(it["price"], "Стипендії не вистачає. Може, щось дешевше?"):
            return
        it["sold"] = True
        self.run.add_card(it["id"])
        audio.play("coin")
        self.fx.burst(self.card_pos[i], theme.MONEY, 24, 260)
        self.say = random.choice(["Гарний вибір!", "Чек не друкуємо, вибачте.", "Смачного... тобто вдалої сесії!"])

    def buy_relic(self, i):
        it = self.stock["relics"][i]
        if it["sold"] or not self.pay(it["price"], "На це треба ще трохи підзаробити."):
            return
        it["sold"] = True
        self.run.add_relic(it["id"])
        audio.play("reward")
        self.fx.burst(self.relic_rects[i].center, theme.MONEY, 24, 260)
        self.say = "Корисна річ у рюкзаку не завадить."

    def buy_lunch(self):
        price, heal = self.run.lunch()
        if self.stock["lunch"] or not self.pay(price, "Борщ у кредит не наливаємо."):
            return
        self.stock["lunch"] = True
        healed = self.run.heal(heal)
        audio.play("heal")
        self.fx.text(self.service_rects["lunch"].center, f"+{healed}", theme.GOOD, 40)
        self.say = "Перше, друге і компот. Життя знову має сенс."

    def tutor(self):
        price = self.run.tutor_price()
        if self.stock["tutor"]:
            return
        idx = set(self.run.upgradable_indices())
        if not idx:
            audio.play("error")
            self.say = "Репетитор каже, що тебе вже нічому навчити."
            return
        if self.run.money < price:
            audio.play("error")
            self.say = "Репетитор працює тільки за передоплатою."
            return

        def pick(i):
            self.run.money -= price
            self.run.tutor_uses += 1
            self.stock["tutor"] = True
            n = self.run.upgrade_card(i)
            audio.play("reward")
            self.say = f"Репетитор підтягнув «{self.run.content.cards[self.run.deck[i]['id']]['name']}» (копій: {n})."
        self.app.push(CardPickScene(self.app, "Що підтягнути з репетитором?", self.run.deck_cards, pick,
                                    filter_fn=lambda i: i in idx, preview_upgrade=True,
                                    subtitle=f"Вартість: {price} ₴ · покращуються всі копії карти"))

    def remove(self):
        price = self.run.removal_price()
        if self.stock["removed"]:
            return
        if self.run.money < price:
            audio.play("error")
            self.say = "Цю послугу ще треба заробити."
            return

        def pick(i):
            self.run.money -= price
            self.run.removals += 1
            self.stock["removed"] = True
            removed = self.run.remove_card(i)
            audio.play("coin")
            self.say = f"«{self.run.content.cards[removed['id']]['name']}» більше не заважатиме."
        self.app.push(CardPickScene(self.app, "Яку карту прибрати з колоди?", self.run.deck_cards, pick,
                                    subtitle=f"Вартість: {price} ₴"))

    def handle_event(self, e):
        if super().handle_event(e):
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.hover:
            kind, i = self.hover
            {"card": lambda: self.buy_card(i), "relic": lambda: self.buy_relic(i), "lunch": self.buy_lunch,
             "tutor": self.tutor, "remove": self.remove}[kind]()
            return True
        return False

    SERVICES = {
        "lunch": ("food", "Комплексний обід", "Відновлює {heal}. Раз за асортимент."),
        "tutor": ("chat", "Репетитор", "Покращує обрану карту і всі її копії."),
        "remove": ("trash", "Видалити карту", "Прибирає одну карту з колоди. Кожного разу дорожче."),
    }

    def service_price(self, kind):
        return {"lunch": self.run.lunch()[0], "tutor": self.run.tutor_price(),
                "remove": self.run.removal_price()}[kind]

    def service_used(self, kind):
        return self.stock["removed"] if kind == "remove" else self.stock[kind]

    def update(self, dt):
        super().update(dt)
        self.hover = None
        for i, (x, y) in enumerate(self.card_pos):
            if abs(self.mouse[0] - x) < 75 and abs(self.mouse[1] - y) < 105 and not self.stock["cards"][i]["sold"]:
                self.hover = ("card", i)
                c = self.run.content.cards[self.stock["cards"][i]["id"]]
                if c.get("flavor"):
                    self.tooltip = (c["name"], c["flavor"])
        for i, r in enumerate(self.relic_rects):
            if r.collidepoint(self.mouse) and not self.stock["relics"][i]["sold"]:
                self.hover = ("relic", i)
                rel = self.run.content.relics[self.stock["relics"][i]["id"]]
                self.tooltip = (rel["name"], rel["desc"] + ("\n" + rel["flavor"] if rel.get("flavor") else ""))
        for kind, r in self.service_rects.items():
            if r.collidepoint(self.mouse) and not self.service_used(kind):
                self.hover = (kind, 0)
                _, name, desc = self.SERVICES[kind]
                self.tooltip = (name, desc.format(heal=nerves(self.run.lunch()[1])))

    def draw(self, surf):
        surf.blit(art.notebook_background(), (0, 0))
        tr = ui.draw_text(surf, "Буфет", (110, 70), 44, theme.INK, True)
        icons.draw(surf, "food", (tr.right + 36, 96), 56)
        bubble = pygame.Rect(tr.right + 78, 72, 1020 - tr.right - 78 + 40, 50)
        ui.panel(surf, bubble, theme.PAPER_LIGHT, theme.INK, 20, False, 2)
        ui.draw_text(surf, self.say, (bubble.x + 20, bubble.centery),
                     ui.fit_size(self.say, bubble.w - 40, 19), theme.INK, False, "midleft")
        ui.draw_text(surf, "Асортимент оновлюється після кожного бою", (bubble.right - 10, bubble.bottom + 4), 15,
                     theme.INK_SOFT, False, "topright")
        for i, c in enumerate(self.cards):
            it = self.stock["cards"][i]
            x, y = self.card_pos[i]
            if it["sold"]:
                ui.draw_text(surf, "ПРОДАНО", (x, y), 26, theme.BAD, True, "center")
                continue
            hov = self.hover == ("card", i)
            art.draw_card(surf, c, (x, y - (8 if hov else 0)), 160 if hov else 150,
                          glow=theme.ACCENT if hov else None)
            self.price_tag(surf, (x, y + 128), it["price"])
        for i, r in enumerate(self.relic_rects):
            it = self.stock["relics"][i]
            rel = self.run.content.relics[it["id"]]
            if it["sold"]:
                ui.draw_text(surf, "ПРОДАНО", r.center, 26, theme.BAD, True, "center")
                continue
            self.offer_box(surf, r, rel["icon"], rel["name"], it["price"], self.hover == ("relic", i))
        for kind, r in self.service_rects.items():
            icon, name, _ = self.SERVICES[kind]
            if self.service_used(kind):
                pygame.draw.rect(surf, (225, 218, 205), r, border_radius=12)
                ui.draw_wrapped(surf, f"{name}: уже було", r.inflate(-20, 0), 18, theme.INK_SOFT, True, "center",
                                valign="center")
                continue
            self.offer_box(surf, r, icon, name, self.service_price(kind), self.hover == (kind, 0))
        if self.relic_rects:
            ui.draw_text(surf, "Річ", (self.relic_rects[0].x, 470), 18, theme.INK_SOFT, True, "bottomleft")
        ui.draw_text(surf, "Послуги", (self.service_rects["lunch"].x, 470), 18, theme.INK_SOFT, True, "bottomleft")
        self.draw_widgets(surf)
        self.fx.draw(surf)
        self.draw_tooltip(surf)

    def offer_box(self, surf, r, icon, name, price, hov):
        ui.panel(surf, r, theme.PAPER_LIGHT, theme.ACCENT if hov else theme.INK, 12, True, 3)
        icons.draw(surf, icon, (r.x + 40, r.centery), 54)
        ui.draw_wrapped(surf, name, (r.x + 76, r.y + 10, r.w - 84, 46), 17, theme.INK, True)
        self.price_tag(surf, ((r.x + 76 + r.right - 8) // 2, r.bottom - 22), price)

    def price_tag(self, surf, center, price):
        ok = self.run.money >= price
        r = pygame.Rect(0, 0, 90, 28)
        r.center = center
        pygame.draw.rect(surf, theme.MONEY if ok else (200, 190, 180), r, border_radius=14)
        pygame.draw.rect(surf, theme.INK, r, 2, border_radius=14)
        ui.draw_text(surf, f"{price} ₴", r.center, 18, theme.INK if ok else theme.BAD, True, "center")
