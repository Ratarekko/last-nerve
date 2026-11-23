import math
import random

import pygame

from engine import assets, audio, icons, theme, ui
from engine.scene import Scene
from engine.tween import ease_out_back, lerp
from game import art
from game.combat.battle import Battle
from game.combat.enemy import intent_kind
from game.combat.statuses import STATUSES, describe
from game.scenes.common import TopBar

PLAYER_POS = (250, 420)
DRAW_POS = (70, 668)
DISCARD_POS = (1210, 668)
PLAY_LINE = 450
HAND_Y = 605

WIN_LINES = ["Завдання закрито!", "Зараховано!", "Здано! Можна видихнути", "Мінус одна проблема",
             "Відмінно... ну, добре"]
LOSE_LINES = ["Нерви здали...", "Відрахування близько...", "Це був не твій день"]
ENEMY_TURN_LINES = ["Хід завдань", "Завдання атакують", "Викладач щось пише в електронний журнал...",
                    "У когось знову не працює мікрофон...", "Викладач ділиться екраном..."]

INTENT_ICONS = {"attack": ("bolt", theme.BAD), "defend": ("shield", theme.EXCUSE), "buff": ("arrow_up", theme.ACCENT),
                "debuff": ("cloud", (150, 110, 180)), "summon": ("group", theme.ACCENT)}


class CardView:
    def __init__(self, card, pos, delay=0.0):
        self.card = card
        self.x, self.y = pos
        self.angle = 0.0
        self.w = 50.0
        self.tx, self.ty, self.ta, self.tw = self.x, self.y, 0.0, 150.0
        self.delay = delay
        self.alpha = 255
        self.dest = None      # куди летить карта після розіграшу
        self.life = None

    def update(self, dt, speed=14):
        if self.delay > 0:
            self.delay -= dt
            return
        k = min(1.0, dt * speed)
        self.x = lerp(self.x, self.tx, k)
        self.y = lerp(self.y, self.ty, k)
        self.angle = lerp(self.angle, self.ta, k)
        self.w = lerp(self.w, self.tw, k)

    @property
    def visible(self):
        return self.delay <= 0


class EnemyView:
    def __init__(self, enemy, x):
        self.enemy = enemy
        self.x = x
        self.tx = x
        self.offset = 0.0
        self.flash = 0.0
        self.alpha = 255.0
        self.hp = float(enemy.hp)
        self.rect = pygame.Rect(0, 0, 1, 1)
        self.scale_in = 0.0


