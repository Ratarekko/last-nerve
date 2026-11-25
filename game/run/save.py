import json
import os

from game.run.state import RunState


class SaveManager:
    def __init__(self, directory):
        self.dir = directory
        os.makedirs(directory, exist_ok=True)
        self.save_path = os.path.join(directory, "save.json")
        self.stats_path = os.path.join(directory, "stats.json")

    def has_run(self):
        return os.path.exists(self.save_path)

    def save_run(self, run):
        tmp = self.save_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(run.to_dict(), f, ensure_ascii=False)
        os.replace(tmp, self.save_path)

    def load_run(self, content=None):
        try:
            with open(self.save_path, encoding="utf-8") as f:
                return RunState.from_dict(json.load(f), content)
        except (OSError, ValueError, KeyError):
            return None

    def delete_run(self):
        if os.path.exists(self.save_path):
            os.remove(self.save_path)

    def load_stats(self):
        base = {"runs": 0, "wins": 0, "best_chapter": 0, "battles": 0, "bosses": 0,
                "cards_played": 0, "best_time": None, "by_character": {}}
        try:
            with open(self.stats_path, encoding="utf-8") as f:
                base.update(json.load(f))
        except (OSError, ValueError):
            pass
        return base

    def record_run(self, run, won):
        s = self.load_stats()
        s["runs"] += 1
        s["wins"] += int(won)
        s["best_chapter"] = max(s["best_chapter"], run.chapter)
        s["battles"] += run.stats["battles"]
        s["bosses"] += run.stats["bosses"]
        s["cards_played"] += run.stats["cards_played"]
        if won:
            t = int(run.playtime())
            s["best_time"] = t if s["best_time"] is None else min(s["best_time"], t)
        ch = s["by_character"].setdefault(run.character, {"runs": 0, "wins": 0})
        ch["runs"] += 1
        ch["wins"] += int(won)
        with open(self.stats_path, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
        return s
