from game.run.state import CHAPTERS


def start_run(app, run):
    app.run = run
    app.saves.save_run(run)
    from game.scenes.story import StoryScene
    app.reset(StoryScene(app, run.chapter))


def continue_run(app):
    run = app.saves.load_run(app.content)
    if run is None:
        return False
    app.run = run
    to_map(app, reset=True)
    return True


def to_map(app, reset=False):
    from game.scenes.map_scene import MapScene
    app.saves.save_run(app.run)
    if reset:
        app.reset(MapScene(app))
    else:
        app.replace(MapScene(app))


def enter_node(app, node):
    run = app.run
    t = node["type"]
    if t in ("battle", "elite", "boss"):
        from game.scenes.battle_scene import BattleScene
        app.replace(BattleScene(app, t))
    elif t == "event":
        from game.scenes.event_scene import EventScene
        app.replace(EventScene(app, run.random_event()))
    elif t == "shop":
        from game.scenes.shop import ShopScene
        app.replace(ShopScene(app))
    elif t == "rest":
        from game.scenes.rest import RestScene
        app.replace(RestScene(app))


def after_boss(app):
    run = app.run
    if run.chapter >= CHAPTERS:
        finish_run(app, won=True)
        return
    run.next_chapter()
    app.saves.save_run(run)
    from game.scenes.story import StoryScene
    app.replace(StoryScene(app, run.chapter))


def finish_run(app, won):
    run = app.run
    run.result = "win" if won else "lose"
    app.saves.delete_run()
    app.saves.record_run(run, won)
    from game.scenes.end_scene import EndScene
    app.reset(EndScene(app, run, won))
