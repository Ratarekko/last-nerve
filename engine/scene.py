import pygame

from engine import ui
from engine.fx import FX
from engine.tween import Timer


class Scene:
    is_overlay = False
    music = None         # назва треку, що вмикається при вході

    def __init__(self, app):
        self.app = app
        self.timer = Timer()
        self.fx = FX()
        self.widgets = []
        self.time = 0.0
        self.tooltip = None
        self.mouse = (0, 0)

    # життєвий цикл
    def on_enter(self):
        pass

    def on_resume(self):
        pass

    def on_exit(self):
        pass

    # введення
    def handle_event(self, e):
        for w in reversed(self.widgets):
            if w.handle_event(e):
                return True
        return False

    def update(self, dt):
        self.time += dt
        self.mouse = pygame.mouse.get_pos()
        self.tooltip = None
        self.timer.update(dt)
        self.fx.update(dt)
        for w in self.widgets:
            w.update(dt, self.mouse)
            if getattr(w, "hovered", False) and getattr(w, "tooltip", None):
                self.tooltip = w.tooltip

    def draw(self, surf):
        pass

    def draw_widgets(self, surf):
        for w in self.widgets:
            w.draw(surf)

    def draw_tooltip(self, surf):
        if self.tooltip:
            title, body = self.tooltip
            ui.draw_tooltip(surf, self.mouse, title, body)
