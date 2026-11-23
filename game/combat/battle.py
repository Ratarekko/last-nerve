import math
import random

from game.combat.cards import Card
from game.combat.enemy import Enemy, Player
from game.combat.statuses import STATUSES

HAND_LIMIT = 10
MAX_ENEMIES = 5


class Battle:
    def __init__(self, run, enemy_ids, rng=None, content=None, hp_mult=1.0):
        from game import content as content_mod
        self.content = content or content_mod.get()
        self.run = run
        self.rng = rng or random.Random()
        self.hp_mult = hp_mult
        self.player = Player(run.nerves, run.max_nerves)
        self.enemies = [Enemy(self.content.enemies[e], self.rng, hp_mult) for e in enemy_ids]
        self.draw_pile = [Card(self.content.cards[c["id"]], c.get("up", False)) for c in run.deck]
        self.hand = []
        self.discard = []
        self.exhausted = []
        self.energy = 0
        self.max_energy = run.base_energy
        self.turn = 0
        self.phase = "start"      # player / enemy / over
        self.result = None        # win / lose
        self.events = []
        self.next_turn = []       # ефекти, відкладені на наступний хід
        self.flags = set()        # одноразові ефекти речей у цьому бою
        self.zero_cost_played = 0
        self.stats = {"cards_played": 0, "progress": 0, "stress": 0}

    def emit(self, kind, **kw):
        kw["type"] = kind
        self.events.append(kw)

    def relics(self):
        return [self.content.relics[r] for r in self.run.relics]

    def relic_sum(self, key):
        return sum(r.get(key, 0) for r in self.relics())

    def has_relic_flag(self, flag):
        return any(flag in r.get("flags", []) for r in self.relics())

    @property
    def alive_enemies(self):
        return [e for e in self.enemies if e.alive]

    def start(self):
        self.rng.shuffle(self.draw_pile)
        for e in self.enemies:
            e.choose_intent(self.rng)
        for r in self.relics():
            for eff in r.get("battle_start", []):
                self.resolve(eff, None, None)
                self.emit("relic", relic=r["id"])
        self.start_player_turn()

    def start_player_turn(self):
        self.turn += 1
        self.phase = "player"
        self.player.block = 0
        self.zero_cost_played = 0
        self.energy = self.max_energy
        draw = 5 + self.relic_sum("draw_bonus")
        if self.turn == 1:
            self.energy += self.relic_sum("first_turn_energy")
            draw += self.relic_sum("first_turn_draw")
        for c in self.draw_pile + self.discard + self.hand:
            c.cost_override = None
        pending, self.next_turn = self.next_turn, []
        for eff in pending:
            self.resolve(eff, None, None)
        self.emit("turn_start", turn=self.turn)
        self.draw(draw)

    def draw(self, n):
        for _ in range(n):
            if len(self.hand) >= HAND_LIMIT:
                self.emit("hand_full")
                return
            if not self.draw_pile:
                if not self.discard:
                    return
                self.draw_pile, self.discard = self.discard, []
                self.rng.shuffle(self.draw_pile)
                self.emit("shuffle")
            card = self.draw_pile.pop()
            self.hand.append(card)
            self.emit("draw", card=card)
            for eff in card.on_draw:
                self.resolve(eff, card, None)

    def add_card(self, card_id, pile, count=1):
        data = self.content.cards[card_id]
        up = card_id in getattr(self.run, "upgraded_ids", ()) and "upgraded" in data
        for _ in range(count):
            card = Card(data, up)
            if pile == "hand" and len(self.hand) < HAND_LIMIT:
                self.hand.append(card)
            elif pile == "draw":
                self.draw_pile.insert(self.rng.randint(0, len(self.draw_pile)), card)
            else:
                self.discard.append(card)
            self.emit("card_added", card=card, pile=pile)

    def cost_of(self, card):
        cost = card.cost
        if cost >= 2 and self.has_relic_flag("powerbank") and "powerbank" not in self.flags:
            cost = 1
        return cost

    def money_bonus(self, eff):
        div = eff.get("plus_money_div")
        return self.run.money // div if div else 0

    def preview_progress(self, eff, target=None):
        return self.calc_progress(eff["value"] + self.money_bonus(eff), target)

    def preview_excuse(self, eff):
        return eff["value"] + self.money_bonus(eff)

    def calc_progress(self, base, target=None):
        p = self.player
        v = base + p.status("focus") + (2 if p.status("caffeine") > 0 else 0)
        if p.status("fatigue") > 0:
            v *= 0.75
        if target is not None and target.status("exposed") > 0:
            v *= 1.5
        return max(0, int(math.floor(v)))

    def calc_stress(self, base, enemy):
        return self.stress_breakdown(base, enemy)[0]

    def stress_breakdown(self, base, enemy):
        mods = []
        v = base + enemy.status("pressure")
        if enemy.status("pressure"):
            mods.append(("Тиск", f"+{enemy.status('pressure')}"))
        if enemy.status("confused") > 0:
            v *= 0.75
            mods.append(("Розгубленість", "−25%"))
        if self.player.status("panic") > 0:
            v *= 1.5
            mods.append(("Паніка", "+50%"))
        mult = self.run.stress_mult() if hasattr(self.run, "stress_mult") else 1.0
        if mult != 1.0:
            v *= mult
            mods.append(("Легкий режим", f"−{round((1 - mult) * 100)}%"))
        red = self.relic_sum("stress_reduction")
        if red:
            mods.append(("Речі", f"−{red}"))
        v = int(math.floor(v)) - red
        return max(0, v), mods

    def apply_status(self, target, sid, amount, from_enemy=False):
        if target is self.player and sid == "panic" and self.has_relic_flag("headphones") \
                and "headphones" not in self.flags:
            self.flags.add("headphones")
            self.emit("relic", relic="headphones")
            return
        target.statuses[sid] = target.statuses.get(sid, 0) + amount
        if target.statuses[sid] <= 0:
            del target.statuses[sid]
        if from_enemy and STATUSES[sid]["decay"]:
            target.fresh.add(sid)
        self.emit("status", target=target, status=sid, amount=amount)

    def decay_statuses(self, who):
        expired = []
        for sid in list(who.statuses):
            if not STATUSES[sid]["decay"]:
                continue
            if sid in who.fresh:
                who.fresh.discard(sid)
                continue
            who.statuses[sid] -= 1
            if who.statuses[sid] <= 0:
                del who.statuses[sid]
                expired.append(sid)
        if who is self.player and "caffeine" in expired:
            self.apply_status(self.player, "fatigue", 1, from_enemy=True)

    def deal_progress(self, enemy, amount):
        if not enemy.alive or amount <= 0:
            return
        absorbed = min(enemy.block, amount)
        enemy.block -= absorbed
        rest = amount - absorbed
        enemy.hp -= rest
        self.stats["progress"] += rest
        self.emit("progress", target=enemy, amount=rest, blocked=absorbed)
        if enemy.hp <= 0:
            if enemy.has_next_phase:
                enemy.next_phase(self.rng)
                enemy.choose_intent(self.rng)
                self.emit("phase", target=enemy, name=enemy.phase_name)
            else:
                enemy.hp = 0
                enemy.block = 0
                self.emit("enemy_dead", target=enemy)
                if not any(e.alive and not e.minion for e in self.enemies):
                    for m in self.alive_enemies:
                        m.hp = 0
                        self.emit("enemy_dead", target=m, fled=True)
        self.check_end()

    def deal_stress(self, enemy, base):
        amount = self.calc_stress(base, enemy)
        absorbed = min(self.player.block, amount)
        self.player.block -= absorbed
        rest = amount - absorbed
        self.lose_nerves(rest)
        self.emit("stress", source=enemy, amount=rest, blocked=absorbed)

    def lose_nerves(self, amount):
        if amount <= 0:
            return
        self.player.hp -= amount
        self.stats["stress"] += amount
        self.check_end()

    def gain_block(self, who, amount):
        who.block += amount
        self.emit("block", target=who, amount=amount)

    def can_play(self, card):
        if self.phase != "player":
            return False, "Зараз не твій хід"
        if card.unplayable:
            return False, "Цю карту не можна зіграти"
        if self.cost_of(card) > self.energy:
            return False, "Не вистачає енергії"
        for e in card.effects:
            if e["type"] == "spend_money" and self.run.money < e["value"]:
                return False, "Не вистачає стипендії"
        return True, ""

    def needs_target(self, card):
        return card.target == "enemy" and len(self.alive_enemies) > 0

    def play(self, card, target=None):
        if not self.can_play(card)[0]:
            return False
        if self.needs_target(card) and (target is None or not target.alive):
            target = self.alive_enemies[0]
        cost = self.cost_of(card)
        if cost != card.cost:
            self.flags.add("powerbank")
            self.emit("relic", relic="powerbank")
        self.energy -= cost
        self.hand.remove(card)
        self.stats["cards_played"] += 1
        self.emit("card_played", card=card, target=target)

        times = 1
        if self.player.status("inspiration") > 0:
            self.apply_status(self.player, "inspiration", -1)
            times = 2
        for _ in range(times):
            if target is not None and not target.alive:
                target = self.rng.choice(self.alive_enemies) if self.alive_enemies else None
            for eff in card.effects:
                if self.phase == "over":
                    break
                self.resolve(eff, card, target)

        # реакції ворогів і речей
        for e in self.alive_enemies:
            if card.type == "skill" and e.status("pedant"):
                self.emit("trigger", target=e, status="pedant")
                self.lose_nerves(e.status("pedant"))
                self.emit("stress", source=e, amount=e.status("pedant"), blocked=0)
            if "cheat" in card.tags and e.status("antiplagiat"):
                self.emit("trigger", target=e, status="antiplagiat")
                self.apply_status(self.player, "panic", 2, from_enemy=True)
                self.lose_nerves(e.status("antiplagiat"))
                self.emit("stress", source=e, amount=e.status("antiplagiat"), blocked=0)
        if cost == 0 and card.base_cost == 0:
            self.zero_cost_played += 1
            if self.zero_cost_played == 1 and self.has_relic_flag("mech_keyboard"):
                self.emit("relic", relic="mech_keyboard")
                self.draw(1)

        if card.exhaust or card.type == "curse":
            self.exhausted.append(card)
            self.emit("exhaust", card=card)
        else:
            self.discard.append(card)
        self.check_end()
        return True

    def resolve(self, eff, card, target):
        t = eff["type"]
        v = eff.get("value", 0)
        if t == "progress":
            for _ in range(eff.get("times", 1)):
                mode = eff.get("target", "enemy")
                if mode == "all":
                    targets = list(self.alive_enemies)
                elif mode == "random" or target is None or not target.alive:
                    targets = [self.rng.choice(self.alive_enemies)] if self.alive_enemies else []
                else:
                    targets = [target]
                for tg in targets:
                    self.deal_progress(tg, self.calc_progress(v + self.money_bonus(eff), tg))
        elif t == "excuse":
            self.gain_block(self.player, v + self.money_bonus(eff))
        elif t == "double_excuse":
            self.gain_block(self.player, self.player.block)
        elif t == "draw":
            self.draw(v)
        elif t == "energy":
            self.energy += v
            self.emit("energy", amount=v)
        elif t == "lose_energy":
            self.energy = max(0, self.energy - v)
            self.emit("energy", amount=-v)
        elif t == "apply_status":
            who = eff.get("target", "self")
            if who == "self":
                self.apply_status(self.player, eff["status"], v)
            elif who == "all":
                for e in self.alive_enemies:
                    self.apply_status(e, eff["status"], v)
            else:
                tg = target if target is not None and target.alive else \
                    (self.rng.choice(self.alive_enemies) if self.alive_enemies else None)
                if tg:
                    self.apply_status(tg, eff["status"], v)
        elif t == "remove_status":
            if self.player.statuses.pop(eff["status"], None):
                self.emit("status", target=self.player, status=eff["status"], amount=0)
        elif t == "self_damage":
            self.lose_nerves(v)
            self.emit("self_damage", amount=v)
        elif t == "heal":
            before = self.player.hp
            self.player.hp = min(self.player.max_hp, self.player.hp + v)
            self.emit("heal", amount=self.player.hp - before)
        elif t == "add_card":
            self.add_card(eff["card"], eff.get("pile", "discard"), eff.get("count", 1))
        elif t == "gain_money":
            self.run.gain_money(v)
            self.emit("money", amount=v)
        elif t == "spend_money":
            self.run.money -= v
            self.emit("money", amount=-v)
        elif t == "next_turn":
            self.next_turn.extend(eff["effects"])
        elif t == "exhaust_curses":
            for c in [c for c in self.hand if c.type == "curse"]:
                self.hand.remove(c)
                self.exhausted.append(c)
                self.emit("exhaust", card=c)

    def end_turn(self):
        if self.phase != "player":
            return []
        for card in list(self.hand):
            for eff in card.end_turn_in_hand:
                self.resolve(eff, card, None)
        self.discard.extend(self.hand)
        self.hand = []
        self.emit("discard_hand")
        self.decay_statuses(self.player)
        if self.phase == "over":
            return []
        self.phase = "enemy"
        for e in self.alive_enemies:
            e.block = 0
        return list(self.alive_enemies)

    def enemy_act(self, enemy):
        if self.phase != "enemy" or not enemy.alive or enemy.intent is None:
            return
        move = enemy.intent
        self.emit("enemy_move", source=enemy, move=move)
        for eff in move["effects"]:
            if self.phase == "over":
                return
            t = eff["type"]
            v = eff.get("value", 0)
            if t == "stress":
                for _ in range(eff.get("times", 1)):
                    if self.phase == "over":
                        return
                    self.deal_stress(enemy, v)
            elif t == "block":
                self.gain_block(enemy, v)
            elif t == "block_ally":
                for e in self.alive_enemies:
                    self.gain_block(e, v)
            elif t == "heal_ally":
                allies = [e for e in self.alive_enemies if e is not enemy] or [enemy]
                tg = max(allies, key=lambda e: e.max_hp - e.hp)
                before = tg.hp
                tg.hp = min(tg.max_hp, tg.hp + v)
                self.emit("enemy_heal", target=tg, amount=tg.hp - before)
            elif t == "apply_status":
                who = eff.get("target", "player")
                if who == "player":
                    self.apply_status(self.player, eff["status"], v, from_enemy=True)
                elif who == "allies":
                    for e in self.alive_enemies:
                        self.apply_status(e, eff["status"], v)
                else:
                    self.apply_status(enemy, eff["status"], v)
            elif t == "add_card":
                self.add_card(eff["card"], eff.get("pile", "discard"), eff.get("count", 1))
            elif t == "summon":
                for _ in range(eff.get("count", 1)):
                    if len(self.alive_enemies) >= MAX_ENEMIES:
                        break
                    new = Enemy(self.content.enemies[eff["enemy"]], self.rng, self.hp_mult)
                    new.choose_intent(self.rng)
                    self.enemies.append(new)
                    self.emit("summon", target=new, source=enemy)

    def finish_enemy_turn(self):
        if self.phase != "enemy":
            return
        self.enemies = [e for e in self.enemies if e.alive]
        for e in self.enemies:
            self.decay_statuses(e)
            if e.status("approaching"):
                self.apply_status(e, "pressure", e.status("approaching"))
            e.choose_intent(self.rng)
        self.start_player_turn()

    def end_turn_full(self):
        for e in self.end_turn():
            self.enemy_act(e)
        self.finish_enemy_turn()

    def check_end(self):
        if self.phase == "over":
            return
        if self.player.hp <= 0:
            self.player.hp = 0
            self.phase = "over"
            self.result = "lose"
            self.emit("defeat")
        elif not any(e.alive and not e.minion for e in self.enemies):
            self.phase = "over"
            self.result = "win"
            self.emit("victory")
