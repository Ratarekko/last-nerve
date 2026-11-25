import random
import time

from game import content as content_mod
from game.combat.cards import Card
from game.map import generator

CHAPTERS = 4


def _rng_to_json(rng):
    v, state, g = rng.getstate()
    return [v, list(state), g]


def _rng_from_json(data):
    rng = random.Random()
    rng.setstate((data[0], tuple(data[1]), data[2]))
    return rng


class RunState:
    def __init__(self, character="programmer", seed=None, content=None, easy=False):
        self.content = content or content_mod.get()
        ch = self.content.characters[character]
        bal = self.content.balance
        self.character = character
        self.easy = easy          # легкий режим для демонстрації
        self.seed = seed if seed is not None else random.randrange(10 ** 9)
        self.rng = random.Random(self.seed)
        self.max_nerves = ch.get("nerves", bal["start_nerves"])
        self.nerves = self.max_nerves
        self.money = ch.get("money", bal["start_money"])
        self.base_energy = bal["energy"]
        self.deck = [{"id": cid, "up": False} for cid in ch["deck"]]
        self.relics = list(ch["relics"])
        self.chapter = 1
        self.map = generator.generate(self.seed, 1)
        self.position = None
        self.visited = []
        self.history = {}
        self.removals = 0
        self.tutor_uses = 0
        self.upgraded_ids = []
        self.shop = None          # асортимент буфету; оновлюється після кожного бою
        self.battles_in_chapter = 0
        self.seen_events = []
        self.stats = {"battles": 0, "elites": 0, "bosses": 0, "cards_played": 0, "progress": 0,
                      "stress": 0, "money_earned": 0, "floors": 0, "time": 0.0}
        self.started = time.time()
        self.result = None

    @property
    def deck_cards(self):
        return [Card(self.content.cards[c["id"]], c["up"]) for c in self.deck]

    def relic(self, rid):
        return self.content.relics[rid]

    def relic_sum(self, key):
        return sum(self.relic(r).get(key, 0) for r in self.relics)

    def heal(self, amount):
        before = self.nerves
        self.nerves = min(self.max_nerves, self.nerves + max(0, int(amount)))
        return self.nerves - before

    def damage(self, amount):
        self.nerves = max(0, self.nerves - amount)

    def gain_money(self, amount):
        self.money += amount
        if amount > 0:
            self.stats["money_earned"] += amount

    def add_card(self, cid, upgraded=False):
        up = (upgraded or cid in self.upgraded_ids) and "upgraded" in self.content.cards[cid]
        self.deck.append({"id": cid, "up": up})

    def remove_card(self, index):
        return self.deck.pop(index)

    def upgrade_card(self, index):
        cid = self.deck[index]["id"]
        if self.deck[index]["up"] or "upgraded" not in self.content.cards[cid]:
            return 0
        if cid not in self.upgraded_ids:
            self.upgraded_ids.append(cid)
        n = 0
        for c in self.deck:
            if c["id"] == cid and not c["up"]:
                c["up"] = True
                n += 1
        return n

    def copies(self, cid):
        return sum(1 for c in self.deck if c["id"] == cid)

    def upgradable_indices(self):
        return [i for i, c in enumerate(self.deck)
                if not c["up"] and "upgraded" in self.content.cards[c["id"]]]

    def add_relic(self, rid):
        if rid in self.relics:
            return
        self.relics.append(rid)
        r = self.relic(rid)
        if r.get("pickup_max_nerves"):
            self.max_nerves += r["pickup_max_nerves"]
            self.nerves += r["pickup_max_nerves"]
        if r.get("pickup_money"):
            self.gain_money(r["pickup_money"])

    def nodes(self):
        return generator.all_nodes(self.map)

    def available_nodes(self):
        if self.easy:
            return [nid for nid in self.nodes() if nid not in self.visited]
        return generator.available(self.map, self.position)

    def chapter_map(self, chapter):
        if chapter == self.chapter:
            return self.map, list(self.visited)
        if str(chapter) in self.history:
            h = self.history[str(chapter)]
            return h["map"], list(h["visited"])
        return generator.generate(self.seed, chapter), []

    def move_to(self, node_id):
        self.position = node_id
        self.visited.append(node_id)
        self.stats["floors"] += 1
        return self.nodes()[node_id]

    def next_chapter(self):
        self.history[str(self.chapter)] = {"map": self.map, "visited": list(self.visited)}
        self.chapter += 1
        self.map = generator.generate(self.seed, self.chapter)
        self.position = None
        self.visited = []
        self.battles_in_chapter = 0
        self.nerves = self.max_nerves
        self.shop = None

    def pick_encounter(self, kind):
        enc = self.content.encounters[str(self.chapter)]
        if kind == "boss":
            return list(enc["boss"])
        if kind == "elite":
            return list(self.rng.choice(enc["elite"]))
        pool = enc["easy"] if self.battles_in_chapter < 2 else enc["normal"]
        self.battles_in_chapter += 1
        return list(self.rng.choice(pool))

    def battle_rng(self):
        return random.Random(self.rng.randrange(10 ** 9))

    def hp_mult(self):
        mult = self.content.balance.get("hp_mult", {}).get(str(self.chapter), 1.0)
        if self.easy:
            mult *= self.content.balance["easy"]["hp_mult"]
        return mult

    def stress_mult(self):
        return self.content.balance["easy"]["stress_mult"] if self.easy else 1.0

    def after_battle(self, battle, kind):
        self.nerves = max(0, battle.player.hp)
        self.stats["cards_played"] += battle.stats["cards_played"]
        self.stats["progress"] += battle.stats["progress"]
        self.stats["stress"] += battle.stats["stress"]
        if battle.result != "win":
            return None
        self.stats["battles"] += 1
        if kind == "elite":
            self.stats["elites"] += 1
        if kind == "boss":
            self.stats["bosses"] += 1
        bal = self.content.balance["rewards"][kind]
        money = self.rng.randint(bal["money"][0], bal["money"][1])
        money = int(money * (1 + self.relic_sum("money_mult")))
        money += self.relic_sum("after_battle_money")
        self.gain_money(money)
        self.shop = None   # після бою в буфеті новий асортимент
        healed = self.heal(self.relic_sum("after_battle_heal"))
        if kind == "boss":
            healed += self.heal(self.max_nerves * bal.get("heal_pct", 0.5))
        rewards = {
            "money": money,
            "healed": healed,
            "cards": self.card_choices(3, rare_only=(kind == "boss")),
            "relic": self.random_relic() if bal.get("relic") else None,
        }
        return rewards

    def _roll_rarity(self, weights):
        names = list(weights)
        return self.rng.choices(names, [weights[n] for n in names])[0]

    def card_choices(self, n=3, rare_only=False):
        weights = self.content.balance["card_rarity_weights"]
        out = []
        tries = 0
        while len(out) < n and tries < 100:
            tries += 1
            rarity = "rare" if rare_only else self._roll_rarity(weights)
            pool = [c for c in self.content.card_pool(self.character, rarity) if c not in out]
            if not pool:
                continue
            out.append(self.rng.choice(pool))
        return out

    def random_relic(self):
        pool = self.content.relic_pool(exclude=self.relics)
        return self.rng.choice(pool) if pool else None

    def random_event(self):
        evs = [e for e in self.content.events.values()
               if self.chapter in e.get("chapters", [1, 2, 3, 4]) and e["id"] not in self.seen_events]
        if not evs:
            self.seen_events = []
            evs = [e for e in self.content.events.values() if self.chapter in e.get("chapters", [1, 2, 3, 4])]
        weights = [e.get("weight", 10) for e in evs]
        ev = self.rng.choices(evs, weights)[0]
        self.seen_events.append(ev["id"])
        return ev

    def get_shop(self):
        if self.shop is None:
            self.shop = self.shop_stock()
        return self.shop

    def shop_stock(self):
        bal = self.content.balance["shop"]
        cards = []
        for rarity in ("common", "common", "uncommon", "uncommon", "rare"):
            pool = [c for c in self.content.card_pool(self.character, rarity) if c not in [x["id"] for x in cards]]
            if pool:
                cid = self.rng.choice(pool)
                price = int(bal["card"][rarity] * self.rng.uniform(0.9, 1.1))
                cards.append({"id": cid, "price": price, "sold": False})
        relics = []
        pool = self.content.relic_pool(exclude=self.relics)
        for rid in self.rng.sample(pool, min(1, len(pool))):
            lo, hi = bal["relic"]
            relics.append({"id": rid, "price": self.rng.randint(lo, hi) // 5 * 5, "sold": False})
        return {"cards": cards, "relics": relics, "removed": False, "lunch": False, "tutor": False}

    def removal_price(self):
        bal = self.content.balance["shop"]
        return bal["remove"] + bal["remove_step"] * self.removals

    def tutor_price(self):
        bal = self.content.balance["shop"]
        return bal["tutor"] + bal["tutor_step"] * self.tutor_uses

    def lunch(self):
        bal = self.content.balance["shop"]
        return bal["lunch_price"], bal["lunch_heal"]

    def rest_heal_amount(self):
        pct = self.content.balance["rest_heal"] + self.relic_sum("rest_bonus")
        return int(self.max_nerves * pct)

    def to_dict(self):
        return {
            "character": self.character, "seed": self.seed, "rng": _rng_to_json(self.rng),
            "nerves": self.nerves, "max_nerves": self.max_nerves, "money": self.money,
            "base_energy": self.base_energy, "deck": self.deck, "relics": self.relics,
            "chapter": self.chapter, "map": self.map, "position": self.position,
            "visited": self.visited, "removals": self.removals, "tutor_uses": self.tutor_uses,
            "upgraded_ids": self.upgraded_ids, "shop": self.shop, "easy": self.easy, "history": self.history,
            "battles_in_chapter": self.battles_in_chapter, "seen_events": self.seen_events,
            "stats": self.stats, "playtime": self.playtime(),
        }

    @classmethod
    def from_dict(cls, d, content=None):
        run = cls(d["character"], d["seed"], content)
        for k in ("nerves", "max_nerves", "money", "base_energy", "deck", "relics", "chapter", "map",
                  "position", "visited", "removals", "battles_in_chapter", "seen_events", "stats"):
            setattr(run, k, d[k])
        run.tutor_uses = d.get("tutor_uses", 0)
        run.upgraded_ids = d.get("upgraded_ids", sorted({c["id"] for c in run.deck if c["up"]}))
        run.shop = d.get("shop")
        run.easy = d.get("easy", False)
        run.history = d.get("history", {})
        run.rng = _rng_from_json(d["rng"])
        run.started = time.time() - d.get("playtime", 0)
        return run

    def playtime(self):
        return time.time() - self.started
