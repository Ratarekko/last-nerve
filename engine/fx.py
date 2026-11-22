import math
import random

import pygame

from engine import assets


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size", "gravity", "shape", "rot", "vrot")

    def __init__(self, x, y, vx, vy, life, color, size, gravity, shape):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color = color
        self.size = size
        self.gravity = gravity
        self.shape = shape
        self.rot = random.uniform(0, 360)
        self.vrot = random.uniform(-400, 400)


class FloatText:
    def __init__(self, x, y, text, color, size, life=1.0, vy=-70):
        self.x, self.y = x, y
        self.text = text
        self.color = color
        self.size = size
        self.life = self.max_life = life
        self.vy = vy
        self.vx = random.uniform(-20, 20)


class FX:
    def __init__(self):
        self.particles = []
        self.texts = []

    def burst(self, pos, color, n=18, speed=220, size=(3, 7), life=(0.4, 0.9), gravity=380, shape="circle"):
        x, y = pos
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(speed * 0.3, speed)
            self.particles.append(Particle(
                x, y, math.cos(a) * s, math.sin(a) * s - speed * 0.3,
                random.uniform(*life), color, random.uniform(*size), gravity, shape))

    def paper_burst(self, pos, n=26):
        colors = [(250, 246, 234), (236, 226, 204), (210, 226, 244), (240, 200, 180)]
        x, y = pos
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(80, 320)
            self.particles.append(Particle(
                x + random.uniform(-30, 30), y + random.uniform(-40, 40),
                math.cos(a) * s, math.sin(a) * s - 160, random.uniform(0.8, 1.6),
                random.choice(colors), random.uniform(6, 12), 420, "rect"))

    def confetti(self, rect, n=120):
        colors = [(232, 150, 58), (98, 170, 108), (84, 146, 210), (214, 86, 82), (234, 186, 64)]
        for _ in range(n):
            self.particles.append(Particle(
                random.uniform(rect[0], rect[0] + rect[2]), rect[1] - random.uniform(0, 200),
                random.uniform(-40, 40), random.uniform(40, 160), random.uniform(2.5, 4.5),
                random.choice(colors), random.uniform(5, 10), 60, "rect"))

    def text(self, pos, text, color, size=34, life=1.0, vy=-70):
        self.texts.append(FloatText(pos[0], pos[1], text, color, size, life, vy))

    def update(self, dt):
        for p in self.particles:
            p.life -= dt
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= 0.99
            p.rot += p.vrot * dt
        self.particles = [p for p in self.particles if p.life > 0]
        for t in self.texts:
            t.life -= dt
            t.y += t.vy * dt
            t.x += t.vx * dt
            t.vy *= 0.96
        self.texts = [t for t in self.texts if t.life > 0]

    def draw(self, surf):
        for p in self.particles:
            k = max(p.life / p.max_life, 0)
            size = max(1, p.size * (0.4 + 0.6 * k))
            if p.shape == "rect":
                s = pygame.Surface((size * 1.6, size), pygame.SRCALPHA)
                s.fill((*p.color, int(255 * min(1, k * 2))))
                s = pygame.transform.rotate(s, p.rot)
                surf.blit(s, s.get_rect(center=(p.x, p.y)))
            else:
                pygame.draw.circle(surf, p.color, (int(p.x), int(p.y)), int(size))
        for t in self.texts:
            k = t.life / t.max_life
            scale = 1.0 + 0.4 * max(0, (k - 0.8) / 0.2)
            img = assets.text_outlined(t.text, int(t.size * scale), t.color, bold=True)
            img.set_alpha(int(255 * min(1, k * 2.5)))
            surf.blit(img, img.get_rect(center=(t.x, t.y)))
