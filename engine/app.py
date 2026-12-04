import ctypes
import json
import os
import random
import warnings

import pygame

from engine import assets, audio, theme

DEFAULT_SETTINGS = {"music": 0.45, "sfx": 0.7, "fullscreen": False, "fast": False, "enemy_info": True,
                    "easy": False}


class Settings(dict):
    FILE = "settings.json"

    @classmethod
    def load(cls):
        s = cls(DEFAULT_SETTINGS)
        try:
            with open(os.path.join(assets.user_dir(), cls.FILE), encoding="utf-8") as f:
                s.update(json.load(f))
        except (OSError, ValueError):
            pass
        return s

    def save(self):
        try:
            with open(os.path.join(assets.user_dir(), self.FILE), "w", encoding="utf-8") as f:
                json.dump(dict(self), f, ensure_ascii=False, indent=2)
        except OSError:
            pass


class App:
    FADE = 0.22

    def __init__(self, title="На нервах"):
        # Windows з масштабом екрана 125–150 % інакше сам розтягує вікно, і картинка
        # стає розмитою, а на весь екран – ще й меншої роздільності, ніж монітор.
        # Так гра бачить справжні пікселі екрана і масштабує себе з плавним згладжуванням.
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
        os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        self.settings = Settings.load()
        flags = pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((theme.WIDTH, theme.HEIGHT), flags, vsync=1)
        pygame.display.set_caption(title)
        self._fit_window_to_dpi()
        if self.settings.get("fullscreen"):
            pygame.display.toggle_fullscreen()
        self.canvas = pygame.Surface((theme.WIDTH, theme.HEIGHT))
        self.clock = pygame.time.Clock()
        audio.init(self.settings["sfx"], self.settings["music"])
        self.scenes = []
        self.running = True
        self.fade = 0.0          # 0..1 – непрозорість затемнення
        self.fade_dir = 0        # -1 світлішає, 1 темнішає
        self.pending = None      # дія, що виконується на піку затемнення
        self.shake_time = 0.0
        self.shake_power = 0.0
        self.dt = 0.0

    def _fit_window_to_dpi(self):
        """Збільшує вікно відповідно до масштабу Windows (125 % → 1600×900).

        Без цього вікно 1280×720 на такому екрані виглядало б дрібним. Розмір змінюємо
        через саме вікно, а не через SDL_WINDOWS_DPI_SCALING: з тією підказкою
        pygame.mouse.get_pos() і координати подій миші розходяться.

        У вікні pygame (SCALED) масштабує картинку лише в ціле число разів, тож на
        1600×900 гра стояла б у чорній рамці. Тому вимикаємо цілочисельний масштаб
        у рендерері SDL; pygame вмикає його знову після виходу з повного екрана.
        Якщо щось із цього недоступно, вікно лишається звичайного розміру.
        """
        if not hasattr(ctypes, "windll"):
            return
        try:
            hwnd = pygame.display.get_wm_info()["window"]
            scale = ctypes.windll.user32.GetDpiForWindow(hwnd) / 96
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                window = pygame.Window.from_display_module()
            sdl = ctypes.CDLL(os.path.join(os.path.dirname(pygame.__file__), "SDL2.dll"))
            sdl.SDL_GetWindowFromID.restype = ctypes.c_void_p
            sdl.SDL_GetRenderer.argtypes = [ctypes.c_void_p]
            sdl.SDL_GetRenderer.restype = ctypes.c_void_p
            sdl.SDL_RenderSetIntegerScale.argtypes = [ctypes.c_void_p, ctypes.c_int]
            renderer = sdl.SDL_GetRenderer(sdl.SDL_GetWindowFromID(window.id))
        except (KeyError, AttributeError, OSError, pygame.error):
            return
        w, h = round(theme.WIDTH * scale), round(theme.HEIGHT * scale)
        dw, dh = pygame.display.get_desktop_sizes()[0]
        if not renderer or scale <= 1 or w > dw or h > dh - 80:   # 80 px – на панель задач і заголовок
            return
        if sdl.SDL_RenderSetIntegerScale(renderer, 0) != 0:
            return
        window.size = (w, h)
        window.position = pygame.WINDOWPOS_CENTERED

    @property
    def scene(self):
        return self.scenes[-1] if self.scenes else None

    def _enter(self, scene):
        self.scenes.append(scene)
        if scene.music:
            audio.music(scene.music)
        scene.on_enter()

    def push(self, scene, fade=False):
        self._do(lambda: self._enter(scene), fade)

    def pop(self, fade=False):
        def act():
            if self.scenes:
                self.scenes.pop().on_exit()
            if self.scene:
                if self.scene.music:
                    audio.music(self.scene.music)
                self.scene.on_resume()
        self._do(act, fade)

    def replace(self, scene, fade=True):
        def act():
            if self.scenes:
                self.scenes.pop().on_exit()
            self._enter(scene)
        self._do(act, fade)

    def reset(self, scene, fade=True):
        def act():
            while self.scenes:
                self.scenes.pop().on_exit()
            self._enter(scene)
        self._do(act, fade)

    def _do(self, action, fade):
        if fade:
            self.pending = action
            self.fade_dir = 1
        else:
            action()

    @property
    def transitioning(self):
        return self.fade_dir != 0

    def shake(self, power=8, time=0.25):
        self.shake_power = max(self.shake_power, power)
        self.shake_time = max(self.shake_time, time)

    def toggle_fullscreen(self):
        pygame.display.toggle_fullscreen()
        self.settings["fullscreen"] = not self.settings.get("fullscreen")
        if not self.settings["fullscreen"]:
            self._fit_window_to_dpi()   # після повного екрана вікно повертається до 1280×720
        self.settings.save()

    def loop(self):
        while self.running:
            dt = min(self.clock.tick(60) / 1000.0, 0.05)
            self.step(dt)
        pygame.quit()

    def step(self, dt, events=None):
        self.dt = dt
        for e in (pygame.event.get() if events is None else events):
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                self.toggle_fullscreen()
            elif not self.transitioning and self.scene:
                self.scene.handle_event(e)
        if self.fade_dir:
            self.fade += self.fade_dir * dt / self.FADE
            if self.fade >= 1.0:
                self.fade = 1.0
                if self.pending:
                    act, self.pending = self.pending, None
                    act()
                self.fade_dir = -1
            elif self.fade <= 0.0:
                self.fade = 0.0
                self.fade_dir = 0
        if self.scene:
            self.scene.update(dt)
        audio.update()
        self.shake_time = max(0.0, self.shake_time - dt)
        self.draw()

    def draw(self):
        self.canvas.fill(theme.BOARD_DARK)
        start = len(self.scenes) - 1
        while start > 0 and self.scenes[start].is_overlay:
            start -= 1
        for sc in self.scenes[start:]:
            sc.draw(self.canvas)
        if self.fade > 0:
            veil = pygame.Surface((theme.WIDTH, theme.HEIGHT))
            veil.fill(theme.BOARD_DARK)
            veil.set_alpha(int(255 * self.fade))
            self.canvas.blit(veil, (0, 0))
        off = (0, 0)
        if self.shake_time > 0:
            p = self.shake_power * (self.shake_time / 0.25)
            off = (random.uniform(-p, p), random.uniform(-p, p))
        else:
            self.shake_power = 0
        self.screen.fill(theme.BOARD_DARK)
        self.screen.blit(self.canvas, off)
        pygame.display.flip()