class BattleScene(Scene):
    def __init__(self, app, kind):
        super().__init__(app)
        self.run = app.run
        self.kind = kind
        self.music = "boss" if kind == "boss" else "battle"
        enc = self.run.pick_encounter(kind)
        self.battle = Battle(self.run, enc, self.run.battle_rng(), hp_mult=self.run.hp_mult())
        self.topbar = TopBar(self, self.run)
        self.views = {}
        self.flying = []
        self.eviews = {}
        self.selected = None
        self.dragging = None
        self.drag_start = (0, 0)
        self.hover_card = None
        self.hover_enemy = None
        self.busy = False
        self.ending = False
        self.banner = None
        self.player_flash = 0.0
        self.player_hp = float(self.battle.player.hp)
        self.status_rects = []
        self.end_btn = ui.Button((1062, 540, 190, 56), "Завершити хід", self.end_turn, "primary", 22,
                                 hotkey=pygame.K_e)
        self.info_btn = ui.Button((16, 68, 176, 40), "Хто на парі? (I)", self.show_info, "dark", 17,
                                  tooltip=("Вороги", "Скільки роботи до здачі, ходи, порядок ходів і фази босів з усіма "
                                                     "поточними модифікаторами."))
        self.widgets = [self.topbar, self.end_btn, self.info_btn]
        self.battle.start()
        self._layout_enemies(instant=True)
        self.process_events()
        if kind == "boss":
            boss = self.battle.enemies[0]
            self.show_banner(boss.name, boss.phase_name or "Бос глави", 2.0)
            self.timer.after(0.1, lambda: audio.play("boss"))
        elif kind == "elite":
            self.show_banner("Модульна!", "Складний бій", 1.4)
        else:
            self.show_banner("Твій хід", None, 1.0)

    def on_enter(self):
        if self.app.settings.get("enemy_info", True):
            self.show_info(intro=True)

    def show_info(self, intro=False):
        from game.scenes.enemy_info import EnemyInfoScene
        self.app.push(EnemyInfoScene(self.app, self, intro))

    @property
    def speed(self):
        return 0.55 if self.app.settings.get("fast") else 1.0

    def _layout_enemies(self, instant=False):
        enemies = [e for e in self.battle.enemies]
        for e in enemies:
            if e.uid not in self.eviews:
                self.eviews[e.uid] = EnemyView(e, 1300)
        n = len(enemies)
        if n == 1:
            xs = [920]
        else:
            span = min(540, 240 * (n - 1))
            xs = [920 - span / 2 + span * i / (n - 1) for i in range(n)]
        for e, x in zip(enemies, xs):
            v = self.eviews[e.uid]
            v.tx = x
            if instant:
                v.x = x
                v.scale_in = 1.0

    def _layout_hand(self):
        hand = self.battle.hand
        n = len(hand)
        if n == 0:
            return
        spacing = min(132, 720 / max(1, n))
        hover_i = None
        for i, c in enumerate(hand):
            v = self.views.get(c.uid)
            if v is self.hover_card and v is not self.dragging and v is not self.selected:
                hover_i = i
        for i, c in enumerate(hand):
            v = self.views[c.uid]
            off = i - (n - 1) / 2
            x = 640 + off * spacing
            if hover_i is not None and i != hover_i:
                x += 40 if i > hover_i else -40
            y = HAND_Y + abs(off) ** 2 * 3
            ang = -off * 3.5
            w = 150
            if v is self.dragging:
                x, y = self.mouse
                if self._needs_target(c) and self.mouse[1] < PLAY_LINE + 40:
                    x, y = 640, 520
                ang, w = 0, 160
            elif v is self.selected:
                y, ang, w = HAND_Y - 120, 0, 175
            elif i == hover_i:
                y, ang, w = HAND_Y - 110, 0, 190
            v.tx, v.ty, v.ta, v.tw = x, y, ang, w

    def _needs_target(self, card):
        return self.battle.needs_target(card)

    def sync(self):
        b = self.battle
        new = 0
        hand_uids = {c.uid for c in b.hand}
        for c in b.hand:
            if c.uid not in self.views:
                v = CardView(c, DRAW_POS, delay=new * 0.07 * self.speed)
                v.w = 40
                self.views[c.uid] = v
                new += 1
                self.timer.after(v.delay, lambda: audio.play("draw", 0.7))
        for uid, v in list(self.views.items()):
            if uid not in hand_uids:
                del self.views[uid]
                if v is self.selected:
                    self.selected = None
                if v is self.dragging:
                    self.dragging = None
                c = v.card
                if any(x is c for x in b.exhausted):
                    v.dest = "exhaust"
                    v.life = 0.5
                elif any(x is c for x in b.draw_pile):
                    v.dest = "draw"
                    v.tx, v.ty, v.tw, v.ta = DRAW_POS[0], DRAW_POS[1], 40, 0
                    v.life = 0.6
                else:
                    v.dest = "discard"
                    v.life = 0.6
                    if not getattr(v, "played", False):
                        v.tx, v.ty, v.tw, v.ta = DISCARD_POS[0], DISCARD_POS[1], 40, 20
                self.flying.append(v)

    def enemy_center(self, e):
        v = self.eviews.get(e.uid)
        if v is None:
            return (930, 330)
        return (v.rect.centerx, v.rect.centery)

    def process_events(self):
        b = self.battle
        for ev in b.events:
            t = ev["type"]
            if t == "progress":
                e = ev["target"]
                p = self.enemy_center(e)
                v = self.eviews.get(e.uid)
                if ev["amount"] > 0:
                    self.fx.text(p, str(ev["amount"]), theme.PROGRESS, 40 + min(20, ev["amount"]))
                    self.fx.burst(p, theme.PAPER_LIGHT, 10, 260)
                    audio.play("hit")
                    if v:
                        v.flash = 1.0
                        v.offset = 18
                    if ev["amount"] >= 15:
                        self.app.shake(6, 0.2)
                if ev["blocked"] > 0:
                    self.fx.text((p[0] + 40, p[1] - 30), f"−{ev['blocked']}", theme.EXCUSE, 26)
                    audio.play("block", 0.7)
            elif t == "stress":
                p = (PLAYER_POS[0], PLAYER_POS[1] - 130)
                if ev["amount"] > 0:
                    self.fx.text(p, f"−{ev['amount']}", theme.NERVES, 40 + min(20, ev["amount"]))
                    self.fx.burst(p, theme.NERVES, 12, 240)
                    audio.play("hurt")
                    self.player_flash = 1.0
                    self.app.shake(4 + min(10, ev["amount"] / 2), 0.25)
                if ev["blocked"] > 0:
                    self.fx.text((p[0] + 50, p[1] - 30), f"відмазка −{ev['blocked']}", theme.EXCUSE, 24)
                    audio.play("block")
            elif t == "self_damage":
                p = (PLAYER_POS[0], PLAYER_POS[1] - 130)
                self.fx.text(p, f"−{ev['amount']}", theme.NERVES, 36)
                self.player_flash = 1.0
            elif t == "block":
                who = ev["target"]
                if who is b.player:
                    p = (PLAYER_POS[0], PLAYER_POS[1] - 100)
                else:
                    p = self.enemy_center(who)
                self.fx.text(p, f"+{ev['amount']}", theme.EXCUSE, 30)
                self.fx.burst(p, theme.EXCUSE, 8, 160, gravity=0)
                audio.play("block", 0.6)
            elif t == "status":
                who = ev["target"]
                sid = ev["status"]
                if ev["amount"] == 0 or (sid == "inspiration" and ev["amount"] < 0):
                    continue
                p = (PLAYER_POS[0], PLAYER_POS[1] - 180) if who is b.player else self.enemy_center(who)
                st = STATUSES[sid]
                sign = "+" if ev["amount"] > 0 else ""
                bad = (st["kind"] == "debuff") == (who is b.player)
                self.fx.text((p[0], p[1] - 40), f"{st['name']} {sign}{ev['amount']}",
                             (255, 150, 150) if bad else (170, 240, 170), 24, 1.2, -40)
                audio.play("debuff" if st["kind"] == "debuff" else "buff", 0.7)
            elif t == "enemy_dead":
                e = ev["target"]
                p = self.enemy_center(e)
                self.fx.paper_burst(p, 30)
                audio.play("kill")
                if ev.get("fled"):
                    self.fx.text(p, "Пішло!", theme.CHALK, 28)
            elif t == "phase":
                e = ev["target"]
                p = self.enemy_center(e)
                self.fx.paper_burst(p, 40)
                self.app.shake(10, 0.4)
                audio.play("boss")
                self.show_banner(f"Фаза: {ev['name']}", e.name, 1.6)
                v = self.eviews.get(e.uid)
                if v:
                    v.hp = e.hp
            elif t == "summon":
                e = ev["target"]
                self._layout_enemies()
                self.fx.text((self.eviews[e.uid].tx, 200), e.name, theme.CHALK, 22)
                audio.play("buff")
            elif t == "heal":
                if ev["amount"] > 0:
                    self.fx.text((PLAYER_POS[0], PLAYER_POS[1] - 140), f"+{ev['amount']}", theme.GOOD, 36)
                    audio.play("heal")
            elif t == "enemy_heal":
                if ev["amount"] > 0:
                    self.fx.text(self.enemy_center(ev["target"]), f"+{ev['amount']}", theme.GOOD, 32)
                    audio.play("heal", 0.6)
            elif t == "money":
                sign = "+" if ev["amount"] > 0 else ""
                self.fx.text((370, 80), f"{sign}{ev['amount']} ₴", theme.MONEY, 28)
                audio.play("coin")
            elif t == "relic":
                self.topbar.flash_relic(ev["relic"])
            elif t == "shuffle":
                self.fx.text((DRAW_POS[0] + 40, DRAW_POS[1] - 70), "Перемішано", theme.CHALK, 22)
                audio.play("shuffle")
            elif t == "card_added":
                name = ev["card"].name
                pos = {"hand": (640, 520), "draw": (DRAW_POS[0] + 80, DRAW_POS[1] - 90)}.get(
                    ev["pile"], (DISCARD_POS[0] - 80, DISCARD_POS[1] - 90))
                self.fx.text(pos, f"+ «{name}»", (220, 190, 250), 22, 1.6, -30)
            elif t == "energy":
                sign = "+" if ev["amount"] > 0 else ""
                self.fx.text((95, 480), f"{sign}{ev['amount']}", theme.ENERGY, 30)
            elif t == "trigger":
                self.fx.text(self.enemy_center(ev["target"]), STATUSES[ev["status"]]["name"] + "!", theme.ACCENT, 26)
            elif t == "hand_full":
                self.fx.text((640, 480), "Рука повна", theme.CHALK, 26)
            elif t == "enemy_move":
                e = ev["source"]
                v = self.eviews.get(e.uid)
                if v:
                    self.fx.text((v.x, v.rect.y - 50), ev["move"]["name"], theme.WHITE, 22, 1.4, -20)
            elif t == "exhaust":
                pass
            elif t in ("victory", "defeat"):
                self.on_battle_end(t == "victory")
        b.events.clear()
        self.sync()
        self._layout_enemies()

    def show_banner(self, text, sub=None, time=1.2):
        self.banner = [text, sub, time * self.speed, time * self.speed]

    def play_card(self, view, target=None):
        b = self.battle
        card = view.card
        ok, reason = b.can_play(card)
        if not ok:
            audio.play("error")
            self.fx.text((640, 470), reason, theme.CHALK, 26)
            return False
        if not b.play(card, target):
            return False
        audio.play("play")
        view.played = True
        if target is not None:
            p = self.enemy_center(target)
            view.tx, view.ty = p[0] - 60, p[1] + 40
        else:
            view.tx, view.ty = 640, 380
        view.tw, view.ta = 120, 0
        self.selected = None
        self.dragging = None

        def send(v=view):
            if v.dest == "discard":
                v.tx, v.ty, v.tw, v.ta = DISCARD_POS[0], DISCARD_POS[1], 40, 20
            elif v.dest == "exhaust":
                v.tw = 10
        self.timer.after(0.18 * self.speed, send)
        self.process_events()
        return True

    def handle_event(self, e):
        b = self.battle
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_F1:
                from game.scenes.debug import DebugScene
                self.app.push(DebugScene(self.app, self))
                return True
            if e.key == pygame.K_ESCAPE:
                if self.selected or self.dragging:
                    self.selected = self.dragging = None
                else:
                    from game.scenes.menus import PauseScene
                    self.app.push(PauseScene(self.app))
                return True
            if e.key == pygame.K_d:
                self.open_pile("draw")
                return True
            if e.key == pygame.K_f:
                self.open_pile("discard")
                return True
            if e.key == pygame.K_i:
                self.show_info()
                return True
            if e.key == pygame.K_m:
                from game.scenes.map_scene import MapScene
                self.app.push(MapScene(self.app, preview=True))
                return True
            if pygame.K_1 <= e.key <= pygame.K_9 and not self.busy:
                i = e.key - pygame.K_1
                if i < len(b.hand):
                    v = self.views.get(b.hand[i].uid)
                    if v is self.selected:
                        self.selected = None
                    else:
                        self.selected = v
                        audio.play("hover")
                        if v and not self._needs_target(v.card):
                            pass
                return True
            if e.key in (pygame.K_RETURN, pygame.K_SPACE) and self.selected and not self._needs_target(self.selected.card):
                self.play_card(self.selected)
                return True
        if self.busy or self.ending or b.phase != "player":
            return super().handle_event(e)
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
            self.selected = self.dragging = None
            return True
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.handle_pile_click(e.pos):
                return True
            if self.selected:
                v = self.selected
                if self._needs_target(v.card):
                    if self.hover_enemy:
                        self.play_card(v, self.hover_enemy)
                        return True
                elif e.pos[1] < PLAY_LINE:
                    self.play_card(v)
                    return True
                if self.hover_card and self.hover_card is not v:
                    self.selected = None
                else:
                    self.selected = None
                    return True
            if self.hover_card:
                self.dragging = self.hover_card
                self.drag_start = e.pos
                audio.play("hover")
                return True
        if e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.dragging:
            v = self.dragging
            moved = math.hypot(e.pos[0] - self.drag_start[0], e.pos[1] - self.drag_start[1])
            self.dragging = None
            if self._needs_target(v.card):
                if self.hover_enemy and e.pos[1] < PLAY_LINE + 40:
                    self.play_card(v, self.hover_enemy)
                elif moved < 12:
                    self.selected = v
            else:
                if e.pos[1] < PLAY_LINE:
                    self.play_card(v)
                elif moved < 12:
                    self.selected = v
            return True
        return super().handle_event(e)

    def handle_pile_click(self, pos):
        if math.hypot(pos[0] - DRAW_POS[0], pos[1] - DRAW_POS[1]) < 45:
            self.open_pile("draw")
            return True
        if math.hypot(pos[0] - DISCARD_POS[0], pos[1] - DISCARD_POS[1]) < 45:
            self.open_pile("discard")
            return True
        return False

    def open_pile(self, which):
        from game.scenes.deck_view import DeckView
        b = self.battle
        if which == "draw":
            self.app.push(DeckView(self.app, list(b.draw_pile), "Колода добору (порядок прихований)"))
        else:
            self.app.push(DeckView(self.app, list(b.discard), "Відбій", sort=False))

    def end_turn(self):
        b = self.battle
        if self.busy or self.ending or b.phase != "player":
            return
        self.selected = self.dragging = None
        actors = b.end_turn()
        self.process_events()
        if b.phase != "enemy":
            return
        self.busy = True
        self.end_btn.enabled = False
        self.show_banner(random.choice(ENEMY_TURN_LINES), None, 0.9)
        t = 0.75 * self.speed
        for e in actors:
            self.timer.after(t, lambda e=e: self.enemy_action(e))
            t += 0.75 * self.speed
        self.timer.after(t + 0.1, self.finish_enemy_turn)

    def enemy_action(self, e):
        b = self.battle
        if b.phase != "enemy" or not e.alive:
            return
        v = self.eviews.get(e.uid)
        if v and e.intent and intent_kind(e.intent) == "attack":
            v.offset = -60
        b.enemy_act(e)
        self.process_events()

    def finish_enemy_turn(self):
        b = self.battle
        if b.phase != "enemy":
            return
        b.finish_enemy_turn()
        self.busy = False
        self.end_btn.enabled = True
        self.process_events()
        self.show_banner(f"Твій хід · {b.turn}", None, 0.8)

    def on_battle_end(self, won):
        if self.ending:
            return
        self.ending = True
        self.busy = True
        self.end_btn.enabled = False
        if won:
            self.timer.after(0.4, lambda: audio.play("victory"))
            line = random.choice(WIN_LINES)
            self.timer.after(0.3, lambda: self.show_banner(line, None, 1.4))
            self.timer.after(1.6 * self.speed + 0.3, self.go_rewards)
        else:
            self.timer.after(0.3, lambda: audio.play("defeat"))
            line = random.choice(LOSE_LINES)
            self.timer.after(0.3, lambda: self.show_banner(line, None, 1.6))
            self.timer.after(2.0, self.go_defeat)

    def go_rewards(self):
        rewards = self.run.after_battle(self.battle, self.kind)
        from game.scenes.reward import RewardScene
        self.app.replace(RewardScene(self.app, rewards, self.kind))

    def go_defeat(self):
        self.run.after_battle(self.battle, self.kind)
        from game import flow
        flow.finish_run(self.app, False)

    def update(self, dt):
        super().update(dt)
        b = self.battle
        if b.events:
            self.process_events()
        self.topbar.nerves_override = b.player.hp
        self.player_flash = max(0.0, self.player_flash - dt * 3)
        self.player_hp = lerp(self.player_hp, b.player.hp, min(1, dt * 8))
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None
        # вороги
        self.hover_enemy = None
        for e in b.enemies:
            v = self.eviews.get(e.uid)
            if not v:
                continue
            v.x = lerp(v.x, v.tx, min(1, dt * 8))
            v.offset = lerp(v.offset, 0, min(1, dt * 10))
            v.flash = max(0, v.flash - dt * 4)
            v.hp = lerp(v.hp, e.hp, min(1, dt * 8))
            v.scale_in = min(1.0, v.scale_in + dt * 3)
            if not e.alive:
                v.alpha = max(0, v.alpha - dt * 400)
            elif v.rect.inflate(20, 30).collidepoint(self.mouse):
                self.hover_enemy = e
        # карти
        self.hover_card = None
        if not self.dragging and not self.busy:
            best = None
            for c in reversed(b.hand):
                v = self.views.get(c.uid)
                if v and v.visible and abs(self.mouse[0] - v.x) < 66 and self.mouse[1] > v.y - 115 and \
                        self.mouse[1] < theme.HEIGHT:
                    if best is None or abs(self.mouse[0] - v.x) < abs(self.mouse[0] - best.x):
                        best = v
            self.hover_card = best
        self._layout_hand()
        for v in self.views.values():
            v.update(dt, 18 if v is self.dragging else 14)
        for v in list(self.flying):
            v.update(dt, 10)
            v.life -= dt
            if v.dest == "exhaust":
                v.alpha = max(0, int(255 * v.life / 0.5))
                if int(v.life * 30) % 3 == 0:
                    self.fx.burst((v.x, v.y), (120, 110, 130), 2, 60, gravity=-80, life=(0.3, 0.6))
            if v.life <= 0:
                self.flying.remove(v)
        # підказки
        if not self.tooltip:
            for rect, tip in self.status_rects:
                if rect.collidepoint(self.mouse):
                    self.tooltip = tip
            if not self.tooltip and self.hover_enemy and not self.dragging and not self.selected:
                self.tooltip = self.intent_tooltip(self.hover_enemy)
            if math.hypot(self.mouse[0] - DRAW_POS[0], self.mouse[1] - DRAW_POS[1]) < 45:
                self.tooltip = ("Колода добору", f"{len(b.draw_pile)} карт. Клік або D – переглянути.")
            if math.hypot(self.mouse[0] - DISCARD_POS[0], self.mouse[1] - DISCARD_POS[1]) < 45:
                self.tooltip = ("Відбій", f"{len(b.discard)} карт. Знищено: {len(b.exhausted)}. Клік або F – переглянути.")
            if math.hypot(self.mouse[0] - 95, self.mouse[1] - 545) < 50:
                self.tooltip = ("Енергія", "Витрачається на розіграш карт. Щоходу відновлюється до "
                                f"{b.max_energy}.")

    def intent_tooltip(self, e):
        move = e.intent
        if not move:
            return None
        parts = []
        for eff in move["effects"]:
            t = eff["type"]
            if t == "stress":
                v = self.battle.calc_stress(eff["value"], e)
                n = eff.get("times", 1)
                parts.append(f"Завдасть {v} стресу" + (f" ×{n}" if n > 1 else "") + ".")
            elif t in ("block", "block_ally"):
                parts.append(f"Отримає {eff['value']} захисту" + (" (усі)" if t == "block_ally" else "") + ".")
            elif t == "heal_ally":
                parts.append(f"Додасть союзнику {eff['value']} роботи до здачі.")
            elif t == "apply_status":
                st = STATUSES[eff["status"]]["name"]
                if eff.get("target", "player") == "player":
                    parts.append(f"Накладе на тебе {st} {eff['value']}.")
                else:
                    parts.append(f"Отримає {st} {eff['value']}.")
            elif t == "add_card":
                name = self.run.content.cards[eff["card"]]["name"]
                parts.append(f"Додасть «{name}» ×{eff.get('count', 1)} у твою колоду.")
            elif t == "summon":
                parts.append(f"Покличе підкріплення ({eff.get('count', 1)}).")
        title = f"{e.name}: {move['name']}"
        if e.phase_name:
            title = f"{e.name} – {e.phase_name}"
            parts.insert(0, f"Намір: {move['name']}.")
        lim = e.phase_data.get("turn_limit")
        if lim:
            left = lim - e.turn
            parts.append(f"До кінця регламенту: {max(0, left)} ход." if left >= 0 else "Регламент вичерпано!")
        return title, " ".join(parts)

    def draw(self, surf):
        b = self.battle
        surf.blit(art.battle_background(self.run.chapter, self.kind == "boss"), (0, 0))
        self.status_rects = []
        # гравець
        art.draw_student(surf, PLAYER_POS, self.time, self.player_flash, self.run.character,
                         b.player.hp / max(1, b.player.max_hp))
        self.draw_combatant_info(surf, b.player, PLAYER_POS[0], 438, 200, self.player_hp, theme.NERVES, "нерви")
        # вороги
        for e in b.enemies:
            v = self.eviews.get(e.uid)
            if not v or v.alpha <= 0:
                continue
            pos = (v.x + v.offset, 415 + (1 - v.scale_in) * 40)
            v.rect = art.draw_enemy(surf, e, pos, self.time, v.flash, int(v.alpha * v.scale_in))
            if e.alive and v.scale_in > 0.5:
                y = self.draw_combatant_info(surf, e, v.x, 438, 150, v.hp, theme.PROGRESS, None)
                note = self.special_note(e)
                if note:
                    ui.draw_text(surf, note, (v.x, y + 2), 15, (255, 215, 150), True, "midtop", True)
                self.draw_intent(surf, e, (v.x, v.rect.y - 50))
                name = e.name + (f" · {e.phase_name}" if e.phase_name else "")
                ui.draw_text(surf, name, (v.x, v.rect.y - 90), 16, theme.WHITE, True, "center", True)
                if e is self.hover_enemy and (self.dragging or self.selected) and \
                        self._needs_target((self.dragging or self.selected).card):
                    pygame.draw.rect(surf, theme.ACCENT, v.rect.inflate(24, 24), 4, border_radius=16)
        # енергія, колоди
        self.draw_energy(surf)
        self.draw_pile(surf, DRAW_POS, len(b.draw_pile), "deck")
        self.draw_pile(surf, DISCARD_POS, len(b.discard), "discard")
        if b.exhausted:
            ui.draw_text(surf, f"знищено: {len(b.exhausted)}", (DISCARD_POS[0], DISCARD_POS[1] - 58), 14,
                         theme.CHALK_DIM, True, "center")
        self.draw_widgets(surf)
        # карти, що летять
        for v in self.flying:
            if v.visible and v.tw > 12:
                art.draw_card(surf, v.card, (v.x, v.y), v.tw, v.ta, alpha=v.alpha)
        # рука
        target = self.hover_enemy if (self.dragging or self.selected) else None
        top = [x for x in (self.hover_card, self.selected, self.dragging) if x]
        for c in b.hand:
            v = self.views.get(c.uid)
            if v and v.visible and v not in top:
                self.draw_hand_card(surf, v, None)
        for v in top:
            if v.visible and v.card in b.hand:
                self.draw_hand_card(surf, v, target)
        # стрілка прицілу
        active = self.dragging or self.selected
        if active and self._needs_target(active.card) and (self.selected or self.mouse[1] < PLAY_LINE + 40):
            self.draw_arrow(surf, (active.x, active.y - active.tw * 0.7), self.mouse, bool(self.hover_enemy))
        elif active and not self._needs_target(active.card) and self.mouse[1] < PLAY_LINE and self.dragging:
            ui.draw_text(surf, "Відпусти, щоб зіграти", (640, PLAY_LINE - 30), 22, theme.CHALK, True, "center", True)
        self.fx.draw(surf)
        self.topbar.draw(surf)
        if self.banner:
            self.draw_banner(surf)
        self.draw_tooltip(surf)

    def draw_hand_card(self, surf, v, target):
        b = self.battle
        c = v.card
        playable = b.can_play(c)[0] and not self.busy
        desc = c.description(b, target)
        glow = None
        if v is self.selected or v is self.dragging:
            glow = theme.ACCENT
        elif playable and v is self.hover_card:
            glow = (255, 240, 180)
        art.draw_card(surf, c, (v.x, v.y), v.w, v.angle, desc, playable, glow, v.alpha)

    def draw_combatant_info(self, surf, who, x, y, w, shown_hp, color, label):
        rect = pygame.Rect(0, 0, w, 20)
        rect.midtop = (x, y)
        ui.bar(surf, rect, shown_hp, who.max_hp, color, size=15)
        if who.block > 0:
            bx = rect.x - 6
            icons.draw(surf, "shield", (bx, rect.centery), 36)
            ui.draw_text(surf, str(who.block), (bx, rect.centery + 1), 16, theme.WHITE, True, "center", True)
            pygame.draw.rect(surf, theme.EXCUSE, rect.inflate(4, 4), 3, border_radius=12)
        is_player = who is self.battle.player
        max_w = w + 70
        sy = rect.bottom + 5
        chips = []
        for sid, val in who.statuses.items():
            st = STATUSES[sid]
            label = f"{st['name']} {val}"
            cw = 30 + assets.text_size(label, 14, True)[0]
            chips.append((sid, val, label, cw))
        rows, row, row_w = [], [], 0
        for c in chips:
            if row and row_w + c[3] > max_w:
                rows.append((row, row_w))
                row, row_w = [], 0
            row.append(c)
            row_w += c[3] + 4
        if row:
            rows.append((row, row_w))
        for row, row_w in rows:
            cx = x - (row_w - 4) // 2
            for sid, val, label, cw in row:
                st = STATUSES[sid]
                good = (st["kind"] == "buff") == is_player
                r = pygame.Rect(cx, sy, cw, 24)
                pygame.draw.rect(surf, (226, 244, 226) if good else (252, 222, 218), r, border_radius=12)
                pygame.draw.rect(surf, theme.GOOD if good else theme.BAD, r, 2, border_radius=12)
                icons.draw(surf, st["icon"], (r.x + 14, r.centery), 20)
                ui.draw_text(surf, label, (r.x + 26, r.centery), 14, theme.INK, True, "midleft")
                self.status_rects.append((r, describe(sid, val)))
                cx += cw + 4
            sy += 28
        return sy

    @staticmethod
    def special_note(e):
        p = e.phase_data
        if p.get("turn_limit"):
            left = p["turn_limit"] - e.turn
            return f"Регламент: {left} ход." if left > 0 else "Регламент вичерпано!"
        every = p.get("every")
        if every:
            k = every["n"] - e.turn % every["n"]
            label = every.get("label", "Білет")
            return f"{label} – зараз!" if e.turn % every["n"] == 0 else f"{label} через {k} ход."
        return None

    def draw_intent(self, surf, e, pos):
        move = e.intent
        if not move or self.busy and not e.alive:
            return
        kind = intent_kind(move)
        icon, color = INTENT_ICONS.get(kind, ("question", theme.INK))
        bob = math.sin(self.time * 3 + e.uid) * 3
        x, y = pos[0], pos[1] + bob
        pygame.draw.circle(surf, theme.PAPER_LIGHT, (x, y), 22)
        pygame.draw.circle(surf, color, (x, y), 22, 3)
        icons.draw(surf, icon, (x, y), 32)
        stress = [eff for eff in move["effects"] if eff["type"] == "stress"]
        if stress:
            eff = stress[0]
            v, mods = self.battle.stress_breakdown(eff["value"], e)
            n = eff.get("times", 1)
            s = f"{v}×{n}" if n > 1 else str(v)
            col = theme.WHITE if v == eff["value"] else ((255, 140, 130) if v > eff["value"] else (150, 240, 150))
            ui.draw_text(surf, s, (x + 24, y + 2), 28, col, True, "midleft", True)
            if mods:
                ui.draw_text(surf, f"база {eff['value']}: " + ", ".join(f"{a} {b}" for a, b in mods),
                             (x, y + 25), 14, col, True, "midtop", True)
        r = pygame.Rect(x - 24, y - 24, 48, 48)
        if r.collidepoint(self.mouse):
            self.status_rects.append((r, self.intent_tooltip(e)))

    def draw_energy(self, surf):
        b = self.battle
        c = (95, 545)
        glow = 0.5 + 0.5 * math.sin(self.time * 3)
        if b.energy > 0 and b.phase == "player":
            pygame.draw.circle(surf, (255, 230, 120), c, int(50 + glow * 4))
        pygame.draw.circle(surf, theme.ENERGY if b.energy > 0 else (150, 140, 120), c, 46)
        pygame.draw.circle(surf, theme.INK, c, 46, 4)
        ui.draw_text(surf, f"{b.energy}/{b.max_energy}", c, 32, theme.WHITE, True, "center", True)

    def draw_pile(self, surf, pos, count, icon):
        x, y = pos
        for i in range(min(3, max(1, count))):
            r = pygame.Rect(0, 0, 54, 72)
            r.center = (x - i * 3, y - i * 3)
            pygame.draw.rect(surf, (200, 90, 70) if icon == "deck" else (130, 120, 115), r, border_radius=6)
            pygame.draw.rect(surf, theme.INK, r, 3, border_radius=6)
        pygame.draw.circle(surf, theme.INK, (x + 24, y + 28), 16)
        ui.draw_text(surf, str(count), (x + 24, y + 28), 18, theme.WHITE, True, "center")
        icons.draw(surf, icon, (x - 6, y - 6), 30, theme.PAPER_LIGHT)

    def draw_arrow(self, surf, start, end, locked):
        sx, sy = start
        ex, ey = end
        cx, cy = (sx + ex) / 2, min(sy, ey) - 120
        color = theme.ACCENT if locked else theme.CHALK
        pts = []
        n = 18
        for i in range(n + 1):
            t = i / n
            x = (1 - t) ** 2 * sx + 2 * (1 - t) * t * cx + t ** 2 * ex
            y = (1 - t) ** 2 * sy + 2 * (1 - t) * t * cy + t ** 2 * ey
            pts.append((x, y))
        for i, p in enumerate(pts[:-1]):
            pygame.draw.circle(surf, theme.INK, p, 7 + i * 0.25)
            pygame.draw.circle(surf, color, p, 5 + i * 0.25)
        dx, dy = pts[-1][0] - pts[-3][0], pts[-1][1] - pts[-3][1]
        ang = math.atan2(dy, dx)
        tip = (ex, ey)
        left = (ex - math.cos(ang - 0.5) * 26, ey - math.sin(ang - 0.5) * 26)
        right = (ex - math.cos(ang + 0.5) * 26, ey - math.sin(ang + 0.5) * 26)
        pygame.draw.polygon(surf, color, [tip, left, right])
        pygame.draw.polygon(surf, theme.INK, [tip, left, right], 3)

    def draw_banner(self, surf):
        text, sub, t, total = self.banner
        k = t / total
        alpha = min(1.0, (1 - k) * 6, k * 4)
        band = pygame.Surface((theme.WIDTH, 120), pygame.SRCALPHA)
        band.fill((20, 22, 30, int(170 * alpha)))
        surf.blit(band, (0, 250))
        scale = ease_out_back(min(1.0, (1 - k) * 4))
        img = assets.text_outlined(text, int(54 * max(0.3, scale)), theme.CHALK, True, theme.INK, 3)
        img.set_alpha(int(255 * alpha))
        surf.blit(img, img.get_rect(center=(theme.WIDTH // 2, 300 if sub else 310)))
        if sub:
            st = assets.text(sub, 24, theme.CHALK_DIM, True)
            st.set_alpha(int(255 * alpha))
            surf.blit(st, st.get_rect(center=(theme.WIDTH // 2, 345)))
