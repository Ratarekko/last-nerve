import re

import pytest

from game.combat.cards import Card
from game.combat.statuses import STATUSES, status_desc
from game.text import nerves


@pytest.mark.parametrize("n, text", [(1, "1 нерв"), (4, "4 нерви"), (5, "5 нервів"), (12, "12 нервів"),
                                     (21, "21 нерв"), (22, "22 нерви"), ("N", "N нервів")])
def test_nerves_agree_with_number(n, text):
    assert nerves(n) == text


def test_card_texts_are_grammatical(content):
    lowered = [s["name"].lower() for s in STATUSES.values()]
    for data in content.cards.values():
        for upgraded in (False, True):
            text = Card(data, upgraded).description()
            assert not re.search(r"(?<!\d)([2-4]|[2-9][2-4]) нервів", text), text
            assert not re.search(r"Отримай \d", text, re.IGNORECASE), text
            assert "Знімає Паніка" not in text and "Знімає Втома" not in text, text
            for name in lowered:   # назви статусів завжди з великої літери
                assert not re.search(rf"\b{name}\b", text), text


def test_status_texts_use_nerve_forms():
    assert status_desc("pedant", 3) == "Коли граєш Навичку, втрачаєш 3 нерви."
    assert status_desc("pedant", "N").endswith("втрачаєш N нервів.")
