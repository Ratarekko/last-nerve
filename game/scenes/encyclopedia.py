import random

import pygame

from engine import assets, icons, theme, ui
from engine.scene import Scene
from game import art, describe
from game.combat.cards import Card
from game.combat.enemy import Enemy
from game.combat.statuses import STATUSES, status_desc
from game.map.generator import NODE_NAMES
from game.scenes.common import CardGrid, draw_node_icon
from game.text import nerves

RULES = [
    ("Мета", "Пройди чотири курси (глави) і захисти диплом. Кожна глава – шлях із розвилками, наприкінці бос. "
             "Якщо нерви впадуть до нуля – відрахування, забіг починається спочатку з новою картою."),
    ("Бій", "Щоходу ти береш 5 карт і маєш 3 енергії. Карти коштують енергію (число в кружечку). "
            "Перетягни карту на ворога або клікни карту, а потім ціль. Невикористані карти йдуть у відбій. "
            "Коли колода добору закінчиться, відбій перемішується і стає новою колодою."),
    ("Прогрес і «до здачі»", "Карти навчання (червоні) дають прогрес – це «шкода» завданням. «До здачі» – скільки "
                             "роботи лишилося, тобто здоров'я завдання. Коли до здачі 0, завдання закрите. "
                             "Карти з «×2», «×3» б'ють кілька разів: Фокус, "
                        "Кофеїн і Розкриття діють на кожен удар, тож такі карти сильніші за просту суму."),
    ("Стрес і відмазки", "Вороги завдають стресу – він знімає нерви. Відмазки (сині карти захисту) поглинають "
                         "стрес до кінця ходу ворогів. Зелені карти – навички: добір, енергія, статуси. Нерви переносяться між боями, тож бережи їх."),
    ("Наміри ворогів", "Над кожним завданням видно, що воно зробить наступного ходу. Число – фактичний стрес з "
                       "урахуванням усіх модифікаторів; червоне – посилено, зелене – ослаблено, під ним "
                       "написано чому. Кнопка «Хто на парі?» (I) показує всі ходи, порядок і фази босів."),
    ("Статуси", "Підписані фішки під смужкою здоров'я: Тиск, Паніка, Фокус тощо. Зелена фішка – на твою "
                "користь, червона – проти тебе. Повний список – у вкладці «Статуси»."),
    ("Карта глави", "Шлях складається з кроків. На більшості кроків вибір: піти на пару (бій, модульна, "
                    "гуртожиток) або прогуляти (випадкова подія – може бути і вигідною, і болючою). "
                    "Перед босом – гуртожиток."),
    ("Буфет", "Кнопка на карті глави, працює завжди між вузлами. Карти, речі, комплексний обід (нерви), "
              "репетитор (покращення карти) і видалення карти. Асортимент оновлюється після кожного бою."),
    ("Покращення", "У гуртожитку, у репетитора або в подіях. Покращується одразу вся група однакових карт: "
                   "усі копії в колоді і всі, що ти отримаєш пізніше. Покращені карти мають «+» у назві."),
    ("Глави і нерви", "Після боса – канікули: нерви відновлюються повністю. Після бою дають стипендію (₴) "
                      "і вибір однієї з трьох карт; після модульної і боса – ще й річ."),
    ("Легкий режим", "Вмикається на екрані вибору спеціальності: у ворогів на 30% менше роботи до здачі, їхні удари "
                     "слабші на 25%. Зручно для демонстрації."),
    ("Керування", "Миша: перетягування або клік. 1–9 – вибрати карту, Enter/Пробіл – зіграти карту без цілі, "
                  "E – завершити хід, D/F – колода добору/відбій, I – вороги, M – карта глави, "
                  "H – довідник, B – буфет (на карті), Esc – пауза, F11 – повний екран, F1 – режим налагодження."),
]

TABS = [("rules", "Як грати"), ("cards", "Карти"), ("enemies", "Вороги"), ("relics", "Речі"),
        ("statuses", "Статуси"), ("events", "Події"), ("map", "Карта і буфет")]

TYPE_ORDER = {"study": 0, "defense": 1, "skill": 2, "curse": 3}
RARITY_ORDER = {"starter": 0, "common": 1, "uncommon": 2, "rare": 3, "special": 4}


