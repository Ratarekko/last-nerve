import json
import os
import sys

ROOT = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(ROOT, "data")


def _load(name, data_dir):
    with open(os.path.join(data_dir, name), encoding="utf-8") as f:
        return json.load(f)


class Content:
    def __init__(self, data_dir=DATA_DIR):
        self.cards = {c["id"]: c for c in _load("cards.json", data_dir)}
        enemies = _load("enemies.json", data_dir)
        self.enemies = {e["id"]: e for e in enemies["enemies"]}
        self.encounters = enemies["encounters"]
        self.relics = {r["id"]: r for r in _load("relics.json", data_dir)}
        self.events = {e["id"]: e for e in _load("events.json", data_dir)}
        self.characters = {c["id"]: c for c in _load("characters.json", data_dir)}
        self.balance = _load("balance.json", data_dir)
        self.story = _load("story.json", data_dir)

    def card_pool(self, character, rarity=None):
        out = []
        for c in self.cards.values():
            if c["rarity"] not in ("common", "uncommon", "rare"):
                continue
            if c.get("character") not in (None, character):
                continue
            if rarity and c["rarity"] != rarity:
                continue
            out.append(c["id"])
        return sorted(out)

    def relic_pool(self, exclude=()):
        return sorted(r["id"] for r in self.relics.values()
                      if r.get("rarity") != "starter" and r["id"] not in exclude)


_instance = None


def get():
    global _instance
    if _instance is None:
        _instance = Content()
    return _instance
