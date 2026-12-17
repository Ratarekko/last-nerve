from game.text import nerves


def choice_available(run, choice):
    req = choice.get("require", {})
    if run.money < req.get("money", 0):
        return False
    return True


def apply_ops(run, ops):
    texts = []
    pending = []
    log = []
    for op in ops:
        kind = op["op"]
        if kind == "nerves":
            if op["value"] >= 0:
                run.heal(op["value"])
                log.append(f"+{nerves(op['value'])}")
            else:
                run.damage(-op["value"])
                log.append(f"−{nerves(-op['value'])}")
                if run.nerves <= 0:
                    run.nerves = 1   # подія не вбиває – лише залишає на межі
        elif kind == "max_nerves":
            run.max_nerves = max(10, run.max_nerves + op["value"])
            run.nerves = max(1, min(run.max_nerves, run.nerves + op["value"]))
            sign = "+" if op["value"] >= 0 else ""
            log.append(f"{sign}{op['value']} до максимуму нервів")
        elif kind == "relic":
            if op["relic"] in run.relics:
                run.gain_money(40)
                log.append("+40 ₴ (така річ уже є)")
            else:
                run.add_relic(op["relic"])
                log.append(f"Нова річ: «{run.content.relics[op['relic']]['name']}»")
        elif kind == "remove_curses":
            before = len(run.deck)
            run.deck = [c for c in run.deck if run.content.cards[c["id"]]["type"] != "curse"]
            if before != len(run.deck):
                log.append(f"Прибрано прокльонів: {before - len(run.deck)}")
        elif kind == "money":
            if op["value"] >= 0:
                run.gain_money(op["value"])
                log.append(f"+{op['value']} ₴")
            else:
                run.money = max(0, run.money + op["value"])
                log.append(f"{op['value']} ₴")
        elif kind == "add_card":
            cid = op["card"]
            if cid == "random_rare":
                cid = run.rng.choice(run.content.card_pool(run.character, "rare"))
            run.add_card(cid, op.get("up", False))
            log.append(f"Нова карта: «{run.content.cards[cid]['name']}{'+' if op.get('up') else ''}»")
        elif kind == "upgrade_random":
            idx = run.upgradable_indices()
            run.rng.shuffle(idx)
            done = 0
            for i in idx:
                if done >= op.get("count", 1):
                    break
                n = run.upgrade_card(i)
                if n:
                    done += 1
                    log.append(f"Покращено: «{run.content.cards[run.deck[i]['id']]['name']}» ×{n}")
        elif kind == "relic_random":
            rid = run.random_relic()
            if rid:
                run.add_relic(rid)
                log.append(f"Нова річ: «{run.content.relics[rid]['name']}»")
            else:
                run.gain_money(50)
                log.append("+50 ₴")
        elif kind == "gamble":
            if run.rng.random() < op["chance"]:
                t, p, lg = apply_ops(run, op["win"])
                texts.append(op.get("win_text", ""))
            else:
                t, p, lg = apply_ops(run, op["lose"])
                texts.append(op.get("lose_text", ""))
            texts += t
            pending += p
            log += lg
        elif kind in ("remove_card", "upgrade_card", "card_reward"):
            pending.append(kind)
    return [t for t in texts if t], pending, log
