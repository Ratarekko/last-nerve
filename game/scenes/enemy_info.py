import pygame

from engine import assets, theme, ui
from engine.scene import Scene
from game import art, describe
from game.combat.statuses import STATUSES, status_desc

KIND_TITLES = {"battle": "Сьогодні на парі", "elite": "Модульна! Сьогодні на парі", "boss": "Бос глави"}


class EnemyInfoScene(Scene):
    is_overlay = True

    def __init__(self, app, battle_scene, intro=False):
        super().__init__(app)
        self.bs = battle_scene
        self.battle = battle_scene.battle
        self.intro = intro
        cx = theme.WIDTH // 2
        label = "До бою!" if intro else "Закрити"
        self.close_btn = ui.Button((cx - 120, theme.HEIGHT - 70, 240, 54), label, self.close, "good", 24,
                                   hotkey=pygame.K_RETURN)
        self.toggle_btn = ui.Button((30, theme.HEIGHT - 64, 330, 42), "", self.toggle, "dark", 17)
        self.widgets = [self.close_btn, self.toggle_btn]
        self.refresh()
        # однакові вороги показуються одним блоком «×N»
        groups = {}
        for e in self.battle.alive_enemies:
            groups.setdefault(e.id, []).append(e)
        self.groups = list(groups.values())
        self.portraits = {}

    def refresh(self):
        on = self.app.settings.get("enemy_info", True)
        self.toggle_btn.text = "Показувати перед кожним боєм: " + ("так" if on else "ні")

    def toggle(self):
        self.app.settings["enemy_info"] = not self.app.settings.get("enemy_info", True)
        self.app.settings.save()
        self.refresh()

    def close(self):
        self.app.pop()

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_SPACE, pygame.K_i):
            self.close()
            return True
        return super().handle_event(e)

    def portrait(self, enemy, h=120):
        key = (enemy.uid, h)
        if key not in self.portraits:
            layer = pygame.Surface((340, 360), pygame.SRCALPHA)
            r = art.draw_enemy(layer, enemy, (170, 330), 0.0)
            img = layer.subsurface(r.clip(layer.get_rect())).copy()
            k = h / img.get_height()
            if img.get_width() * k > h * 1.3:
                k = h * 1.3 / img.get_width()
            self.portraits[key] = pygame.transform.smoothscale(
                img, (max(1, int(img.get_width() * k)), max(1, int(img.get_height() * k))))
        return self.portraits[key]

    def lines_for(self, enemies):
        e = enemies[0]
        b = self.battle
        content = b.content
        out = []
        cur = e.phase_data
        if e.statuses:
            for sid, v in e.statuses.items():
                st = STATUSES[sid]
                out.append((f"{st['name']} {v}: " + status_desc(sid, v), 16,
                            theme.BAD if st["kind"] == "buff" else theme.GOOD, True))
        if e.intent:
            txt = describe.move_text(e.intent, content, lambda v: b.calc_stress(v, e))
            out.append((f"Зараз готує: {e.intent['name']} – {txt}", 17, theme.ACCENT_DARK, True))
        out.append(("Ходи" + (f" (фаза «{e.phase_name}»)" if e.phase_name else "") + ":", 16, theme.INK, True))
        for m in cur["moves"].values():
            stress_fn = (lambda v, e=e: b.calc_stress(v, e))
            txt = describe.move_text(m, content, stress_fn)
            base = describe.move_text(m, content)
            if txt != base:
                txt += f"   (без модифікаторів: {base})"
            out.append((f"• {m['name']}: {txt}", 16, theme.INK, False))
        out.append((describe.pattern_text(cur), 16, theme.INK_SOFT, False))
        if e.has_next_phase:
            for i in range(e.phase + 1, len(e.phases)):
                ph = e.phases[i]
                moves = "; ".join(f"{m['name']} ({describe.move_text(m, content)})" for m in ph["moves"].values())
                out.append((f"Далі – фаза {i + 1} «{ph.get('phase_name', '')}»: до здачі "
                            f"{describe.hp_text(ph['hp'], e.hp_mult)}. {moves}", 15, theme.INK_SOFT, False))
        if e.data.get("flavor"):
            out.append((e.data["flavor"], 15, (120, 110, 100), False))
        return out

    def draw(self, surf):
        ui.veil(surf, 215)
        kind = self.bs.kind
        ui.draw_text(surf, KIND_TITLES.get(kind, "Вороги"), (theme.WIDTH // 2, 40), 38, theme.CHALK, True,
                     "center", True)
        total = sum(len(g) for g in self.groups)
        ui.draw_text(surf, f"Завдань: {total}. Стрес = шкода твоїм нервам. До здачі = скільки прогресу треба, "
                           f"щоб закрити завдання.", (theme.WIDTH // 2, 78), 17, theme.CHALK_DIM, False, "center")
        n = max(1, len(self.groups))
        gap = 20
        w = min(760, (theme.WIDTH - 60 - gap * (n - 1)) // n)
        x0 = (theme.WIDTH - (w * n + gap * (n - 1))) // 2
        for i, group in enumerate(self.groups):
            rect = pygame.Rect(x0 + i * (w + gap), 104, w, theme.HEIGHT - 190)
            self.draw_panel(surf, rect, group)
        self.draw_widgets(surf)

    def draw_panel(self, surf, rect, group):
        e = group[0]
        ui.panel(surf, rect, theme.PAPER_LIGHT, theme.INK, 14)
        img = self.portrait(e, 110 if rect.w > 300 else 80)
        surf.blit(img, img.get_rect(midtop=(rect.x + 70, rect.y + 12)))
        tx = rect.x + 140
        name = e.name + (f" ×{len(group)}" if len(group) > 1 else "")
        size = 26
        while size > 16 and assets.text_size(name, size, True)[0] > rect.right - tx - 12:
            size -= 1
        ui.draw_text(surf, name, (tx, rect.y + 14), size, theme.INK, True)
        tier = describe.TIER_NAMES.get(e.data.get("tier"), "")
        ui.draw_text(surf, tier, (tx, rect.y + 48), 16, theme.INK_SOFT, True)
        hp = ", ".join(f"{x.hp}/{x.max_hp}" for x in group)
        ui.draw_text(surf, f"До здачі: {hp}", (tx, rect.y + 72), 18, theme.PROGRESS, True)
        if e.block:
            ui.draw_text(surf, f"Захист: {e.block}", (tx, rect.y + 96), 16, theme.EXCUSE, True)
        y = rect.y + 136
        bottom = rect.bottom - 10
        for text, size, color, bold in self.lines_for(group):
            lh = assets.font(size, bold).get_linesize() + 1
            lines = assets.wrap(text, size, rect.w - 32, bold)
            for line in lines:
                if y + lh > bottom:
                    ui.draw_text(surf, "…", (rect.x + 16, y - 4), size, theme.INK_SOFT, True)
                    return
                surf.blit(assets.text(line, size, color, bold), (rect.x + 16, y))
                y += lh
            y += 4
