import random

from conftest import make_run
from game.combat.battle import Battle
from game.run import events
from game.run.save import SaveManager
from game.run.state import RunState


def won_battle(run, enemies=("homework",)):
    b = Battle(run, list(enemies), random.Random(0))
    b.start()
    for e in b.enemies:
        b.deal_progress(e, 999)
    return b


def test_new_run_matches_character(content):
    run = RunState("economist", seed=1)
    ch = content.characters["economist"]
    assert run.nerves == run.max_nerves == ch["nerves"]
    assert run.money == ch["money"]
    assert len(run.deck) == 10
    assert run.relics == ["calculator"]


def test_battle_reward_money_range():
    run = make_run(relics=[])
    rewards = run.after_battle(won_battle(run), "battle")
    assert 30 <= rewards["money"] <= 40
    assert len(rewards["cards"]) == 3
    assert len(set(rewards["cards"])) == 3
    assert rewards["relic"] is None


def test_calculator_increases_money():
    run = make_run(relics=["calculator"])
    random.seed(0)
    rewards = run.after_battle(won_battle(run), "battle")
    assert rewards["money"] >= int(30 * 1.25)


def test_elite_gives_relic_and_boss_heals():
    run = make_run(relics=[])
    r = run.after_battle(won_battle(run), "elite")
    assert r["relic"] in run.content.relics
    run.nerves = 10
    r = run.after_battle(won_battle(run), "boss")
    assert run.nerves == run.max_nerves
    assert all(run.content.cards[c]["rarity"] == "rare" for c in r["cards"])


def test_lost_battle_gives_no_rewards():
    run = make_run()
    b = Battle(run, ["control"], random.Random(0))
    b.start()
    b.player.hp = 1
    b.end_turn_full()
    assert run.after_battle(b, "battle") is None
    assert run.nerves == 0


def test_card_pool_respects_character(content):
    pool = content.card_pool("programmer")
    assert "hotkey" not in pool          # стартові карти не випадають
    assert "for_loop" in pool
    assert "business_plan" not in pool   # карта економіста
    assert "procrastination" not in pool


def test_shop_and_removal_price():
    run = make_run()
    stock = run.shop_stock()
    assert len(stock["cards"]) == 5
    assert len(stock["relics"]) == 1
    assert run.removal_price() == 60
    run.removals = 2
    assert run.removal_price() == 100
    assert run.tutor_price() == 80


def test_shop_persists_until_next_battle():
    run = make_run()
    shop = run.get_shop()
    assert run.get_shop() is shop
    shop["cards"][0]["sold"] = True
    run.after_battle(won_battle(run), "battle")
    assert run.get_shop() is not shop
    assert not any(c["sold"] for c in run.get_shop()["cards"])


def test_rest_heal_with_student_id():
    run = make_run(relics=[])
    base = run.rest_heal_amount()
    run.add_relic("student_id")
    assert run.rest_heal_amount() > base


def test_gym_pass_raises_max_nerves():
    run = make_run(relics=[])
    m = run.max_nerves
    run.add_relic("gym_pass")
    assert run.max_nerves == m + 8


def test_upgrade_and_remove_card():
    run = make_run(deck=["notes", "excuse", "procrastination"])
    assert run.upgradable_indices() == [0, 1]
    assert run.upgrade_card(0) == 1
    assert run.deck[0]["up"]
    assert not run.upgrade_card(0)
    run.remove_card(2)
    assert len(run.deck) == 2


def test_upgrade_applies_to_all_copies_and_new_ones():
    run = make_run(deck=["notes", "notes", "excuse", "notes"])
    assert run.upgrade_card(1) == 3
    assert [c["up"] for c in run.deck] == [True, True, False, True]
    run.add_card("notes")
    assert run.deck[-1]["up"]
    run.add_card("procrastination")   # прокляття не покращуються
    assert not run.deck[-1]["up"]


def test_upgraded_debug_is_stronger(content):
    from game.combat.cards import Card
    base, up = Card(content.cards["debug"]), Card(content.cards["debug"], True)
    assert up.cost < base.cost
    assert up.description() != base.description()


def test_easy_mode_weakens_enemies():
    normal, easy = make_run(), make_run()
    easy.easy = True
    bn = Battle(normal, ["exam_math"], random.Random(0), hp_mult=normal.hp_mult())
    be = Battle(easy, ["exam_math"], random.Random(0), hp_mult=easy.hp_mult())
    assert be.enemies[0].max_hp < bn.enemies[0].max_hp
    assert be.calc_stress(12, be.enemies[0]) < bn.calc_stress(12, bn.enemies[0])


def test_next_chapter_generates_new_map():
    run = make_run()
    run.move_to(run.available_nodes()[0])
    old = run.map
    run.next_chapter()
    assert run.chapter == 2
    assert run.position is None and run.visited == []
    assert run.map != old


def test_new_chapter_restores_nerves():
    run = make_run()
    run.nerves = 5
    run.next_chapter()
    assert run.nerves == run.max_nerves


def test_save_load_roundtrip(tmp_path):
    saves = SaveManager(str(tmp_path))
    run = make_run(seed=77)
    run.move_to(run.available_nodes()[0])
    run.add_card("muse", True)
    run.rng.random()
    saves.save_run(run)
    loaded = saves.load_run()
    assert loaded.deck == run.deck
    assert loaded.position == run.position
    assert loaded.map == run.map
    assert loaded.rng.random() == run.rng.random()
    saves.delete_run()
    assert not saves.has_run()


def test_stats_are_recorded(tmp_path):
    saves = SaveManager(str(tmp_path))
    run = make_run()
    saves.record_run(run, won=False)
    s = saves.record_run(run, won=True)
    assert s["runs"] == 2 and s["wins"] == 1
    assert s["by_character"]["programmer"]["runs"] == 2


def test_event_ops(content):
    run = make_run(money=100)
    run.nerves = 50
    texts, pending, log = events.apply_ops(run, [
        {"op": "nerves", "value": 5}, {"op": "money", "value": -40},
        {"op": "add_card", "card": "cheat_sheet"}, {"op": "remove_card"}])
    assert run.nerves == 55
    assert run.money == 60
    assert run.deck[-1]["id"] == "cheat_sheet"
    assert pending == ["remove_card"]


def test_event_requirements():
    run = make_run(money=10)
    ev = run.content.events["headman_money"]
    assert not events.choice_available(run, ev["choices"][0])
    assert events.choice_available(run, ev["choices"][1])


def test_events_do_not_repeat_until_pool_exhausted():
    run = make_run()
    seen = [run.random_event()["id"] for _ in range(5)]
    assert len(set(seen)) == 5


def test_easy_mode_can_pick_any_node():
    run = make_run()
    run.easy = True
    assert "boss" in run.available_nodes()
    run.move_to("boss")
    assert "boss" not in run.available_nodes()


def test_chapter_maps_for_browsing():
    run = make_run()
    run.move_to(run.available_nodes()[0])
    future, visited = run.chapter_map(2)
    assert visited == []
    first_map, first_visited = run.map, list(run.visited)
    run.next_chapter()
    assert run.map == future              # попередній перегляд збігся з реальною картою
    assert run.chapter_map(1) == (first_map, first_visited)
    restored = RunState.from_dict(run.to_dict())
    assert restored.chapter_map(1) == (first_map, first_visited)
