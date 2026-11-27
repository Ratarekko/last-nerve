from engine import assets
from engine.app import App
from game import content
from game.run.save import SaveManager
from game.scenes.menus import MenuScene


def create_app():
    app = App("На нервах")
    app.content = content.get()
    app.saves = SaveManager(assets.user_dir())
    app.run = None          # поточний забіг (RunState)
    app.push(MenuScene(app))
    return app


if __name__ == "__main__":
    create_app().loop()
