"""Узгодження українських слів із числами."""


def plural(n, one, few, many):
    """Форма слова для числа n: plural(3, "карту", "карти", "карт") -> "карти"."""
    n = abs(n)
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def nerves(n):
    """«1 нерв», «3 нерви», «15 нервів». Для нечислового n (як «N» у довіднику) – «N нервів»."""
    if not isinstance(n, int):
        return f"{n} нервів"
    return f"{n} {plural(n, 'нерв', 'нерви', 'нервів')}"
