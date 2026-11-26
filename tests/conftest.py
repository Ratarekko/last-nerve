import os
import random
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import content as content_mod  # noqa: E402
from game.combat.battle import Battle  # noqa: E402
from game.combat.cards import Card  # noqa: E402
from game.run.state import RunState  # noqa: E402


@pytest.fixture
def content():
    return content_mod.get()


def make_run(character="programmer", deck=None, relics=None, money=100, seed=1):
    run = RunState(character, seed=seed)
    if deck is not None:
        run.deck = [{"id": c, "up": False} for c in deck]
    if relics is not None:
        run.relics = list(relics)
    run.money = money
    return run


def make_battle(deck=("notes",) * 10, enemies=("homework",), relics=(), money=100, nerves=None, start=True):
    run = make_run(deck=list(deck), relics=list(relics), money=money)
    if nerves is not None:
        run.nerves = nerves
    b = Battle(run, list(enemies), random.Random(0))
    if start:
        b.start()
        b.events.clear()
    return b


def give(b, card_id, upgraded=False):
    c = Card(b.content.cards[card_id], upgraded)
    b.hand.append(c)
    return c


def set_hp(enemy, hp):
    enemy.hp = enemy.max_hp = hp
