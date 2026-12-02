import random
import sys

from game.combat.battle import Battle
from game.run import events as run_events
from game.run.state import CHAPTERS, RunState


def play_battle(run, kind, max_turns=60):
    enc = run.pick_encounter(kind)
    b = Battle(run, enc, run.battle_rng(), hp_mult=run.hp_mult())
    b.start()
    while b.phase != "over" and b.turn < max_turns:
        played = True
        while played and b.phase == "player":
            played = False
            playable = [c for c in b.hand if b.can_play(c)[0]]
            incoming = sum(e.intent and sum(x.get("value", 0) * x.get("times", 1)
                           for x in e.intent["effects"] if x["type"] == "stress") or 0
                           for e in b.alive_enemies)
            def score(c):
                if c.type == "skill":
                    return 3
                if c.type == "defense":
                    return 2 if incoming > b.player.block else 0
                return 1
            playable.sort(key=score, reverse=True)
            if playable:
                target = min(b.alive_enemies, key=lambda e: e.hp) if b.alive_enemies else None
                played = b.play(playable[0], target)
        if b.phase == "player":
            b.end_turn_full()
    if b.phase != "over":
        b.result = "lose"
    return run.after_battle(b, kind), b


def visit_shop(run, rng):
    shop = run.get_shop()
    price, heal = run.lunch()
    if not shop["lunch"] and run.nerves < run.max_nerves * 0.6 and run.money >= price:
        run.money -= price
        run.heal(heal)
        shop["lunch"] = True
    for item in shop["cards"]:
        if not item["sold"] and run.money >= item["price"] + 40 and rng.random() < 0.4:
            run.money -= item["price"]
            item["sold"] = True
            run.add_card(item["id"])


def play_run(seed, character=None):
    rng = random.Random(seed)
    run = RunState(character or rng.choice(["programmer", "economist"]), seed)
    while True:
        visit_shop(run, rng)
        avail = run.available_nodes()
        node = run.move_to(rng.choice(avail))
        t = node["type"]
        if t in ("battle", "elite", "boss"):
            rewards, _ = play_battle(run, t)
            if rewards is None:
                return run, False
            if rewards["cards"]:
                run.add_card(rng.choice(rewards["cards"]))
            if rewards["relic"]:
                run.add_relic(rewards["relic"])
            if t == "boss":
                if run.chapter >= CHAPTERS:
                    return run, True
                run.next_chapter()
        elif t == "rest":
            if run.nerves < run.max_nerves * 0.6 or not run.upgradable_indices():
                run.heal(run.rest_heal_amount())
            else:
                run.upgrade_card(rng.choice(run.upgradable_indices()))
        elif t == "event":
            ev = run.random_event()
            choices = [c for c in ev["choices"] if run_events.choice_available(run, c)]
            _, pending, _ = run_events.apply_ops(run, rng.choice(choices)["ops"])
            for p in pending:
                if p == "remove_card" and run.deck:
                    run.remove_card(rng.randrange(len(run.deck)))
                elif p == "upgrade_card" and run.upgradable_indices():
                    run.upgrade_card(rng.choice(run.upgradable_indices()))
                elif p == "card_reward":
                    run.add_card(rng.choice(run.card_choices()))
            if run.nerves <= 0:
                return run, False


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    wins = 0
    chapters = {1: 0, 2: 0, 3: 0, 4: 0}
    for s in range(n):
        run, won = play_run(s)
        wins += won
        chapters[run.chapter] += 1
    print(f"забігів: {n}, перемог: {wins} ({wins / n:.0%}), дійшли до глави: {chapters}")
