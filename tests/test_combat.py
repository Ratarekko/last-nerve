from conftest import give, make_battle, set_hp


def test_start_of_battle_draws_five_and_gives_energy():
    b = make_battle()
    assert len(b.hand) == 5
    assert len(b.draw_pile) == 5
    assert b.energy == 3
    assert b.phase == "player"


def test_progress_reduces_enemy_volume():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 20)
    card = give(b, "notes")
    assert b.play(card, e)
    assert e.hp == 14
    assert b.energy == 2
    assert card in b.discard


def test_block_absorbs_progress_first():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 20)
    e.block = 4
    b.play(give(b, "notes"), e)
    assert e.block == 0
    assert e.hp == 18


def test_not_enough_energy():
    b = make_battle()
    b.energy = 1
    card = give(b, "all_nighter")
    ok, reason = b.can_play(card)
    assert not ok and "енергії" in reason
    assert not b.play(card, b.enemies[0])


def test_exposed_increases_progress_by_half():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 50)
    b.apply_status(e, "exposed", 2)
    b.play(give(b, "notes"), e)
    assert e.hp == 50 - 9


def test_fatigue_reduces_progress_by_quarter():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 50)
    b.apply_status(b.player, "fatigue", 1)
    b.play(give(b, "all_nighter"), e)   # 20 * 0.75 = 15
    assert e.hp == 35


def test_focus_and_caffeine_add_flat_progress():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 50)
    b.apply_status(b.player, "focus", 2)
    b.apply_status(b.player, "caffeine", 1)
    b.play(give(b, "notes"), e)   # 6 + 2 + 2
    assert e.hp == 40


def test_caffeine_expiry_gives_fatigue_for_next_turn():
    b = make_battle(enemies=("lab",))
    b.apply_status(b.player, "caffeine", 1)
    b.end_turn_full()
    assert b.player.status("caffeine") == 0
    assert b.player.status("fatigue") == 1


def test_coffee_fatigue_arrives_next_turn():
    b = make_battle(enemies=("lab",))
    b.play(give(b, "coffee"))
    assert b.energy == 5
    assert b.player.status("fatigue") == 0
    b.end_turn_full()
    assert b.player.status("fatigue") == 1


def test_excuse_absorbs_stress_and_burns_next_turn():
    b = make_battle(enemies=("lab",))
    lab = b.enemies[0]
    assert lab.intent["id"] == "experiment"   # 9 стресу
    b.play(give(b, "excuse"))
    hp = b.player.hp
    b.end_turn_full()
    assert b.player.hp == hp - 4
    assert b.player.block == 0


def test_panic_from_enemy_survives_until_enemy_attack():
    b = make_battle(enemies=("test",))
    t = b.enemies[0]
    assert t.intent["id"] == "surprise"
    b.end_turn_full()                         # Тест накладає 2 Паніки
    assert b.player.status("panic") == 2
    hp = b.player.hp
    b.end_turn_full()                         # «Час минає»: 10 * 1.5
    assert b.player.hp == hp - 15


def test_deep_breath_removes_panic():
    b = make_battle()
    b.apply_status(b.player, "panic", 2)
    b.play(give(b, "deep_breath"))
    assert b.player.status("panic") == 0
    assert b.player.block == 8


def test_inspiration_plays_next_card_twice():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 100)
    b.play(give(b, "muse"))
    assert b.player.status("inspiration") == 1
    b.play(give(b, "notes"), e)
    assert e.hp == 88
    assert b.player.status("inspiration") == 0


def test_exhaust_card_goes_to_exhaust_pile():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 50)
    card = give(b, "cheat_sheet")
    b.play(card, e)
    assert card in b.exhausted and card not in b.discard


def test_curse_is_unplayable():
    b = make_battle()
    card = give(b, "procrastination")
    assert not b.can_play(card)[0]


def test_sleepless_drains_energy_on_draw():
    b = make_battle(deck=("sleepless",) + ("notes",) * 9, start=False)
    b.start()
    assert b.energy == 2


def test_conscience_hurts_at_end_of_turn():
    b = make_battle(enemies=("lab",))
    give(b, "conscience")
    b.enemies[0].intent = {"id": "x", "name": "x", "effects": [{"type": "block", "value": 1}]}
    hp = b.player.hp
    b.end_turn_full()
    assert b.player.hp == hp - 2


def test_discard_reshuffles_into_draw_pile():
    b = make_battle()
    b.discard.extend(b.draw_pile)
    b.draw_pile = []
    n = len(b.discard)
    b.draw(2)
    assert len(b.discard) == 0
    assert len(b.draw_pile) == n - 2
    assert any(ev["type"] == "shuffle" for ev in b.events)


def test_hand_limit_is_ten():
    b = make_battle(deck=("notes",) * 20)
    b.draw(20)
    assert len(b.hand) == 10


def test_enemy_cycle_pattern():
    b = make_battle(enemies=("lab",))
    lab = b.enemies[0]
    seen = [lab.intent["id"]]
    for _ in range(3):
        b.end_turn_full()
        seen.append(lab.intent["id"])
    assert seen == ["experiment", "postpone", "experiment", "postpone"]


def test_enemy_block_resets_at_its_turn():
    b = make_battle(enemies=("lab",))
    lab = b.enemies[0]
    b.end_turn_full()          # experiment
    b.end_turn_full()          # postpone: +8 захисту
    assert lab.block == 8
    b.end_turn_full()
    assert lab.block == 0


