import itertools

_uid = itertools.count(1)


class Combatant:
    def __init__(self, hp, max_hp):
        self.hp = hp
        self.max_hp = max_hp
        self.block = 0
        self.statuses = {}
        self.fresh = set()

    def status(self, sid):
        return self.statuses.get(sid, 0)

    @property
    def alive(self):
        return self.hp > 0


class Player(Combatant):
    pass


class Enemy(Combatant):
    def __init__(self, data, rng, hp_mult=1.0):
        self.data = data
        self.id = data["id"]
        self.uid = next(_uid)
        self.phases = data.get("phases") or [data]
        self.phase = 0
        hp = self._roll_hp(self.phases[0], rng, hp_mult)
        super().__init__(hp, hp)
        self.hp_mult = hp_mult
        self.intent = None
        self.history = []
        self.turn = 0          # ходів у поточній фазі
        self.statuses = dict(self.phases[0].get("statuses", data.get("statuses", {})))

    @staticmethod
    def _roll_hp(phase, rng, mult):
        hp = phase["hp"]
        if isinstance(hp, list):
            hp = rng.randint(hp[0], hp[1])
        return max(1, int(round(hp * mult)))

    @property
    def name(self):
        return self.data["name"]

    @property
    def phase_data(self):
        return self.phases[self.phase]

    @property
    def phase_name(self):
        return self.phase_data.get("phase_name")

    @property
    def minion(self):
        return self.data.get("minion", False)

    @property
    def has_next_phase(self):
        return self.phase + 1 < len(self.phases)

    def next_phase(self, rng):
        self.phase += 1
        p = self.phase_data
        hp = self._roll_hp(p, rng, self.hp_mult)
        self.hp = self.max_hp = hp
        self.block = 0
        self.statuses = {k: v for k, v in self.statuses.items() if k == "pressure"}
        self.statuses.update(p.get("statuses", {}))
        self.history = []
        self.turn = 0

    def moves(self):
        return self.phase_data["moves"]

    def choose_intent(self, rng):
        p = self.phase_data
        moves = self.moves()
        self.turn += 1
        n = self.turn
        move_id = None
        limit = p.get("turn_limit")
        opening = p.get("opening", [])
        every = p.get("every")
        if limit and n > limit:
            move_id = p["limit_move"]
        elif n <= len(opening):
            move_id = opening[n - 1]
        elif every and n % every["n"] == 0:
            move_id = rng.choice(every["moves"])
        else:
            pattern = p.get("pattern", {"type": "cycle", "order": list(moves)})
            k = n - len(opening)
            if pattern["type"] == "cycle":
                order = pattern["order"]
                move_id = order[(k - 1) % len(order)]
            else:  # random з вагами і без трьох однакових поспіль
                weights = dict(pattern["weights"])
                if len(self.history) >= 2 and self.history[-1] == self.history[-2]:
                    weights.pop(self.history[-1], None)
                ids = list(weights)
                move_id = rng.choices(ids, [weights[i] for i in ids])[0]
        self.history.append(move_id)
        move = dict(moves[move_id])
        move["id"] = move_id
        self.intent = move
        return move


def intent_kind(move):
    types = {e["type"] for e in move["effects"]}
    if "stress" in types:
        return "attack"
    if "summon" in types:
        return "summon"
    if types & {"add_card"} or any(e["type"] == "apply_status" and e.get("target") == "player"
                                   for e in move["effects"]):
        return "debuff"
    if types & {"block", "block_ally", "heal_ally"}:
        return "defend"
    return "buff"
