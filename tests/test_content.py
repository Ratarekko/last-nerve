import pytest

from engine.icons import ICONS
from game.combat.statuses import STATUSES

CARD_EFFECTS = {"progress", "excuse", "double_excuse", "draw", "energy", "lose_energy", "apply_status",
                "remove_status", "self_damage", "heal", "add_card", "gain_money", "spend_money", "next_turn",
                "exhaust_curses"}
ENEMY_EFFECTS = {"stress", "block", "block_ally", "heal_ally", "apply_status", "add_card", "summon"}
EVENT_OPS = {"nerves", "max_nerves", "money", "add_card", "upgrade_random", "relic_random", "gamble",
             "remove_card", "upgrade_card", "card_reward", "relic", "remove_curses"}


def _check_card_effects(content, effects, where):
    for e in effects:
        assert e["type"] in CARD_EFFECTS, f"{where}: невідомий ефект {e['type']}"
        if e["type"] in ("apply_status", "remove_status"):
            assert e["status"] in STATUSES, where
        if e["type"] == "add_card":
            assert e["card"] in content.cards, where
        if e["type"] == "next_turn":
            _check_card_effects(content, e["effects"], where)


def test_cards(content):
    assert len(content.cards) >= 30
    for cid, c in content.cards.items():
        assert c["type"] in ("study", "defense", "skill", "curse"), cid
        assert c["rarity"] in ("starter", "common", "uncommon", "rare", "special"), cid
        assert c["icon"] in ICONS, f"{cid}: немає іконки {c['icon']}"
        _check_card_effects(content, c["effects"], cid)
        for key in ("on_draw", "end_turn_in_hand"):
            _check_card_effects(content, c.get(key, []), cid)
        if "upgraded" in c:
            up = c["upgraded"]
            assert up, cid
            _check_card_effects(content, up.get("effects", []), cid)
            assert up != {"effects": c["effects"]}, f"{cid}: покращення нічого не змінює"
        if c.get("target") == "enemy":
            assert c["type"] != "curse"
        if c.get("character"):
            assert c["character"] in content.characters


def test_every_card_has_description(content):
    from game.combat.cards import Card
    for c in content.cards.values():
        for up in (False, True):
            assert Card(c, up).description().strip(), c["id"]


def test_enemies(content):
    assert len([e for e in content.enemies.values() if e["tier"] != "minion"]) >= 15
    for eid, e in content.enemies.items():
        assert e["tier"] in ("normal", "elite", "boss", "minion"), eid
        phases = e.get("phases") or [e]
        for p in phases:
            assert "hp" in p, eid
            moves = p["moves"]
            for mid, m in moves.items():
                assert m["name"], eid
                for eff in m["effects"]:
                    assert eff["type"] in ENEMY_EFFECTS, f"{eid}.{mid}"
                    if eff["type"] == "apply_status":
                        assert eff["status"] in STATUSES
                    if eff["type"] == "add_card":
                        assert eff["card"] in content.cards
                    if eff["type"] == "summon":
                        assert eff["enemy"] in content.enemies
            pat = p.get("pattern", {"type": "cycle", "order": list(moves)})
            ids = pat["order"] if pat["type"] == "cycle" else list(pat["weights"])
            ids += p.get("opening", []) + e.get("every", {}).get("moves", [])
            if p.get("limit_move"):
                ids.append(p["limit_move"])
            for mid in ids:
                assert mid in moves, f"{eid}: хід {mid} не описаний"
            for sid in p.get("statuses", {}):
                assert sid in STATUSES


def test_four_chapters_four_courses(content):
    from game.run.state import CHAPTERS
    assert CHAPTERS == 4
    assert sorted(content.story["chapters"]) == ["1", "2", "3", "4"]
    assert sorted(content.encounters) == ["1", "2", "3", "4"]
    assert content.encounters["2"]["boss"] == ["online_exam"]
    for ch in range(1, CHAPTERS + 1):
        assert any(e["chapter"] == ch and e["tier"] == "normal" for e in content.enemies.values())
        assert sum(ch in e.get("chapters", [1, 2, 3, 4]) for e in content.events.values()) >= 15


def test_bosses_for_every_chapter(content):
    for ch in ("1", "2", "3", "4"):
        enc = content.encounters[ch]
        for key in ("easy", "normal", "elite", "boss"):
            assert enc[key], f"глава {ch}: порожній пул {key}"
        assert content.enemies[enc["boss"][0]]["tier"] == "boss"
        for group in enc["easy"] + enc["normal"] + enc["elite"]:
            for eid in group:
                assert eid in content.enemies


def test_relics(content):
    assert len(content.relics) >= 12
    for rid, r in content.relics.items():
        assert r["icon"] in ICONS, rid
        assert r["desc"], rid
        _check_card_effects(content, r.get("battle_start", []), rid)


def test_characters(content):
    for cid, ch in content.characters.items():
        assert len(ch["deck"]) == 10
        for card in ch["deck"]:
            assert card in content.cards
        for rid in ch["relics"]:
            assert rid in content.relics


def _check_ops(content, ops, where):
    for op in ops:
        assert op["op"] in EVENT_OPS, where
        if op["op"] == "add_card" and op["card"] != "random_rare":
            assert op["card"] in content.cards, where
        if op["op"] == "relic":
            assert op["relic"] in content.relics, where
        if op["op"] == "gamble":
            assert 0 < op["chance"] < 1
            _check_ops(content, op["win"], where)
            _check_ops(content, op["lose"], where)


def test_events(content):
    assert len(content.events) >= 10
    for eid, ev in content.events.items():
        assert ev["icon"] in ICONS, eid
        assert 1 <= len(ev["choices"]) <= 3, eid
        for ch in ev["choices"]:
            _check_ops(content, ch["ops"], eid)


def test_every_event_has_a_free_choice(content):
    for e in content.events.values():
        assert any(not c.get("require") for c in e["choices"]), e["id"]


IN_PERSON_EVENTS = ("cheat_offer", "vending", "roll_call", "dean_corridor", "cafe_skip",
                    "schedule_change", "lost_student_id", "blood_bank", "elevator")
REMOTE_EVENTS = ("zoom_sleep", "hot_mic", "moodle_down", "google_doc", "blackout", "recorded_lecture")


def test_events_follow_study_format(content):
    """Перший курс навчається очно, з другого – дистанційно."""
    for eid in IN_PERSON_EVENTS:
        assert content.events[eid]["chapters"] == [1], eid
    for eid in REMOTE_EVENTS:
        assert content.events[eid]["chapters"] == [2, 3, 4], eid
    assert "mixed_mode" not in content.events


def test_story(content):
    for ch in ("1", "2", "3", "4"):
        assert content.story["chapters"][ch]["lines"]


@pytest.mark.parametrize("seed", range(25))
def test_bot_plays_full_runs_without_errors(seed):
    from game.bot import play_run
    run, won = play_run(seed)
    assert run.chapter >= 1
