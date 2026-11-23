from game.combat.statuses import STATUSES

TIER_NAMES = {"normal": "Звичайне завдання", "elite": "Модульна (еліта)", "boss": "Бос глави",
              "minion": "Підкріплення"}


def hp_text(hp, mult=1.0):
    if isinstance(hp, list):
        lo, hi = (max(1, round(v * mult)) for v in hp)
        return f"{lo}–{hi}" if lo != hi else str(lo)
    return str(max(1, round(hp * mult)))


def effect_text(eff, content, stress=None):
    t = eff["type"]
    v = eff.get("value", 0)
    if t == "stress":
        n = eff.get("times", 1)
        shown = stress if stress is not None else v
        return f"{shown} стресу" + (f" ×{n}" if n > 1 else "")
    if t == "block":
        return f"+{v} захисту"
    if t == "block_ally":
        return f"+{v} захисту всім"
    if t == "heal_ally":
        return f"лікує союзника на {v}"
    if t == "apply_status":
        st = STATUSES[eff["status"]]["name"]
        who = eff.get("target", "player")
        if who == "player":
            return f"тобі {st} {v}"
        if who == "allies":
            return f"усім своїм {st} +{v}"
        return f"собі {st} +{v}"
    if t == "add_card":
        name = content.cards[eff["card"]]["name"]
        n = eff.get("count", 1)
        return f"«{name}»" + (f" ×{n}" if n > 1 else "") + " у колоду"
    if t == "summon":
        name = content.enemies[eff["enemy"]]["name"]
        return f"кличе «{name}» ×{eff.get('count', 1)}"
    return t


def move_text(move, content, stress_fn=None):
    parts = []
    for eff in move["effects"]:
        s = stress_fn(eff["value"]) if (stress_fn and eff["type"] == "stress") else None
        parts.append(effect_text(eff, content, s))
    return ", ".join(parts)


def pattern_text(phase):
    moves = phase["moves"]
    out = []
    if phase.get("opening"):
        out.append("Перший хід: " + ", ".join(moves[m]["name"] for m in phase["opening"]) + ".")
    pattern = phase.get("pattern", {"type": "cycle", "order": list(moves)})
    if pattern["type"] == "cycle":
        order = pattern["order"]
        if len(order) == 1:
            out.append(f"Щоходу: {moves[order[0]]['name']}.")
        else:
            out.append("По колу: " + " → ".join(moves[m]["name"] for m in order) + ".")
    else:
        w = pattern["weights"]
        total = sum(w.values())
        out.append("Випадково: " + ", ".join(f"{moves[m]['name']} ({round(100 * v / total)}%)"
                                             for m, v in w.items()) + ". Не тричі поспіль.")
    every = phase.get("every")
    if every:
        out.append(f"Кожен {every['n']}-й хід – особливий: " +
                   " / ".join(moves[m]["name"] for m in every["moves"]) +
                   (" (випадково)." if len(every["moves"]) > 1 else "."))
    if phase.get("turn_limit"):
        out.append(f"Регламент: {phase['turn_limit']} ходів, потім «{moves[phase['limit_move']]['name']}».")
    return " ".join(out)


def statuses_text(statuses):
    return [f"{STATUSES[s]['name']} {v}: " + STATUSES[s]["desc"].format(v=v) for s, v in statuses.items()]


def enemy_sections(data, content, hp_mult=1.0):
    phases = data.get("phases") or [data]
    out = []
    for i, ph in enumerate(phases):
        title = ""
        if len(phases) > 1:
            title = f"Фаза {i + 1}: {ph.get('phase_name', '')}"
        lines = [f"До здачі (здоров'я): {hp_text(ph['hp'], hp_mult)}"]
        sts = ph.get("statuses", data.get("statuses", {}) if i == 0 else {})
        lines += statuses_text(sts)
        for m in ph["moves"].values():
            lines.append(f"• {m['name']}: {move_text(m, content)}")
        lines.append(pattern_text(ph))
        out.append((title, lines))
    return out
