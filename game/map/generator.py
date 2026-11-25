import random

NODE_TYPES = ("battle", "elite", "event", "rest", "boss")
NODE_NAMES = {
    "battle": "Пара",
    "elite": "Модульна",
    "event": "Прогул",
    "rest": "Гуртожиток",
    "boss": "Бос",
}

STEPS = 10
LAYERS = STEPS        # сумісність зі старими назвами
MIDDLE = STEPS - 2    # стовпці між першою парою і гуртожитком

LANE_Y = {1: [0.5], 2: [0.25, 0.75], 3: [0.14, 0.5, 0.86]}
LANE_NAMES = {1: ["mid"], 2: ["class", "skip"], 3: ["class", "mid", "skip"]}

TYPE_WEIGHTS = {
    "class": {"battle": 62, "elite": 18, "rest": 12, "event": 8},
    "skip": {"event": 72, "battle": 14, "rest": 14},
    "mid": {"battle": 45, "event": 40, "rest": 15},
}
SEGMENTS = [  # (доріжок, довжина, вага)
    (2, 1, 3), (2, 2, 4), (2, 3, 3), (3, 1, 2), (3, 2, 2), (1, 1, 2),
]


def _plan(rng):
    cols = []
    while len(cols) < MIDDLE:
        left = MIDDLE - len(cols)
        options = [s for s in SEGMENTS if s[1] <= left]
        if cols and cols[-1]["lanes"] == 1:
            options = [s for s in options if s[0] > 1] or options
        if not cols:   # одразу після першої пари – розвилка
            options = [s for s in options if s[0] > 1]
        lanes, length, _ = rng.choices(options, [o[2] for o in options])[0]
        for i in range(length):
            cols.append({"lanes": lanes, "seg_start": i == 0, "cross": lanes > 1 and i > 0 and rng.random() < 0.45})
    return cols


def _connect(a, b, cross, rng):  # a, b — кількість вузлів у стовпцях
    na, nb = a, b
    if na == 1 or nb == 1:
        return [(i, j) for i in range(na) for j in range(nb)]
    if na == nb:
        edges = [(i, i) for i in range(na)]
        if cross:
            i = rng.randrange(na - 1)
            edges.append((i, i + 1) if rng.random() < 0.5 else (i + 1, i))
        return edges
    if na == 2 and nb == 3:
        return [(0, 0), (0, 1), (1, 2)] if rng.random() < 0.5 else [(0, 0), (1, 1), (1, 2)]
    if na == 3 and nb == 2:
        return [(0, 0), (1, 0), (2, 1)] if rng.random() < 0.5 else [(0, 0), (1, 1), (2, 1)]
    return [(i, j) for i in range(na) for j in range(nb)]


def generate(seed, chapter=1):
    rng = random.Random(f"{seed}-{chapter}")
    plan = [{"lanes": 1, "seg_start": True, "cross": False}] + _plan(rng) + \
           [{"lanes": 1, "seg_start": True, "cross": False}]
    layers = []
    for li, col in enumerate(plan):
        n = col["lanes"]
        layer = []
        for k in range(n):
            lane = LANE_NAMES[n][k]
            if li == 0:
                t = "battle"
            elif li == len(plan) - 1:
                t = "rest"
            else:
                w = dict(TYPE_WEIGHTS[lane])
                if li < 3:
                    w.pop("elite", None)
                    w.pop("rest", None)
                t = rng.choices(list(w), list(w.values()))[0]
            layer.append({
                "id": f"{li}-{k}", "layer": li, "type": t, "lane": lane,
                "x": (li + 0.5) / (len(plan) + 1),
                "y": LANE_Y[n][k] + rng.uniform(-0.03, 0.03),
                "next": [],
            })
        layers.append(layer)
    for li in range(len(layers) - 1):
        a, b = layers[li], layers[li + 1]
        for i, j in _connect(len(a), len(b), plan[li + 1]["cross"], rng):
            a[i]["next"].append(b[j]["id"])
    boss = {"id": "boss", "layer": len(layers), "type": "boss", "lane": "mid",
            "x": (len(plan) + 0.5) / (len(plan) + 1), "y": 0.5, "next": []}
    for n in layers[-1]:
        n["next"].append("boss")
    layers.append([boss])
    _fix_types(layers, rng)
    return {"seed": seed, "chapter": chapter, "layers": layers}


def _fix_types(layers, rng):
    nodes = {n["id"]: n for layer in layers for n in layer}
    middle = [n for layer in layers[1:-2] for n in layer]
    for n in (x for layer in layers for x in layer):
        for nid in n["next"]:
            m = nodes[nid]
            if n["type"] == "elite" and m["type"] == "elite":
                m["type"] = "battle"
            if n["type"] == "rest" and m["type"] == "rest" and m["layer"] < len(layers) - 2:
                m["type"] = "event"
    # щонайменше одна модульна і три прогули
    if not any(n["type"] == "elite" for n in middle):
        cand = [n for n in middle if n["layer"] >= 3 and n["lane"] != "skip"] or middle
        rng.choice(cand)["type"] = "elite"
    while sum(n["type"] == "event" for n in middle) < 3:
        cand = [n for n in middle if n["type"] == "battle"]
        if not cand:
            break
        rng.choice(cand)["type"] = "event"
    for n in middle:   # повторна перевірка після змін
        if n["type"] == "elite" and any(nodes[x]["type"] == "elite" for x in n["next"]):
            n["type"] = "battle"


def all_nodes(m):
    return {n["id"]: n for layer in m["layers"] for n in layer}


def available(m, current_id):
    if current_id is None:
        return [n["id"] for n in m["layers"][0]]
    return list(all_nodes(m)[current_id]["next"])
