"""The paper's own figure: every held pull request a line, from the moment its checks were held to the moment they were started.
It is registered beside the kinds of the paper kit when `build.py` runs; the kit itself is not changed."""
from kit.figures.canvas import text_width, wrap
from kit.figures.parts import need
from kit.figures.signature import check_cases, foot
from kit.figures import theme as T

L, S, N, B = T.SIZE["label"], T.SIZE["small"], T.SIZE["name"], T.SIZE["big"]


def waiting(c, d):
    check_cases(d)
    cases, end = d["cases"], d["end"]
    need([g["state"] for g in d["groups"]] == d["order"], "one group for each state, in their order")
    need(all(0 <= e["days"] <= end for e in cases), "a line ends beyond the axis")
    y = 0
    for t in wrap(d["lead"], c.w, N, 600):
        c.text(0, y + 11, t, "name", 600)
        y += 17
    for t in wrap(d["how"], c.w, L) if d["how"] else []:
        c.text(0, y + 11, t, color="body")
        y += 15.5
    y += 12
    x0, x1 = 2, c.w - 2
    at = lambda v: x0 + v / end * (x1 - x0)
    pitch = d["pitch"][0 if c.narrow else 1]
    c.text(0, y + 9, d["from_label"], weight=600)
    c.text(c.w, y + 9, d["to_label"], weight=600, anchor="end")
    y += 17
    top, bars = y, []
    for g in d["groups"]:
        ids = sorted((i for i, e in enumerate(cases) if e["state"] == g["state"]), key=lambda i: cases[i]["days"])
        st, high = d["states"][g["state"]], pitch * len([1 for e in cases if e["state"] == g["state"]])
        big = 24 if c.narrow else 30
        num = str(len(ids))
        nw = text_width(num, big, 600)

        def words(x, y, room):
            """The number and what it counts; returns where the words end."""
            c.text(x, y + big * .74, num, big, 600, "alert" if st["style"] == "alert" else "ink")
            lab = wrap(st["label"], room - nw - 8, N, 600)
            for q, t in enumerate(lab):
                c.text(x + nw + 8, y + big * .74 - (8 if len(lab) > 1 else 0) + 16 * q, t, "name", 600)
            y += big * .74 + 16 * (len(lab) - 1) - (8 if len(lab) > 1 else 0) + 4
            for t in wrap(g["note"], room, S):
                c.text(x, y + 13, t, "small", color="body")
                y += 13.5
            return y + 4

        c.line(0, y, c.w, y, "ink", 1.2)
        y += 11
        # a block whose lines leave room above their right half takes its words there
        x = c.w * (.2 if c.narrow else .16)
        lines_there = sum(at(cases[i]["days"]) > x - 8 for i in ids) * pitch
        if high - lines_there > (40 if c.narrow else 54):
            words(x, y + 2, c.w - x)
        else:
            y = words(0, y, c.w) + 8
        y0 = y
        for i in ids:
            e = cases[i]
            yl, xe = y + pitch / 2, max(at(e["days"]), x0 + 1.4)
            c.case(i, x0, yl, xe, yl, cls="ln")
            c.line(x0, yl, xe, yl, st["style"], pitch * 1.12)
            c.end()
            y += pitch
        bars.append([(cases[i]["days"], y0 + pitch * k) for k, i in enumerate(ids)] + [(end + 1, y)])
        y += 11
    c.line(0, y, c.w, y, "ink", 1.2)
    xk = max(at(d["checks_days"]), x0 + 1.1)
    c.rect(x0 - .4, y + 9, xk - x0 + .4, 24, "s1")
    xt = x0 + 10
    c.text(xt, y + 19, d["checks_label"], "name", 600)
    for q, t in enumerate(wrap(d["checks_note"], c.w - xt, S)):
        c.text(xt, y + 33 + 13.5 * q, t, "small", color="body")
    y += 44 + 13.5 * q
    for v in d["ticks"]:
        c.line(at(v), y, at(v), y + 4, "line2")
        lab = f"{v}" + (" days" if v == d["ticks"][-1] else "")
        if v:  # "held" stands at the start; a 0 so near the 1 would read as 01
            c.text(at(v), y + 16, lab, "small", color="muted", anchor="end" if v == end else "middle")
        if 0 < v < end:
            for b in bars:  # a white cut where a line of this block is that long
                c.line(at(v), next(yl for t, yl in b if t >= v), at(v), b[-1][1] + .5, "surface", .9)
    c.line(x0, y, x1, y, "line2")
    c.h = foot(c, d, y + 28)


def social(c, d, x, y, w, h):
    cases = d["cases"]
    n = lambda *s: sum(e["state"] in s for e in cases)
    never = [s for s in d["order"] if d["states"][s]["style"] == "alert"]
    c.text(x, y + 24, d["social"]["lead"], 25, 600)
    y, h = y + 52, h - 52
    order = sorted(cases, key=lambda e: (d["states"][e["state"]]["style"] == "alert", e["days"]))
    gap, p = 74, (h - 74 * 2 + 30) / len(cases)
    k = 0
    for style, words in (("trace", d["social"]["started"]), ("alert", d["social"]["never"])):
        part = [e for e in order if d["states"][e["state"]]["style"] == style]
        a = c.text(x, y + 28, str(len(part)), 40, 600, "alert" if style == "alert" else "ink")
        c.text(x + a + 14, y + 28, words, 25, 500)
        y += 42
        for e in part:
            c.line(x, y + p / 2, x + max(e["days"] / d["end"] * w, 2), y + p / 2, style, p * 1.12)
            y += p
        y += gap - 42
        k += 1


def register():
    from kit import render, social as kit_social
    from kit.figures import signature, templates
    import kit.figures as figures
    for table in (templates.KINDS, signature.KINDS, figures.KINDS):
        table["waiting"] = waiting
    signature.EXPLORE.add("waiting")
    assert "waiting" in render.EXPLORE
    kit_social.KINDS["waiting"] = social
