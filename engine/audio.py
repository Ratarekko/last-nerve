import os
import random

import pygame

from engine import assets

GAIN = {"hover": 0.3, "type": 0.25, "click": 0.8, "heal": 0.5, "buff": 0.5, "debuff": 0.45,
        "reward": 0.6, "error": 0.6, "victory": 0.9, "defeat": 0.9}
MAX_MS = {"shuffle": 1200}

_sounds = {}
_state = {"sfx": 0.7, "music": 0.5, "want": None, "playing": None, "ok": False}


def music_file(name):
    for ext in (".ogg", ".mp3"):
        p = assets.path("assets", "music", name + ext)
        if os.path.exists(p):
            return p
    return None


def load_sounds():
    d = assets.path("assets", "sounds")
    out = {}
    for f in sorted(os.listdir(d)):
        stem, ext = os.path.splitext(f)
        if ext.lower() not in (".ogg", ".wav"):
            continue
        base, _, num = stem.rpartition("_")
        name = base if num.isdigit() else stem
        out.setdefault(name, []).append(pygame.mixer.Sound(os.path.join(d, f)))
    return out


def init(sfx_volume=0.7, music_volume=0.5):
    _state["sfx"] = sfx_volume
    _state["music"] = music_volume
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(44100, -16, 2, 512)
        pygame.mixer.set_num_channels(16)
        _sounds.update(load_sounds())
        _state["ok"] = True
    except (pygame.error, OSError):
        _state["ok"] = False


def play(name, volume=1.0):
    if not _state["ok"]:
        return
    variants = _sounds.get(name)
    if variants:
        snd = random.choice(variants)
        snd.set_volume(_state["sfx"] * volume * GAIN.get(name, 1.0))
        snd.play(maxtime=MAX_MS.get(name, 0))


def music(name):
    _state["want"] = name


def set_volumes(sfx=None, music_vol=None):
    if sfx is not None:
        _state["sfx"] = sfx
    if music_vol is not None:
        _state["music"] = music_vol
        if _state["ok"]:
            pygame.mixer.music.set_volume(music_vol)


def update():
    if not _state["ok"]:
        return
    want = _state["want"]
    if want == _state["playing"]:
        return
    if want is None:
        pygame.mixer.music.fadeout(600)
        _state["playing"] = None
        return
    # спершу даємо старому треку згаснути
    if _state["playing"] is not None:
        pygame.mixer.music.fadeout(400)
        _state["playing"] = None
        return
    if pygame.mixer.music.get_busy():
        return
    path = music_file(want)
    if path is None:
        return
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(_state["music"])
        pygame.mixer.music.play(loops=-1, fade_ms=900)
    except pygame.error:
        return
    _state["playing"] = want