def test_victory_when_all_enemies_closed():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 5)
    b.play(give(b, "notes"), e)
    assert b.result == "win" and b.phase == "over"


def test_defeat_when_nerves_run_out():
    b = make_battle(enemies=("control",), nerves=5)
    b.end_turn_full()
    assert b.result == "lose"
    assert b.player.hp == 0


def test_boss_phase_transition():
    b = make_battle(enemies=("coursework_defense",))
    boss = b.enemies[0]
    assert boss.phase == 0
    b.deal_progress(boss, boss.hp)
    assert boss.alive and boss.phase == 1
    assert boss.phase_name == "Питання комісії"
    assert boss.intent["id"] == "invite"
    assert b.result is None


def test_minions_flee_when_boss_closed():
    b = make_battle(enemies=("coursework_defense",))
    boss = b.enemies[0]
    b.deal_progress(boss, boss.hp)
    b.end_turn_full()                       # кличе двох «Питань»
    assert len(b.alive_enemies) == 3
    b.deal_progress(boss, boss.hp + boss.block)
    assert b.result == "win"
    assert not b.alive_enemies


def test_coursework_turn_limit():
    b = make_battle(enemies=("coursework_defense",))
    boss = b.enemies[0]
    b.player.hp = b.player.max_hp = 10_000
    for _ in range(8):
        b.end_turn_full()
    assert boss.intent["id"] == "timeout"


def test_exam_draws_ticket_every_third_turn():
    b = make_battle(enemies=("exam_math",))
    boss = b.enemies[0]
    b.player.hp = b.player.max_hp = 10_000
    b.end_turn_full()
    b.end_turn_full()
    assert boss.intent["id"].startswith("ticket_")


def test_deadline_pressure_grows():
    b = make_battle(enemies=("deadline",))
    b.player.hp = b.player.max_hp = 10_000
    d = b.enemies[0]
    b.end_turn_full()
    b.end_turn_full()
    assert d.status("pressure") == 4
    assert b.calc_stress(6, d) == 10


def test_normcontrol_punishes_skills():
    b = make_battle(enemies=("normcontrol",))
    hp = b.player.hp
    b.play(give(b, "google"))
    assert b.player.hp == hp - 2


def test_antiplagiat_punishes_cheat_sheets():
    b = make_battle(enemies=("antiplagiat",))
    e = b.enemies[0]
    hp = b.player.hp
    b.play(give(b, "cheat_sheet"), e)
    assert b.player.hp == hp - 4
    assert b.player.status("panic") == 2


def test_heal_ally():
    b = make_battle(enemies=("practical", "homework_hard"))
    pr, hw = b.enemies
    hw.hp = 5
    pr.intent = dict(pr.moves()["help"], id="help")
    b.end_turn()
    b.enemy_act(pr)
    assert hw.hp == 17


def test_relic_headphones_blocks_first_panic():
    b = make_battle(relics=("headphones",))
    b.apply_status(b.player, "panic", 2, from_enemy=True)
    assert b.player.status("panic") == 0
    b.apply_status(b.player, "panic", 2, from_enemy=True)
    assert b.player.status("panic") == 2


def test_relic_powerbank_once_per_battle():
    b = make_battle(relics=("powerbank",))
    e = b.enemies[0]
    set_hp(e, 200)
    b.play(give(b, "all_nighter"), e)
    assert b.energy == 2
    assert b.cost_of(give(b, "all_nighter")) == 2


def test_relic_thermo_mug_and_planner():
    b = make_battle(relics=("thermo_mug", "planner"))
    assert b.energy == 4
    assert len(b.hand) == 7


def test_relic_hoodie_reduces_stress():
    b = make_battle(relics=("hoodie",))
    assert b.calc_stress(6, b.enemies[0]) == 5


def test_mech_keyboard_draws_on_first_zero_cost_card():
    b = make_battle(relics=("mech_keyboard",))
    e = b.enemies[0]
    set_hp(e, 100)
    n = len(b.hand)
    b.play(give(b, "board_notes"), e)    # перша карта за 0 — клавіатура дає +1 карту
    assert len(b.hand) == n + 1
    b.play(give(b, "board_notes"), e)    # друга — уже без бонусу
    assert len(b.hand) == n + 1


def test_money_cards():
    b = make_battle(money=90)
    e = b.enemies[0]
    set_hp(e, 100)
    b.play(give(b, "tutor"), e)          # 4 + 90 // 30
    assert e.hp == 93
    paid = give(b, "paid_courses")
    b.run.money = 10
    assert not b.can_play(paid)[0]
    b.run.money = 40
    b.play(paid)
    assert b.run.money == 10
    assert b.player.status("focus") == 3


def test_description_shows_live_numbers():
    b = make_battle()
    e = b.enemies[0]
    b.apply_status(b.player, "focus", 3)
    card = give(b, "notes")
    assert card.description().startswith("6 прогресу")
    assert card.description(b, e).startswith("9 прогресу")


def test_upgraded_card_is_stronger():
    b = make_battle()
    e = b.enemies[0]
    set_hp(e, 50)
    b.play(give(b, "notes", upgraded=True), e)
    assert e.hp == 41
