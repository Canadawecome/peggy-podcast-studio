"""Transparent editorial scores for spoken English. No percentile or per-episode quota."""
from collections import Counter
import re

DEFAULT_MIN = 70
BANDS = ("90–100", "80–89", "70–79", "0–69")
LABELS = {"hook": "Câu mở", "flow": "Mạch kể", "engagement": "Sức hút", "ending": "Câu chốt"}
WEIGHTS = dict(hook=30, flow=25, engagement=25, ending=20)


def threshold(value):
    if not re.fullmatch(r"[0-9]{1,3}", str(value)) or not 0 <= int(value) <= 100:
        raise ValueError("Điểm sàn phải là số nguyên từ 0 đến 100.")
    return int(value)


def band(score):
    score = threshold(score)
    return BANDS[0 if score >= 90 else 1 if score >= 80 else 2 if score >= 70 else 3]


def breakdown(score):
    if score.get("version") != 3:
        return ""
    fields = [f"{LABELS[key]} {score[key]}/{limit}" for key, limit in WEIGHTS.items()]
    if score["penalty"]:
        fields.append(f"Trừ {score['penalty']}")
    return " · ".join(fields)


def grade(text, plan, base):
    """Score the actual moved opener and edited speech, before encoding or committing."""
    import editor
    import peggy_v2 as v2
    import studio_edit as st

    opening, last = plan["opening"], plan["closing"]
    lead = plan.get("first_three_seconds") or " ".join(opening.split()[:8])
    words = text.split()
    body = " ".join(words[len(opening.split()):])
    body_terms = editor.terms(body)
    anchors = editor.terms(opening) & body_terms
    arc = v2.structure(text)
    kind = plan.get("opening_profile", {}).get("kind")
    if kind not in v2.WINDOWS:
        kind = arc["kind"]
    # A topic must be understandable in isolation. Generic questions are weak hooks.
    premise = v2.value(opening, body_terms, kind)
    hook = min(30, max(0, round(1.15 * premise + min(8, max(0, st.impact(lead))) +
                                 3 * bool(anchors) + 2 * bool(2 <= plan["opening_seconds"] <= 7))))
    if v2.FILL.match(opening) or v2.SOFT.match(opening):
        hook = min(10, hook)
    if v2.DEPEND.match(opening) and not anchors:
        hook = min(12, hook)

    # Both speakers need a thread in common. A transition alone is not a payoff.
    parts = [editor.terms(" ".join(words[len(words)*i//3:len(words)*(i+1)//3])) for i in range(3)]
    bridges = sum(bool(a & b) for a, b in zip(parts, parts[1:]))
    flow = (4 * bridges + min(6, base["coherence"]) + 4 * arc["turn"] +
            4 * bool(anchors) + 3 * (not base["shift"]))
    detail = bool(st.numbers(text) or st.NAMED.search(text) or st.hd.DETAIL.search(text))
    # Storytelling, practical advice, comedy and debate can all engage independently.
    signals = [bool(rx.search(text)) for rx in (v2.HEART, v2.CONFLICT, v2.GUIDE,
                                               v2.JOKE, v2.SHOCK, v2.NARRATE)]
    tension = bool(v2.TURN.search(body) and v2.TELL.search(text))
    engagement = min(25, 4 * detail + 4 * tension + 4 * st.strong_question(text) +
                     min(7, 3 * sum(signals)) + min(8, round((base["emotion"] + base["discussion"]) / 4)))
    callback = bool(editor.terms(" ".join(words[-28:])) & editor.terms(" ".join(words[:32])))
    ending = (7 * st.clean_end(last) + 5 * base["payoff"] + 4 * arc["finish"] + 4 * callback)
    if v2.FILL.match(last) or not st.clean_end(last):
        ending = min(6, ending)

    penalty = base["penalty"]
    terms = [st.norm(w) for w in words]
    repeats = sum(n-1 for n in Counter(zip(terms, terms[1:], terms[2:], terms[3:])).values())
    if repeats > len(terms) * .12:
        penalty += 15
    if plan.get("reading", {}).get("percent", 0) > 40:
        penalty += 4
    if plan.get("ending_review"):
        penalty += 4
    total = max(0, min(100, hook + flow + engagement + ending - penalty))
    return dict(version=3, total=total, band=band(total), hook=hook, flow=flow,
                engagement=engagement, ending=ending, penalty=penalty, anchors=sorted(anchors),
                turn=arc["turn"], payoff=base["payoff"], shift=base["shift"], bleeps=base["bleeps"])


def order(jobs, minimum, cap=None, include_review=False):
    """Assign one outcome per valid candidate and rank before applying any explicit ceiling."""
    def key(job):
        p = job[2]
        s = p["studio"]["score"]
        return -s["total"], -s["hook"], -s["ending"], p["start"]

    ranked = sorted(jobs, key=key)
    kept = 0
    for index, (_, _, pick, _) in enumerate(ranked, 1):
        plan = pick["studio"]
        score = plan["score"]
        score["band"] = band(score["total"])
        pick.update(rank=index, min_score=minimum, clip=f"Clip-{index:02}")
        if plan["hold"] and not include_review:
            status = "hold"
        elif score["total"] < minimum:
            status = "below_score"
        elif cap is not None and kept >= cap:
            status = "over_limit"
        else:
            status = "selected"
            kept += 1
        pick["status"] = status
    return ranked
