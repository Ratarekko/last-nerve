import pygame

from engine import assets, audio, theme, ui
from engine.scene import Scene
from game import art, flow


class StoryScene(Scene):
    music = "menu"
    SPEED = 45  # символів за секунду

    def __init__(self, app, chapter, lines=None, title=None, subtitle=None, illustration=None, on_done=None):
        super().__init__(app)
        data = app.content.story["chapters"].get(str(chapter), {})
        self.lines = lines or data.get("lines", [])
        self.title = title or data.get("title", "")
        self.subtitle = subtitle or data.get("subtitle", "")
        self.illustration = illustration or data.get("scene", "university")
        self.on_done = on_done or (lambda: flow.to_map(app))
        self.index = 0
        self.chars = 0.0
        self.tick = 0
        self.widgets = [ui.Button((theme.WIDTH - 220, theme.HEIGHT - 76, 180, 48), "Пропустити", self.finish,
                                  "paper", 20, hotkey=pygame.K_ESCAPE)]

    def finish(self):
        self.on_done()

    def advance(self):
        if self.index >= len(self.lines):
            return
        if self.chars < len(self.lines[self.index]):
            self.chars = len(self.lines[self.index])
            return
        self.index += 1
        self.chars = 0
        audio.play("click")
        if self.index >= len(self.lines):
            self.finish()

    def handle_event(self, e):
        if super().handle_event(e):
            return True
        if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1) or \
                (e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_RETURN)):
            self.advance()
            return True
        return False

    def update(self, dt):
        super().update(dt)
        if self.index < len(self.lines):
            before = int(self.chars)
            speed = self.SPEED * (2 if self.app.settings.get("fast") else 1)
            self.chars = min(len(self.lines[self.index]), self.chars + dt * speed)
            if int(self.chars) != before:
                self.tick += 1
                if self.tick % 3 == 0:
                    audio.play("type", 0.5)

    LINE = 40   # крок ліній зошита

    def draw_on_lines(self, surf, paper, full, shown):
        width = paper.w - 56 - 50
        rows = (paper.h - 6) // self.LINE
        size = 24
        while size > 15 and len(assets.wrap(full, size, width)) > rows:
            size -= 1
        f = assets.font(size)
        left = shown
        for k, line in enumerate(assets.wrap(full, size, width)):
            if left <= 0:
                break
            part = line[:left]
            left -= len(line) + 1
            base = paper.y + self.LINE * (k + 1)
            surf.blit(assets.text(part, size, theme.INK), (paper.x + 56, base - f.get_ascent() - 3))

    def draw(self, surf):
        surf.blit(art.board_background(), (0, 0))
        ui.draw_text(surf, self.subtitle, (theme.WIDTH // 2, 50), 22, theme.CHALK_DIM, True, "center")
        ui.draw_text(surf, self.title, (theme.WIDTH // 2, 92), 46, theme.CHALK, True, "center", outlined=True)
        ill = art.story_illustration(self.illustration)
        surf.blit(ill, ill.get_rect(midtop=(theme.WIDTH // 2, 130)))
        box = pygame.Rect(170, 444, theme.WIDTH - 340, 184)
        ui.panel(surf, box, theme.PAPER, theme.INK, 14)
        paper = box.inflate(-6, -6)
        ui.lined_paper(surf, paper, 12, theme.PAPER, spacing=self.LINE)
        if self.index < len(self.lines):
            self.draw_on_lines(surf, paper, self.lines[self.index], int(self.chars))
            if self.chars >= len(self.lines[self.index]) and int(self.time * 2) % 2 == 0:
                ui.draw_text(surf, "▼", (box.right - 30, box.bottom - 34), 20, theme.INK_SOFT, True)
        ui.draw_text(surf, f"{min(self.index + 1, len(self.lines))}/{len(self.lines)}  ·  клік або пробіл – далі",
                     (theme.WIDTH // 2, theme.HEIGHT - 50), 18, theme.CHALK_DIM, False, "center")
        self.draw_widgets(surf)
