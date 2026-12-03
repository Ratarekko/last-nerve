"""Проходить усі екрани без вікна і зберігає скріншоти в docs/screenshots.

Запуск: python tools/screenshots.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
OUT = os.path.join(ROOT, "docs", "screenshots")
os.makedirs(OUT, exist_ok=True)

import pygame  # noqa: E402

import main  # noqa: E402
from game import flow  # noqa: E402
from game.run.save import SaveManager  # noqa: E402
from game.run.state import RunState  # noqa: E402

MOUSE = [640, 300]
pygame.mouse.get_pos = lambda: tuple(MOUSE)
# без вікна повноекранний режим недоступний, а в налаштуваннях гравця він може бути ввімкнений
pygame.display.toggle_fullscreen = lambda: 0


def frames(app, n=30):
    for _ in range(n):
        app.step(1 / 60, [])


def shot(app, name):
    pygame.image.save(app.canvas, os.path.join(OUT, name + ".png"))
    print(f"  {name}.png  ←  {type(app.scene).__name__}")


def close_info(app, name=None):
    from game.scenes.enemy_info import EnemyInfoScene
    if isinstance(app.scene, EnemyInfoScene):
        if name:
            shot(app, name)
        app.pop()
        frames(app, 5)


def main_flow():
    app = main.create_app()
    app.settings["enemy_info"] = True
    app.saves = SaveManager(os.path.join(ROOT, "saves", "screenshots"))
    frames(app, 60)
    shot(app, "01_menu")

    from game.scenes.menus import CharacterSelectScene, CreditsScene
    app.push(CreditsScene(app))
    frames(app, 20)
    shot(app, "24_credits")
    app.pop()
    frames(app, 20)

    app.push(CharacterSelectScene(app))
    frames(app)
    shot(app, "02_character_select")

    run = RunState("programmer", seed=2026, content=app.content)
    flow.start_run(app, run)
    frames(app, 150)
    shot(app, "03_story")

    flow.to_map(app)
    frames(app, 60)
    shot(app, "04_map")

    node = run.move_to(run.available_nodes()[0])
    flow.enter_node(app, node)
    frames(app, 90)
    close_info(app, "16_enemy_info")
    frames(app, 60)
    bs = app.scene
    b = bs.battle
    target = b.alive_enemies[0]
    card = next(c for c in b.hand if b.needs_target(c))
    bs.dragging = bs.views[card.uid]
    MOUSE[:] = bs.eviews[target.uid].rect.center
    bs.hover_enemy = target
    frames(app, 20)
    shot(app, "05_battle_targeting")
    bs.dragging = None
    bs.play_card(bs.views[card.uid], target)
    frames(app, 8)
    shot(app, "06_battle_hit")
    bs.end_turn()
    frames(app, 220)
    MOUSE[:] = (640, 300)
    frames(app, 5)
    shot(app, "07_battle_enemy_turn")

    b.apply_status(b.alive_enemies[0], "pressure", 3)
    b.apply_status(b.player, "panic", 2, from_enemy=True)
    b.apply_status(b.player, "focus", 1)
    frames(app, 60)
    shot(app, "17_battle_modifiers")
    bs.show_info()
    frames(app, 10)
    shot(app, "18_enemy_info_modifiers")
    app.pop()
    frames(app, 5)

    for e in b.alive_enemies:
        b.deal_progress(e, 999)
    frames(app, 200)
    shot(app, "08_reward")

    from game.scenes.event_scene import EventScene
    from game.scenes.rest import RestScene
    from game.scenes.shop import ShopScene
    flow.to_map(app)
    frames(app, 40)
    run.move_to(run.available_nodes()[0])
    run.move_to(run.available_nodes()[-1])
    flow.to_map(app)
    frames(app, 40)
    shot(app, "04_map_progress")
    app.scene.flip(1)
    frames(app, 5)
    shot(app, "04_map_next_chapter")
    app.scene.flip(-1)
    for rid in list(app.content.relics)[:12]:
        run.add_relic(rid)
    frames(app, 5)
    shot(app, "21_topbar_relics")
    from game.scenes.backpack import BackpackScene
    app.push(BackpackScene(app, run))
    frames(app, 10)
    shot(app, "21_backpack")
    app.pop()
    app.push(ShopScene(app))
    frames(app)
    shot(app, "09_shop")
    app.pop()
    app.replace(RestScene(app), fade=False)
    frames(app)
    shot(app, "10_rest")
    ev = app.content.events["dean_corridor"]
    app.replace(EventScene(app, ev), fade=False)
    frames(app)
    shot(app, "11_event")

    from game.scenes.battle_scene import BattleScene
    for ch in (1, 2, 3, 4):
        run.chapter = ch
        app.replace(BattleScene(app, "boss"), fade=False)
        frames(app, 20)
        close_info(app, f"19_boss_info_chapter{ch}")
        frames(app, 150)
        shot(app, f"12_boss_chapter{ch}")

    # друга глава: дистанційка
    from game.scenes.story import StoryScene
    run.chapter = 2
    app.replace(StoryScene(app, 2), fade=False)
    frames(app, 260)
    shot(app, "03_story_chapter2")
    run.pick_encounter = lambda kind: ["online_lecture", "moodle_test", "chat_message"]
    app.replace(BattleScene(app, "battle"), fade=False)
    frames(app, 20)
    close_info(app, "23_battle_remote_info")
    frames(app, 150)
    shot(app, "23_battle_remote")
    del run.pick_encounter

    from game.scenes.deck_view import DeckView
    app.push(DeckView(app, run.deck_cards, "Твоя колода"))
    frames(app, 20)
    shot(app, "13_deck")
    app.pop()

    from game.scenes.encyclopedia import EncyclopediaScene
    enc = EncyclopediaScene(app)
    app.push(enc)
    for tab in ("rules", "cards", "enemies", "relics", "statuses", "events", "map"):
        enc.set_tab(tab)
        frames(app, 20)
        shot(app, f"20_info_{tab}")
    app.pop()

    # легкий режим: будь-який вузол доступний
    demo = RunState("economist", seed=77, content=app.content, easy=True)
    app.run = demo
    flow.to_map(app)
    frames(app, 40)
    demo.move_to(demo.map["layers"][4][0]["id"])
    flow.to_map(app)
    frames(app, 40)
    shot(app, "22_map_easy_mode")
    app.run = run

    flow.finish_run(app, True)
    frames(app, 150)
    shot(app, "14_victory")
    flow.finish_run(app, False)
    frames(app, 90)
    shot(app, "15_expelled")
    print("Готово:", OUT)


if __name__ == "__main__":
    main_flow()
