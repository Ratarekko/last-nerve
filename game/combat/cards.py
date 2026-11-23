import itertools

from game.combat.statuses import STATUSES

_uid = itertools.count(1)

PILE_NAMES = {"hand": "руку", "draw": "колоду добору", "discard": "відбій"}


def plural(n, one, few, many):
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


class Card:
    def __init__(self, data, upgraded=False):
        self.data = data
        self.id = data["id"]
        self.upgraded = upgraded
        self.uid = next(_uid)
        self.cost_override = None   # тимчасова вартість у бою

    def _get(self, key, default=None):
        if self.upgraded and key in self.data.get("upgraded", {}):
            return self.data["upgraded"][key]
        return self.data.get(key, default)

    @property
    def name(self):
        return self.data["name"] + ("+" if self.upgraded else "")

    @property
    def cost(self):
        if self.cost_override is not None:
            return self.cost_override
        return self._get("cost", 0)

    @property
    def base_cost(self):
        return self._get("cost", 0)

    @property
    def type(self):
        return self.data["type"]

    @property
    def rarity(self):
        return self.data["rarity"]

    @property
    def effects(self):
        return self._get("effects", [])

    @property
    def target(self):
        return self._get("target", "none")

    @property
    def exhaust(self):
        return self._get("exhaust", False)

    @property
    def unplayable(self):
        return self._get("unplayable", False)

    @property
    def tags(self):
        return self.data.get("tags", [])

    @property
    def icon(self):
        return self.data.get("icon", "book")

    @property
    def on_draw(self):
        return self._get("on_draw", [])

    @property
    def end_turn_in_hand(self):
        return self._get("end_turn_in_hand", [])

    @property
    def can_upgrade(self):
        return not self.upgraded and "upgraded" in self.data

    def upgraded_copy(self):
        return Card(self.data, True)

    def to_dict(self):
        return {"id": self.id, "up": self.upgraded}

    def __repr__(self):
        return f"<Card {self.name}>"

    def description(self, battle=None, target=None):
        if self._get("desc"):
            return self._get("desc")
        parts = []
        spend = [e for e in self.effects if e["type"] == "spend_money"]
        for e in spend:
            parts.append(f"Коштує {e['value']} ₴.")
        for e in self.effects:
            if e["type"] != "spend_money":
                parts.append(describe_effect(e, battle, target))
        if self.on_draw:
            parts.append("Коли береш: " + " ".join(describe_effect(e) for e in self.on_draw))
        if self.end_turn_in_hand:
            parts.append("Кінець ходу в руці: " + " ".join(describe_effect(e) for e in self.end_turn_in_hand))
        if self.unplayable:
            parts.append("Не можна зіграти.")
        if self.exhaust:
            parts.append("Знищується.")
        return " ".join(p for p in parts if p)


def describe_effect(e, battle=None, target=None):
    t = e["type"]
    v = e.get("value", 0)
    if t == "progress":
        if battle is not None:
            tgt = target if e.get("target", "enemy") == "enemy" else None
            v = battle.preview_progress(e, tgt)
        times = e.get("times", 1)
        s = f"{v} прогресу"
        if times > 1:
            s = f"{v} прогресу ×{times}"
        if e.get("target") == "all":
            s += " усім завданням"
        elif e.get("target") == "random":
            s += " випадковим завданням"
        if e.get("plus_money_div") and battle is None:
            s += f" (+1 за кожні {e['plus_money_div']} ₴)"
        return s + "."
    if t == "excuse":
        if battle is not None:
            v = battle.preview_excuse(e)
        s = f"{v} відмазки"
        if e.get("plus_money_div") and battle is None:
            s += f" (+1 за кожні {e['plus_money_div']} ₴)"
        return s + "."
    if t == "draw":
        return f"Візьми {v} {plural(v, 'карту', 'карти', 'карт')}."
    if t == "energy":
        return f"+{v} енергії."
    if t == "apply_status":
        st = STATUSES[e["status"]]["name"]
        who = e.get("target", "self")
        if who == "self":
            return f"Отримай {v} {st}."
        if who == "all":
            return f"Усім завданням: {st} {v}."
        return f"Завданню: {st} {v}."
    if t == "self_damage":
        return f"Втрачаєш {v} нервів."
    if t == "heal":
        return f"Відновлюєш {v} нервів."
    if t == "remove_status":
        return f"Знімає {STATUSES[e['status']]['name']}."
    if t == "add_card":
        from game import content
        name = content.get().cards[e["card"]]["name"]
        n = e.get("count", 1)
        cnt = f" ×{n}" if n > 1 else ""
        return f"Додає «{name}»{cnt} у {PILE_NAMES[e.get('pile', 'discard')]}."
    if t == "gain_money":
        return f"+{v} ₴."
    if t == "spend_money":
        return f"Коштує {v} ₴."
    if t == "lose_energy":
        return f"−{v} енергії."
    if t == "next_turn":
        return "Наступного ходу: " + " ".join(describe_effect(x) for x in e["effects"]).lower()
    if t == "exhaust_curses":
        return "Знищує всі прокляття в руці."
    if t == "double_excuse":
        return "Подвоює відмазку."
    return ""
