import pytest

from game.map import generator


def _incoming(layers):
    return {nid for layer in layers for n in layer for nid in n["next"]}


@pytest.mark.parametrize("seed", range(40))
def test_structure(seed):
    layers = generator.generate(seed, 1)["layers"]
    assert len(layers) == generator.STEPS + 1
    assert [n["type"] for n in layers[-1]] == ["boss"]
    assert [n["type"] for n in layers[0]] == ["battle"]
    assert [n["type"] for n in layers[-2]] == ["rest"]
    inc = _incoming(layers)
    for li, layer in enumerate(layers[:-1]):
        assert 1 <= len(layer) <= 3
        for n in layer:
            assert n["next"], f"вузол {n['id']} без виходу"
            if li:
                assert n["id"] in inc, f"у вузол {n['id']} немає входу"


@pytest.mark.parametrize("seed", range(40))
def test_edges_do_not_cross(seed):
    layers = generator.generate(seed, 2)["layers"]
    for a, b in zip(layers, layers[1:]):
        ia = {n["id"]: i for i, n in enumerate(a)}
        ib = {n["id"]: i for i, n in enumerate(b)}
        edges = [(ia[n["id"]], ib[t]) for n in a for t in n["next"]]
        for a1, b1 in edges:
            for a2, b2 in edges:
                assert not (a1 < a2 and b1 > b2)


def test_forks_split_and_merge_in_different_ways():
    seen = {"three": 0, "long": 0, "merge": 0, "cross": 0}
    for seed in range(60):
        layers = generator.generate(seed, 1)["layers"]
        sizes = [len(layer) for layer in layers]
        assert sizes.count(1) < len(sizes) - 3, "занадто мало розвилок"
        seen["three"] += 3 in sizes
        seen["merge"] += any(s == 1 for s in sizes[2:-2])
        seen["long"] += any(sizes[i] > 1 and sizes[i + 1] == sizes[i] for i in range(len(sizes) - 1))
        seen["cross"] += any(len(n["next"]) > 1 for layer in layers[1:-2] for n in layer
                             if len(layer) > 1 and len(layers[layer[0]["layer"] + 1]) > 1)
    assert all(v >= 5 for v in seen.values()), seen


def test_same_seed_same_map():
    assert generator.generate(123, 1) == generator.generate(123, 1)
    assert generator.generate(123, 1) != generator.generate(124, 1)


def test_node_rules():
    for seed in range(80):
        m = generator.generate(seed, 3)
        nodes = generator.all_nodes(m)
        middle = [n for layer in m["layers"][1:-2] for n in layer]
        for layer in m["layers"][:3]:
            assert all(n["type"] != "elite" for n in layer)
        for n in nodes.values():
            if n["type"] == "elite":
                assert all(nodes[x]["type"] != "elite" for x in n["next"])
        assert sum(n["type"] == "event" for n in middle) >= 3
        assert "shop" not in {n["type"] for n in nodes.values()}


def test_skip_lane_is_mostly_events():
    skip = [n for s in range(60) for layer in generator.generate(s, 1)["layers"] for n in layer
            if n["lane"] == "skip"]
    assert sum(n["type"] == "event" for n in skip) / len(skip) > 0.55


def test_available_nodes():
    m = generator.generate(5, 1)
    first = generator.available(m, None)
    assert first == [n["id"] for n in m["layers"][0]]
    assert generator.available(m, first[0]) == [n["id"] for n in m["layers"][1]]