class EncyclopediaScene(Scene):
    is_overlay = True
    AREA = pygame.Rect(40, 122, 1200, 516)

    def __init__(self, app, tab="rules"):
        super().__init__(app)
        self.content = app.content
        self.tab_buttons = []
        x = 40
        for key, label in TABS:
            w = assets.text_size(label, 18, True)[0] + 36
            b = ui.Button((x, 66, w, 40), label, lambda k=key: self.set_tab(k), "dark", 18)
            b.key = key
            self.tab_buttons.append(b)
            x += w + 8
        self.up_btn = ui.Button((theme.WIDTH - 300, theme.HEIGHT - 70, 260, 48), "", self.toggle_up, "paper", 18)
        self.close_btn = ui.Button((theme.WIDTH // 2 - 110, theme.HEIGHT - 70, 220, 50), "Закрити",
                                   lambda: app.pop(), "good", 22, hotkey=pygame.K_ESCAPE)
        self.show_up = False
        self.cache = {}
        self.scroll = 0.0
        self.target_scroll = 0.0
        self.grid = None
        self.set_tab(tab)

    def set_tab(self, key):
        self.tab = key
        self.scroll = self.target_scroll = 0.0
        for b in self.tab_buttons:
            b.style = "primary" if b.key == key else "dark"
        self.widgets = list(self.tab_buttons) + [self.close_btn]
        self.grid = None
        if key == "cards":
            self.build_grid()
            self.widgets += [self.grid, self.up_btn]

    def toggle_up(self):
        self.show_up = not self.show_up
        self.build_grid()
        self.widgets = list(self.tab_buttons) + [self.close_btn, self.grid, self.up_btn]

    def build_grid(self):
        cards = sorted(self.content.cards.values(),
                       key=lambda c: (c.get("character") or "", RARITY_ORDER.get(c["rarity"], 9),
                                      TYPE_ORDER.get(c["type"], 9), c["name"]))
        self.cards = [Card(c, self.show_up and "upgraded" in c) for c in cards]
        self.grid = CardGrid(self.AREA, self.cards, None, 132)
        self.up_btn.text = "Показати покращені: " + ("так" if self.show_up else "ні")

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_h:
            self.app.pop()
            return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_LEFT, pygame.K_RIGHT):
            keys = [k for k, _ in TABS]
            i = (keys.index(self.tab) + (1 if e.key == pygame.K_RIGHT else -1)) % len(keys)
            self.set_tab(keys[i])
            return True
        if self.tab != "cards":
            if e.type == pygame.MOUSEWHEEL:
                self.target_scroll -= e.y * 70
                return True
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_DOWN, pygame.K_PAGEDOWN, pygame.K_UP, pygame.K_PAGEUP):
                step = {pygame.K_DOWN: 70, pygame.K_UP: -70, pygame.K_PAGEDOWN: 400, pygame.K_PAGEUP: -400}[e.key]
                self.target_scroll += step
                return True
        return super().handle_event(e)

    def update(self, dt):
        super().update(dt)
        if self.tab != "cards":
            page = self.page()
            limit = max(0, page.get_height() - self.AREA.h)
            self.target_scroll = max(0, min(limit, self.target_scroll))
            self.scroll += (self.target_scroll - self.scroll) * min(1, dt * 12)
        elif self.grid.hover is not None:
            c = self.cards[self.grid.hover]
            body = c.data.get("flavor", "")
            if c.can_upgrade:
                body += ("\n\n" if body else "") + "Після покращення: " + c.upgraded_copy().description()
            if c.data.get("character"):
                body += "\nСпеціальність: " + self.content.characters[c.data["character"]]["name"]
            if body:
                self.tooltip = (c.name, body)

    def page(self):
        if self.tab not in self.cache:
            self.cache[self.tab] = getattr(self, "build_" + self.tab)()
        return self.cache[self.tab]

    def render_entries(self, entries):
        w = self.AREA.w - 30
        blocks = []
        for kind, data in entries:
            if kind == "header":
                blocks.append(("header", data, 50))
                continue
            icon_fn, title, sub, lines = data
            text_w = w - 120
            h = 34 + (22 if sub else 0)
            wrapped = []
            for text, size, color in lines:
                ls = assets.wrap(text, size, text_w)
                wrapped.append((ls, size, color))
                h += len(ls) * (assets.font(size).get_linesize() + 1) + 3
            blocks.append(("entry", (icon_fn, title, sub, wrapped), max(h + 16, 104)))
        total = sum(b[2] + 10 for b in blocks) + 20
        page = pygame.Surface((w, total), pygame.SRCALPHA)
        y = 4
        for kind, data, h in blocks:
            if kind == "header":
                ui.draw_text(page, data, (6, y + 10), 28, theme.CHALK, True)
                pygame.draw.line(page, theme.CHALK_DIM, (6, y + 46), (w - 6, y + 46), 2)
                y += h + 10
                continue
            icon_fn, title, sub, wrapped = data
            r = pygame.Rect(0, y, w, h)
            pygame.draw.rect(page, theme.PAPER_LIGHT, r, border_radius=12)
            pygame.draw.rect(page, theme.INK, r, 2, border_radius=12)
            if icon_fn:
                icon_fn(page, (r.x + 55, r.y + min(h, 110) // 2))
            tx = r.x + 112
            ui.draw_text(page, title, (tx, r.y + 8), 22, theme.INK, True)
            ty = r.y + 38
            if sub:
                ui.draw_text(page, sub, (tx, r.y + 36), 16, theme.INK_SOFT, True)
                ty += 22
            for ls, size, color in wrapped:
                for line in ls:
                    page.blit(assets.text(line, size, color), (tx, ty))
                    ty += assets.font(size).get_linesize() + 1
                ty += 3
            y += h + 10
        return page

    @staticmethod
    def icon(name, size=64, color=None):
        if color is None:
            return lambda surf, c: icons.draw(surf, name, c, size)
        return lambda surf, c: icons.draw(surf, name, c, size, color)

    def build_rules(self):
        entries = [("header", "Як грати в «На нервах»")]
        icon_for = {"Мета": "gradebook", "Бій": "bolt", "Прогрес і «до здачі»": "book", "Стрес і відмазки": "shield",
                    "Наміри ворогів": "eye", "Статуси": "target", "Карта глави": "planner", "Буфет": "food",
                    "Покращення": "arrow_up", "Глави і нерви": "heart", "Легкий режим": "star",
                    "Керування": "keyboard"}
        for title, text in RULES:
            entries.append(("entry", (self.icon(icon_for.get(title, "book")), title, None,
                                      [(text, 17, theme.INK)])))
        return self.render_entries(entries)

    def build_enemies(self):
        entries = []
        rng = random.Random(1)
        by_ch = {}
        for e in self.content.enemies.values():
            by_ch.setdefault(e.get("chapter", 1), []).append(e)
        tier_order = {"normal": 0, "minion": 1, "elite": 2, "boss": 3}
        for ch in sorted(by_ch):
            title = self.content.story["chapters"][str(ch)]["title"]
            entries.append(("header", f"Глава {ch}. {title}"))
            for data in sorted(by_ch[ch], key=lambda d: tier_order.get(d.get("tier"), 9)):
                enemy = Enemy(data, rng)

                def portrait(surf, c, enemy=enemy):
                    layer = pygame.Surface((340, 360), pygame.SRCALPHA)
                    r = art.draw_enemy(layer, enemy, (170, 330), 0.0).clip(layer.get_rect())
                    img = layer.subsurface(r).copy()
                    k = min(86 / img.get_height(), 96 / img.get_width())
                    img = pygame.transform.smoothscale(img, (int(img.get_width() * k), int(img.get_height() * k)))
                    surf.blit(img, img.get_rect(center=c))
                lines = []
                if data.get("flavor"):
                    lines.append((data["flavor"], 16, (120, 100, 80)))
                for sec_title, sec_lines in describe.enemy_sections(data, self.content):
                    if sec_title:
                        lines.append((sec_title, 17, theme.ACCENT_DARK))
                    for ln in sec_lines:
                        lines.append((ln, 16, theme.INK))
                entries.append(("entry", (portrait, data["name"], describe.TIER_NAMES.get(data.get("tier"), ""),
                                          lines)))
        return self.render_entries(entries)

    def build_relics(self):
        entries = [("header", "Речі в рюкзаку")]
        names = {"starter": "Стартова", "common": "Звичайна", "uncommon": "Незвичайна", "rare": "Рідкісна"}
        rel = sorted(self.content.relics.values(), key=lambda r: (RARITY_ORDER.get(r["rarity"], 9), r["name"]))
        for r in rel:
            lines = [(r["desc"], 17, theme.INK)]
            if r.get("flavor"):
                lines.append((r["flavor"], 16, (120, 100, 80)))
            entries.append(("entry", (self.icon(r["icon"], 70), r["name"], names.get(r["rarity"], ""), lines)))
        return self.render_entries(entries)

    def build_statuses(self):
        entries = [("header", "Статуси")]
        kinds = {"buff": "Посилення", "debuff": "Ослаблення"}
        for sid, st in STATUSES.items():
            desc = status_desc(sid, "N")
            decay = "Зменшується на 1 щоходу." if st["decay"] else "Діє до кінця бою."
            entries.append(("entry", (self.icon(st["icon"], 60), st["name"], kinds[st["kind"]],
                                      [(desc, 17, theme.INK), (decay, 16, theme.INK_SOFT)])))
        return self.render_entries(entries)

    def build_events(self):
        entries = [("header", f"Події (прогули) – {len(self.content.events)}")]
        for ev in self.content.events.values():
            lines = [(ev["text"], 16, theme.INK)]
            for ch in ev["choices"]:
                lines.append((f"• {ch['text']} – {ch.get('hint', '')}", 16, theme.ACCENT_DARK))
            chapters = ", ".join(str(c) for c in ev.get("chapters", [1, 2, 3, 4]))
            entries.append(("entry", (self.icon(ev.get("icon", "question"), 64), ev["title"],
                                      f"Глави: {chapters}", lines)))
        return self.render_entries(entries)

    def build_map(self):
        from game.scenes.map_scene import NODE_DESC
        entries = [("header", "Вузли карти глави")]
        for t in ("battle", "elite", "event", "rest", "boss"):
            entries.append(("entry", (lambda s, c, t=t: draw_node_icon(s, t, c, 64), NODE_NAMES[t], None,
                                      [(NODE_DESC[t], 17, theme.INK)])))
        bal = self.content.balance
        shop = bal["shop"]
        entries.append(("header", "Буфет"))
        entries.append(("entry", (self.icon("food", 70), "Буфет", "Кнопка на карті глави (B)", [
            (f"Карти: звичайна ~{shop['card']['common']} ₴, незвичайна ~{shop['card']['uncommon']} ₴, рідкісна "
             f"~{shop['card']['rare']} ₴. Речі: {shop['relic'][0]}–{shop['relic'][1]} ₴.", 17, theme.INK),
            (f"Комплексний обід: {shop['lunch_price']} ₴, +{nerves(shop['lunch_heal'])}. Репетитор: від "
             f"{shop['tutor']} ₴, покращує карту з усіма копіями. Видалення карти: від {shop['remove']} ₴.",
             17, theme.INK),
            ("Кожна послуга – раз на асортимент. Асортимент оновлюється після кожного бою.", 16, theme.INK_SOFT),
        ])))
        rw = bal["rewards"]
        entries.append(("entry", (self.icon("coin", 64), "Стипендія за бої", None, [
            (f"Пара: {rw['battle']['money'][0]}–{rw['battle']['money'][1]} ₴. Модульна: "
             f"{rw['elite']['money'][0]}–{rw['elite']['money'][1]} ₴ і річ. Бос: {rw['boss']['money'][0]} ₴, "
             "річ, рідкісна карта і повне відновлення нервів.", 17, theme.INK)])))
        return self.render_entries(entries)

    def draw(self, surf):
        surf.blit(art.board_background(), (0, 0))
        ui.veil(surf, 150, (20, 26, 24))
        ui.draw_text(surf, "Довідник", (40, 16), 36, theme.CHALK, True, outlined=True)
        ui.draw_text(surf, "←/→ – вкладки, коліщатко – прокрутка, H або Esc – закрити", (theme.WIDTH - 40, 30), 16,
                     theme.CHALK_DIM, False, "topright")
        if self.tab == "cards":
            ui.draw_text(surf, f"Карт: {len(self.cards)}. Наведи на карту – опис покращення і жарт.",
                         (40, theme.HEIGHT - 52), 16, theme.CHALK_DIM, False, "midleft")
            self.draw_widgets(surf)
        else:
            page = self.page()
            clip = surf.get_clip()
            surf.set_clip(self.AREA)
            surf.blit(page, (self.AREA.x + 6, self.AREA.y - int(self.scroll)))
            surf.set_clip(clip)
            limit = max(1, page.get_height() - self.AREA.h)
            if page.get_height() > self.AREA.h:
                track = pygame.Rect(self.AREA.right - 6, self.AREA.y, 6, self.AREA.h)
                th = max(30, track.h * self.AREA.h / page.get_height())
                pygame.draw.rect(surf, theme.CHALK_DIM, (track.x, track.y + (track.h - th) * self.scroll / limit,
                                                         6, th), border_radius=3)
            self.draw_widgets(surf)
        self.draw_tooltip(surf)
