"""Приводить іконки Kenney і game-icons.net до стилю гри і кладе їх в assets/images/icons.

Запуск: python tools/import_icons.py <тека з наборами Kenney> <тека з game-icons/icons>
"""
import io
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "images", "icons")
INK = (40, 38, 50)   # theme.INK
SIZE = 128
OUTLINE = 5

BOARD = os.path.join("board-game-icons", "PNG", "Double (128px)")
ITEMS = os.path.join("generic-items", "PNG", "Colored")
KENNEY = {
    "shield": (BOARD, "shield.png", (150, 190, 232)),
    "crown": (BOARD, "crown_a.png", (244, 200, 80)),
    "heart": (BOARD, "suit_hearts.png", (232, 92, 92)),
    "flame": (BOARD, "fire.png", (244, 140, 60)),
    "laptop": (ITEMS, "genericItem_color_050.png", None),
    "calculator": (ITEMS, "genericItem_color_074.png", None),
    "headphones": (ITEMS, "genericItem_color_084.png", None),
    "phone": (ITEMS, "genericItem_color_065.png", None),
    "pen": (ITEMS, "genericItem_color_024.png", None),
    "notebook": (ITEMS, "genericItem_color_035.png", None),
    "scroll": (ITEMS, "genericItem_color_037.png", None),
    "planner": (ITEMS, "genericItem_color_034.png", None),
    "bag": (ITEMS, "genericItem_color_146.png", None),
    "idcard": (ITEMS, "genericItem_color_150.png", None),
    "mug": (ITEMS, "genericItem_color_126.png", None),
    "gradebook": (ITEMS, "genericItem_color_033.png", None),
}
GAME_ICONS = {
    "book": ("lorc/open-book", (232, 120, 80)),
    "coffee": ("delapouite/coffee-cup", (170, 115, 80)),
    "moon": ("lorc/moon", (244, 214, 110)),
    "search": ("lorc/magnifying-glass", (150, 190, 232)),
    "group": ("delapouite/three-friends", (120, 170, 222)),
    "chat": ("delapouite/chat-bubble", (246, 240, 226)),
    "wind": ("delapouite/lungs", (232, 140, 150)),
    "cloud": ("caro-asercion/sloth", (190, 160, 130)),
    "zzz": ("lorc/sleepy", (172, 160, 222)),
    "bulb": ("lorc/light-bulb", (250, 222, 100)),
    "brain": ("lorc/brain", (240, 160, 180)),
    "bolt": ("lorc/power-lightning", (250, 210, 80)),
    "clock": ("delapouite/alarm-clock", (232, 110, 100)),
    "keyboard": ("delapouite/keyboard", (200, 200, 215)),
    "coin": ("delapouite/two-coins", (250, 205, 90)),
    "chart": ("delapouite/histogram", (110, 182, 120)),
    "star": ("delapouite/sparkles", (250, 215, 90)),
    "eye": ("delapouite/eye-target", (150, 200, 240)),
    "stack": ("delapouite/book-pile", (182, 140, 100)),
    "target": ("lorc/archery-target", (232, 100, 90)),
    "exclaim": ("lorc/surprised", (242, 120, 90)),
    "ruler": ("delapouite/pencil-ruler", (242, 200, 110)),
    "battery": ("priorblue/battery-75", (120, 200, 120)),
    "duck": ("delapouite/plastic-duck", (250, 215, 80)),
    "blanket": ("delapouite/blanket", (200, 150, 200)),
    "dumbbell": ("delapouite/weight-lifting-up", (150, 160, 182)),
    "hoodie": ("delapouite/hoodie", (120, 150, 200)),
    "bed": ("delapouite/bed", (140, 170, 222)),
    "food": ("delapouite/hot-meal", (232, 170, 110)),
    "question": ("sbed/help", (250, 222, 120)),
    "chains": ("lorc/crossed-chains", (172, 176, 186)),
    "check": ("delapouite/check-mark", (110, 190, 120)),
    "music": ("delapouite/musical-notes", (182, 140, 222)),
    "mask": ("lorc/imp", (220, 110, 110)),
    "umbrella": ("lorc/umbrella", (120, 160, 222)),
    "repeat": ("delapouite/clockwise-rotation", (130, 180, 232)),
    "trash": ("delapouite/trash-can", (172, 176, 186)),
    "upgrade": ("delapouite/upgrade", (110, 190, 120)),
    "deck": ("faithtoken/card-draw", (232, 222, 200)),
    "discard": ("faithtoken/card-discard", (200, 190, 175)),
    "webcam": ("delapouite/video-conference", (150, 200, 240)),
    "video": ("delapouite/video-camera", (150, 190, 232)),
    "plagiarism": ("delapouite/archive-research", (200, 230, 220)),
    "stamp": ("delapouite/stamper", (220, 140, 130)),
}


def fill_white(img, color):
    out = img.copy()
    out.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return out


def with_outline(img, r):
    mask = pygame.mask.from_surface(img, 40)
    edge = mask.to_surface(setcolor=(*INK, 255), unsetcolor=(0, 0, 0, 0))
    out = pygame.Surface((img.get_width() + r * 2, img.get_height() + r * 2), pygame.SRCALPHA)
    for dx in range(-r, r + 1):
        for dy in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out.blit(edge, (r + dx, r + dy))
    out.blit(img, (r, r))
    return out


def load_svg(path):
    # у game-icons перший path – чорне тло на весь квадрат
    svg = open(path, encoding="utf-8").read().replace('<path d="M0 0h512v512H0z"/>', "", 1)
    img = pygame.image.load_sized_svg(io.BytesIO(svg.encode()), (512, 512)).convert_alpha()
    rects = pygame.mask.from_surface(img, 40).get_bounding_rects()
    box = rects[0].unionall(rects[1:])
    return img.subsurface(box).copy()


def process(img, color):
    if color:
        img = fill_white(img, color)
    inner = SIZE - 2 * OUTLINE - 8
    k = min(inner / img.get_width(), inner / img.get_height())
    img = pygame.transform.smoothscale(img, (max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k))))
    img = with_outline(img, OUTLINE)
    out = pygame.Surface((SIZE, SIZE), pygame.SRCALPHA)
    out.blit(img, img.get_rect(center=(SIZE // 2, SIZE // 2)))
    return out


def main(kenney, game_icons):
    pygame.init()
    pygame.display.set_mode((1, 1))
    os.makedirs(OUT, exist_ok=True)
    for name, (pack, file, color) in KENNEY.items():
        img = pygame.image.load(os.path.join(kenney, pack, file)).convert_alpha()
        pygame.image.save(process(img, color), os.path.join(OUT, name + ".png"))
        print(f"{name:12s} ← kenney/{file}")
    for name, (rel, color) in GAME_ICONS.items():
        img = load_svg(os.path.join(game_icons, rel + ".svg"))
        pygame.image.save(process(img, color), os.path.join(OUT, name + ".png"))
        print(f"{name:12s} ← game-icons/{rel}")
    print("Готово:", OUT)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
