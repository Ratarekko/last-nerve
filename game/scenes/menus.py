import math
import random

import pygame

from engine import assets, audio, icons, theme, ui
from engine.scene import Scene
from game import VERSION, art, flow
from game.combat.cards import Card
from game.run.state import RunState


class FloatingSheets:

    def __init__(self, n=14):
        rng = random.Random(5)
        self.items = [[rng.uniform(0, theme.WIDTH), rng.uniform(0, theme.HEIGHT), rng.uniform(10, 30),
                       rng.uniform(0, 360), rng.uniform(-20, 20), rng.uniform(0.6, 1.2)] for _ in range(n)]

    def update(self, dt):
        for it in self.items:
            it[1] -= it[2] * dt
            it[3] += it[4] * dt
            if it[1] < -80:
                it[1] = theme.HEIGHT + 80
                it[0] = random.uniform(0, theme.WIDTH)

    def draw(self, surf):
        for x, y, _, rot, _, s in self.items:
            sheet = pygame.Surface((int(50 * s), int(66 * s)), pygame.SRCALPHA)
            sheet.fill((246, 239, 222, 50))
            for ly in range(8, sheet.get_height(), 8):
                pygame.draw.line(sheet, (176, 200, 228, 50), (4, ly), (sheet.get_width() - 4, ly))
            img = pygame.transform.rotate(sheet, rot)
            surf.blit(img, img.get_rect(center=(x, y)))


