def lerp(a, b, t):
    return a + (b - a) * t


def ease_out_back(t):
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


class Timer:

    def __init__(self):
        self.items = []

    def after(self, delay, fn):
        self.items.append([delay, fn])

    def update(self, dt):
        for item in list(self.items):
            item[0] -= dt
            if item[0] <= 0:
                self.items.remove(item)
                item[1]()

    def busy(self):
        return bool(self.items)
