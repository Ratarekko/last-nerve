"""Генерує docs/content.md з data/*.json.

Запуск: python tools/content_doc.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.theme import CARD_TYPE_NAMES, RARITY_NAMES  # noqa: E402
from game.combat.cards import Card  # noqa: E402
from game.combat.statuses import STATUSES, status_desc  # noqa: E402
from game.content import Content  # noqa: E402

TIERS = {"normal": "Звичайний", "elite": "Елітний", "boss": "Бос", "minion": "Помічник"}


def move_text(content, m):
    parts = []
    for e in m["effects"]:
        t = e["type"]
        v = e.get("value", 0)
        if t == "stress":
            parts.append(f"стрес {v}" + (f"×{e['times']}" if e.get("times", 1) > 1 else ""))
        elif t == "block":
            parts.append(f"захист {v}")
        elif t == "block_ally":
            parts.append(f"захист усім {v}")
        elif t == "heal_ally":
            parts.append(f"лікує союзника на {v}")
        elif t == "apply_status":
            who = "собі" if e.get("target") == "self" else "гравцю"
            parts.append(f"{STATUSES[e['status']]['name']} {v} {who}")
        elif t == "add_card":
            parts.append(f"додає «{content.cards[e['card']]['name']}»" + (f" ×{e['count']}" if e.get("count", 1) > 1 else ""))
        elif t == "summon":
            parts.append(f"кличе «{content.enemies[e['enemy']]['name']}» ×{e.get('count', 1)}")
    return f"**{m['name']}**: " + ", ".join(parts)


def main():
    c = Content()
    out = ["# Довідник контенту гри «На нервах»", "",
           "_Файл згенеровано автоматично скриптом `tools/content_doc.py` з `data/*.json`._", ""]

    out += [f"## Карти ({len(c.cards)})", ""]
    groups = [("Спільні", None)] + [(ch["name"], cid) for cid, ch in c.characters.items()]
    for title, char in groups:
        cards = [x for x in c.cards.values() if x.get("character") == char and x["type"] != "curse"]
        out += [f"### {title}", "", "| Карта | Тип | Рідкість | Вартість | Ефект | Покращення |", "| --- | --- | --- | --- | --- | --- |"]
        order = ["starter", "common", "uncommon", "rare"]
        for d in sorted(cards, key=lambda x: (order.index(x["rarity"]), x["name"])):
            card, up = Card(d), Card(d, True)
            out.append(f"| {card.name} | {CARD_TYPE_NAMES[card.type]} | {RARITY_NAMES[card.rarity]} | {card.cost} | "
                       f"{card.description()} | {up.description() if card.can_upgrade else '–'}"
                       f"{' (вартість ' + str(up.cost) + ')' if up.cost != card.cost else ''} |")
        out.append("")
    out += ["### Прокляття", "", "| Карта | Ефект |", "| --- | --- |"]
    for d in c.cards.values():
        if d["type"] == "curse":
            out.append(f"| {d['name']} | {Card(d).description()} |")
    out.append("")

    out += ["## Статуси", "", "| Статус | Тип | Дія |", "| --- | --- | --- |"]
    for sid, s in STATUSES.items():
        out.append(f"| {s['name']} | {'позитивний' if s['kind'] == 'buff' else 'негативний'} | {status_desc(sid, 'N')} |")
    out.append("")

    out += [f"## Речі в рюкзаку ({len(c.relics)})", "", "| Річ | Рідкість | Ефект |", "| --- | --- | --- |"]
    for r in c.relics.values():
        out.append(f"| {r['name']} | {RARITY_NAMES.get(r['rarity'], r['rarity'])} | {r['desc']} |")
    out.append("")

    out += [f"## Вороги ({len(c.enemies)})", ""]
    for ch in ("1", "2", "3", "4"):
        out += [f"### Глава {ch}", "", "| Ворог | Тип | До здачі | Ходи |", "| --- | --- | --- | --- |"]
        for e in c.enemies.values():
            if str(e["chapter"]) != ch:
                continue
            phases = e.get("phases") or [e]
            for i, p in enumerate(phases):
                hp = p["hp"] if not isinstance(p["hp"], list) else f"{p['hp'][0]}–{p['hp'][1]}"
                name = e["name"] + (f" (фаза {i + 1}: {p['phase_name']})" if e.get("phases") else "")
                st = p.get("statuses", e.get("statuses", {}) if not e.get("phases") else {})
                extra = "; ".join(f"{STATUSES[k]['name']} {v}" for k, v in st.items())
                moves = "<br>".join(move_text(c, m) for m in p["moves"].values())
                if extra:
                    moves = f"_{extra}_<br>" + moves
                out.append(f"| {name} | {TIERS[e['tier']]} | {hp} | {moves} |")
        out.append("")

    out += [f"## Події ({len(c.events)})", ""]
    for ev in c.events.values():
        out += [f"### {ev['title']}", "", ev["text"], ""]
        for ch in ev["choices"]:
            out.append(f"- **{ch['text']}** – {ch.get('hint', '')}")
        out.append("")

    path = os.path.join(ROOT, "docs", "content.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("Згенеровано:", path)


if __name__ == "__main__":
    main()