class MenuScene(Scene):
    music = "menu"

    def __init__(self, app):
        super().__init__(app)
        self.sheets = FloatingSheets()
        self.build()

    def build(self):
        has_save = self.app.saves.has_run()
        items = []
        if has_save:
            items.append(("Продовжити", self.cont, "good"))
        items += [("Новий забіг", self.new, "primary"), ("Довідник", self.info, "dark"),
                  ("Статистика", self.stats, "dark"),
                  ("Налаштування", self.settings, "dark"), ("Титри", self.credits, "dark"),
                  ("Вихід", self.quit, "dark")]
        self.widgets = []
        y = 286
        for text, fn, style in items:
            self.widgets.append(ui.Button((theme.WIDTH // 2 - 140, y, 280, 48), text, fn, style, 23))
            y += 58

    def on_resume(self):
        self.build()

    def cont(self):
        if not flow.continue_run(self.app):
            audio.play("error")
            self.build()

    def new(self):
        self.app.push(CharacterSelectScene(self.app), fade=True)

    def stats(self):
        self.app.push(StatsScene(self.app))

    def info(self):
        from game.scenes.encyclopedia import EncyclopediaScene
        self.app.push(EncyclopediaScene(self.app))

    def settings(self):
        self.app.push(SettingsScene(self.app))

    def credits(self):
        self.app.push(CreditsScene(self.app))

    def quit(self):
        self.app.running = False

    def update(self, dt):
        super().update(dt)
        self.sheets.update(dt)

    def draw(self, surf):
        surf.blit(art.board_background(), (0, 0))
        self.sheets.draw(surf)
        wob = math.sin(self.time * 1.5) * 2
        title = assets.text_outlined("НА НЕРВАХ", 104, theme.CHALK, True, theme.BOARD_DARK, 4)
        surf.blit(title, title.get_rect(center=(theme.WIDTH // 2, 150 + wob)))
        ui.draw_text(surf, "roguelike-декбілдер про виживання в університеті", (theme.WIDTH // 2, 232), 24,
                     theme.CHALK_DIM, False, "center")
        pygame.draw.rect(surf, theme.CHALK_DIM, (theme.WIDTH // 2 - 260, 260, 520, 3), border_radius=1)
        self.draw_widgets(surf)
        ui.draw_text(surf, f"v{VERSION} · F11 – повний екран", (theme.WIDTH - 40, theme.HEIGHT - 44), 16,
                     theme.CHALK_DIM, anchor="topright")
        self.draw_tooltip(surf)


class CharacterSelectScene(Scene):
    music = "menu"

    def __init__(self, app):
        super().__init__(app)
        self.chars = list(app.content.characters.values())
        self.selected = 0
        self.rects = [pygame.Rect(150 + i * 520, 110, 460, 470) for i in range(len(self.chars))]
        self.easy = app.settings.get("easy", False)
        self.easy_btn = ui.Button((theme.WIDTH - 370, 626, 330, 50), "", self.toggle_easy, "dark", 18,
                                  tooltip=("Легкий режим", "У ворогів на 30% менше роботи до здачі, удари слабші на 25%. "
                                                           "Для демонстрації і першого знайомства з грою."))
        self.widgets = [
            ui.Button((theme.WIDTH // 2 + 20, 620, 240, 56), "Почати навчання", self.start, "good", 24,
                      hotkey=pygame.K_RETURN),
            ui.Button((theme.WIDTH // 2 - 260, 620, 240, 56), "Назад", lambda: app.pop(fade=True), "paper", 24,
                      hotkey=pygame.K_ESCAPE),
            self.easy_btn,
        ]
        self.refresh_easy()

    def refresh_easy(self):
        self.easy_btn.text = "Легкий режим (демо): " + ("так" if self.easy else "ні")
        self.easy_btn.style = "good" if self.easy else "dark"

    def toggle_easy(self):
        self.easy = not self.easy
        self.app.settings["easy"] = self.easy
        self.app.settings.save()
        self.refresh_easy()

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, r in enumerate(self.rects):
                if r.collidepoint(e.pos):
                    if self.selected != i:
                        audio.play("click")
                    self.selected = i
                    return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.selected = (self.selected + (1 if e.key == pygame.K_RIGHT else -1)) % len(self.chars)
            audio.play("hover")
        return super().handle_event(e)

    def start(self):
        run = RunState(self.chars[self.selected]["id"], content=self.app.content, easy=self.easy)
        flow.start_run(self.app, run)

    def update(self, dt):
        super().update(dt)
        for i, ch in enumerate(self.chars):
            r = self.rects[i]
            for rid in ch["relics"]:
                ir = pygame.Rect(r.x + 24, r.y + 240, r.w - 48, 64)
                if ir.collidepoint(self.mouse):
                    self.tooltip = (self.app.content.relics[rid]["name"], self.app.content.relics[rid]["desc"])

    def draw(self, surf):
        surf.blit(art.board_background(), (0, 0))
        ui.draw_text(surf, "Обери спеціальність", (theme.WIDTH // 2, 60), 40, theme.CHALK, True, "center",
                     outlined=True)
        content = self.app.content
        for i, ch in enumerate(self.chars):
            r = self.rects[i]
            sel = i == self.selected
            lift = -10 if sel else 0
            rr = r.move(0, lift)
            ui.panel(surf, rr, theme.PAPER_LIGHT if sel else theme.PAPER, theme.ACCENT if sel else theme.INK, 18,
                     True, 5 if sel else 3)
            color = tuple(ch["color"])
            portrait = art.student_portrait(ch["id"], 108, color)
            surf.blit(portrait, portrait.get_rect(center=(rr.x + 80, rr.y + 80)))
            ui.draw_text(surf, ch["name"], (rr.x + 150, rr.y + 44), 36, theme.INK, True)
            ui.draw_text(surf, f"Нерви: {ch['nerves']}   Стипендія: {ch['money']} ₴", (rr.x + 152, rr.y + 92), 18,
                         theme.INK_SOFT)
            ui.draw_wrapped(surf, ch["desc"], (rr.x + 24, rr.y + 145, rr.w - 48, 90), 20, theme.INK)
            for rid in ch["relics"]:
                rel = content.relics[rid]
                box = pygame.Rect(rr.x + 24, rr.y + 240, rr.w - 48, 64)
                pygame.draw.rect(surf, theme.PAPER, box, border_radius=10)
                pygame.draw.rect(surf, theme.INK_SOFT, box, 2, border_radius=10)
                icons.draw(surf, rel["icon"], (box.x + 32, box.centery), 40)
                ui.draw_text(surf, "Стартова річ: " + rel["name"], (box.x + 64, box.y + 8), 18, theme.INK, True)
                ui.draw_wrapped(surf, rel["desc"], (box.x + 64, box.y + 31, box.w - 74, 30), 15, theme.INK_SOFT)
            # фірмові карти
            special = [cid for cid in ch["deck"] if content.cards[cid].get("character") == ch["id"]]
            ui.draw_text(surf, "Фірмові карти:", (rr.x + 24, rr.y + 392), 20, theme.INK, True, "midleft")
            for k, cid in enumerate(special):
                card = Card(content.cards[cid])
                art.draw_card(surf, card, (rr.x + 250 + k * 104, rr.y + 392), 86)
                if abs(self.mouse[0] - (rr.x + 250 + k * 104)) < 43 and abs(self.mouse[1] - (rr.y + 392)) < 60:
                    self.tooltip = (card.name, card.description())
        self.draw_widgets(surf)
        self.draw_tooltip(surf)


class PauseScene(Scene):
    is_overlay = True

    def __init__(self, app):
        super().__init__(app)
        cx = theme.WIDTH // 2
        self.widgets = [
            ui.Button((cx - 140, 250, 280, 54), "Продовжити", lambda: app.pop(), "good", hotkey=pygame.K_ESCAPE),
            ui.Button((cx - 140, 320, 280, 54), "Налаштування", lambda: app.push(SettingsScene(app)), "paper"),
            ui.Button((cx - 140, 390, 280, 54), "Головне меню", self.to_menu, "paper",
                      sub=None),
            ui.Button((cx - 140, 460, 280, 54), "Вийти з гри", self.quit, "bad"),
        ]

    def to_menu(self):
        self.app.reset(MenuScene(self.app))

    def quit(self):
        self.app.running = False

    def draw(self, surf):
        ui.veil(surf, 190)
        ui.panel(surf, (theme.WIDTH // 2 - 200, 150, 400, 400), theme.PAPER, theme.INK, 18)
        ui.draw_text(surf, "Пауза", (theme.WIDTH // 2, 200), 40, theme.INK, True, "center")
        ui.draw_text(surf, "Забіг зберігається після кожного вузла карти", (theme.WIDTH // 2, 580), 18,
                     theme.CHALK_DIM, False, "center")
        self.draw_widgets(surf)


class SettingsScene(Scene):
    is_overlay = True

    def __init__(self, app):
        super().__init__(app)
        s = app.settings
        cx = theme.WIDTH // 2
        self.fs_btn = ui.Button((cx - 180, 400, 360, 50), "", self.toggle_fs, "paper", 20)
        self.fast_btn = ui.Button((cx - 180, 465, 360, 50), "", self.toggle_fast, "paper", 20)
        self.info_btn = ui.Button((cx - 180, 530, 360, 50), "", self.toggle_info, "paper", 20)
        self.widgets = [
            ui.Slider((cx - 180, 220, 360, 18), s["music"], self.set_music, "Музика"),
            ui.Slider((cx - 180, 320, 360, 18), s["sfx"], self.set_sfx, "Звуки"),
            self.fs_btn, self.fast_btn, self.info_btn,
            ui.Button((cx - 100, 605, 200, 50), "Готово", self.close, "good", hotkey=pygame.K_ESCAPE),
        ]
        self.refresh()

    def refresh(self):
        s = self.app.settings
        self.fs_btn.text = "Повний екран: " + ("так" if s.get("fullscreen") else "ні")
        self.fast_btn.text = "Швидкі анімації: " + ("так" if s.get("fast") else "ні")
        self.info_btn.text = "Опис ворогів перед боєм: " + ("так" if s.get("enemy_info", True) else "ні")

    def set_music(self, v):
        self.app.settings["music"] = v
        audio.set_volumes(music_vol=v)

    def set_sfx(self, v):
        self.app.settings["sfx"] = v
        audio.set_volumes(sfx=v)

    def toggle_fs(self):
        self.app.toggle_fullscreen()
        self.refresh()

    def toggle_fast(self):
        self.app.settings["fast"] = not self.app.settings.get("fast")
        self.refresh()

    def toggle_info(self):
        self.app.settings["enemy_info"] = not self.app.settings.get("enemy_info", True)
        self.refresh()

    def close(self):
        self.app.settings.save()
        self.app.pop()

    def draw(self, surf):
        ui.veil(surf, 200)
        ui.panel(surf, (theme.WIDTH // 2 - 230, 110, 460, 570), theme.PAPER, theme.INK, 18)
        ui.draw_text(surf, "Налаштування", (theme.WIDTH // 2, 150), 36, theme.INK, True, "center")
        self.draw_widgets(surf)


class StatsScene(Scene):
    is_overlay = True

    def __init__(self, app):
        super().__init__(app)
        self.stats = app.saves.load_stats()
        self.widgets = [ui.Button((theme.WIDTH // 2 - 100, 580, 200, 50), "Назад", lambda: app.pop(), "paper",
                                  hotkey=pygame.K_ESCAPE)]

    def draw(self, surf):
        ui.veil(surf, 200)
        r = pygame.Rect(theme.WIDTH // 2 - 300, 90, 600, 560)
        ui.panel(surf, r, theme.PAPER, theme.INK, 18)
        ui.lined_paper(surf, r.inflate(-8, -8), 14, theme.PAPER, spacing=34)
        ui.draw_text(surf, "Залікова книжка", (r.centerx, r.y + 40), 36, theme.INK, True, "center")
        s = self.stats
        names = {cid: c["name"] for cid, c in self.app.content.characters.items()}
        rows = [("Забігів", s["runs"]), ("Перемог (дипломів)", s["wins"]),
                ("Найдальша глава", s["best_chapter"] or "–"), ("Виграно боїв", s["battles"]),
                ("Переможено босів", s["bosses"]), ("Зіграно карт", s["cards_played"]),
                ("Найшвидша перемога", _fmt_time(s["best_time"]) if s["best_time"] else "–")]
        for cid, v in s.get("by_character", {}).items():
            rows.append((names.get(cid, cid), f"{v['wins']} / {v['runs']}"))
        y = r.y + 100
        for k, v in rows:
            ui.draw_text(surf, k, (r.x + 70, y), 22, theme.INK)
            ui.draw_text(surf, str(v), (r.right - 50, y), 22, theme.INK, True, "topright")
            y += 34
        self.draw_widgets(surf)


class CreditsScene(Scene):
    is_overlay = True
    LINES = [
        ("На нервах", 40, True),
        ("roguelike-декбілдер про виживання в університеті", 20, False),
        ("", 14, False),
        ("Геймдизайн, програмування, тестування", 22, True),
        ("Ухалов О. А.", 22, False),
        ("", 14, False),
        ("Графіка", 22, True),
        ("Іконки: game-icons.net – Lorc, Delapouite, Faithtoken, PriorBlue, Sbed, Caro Asercion (CC BY 3.0)", 19, False),
        ("та Kenney (kenney.nl, CC0); решта графіки намальована кодом", 19, False),
        ("Шрифт Rubik – SIL Open Font License 1.1", 19, False),
        ("", 10, False),
        ("Звук і музика", 22, True),
        ("Звукові ефекти та джингли – Kenney (kenney.nl), CC0", 19, False),
        ("«Carefree», «Fluffing a Duck», «Sneaky Snitch», «Run Amok» – Kevin MacLeod (incompetech.com)", 19, False),
        ("Licensed under Creative Commons: By Attribution 4.0 License", 19, False),
        ("", 10, False),
        ("Python 3.12 · pygame-ce · pytest · PyInstaller", 19, False),
        ("Дякую викладачам і всім, хто пережив сесію!", 20, False),
    ]

    def __init__(self, app):
        super().__init__(app)
        self.widgets = [ui.Button((theme.WIDTH // 2 - 100, 600, 200, 50), "Назад", lambda: app.pop(), "paper",
                                  hotkey=pygame.K_ESCAPE)]

    def draw(self, surf):
        ui.veil(surf, 238)
        y = 60
        for text, size, bold in self.LINES:
            if text:
                ui.draw_text(surf, text, (theme.WIDTH // 2, y), size, theme.CHALK if bold else theme.CHALK_DIM,
                             bold, "center")
            y += size + 10
        self.draw_widgets(surf)


def _fmt_time(sec):
    sec = int(sec)
    return f"{sec // 60} хв {sec % 60:02d} с"
