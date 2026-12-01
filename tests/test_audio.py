import os
import re

import pytest

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame  # noqa: E402

from engine import assets, audio  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sources():
    for d in ("game", "engine"):
        for base, _, files in os.walk(os.path.join(ROOT, d)):
            for f in files:
                if f.endswith(".py"):
                    yield open(os.path.join(base, f), encoding="utf-8").read()


def used_sounds():
    return {n for src in sources() for n in re.findall(r'audio\.play\("([a-z_]+)"', src)}


def used_tracks():
    names = set()
    for src in sources():
        names |= set(re.findall(r'music = "([a-z_]+)"', src))
        names |= set(re.findall(r'"boss" if kind == "boss" else "([a-z_]+)"', src)) | {"boss"}
    return names


def test_every_used_sound_has_a_recording():
    files = {re.sub(r"_\d+$", "", os.path.splitext(f)[0])
             for f in os.listdir(assets.path("assets", "sounds")) if f.endswith(".ogg")}
    missing = used_sounds() - files
    assert not missing, f"немає запису: {missing}"


def test_every_track_has_music_file():
    assert used_tracks() >= {"menu", "map", "battle", "boss"}
    for name in used_tracks():
        assert audio.music_file(name), f"немає файлу музики для «{name}»"


@pytest.fixture
def mixer():
    pygame.mixer.init(44100, -16, 2, 512)
    yield
    pygame.mixer.quit()


def test_sound_variants_are_grouped(mixer):
    files = audio.load_sounds()
    assert len(files["play"]) == 4
    assert len(files["click"]) == 1
    assert not any(re.search(r"_\d+$", k) for k in files)


def test_sound_licences_are_shipped():
    lic = [f for f in os.listdir(assets.path("assets", "sounds")) if f.startswith("LICENSE")]
    assert len(lic) == 4
