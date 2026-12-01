# Титри та ліцензії

## Автор

**Ухалов О. А.** — геймдизайн, програмування, контент, тестування.

## Графіка

Вороги-документи, студент, рамки карт, фони аудиторії, зошита й дошки, сюжетні ілюстрації та інтерфейс намальовані кодом (`game/art.py`, `engine/ui.py`) — власна робота автора. Іконки — стокові набори нижче, оброблені під єдиний стиль гри.

### Іконки: Kenney (CC0)

16 іконок у `assets/images/icons/` взято з наборів [Kenney](https://www.kenney.nl) — **ліцензія Creative Commons Zero (CC0)**, публічне надбання; зазначення автора не обов'язкове, але ми його вказуємо. Тексти ліцензій — поруч з іконками (`LICENSE-kenney-*.txt`).

| Набір | Іконки в грі |
| --- | --- |
| [Board Game Icons](https://kenney.nl/assets/board-game-icons) (1.1) | shield, crown, heart, flame |
| [Generic Items](https://kenney.nl/assets/generic-items) | laptop, calculator, headphones, phone, pen, notebook, scroll, planner, bag, idcard, mug, gradebook |

### Іконки: game-icons.net (CC BY 3.0)

44 іконки взято з колекції [game-icons.net](https://game-icons.net) (репозиторій [game-icons/icons](https://github.com/game-icons/icons)) — **ліцензія Creative Commons Attribution 3.0**. Текст ліцензії — `assets/images/icons/LICENSE-game-icons.txt`.

Icons made by Lorc, Delapouite, Faithtoken, PriorBlue, Sbed and Caro Asercion, available on https://game-icons.net, licensed under CC BY 3.0.

| Автор | Іконки в грі (оригінальна назва) |
| --- | --- |
| Lorc | book (open-book), moon, search (magnifying-glass), zzz (sleepy), bulb (light-bulb), brain, bolt (power-lightning), target (archery-target), exclaim (surprised), mask (imp), umbrella, chains (crossed-chains) |
| Delapouite | coffee (coffee-cup), group (three-friends), chat (chat-bubble), wind (lungs), clock (alarm-clock), keyboard, coin (two-coins), chart (histogram), star (sparkles), eye (eye-target), stack (book-pile), ruler (pencil-ruler), duck (plastic-duck), blanket, dumbbell (weight-lifting-up), hoodie, bed, food (hot-meal), check (check-mark), music (musical-notes), repeat (clockwise-rotation), trash (trash-can), upgrade, webcam (video-conference), video (video-camera), plagiarism (archive-research), stamp (stamper) |
| Faithtoken | deck (card-draw), discard (card-discard) |
| PriorBlue | battery (battery-75) |
| Sbed | question (help) |
| Caro Asercion | cloud (sloth) |

Усі іконки оброблено скриптом `tools/import_icons.py`: вписано в квадрат 128×128, силуети залито кольорами гри, додано темний контур.

## Звук і музика

### Звукові ефекти: Kenney (CC0)

Файли в `assets/sounds/` взято з наборів [Kenney](https://www.kenney.nl) — **ліцензія Creative Commons Zero (CC0)**, публічне надбання. Тексти ліцензій — поруч (`LICENSE-kenney-*.txt`).

| Набір | Звуки в грі |
| --- | --- |
| [Interface Sounds](https://kenney.nl/assets/interface-sounds) | click, hover, error, type, buff, debuff, heal |
| [Casino Audio](https://kenney.nl/assets/casino-audio) | draw, play, shuffle (карти), coin (фішки) |
| [Impact Sounds](https://kenney.nl/assets/impact-sounds) | hit, hurt, block, kill, boss (дзвін) |
| [Music Jingles](https://kenney.nl/assets/music-jingles) | reward, victory, defeat |

### Музика: Kevin MacLeod (CC BY 4.0)

Файли в `assets/music/`:

| Трек у грі | Композиція |
| --- | --- |
| menu | «Carefree» |
| map | «Fluffing a Duck» |
| battle | «Sneaky Snitch» |
| boss | «Run Amok» |

«Carefree», «Fluffing a Duck», «Sneaky Snitch», «Run Amok» — Kevin MacLeod ([incompetech.com](https://incompetech.com))
Licensed under Creative Commons: By Attribution 4.0 License
<https://creativecommons.org/licenses/by/4.0/>

Ця ж атрибуція показана в грі на екрані «Титри».

Набір зібрано скриптом `tools/import_audio.py`.

## Шрифти

- Основний шрифт: [Rubik](https://fonts.google.com/specimen/Rubik) (SIL Open Font License 1.1), файли `assets/fonts/Rubik-Regular.ttf` і `Rubik-Bold.ttf`; текст ліцензії — `assets/fonts/OFL.txt`.
- Стрілки, π, Δ, ▼ та інші символи, яких немає в Rubik, малюються системним шрифтом: Segoe UI / Segoe UI Symbol (Windows), Arial або DejaVu Sans.

## Бібліотеки

| Бібліотека | Ліцензія |
| --- | --- |
| [pygame-ce](https://github.com/pygame-community/pygame-ce) | LGPL 2.1 |
| [pytest](https://pytest.org) | MIT |
| [PyInstaller](https://pyinstaller.org) | GPL 2.0 з винятком для збірок |
