"""Копіює звуки Kenney і музику Kevin MacLeod в assets/sounds і assets/music.

Запуск: python tools/import_audio.py <тека з розпакованими наборами і MP3>
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUNDS = os.path.join(ROOT, "assets", "sounds")
MUSIC = os.path.join(ROOT, "assets", "music")

UI = "kenney_interface-sounds/Audio"
CARDS = "kenney_casino-audio/Audio"
IMPACT = "kenney_impact-sounds/Audio"
JINGLE = "kenney_music-jingles/Audio"

# звук гри: файли-варіанти
SFX = {
    "click": [f"{UI}/click_001.ogg"],
    "hover": [f"{UI}/tick_002.ogg"],
    "error": [f"{UI}/error_006.ogg"],
    "type": [f"{UI}/tick_001.ogg"],
    "buff": [f"{UI}/maximize_008.ogg"],
    "debuff": [f"{UI}/glitch_001.ogg"],
    "heal": [f"{UI}/confirmation_001.ogg"],
    "draw": [f"{CARDS}/card-slide-{i}.ogg" for i in (1, 2, 3, 4)],
    "play": [f"{CARDS}/card-place-{i}.ogg" for i in (1, 2, 3, 4)],
    "shuffle": [f"{CARDS}/card-shuffle.ogg"],
    "coin": [f"{CARDS}/chips-collide-{i}.ogg" for i in (1, 2, 3)],
    "hit": [f"{IMPACT}/impactPunch_medium_00{i}.ogg" for i in (0, 1, 2)],
    "hurt": [f"{IMPACT}/impactSoft_heavy_00{i}.ogg" for i in (0, 1, 2)],
    "block": [f"{IMPACT}/impactPlate_light_00{i}.ogg" for i in (0, 1)],
    "kill": [f"{IMPACT}/impactPlate_heavy_000.ogg"],
    "boss": [f"{IMPACT}/impactBell_heavy_000.ogg"],
    "reward": [f"{JINGLE}/Pizzicato jingles/jingles_PIZZI02.ogg"],
    "victory": [f"{JINGLE}/Sax jingles/jingles_SAX02.ogg"],
    "defeat": [f"{JINGLE}/Sax jingles/jingles_SAX01.ogg"],
}

# трек гри: файл
TRACKS = {
    "menu": "Carefree.mp3",
    "map": "Fluffing a Duck.mp3",
    "battle": "Sneaky Snitch.mp3",
    "boss": "Run Amok.mp3",
}


def find(src, rel):
    p = os.path.join(src, rel)
    if os.path.exists(p):
        return p
    name = os.path.basename(rel)
    for d, _, files in os.walk(os.path.join(src, rel.split("/")[0])):
        if name in files:
            return os.path.join(d, name)
    raise FileNotFoundError(rel)


def main(src):
    os.makedirs(SOUNDS, exist_ok=True)
    os.makedirs(MUSIC, exist_ok=True)
    for name, files in SFX.items():
        for i, rel in enumerate(files):
            dst = f"{name}.ogg" if len(files) == 1 else f"{name}_{i + 1}.ogg"
            shutil.copyfile(find(src, rel), os.path.join(SOUNDS, dst))
        print(f"{name:8s} ← {len(files)} файл(и)")
    for track, file in TRACKS.items():
        shutil.copyfile(os.path.join(src, file), os.path.join(MUSIC, track + ".mp3"))
        print(f"{track:8s} ← {file}")
    for pack in ("kenney_interface-sounds", "kenney_casino-audio", "kenney_impact-sounds", "kenney_music-jingles"):
        shutil.copyfile(os.path.join(src, pack, "License.txt"),
                        os.path.join(SOUNDS, f"LICENSE-{pack.replace('_', '-')}.txt"))
    print("Готово.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1])
