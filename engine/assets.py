import os
import sys

import pygame

ROOT = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def path(*parts):
    return os.path.join(ROOT, *parts)


def user_dir():
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = ROOT
    d = os.path.join(base, "saves")
    os.makedirs(d, exist_ok=True)
    return d


_FONT_FILES = {}
_fonts = {}
_text_cache = {}
_TEXT_CACHE_LIMIT = 1500


def _find_font_file(bold):
    fonts_dir = path("assets", "fonts")
    wanted = ["Rubik-Bold.ttf", "Rubik-SemiBold.ttf"] if bold else ["Rubik-Regular.ttf", "Rubik-Medium.ttf"]
    for name in wanted + ["Rubik-VariableFont_wght.ttf"]:
        p = os.path.join(fonts_dir, name)
        if os.path.exists(p):
            return p
    for name in ("segoeui", "arial", "dejavusans", "notosans", "liberationsans", "ubuntu"):
        p = pygame.font.match_font(name, bold=bold)
        if p:
            return p
    return None


def font(size, bold=False):
    key = (size, bold)
    f = _fonts.get(key)
    if f is None:
        if bold not in _FONT_FILES:
            _FONT_FILES[bold] = _find_font_file(bold)
        f = pygame.font.Font(_FONT_FILES[bold], size)
        _fonts[key] = f
    return f


_FALLBACK_NAMES = ("segoeui", "segoeuisymbol", "arial", "dejavusans", "notosans", "notosanssymbols")
_fallback_files = None
_glyph_ok = {}


def _fallbacks():
    global _fallback_files
    if _fallback_files is None:
        _fallback_files = []
        for name in _FALLBACK_NAMES:
            p = pygame.font.match_font(name)
            if p and p not in _fallback_files:
                _fallback_files.append(p)
    return _fallback_files


def _has_glyph(file, ch):
    key = (file, ch)
    if key not in _glyph_ok:
        import pygame.freetype
        if not pygame.freetype.get_init():
            pygame.freetype.init()
        f = _ft_fonts.get(file)
        if f is None:
            f = _ft_fonts[file] = pygame.freetype.Font(file, 20)
        _glyph_ok[key] = ch.isspace() or f.get_metrics(ch)[0] is not None
    return _glyph_ok[key]


_ft_fonts = {}


def _font_for(ch, bold):
    main = _FONT_FILES.get(bold)
    if main is None or ord(ch) < 128 or 0x400 <= ord(ch) <= 0x4FF or _has_glyph(main, ch):
        return None
    for fb in _fallbacks():
        if _has_glyph(fb, ch):
            return fb
    return None


_fb_fonts = {}


def _fb_font(file, size):
    key = (file, size)
    if key not in _fb_fonts:
        _fb_fonts[key] = pygame.font.Font(file, size)
    return _fb_fonts[key]


def _runs(s, size, bold):
    main = font(size, bold)
    runs = []
    for ch in s:
        fb = _font_for(ch, bold)
        f = _fb_font(fb, size) if fb else main
        if runs and runs[-1][0] is f:
            runs[-1][1] += ch
        else:
            runs.append([f, ch])
    return runs


def _render(s, size, color, bold):
    runs = _runs(s, size, bold)
    if len(runs) <= 1:
        return (runs[0][0] if runs else font(size, bold)).render(s, True, color)
    parts = [(f, f.render(t, True, color)) for f, t in runs]
    asc = max(f.get_ascent() for f, _ in parts)
    h = max(asc - f.get_ascent() + img.get_height() for f, img in parts)
    out = pygame.Surface((sum(img.get_width() for _, img in parts), h), pygame.SRCALPHA)
    x = 0
    for f, img in parts:
        out.blit(img, (x, asc - f.get_ascent()))
        x += img.get_width()
    return out


def text_size(s, size, bold=False):
    runs = _runs(s, size, bold)
    if len(runs) <= 1:
        return (runs[0][0] if runs else font(size, bold)).size(s)
    return sum(f.size(t)[0] for f, t in runs), font(size, bold).get_linesize()


def text(s, size, color, bold=False):
    key = (s, size, color, bold)
    img = _text_cache.get(key)
    if img is None:
        if len(_text_cache) > _TEXT_CACHE_LIMIT:
            _text_cache.clear()
        img = _render(s, size, color, bold)
        _text_cache[key] = img
    return img


def text_outlined(s, size, color, bold=True, outline=(30, 28, 36), width=2):
    key = ("o", s, size, color, bold, outline, width)
    img = _text_cache.get(key)
    if img is None:
        base = _render(s, size, color, bold)
        edge = _render(s, size, outline, bold)
        w, h = base.get_width() + width * 2, base.get_height() + width * 2
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        for dx in (-width, 0, width):
            for dy in (-width, 0, width):
                if dx or dy:
                    img.blit(edge, (dx + width, dy + width))
        img.blit(base, (width, width))
        _text_cache[key] = img
    return img


def wrap(s, size, max_width, bold=False):
    lines = []
    for para in s.split("\n"):
        words = para.split(" ")
        line = ""
        for w in words:
            test = (line + " " + w).strip()
            if text_size(test, size, bold)[0] <= max_width or not line:
                line = test
            else:
                lines.append(line)
                line = w
        lines.append(line)
    return lines


_images = {}


def image(name):
    if name not in _images:
        p = path("assets", "images", name)
        _images[name] = pygame.image.load(p).convert_alpha() if os.path.exists(p) else None
    return _images[name]
