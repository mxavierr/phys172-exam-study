"""Selection policies. Callers supply progress, the time and a seeded RNG."""
from __future__ import annotations

import random
from dataclasses import dataclass

from . import content
from .families import by_seat, pf_seats
from .topics import BY_CODE, MOCK_SEATS, STUDY_ORDER, TOPICS

REVIEW_SCHEDULE = [("q", 4), ("q", 8), ("q", 15), ("d", 1), ("d", 3)]
DAY = 86400.0


ALL_SECTIONS = (1, 2, 3)  # topics.PERIODS: Module 1 / Exam 1, Module 2 / Exam 2, Module 3 / Exam 3 + final-only


def section_seats(sections) -> list[int]:
    """Practice-final problems whose slot belongs to one of the selected sections, in order."""
    return [s for s in range(1, len(MOCK_SEATS) + 1) if BY_CODE[MOCK_SEATS[s - 1]].period in sections]


def section_topics(sections) -> set[str]:
    return {t.code for t in TOPICS if t.period in sections}


@dataclass(frozen=True)
class StudySnapshot:
    mastery: dict[str, dict]
    lever_estimates: dict[int, float]
    reviews: list[dict]
    recent: list[str]
    next_q: int
    sections: tuple[int, ...] = ALL_SECTIONS


def review_deadline(stage: int, miss_q: int, miss_at: float, *,
                    reviewed_q: int | None = None, reviewed_at: float | None = None
                    ) -> tuple[int | None, float | None] | None:
    """Return the stage deadline, keeping late reviews spaced from the latest success."""
    if stage >= len(REVIEW_SCHEDULE):
        return None
    kind, offset = REVIEW_SCHEDULE[stage]
    if kind == "q":
        due_q = miss_q + offset
        return (max(due_q, reviewed_q + 4) if reviewed_q is not None else due_q), None
    due_at = miss_at + offset * DAY
    return None, (max(due_at, reviewed_at + DAY) if reviewed_at is not None else due_at)


def is_due(row, next_q: int, now: float) -> bool:
    return (row["due_q"] is not None and row["due_q"] <= next_q) or (
        row["due_at"] is not None and row["due_at"] <= now)


# ---------- easiest-first study order ----------
LEVER0_MASTERED, TWEAK_MASTERED, MIN_ATTEMPTS = 0.80, 0.70, 2
NEXT_RANK_SHARE = 0.25  # easiest-first: share of picks that preview the next rank


def study_progress(mm: dict[str, dict]) -> list[dict]:
    """Per study rank: family (archetypes whose PF set meets the rank's PFs), built?, mastered?, lever-0 / tweak mastery.
    Mastered = every lever-0 archetype has m >= 0.80 and every tweak (lever > 0) has n >= 2, lever-0 ones n >= 2 too,
    and the tweaks' mean m >= 0.70. Mastery means are None when the family has no archetype of that kind."""
    out = []
    for rank, pfs, label in STUDY_ORDER:
        fam = [a for a in content.ARCHETYPES.values() if pf_seats(a.id) & set(pfs)]
        l0 = [a for a in fam if a.lever == 0]
        tw = [a for a in fam if a.lever > 0]
        mean = lambda xs: round(sum(mm[a.id]["m"] for a in xs) / len(xs), 4) if xs else None  # noqa: E731
        ok = (all(mm[a.id]["m"] >= LEVER0_MASTERED for a in l0)
              and (not tw or sum(mm[a.id]["m"] for a in tw) / len(tw) >= TWEAK_MASTERED)
              and all(mm[a.id]["n"] >= MIN_ATTEMPTS for a in fam))
        out.append({"rank": rank, "label": label, "pf": pfs, "built": bool(fam), "mastered": bool(fam) and ok,
                    "lever0": mean(l0), "tweaks": mean(tw), "_fam": [a.id for a in fam],
                    "_l0": [a.id for a in l0], "_tw": [a.id for a in tw]})
    return out


def scoped_progress(mm: dict[str, dict], sections=ALL_SECTIONS) -> list[dict]:
    """The study ranks inside the selected sections, in easiest-first order."""
    seats = set(section_seats(sections))
    return [r for r in study_progress(mm) if set(r["pf"]) & seats]


def study_view(mm: dict[str, dict], sections=ALL_SECTIONS) -> dict:
    prog = scoped_progress(mm, sections)
    pos, cur = next(((i, r) for i, r in enumerate(prog, 1) if r["built"] and not r["mastered"]), (0, None))
    strip = [{k: v for k, v in r.items() if not k.startswith("_")} for r in prog]
    return {"current": ({k: v for k, v in cur.items() if not k.startswith("_")} | {"of": len(prog), "step": pos})
            if cur else None, "ranks": strip}


def pick_study(snapshot: StudySnapshot, rng: random.Random, skipped: set[str], now: float) -> tuple[str, bool] | None:
    ranks = scoped_progress(snapshot.mastery, snapshot.sections)
    step = next((r for r in ranks if r["built"] and not r["mastered"]), None)
    if step is None:
        return None
    eligible, due = automatic_pool(snapshot, set(content.ARCHETYPES) - skipped, now)
    fam = [i for i in step["_fam"] if i in eligible]
    if due:
        return due[0]["archetype"], True
    # Mix the step's near-copies and tweaks (near-copies x1.5); about 1 pick in 4 previews the next built unmastered
    # rank, so one missed type does not monopolise the queue.
    weight: dict[str, float] = {}
    for i in fam:
        bar = LEVER0_MASTERED if i in step["_l0"] else TWEAK_MASTERED
        if snapshot.mastery[i]["m"] < bar or snapshot.mastery[i]["n"] < MIN_ATTEMPTS:
            weight[i] = max(0.05, 1 - snapshot.mastery[i]["m"]) * (1.5 if i in step["_l0"] else 1.0)
    if not weight:  # each is practised but the tweak mean is under 0.70: the weakest tweaks
        weight = {i: max(0.05, 1 - snapshot.mastery[i]["m"]) for i in step["_tw"] if i in fam}
    nxt = next((r for r in ranks if r["built"] and not r["mastered"] and r["rank"] > step["rank"]), None)
    ahead = [i for i in (nxt["_fam"] if nxt else []) if i in eligible]
    if ahead and (not weight or rng.random() < NEXT_RANK_SHARE):
        weight = {i: max(0.05, 1 - snapshot.mastery[i]["m"]) for i in ahead}
    cands = list(weight)
    if not cands:
        return None
    return rng.choices(cands, weights=[weight[i] for i in cands], k=1)[0], False


# ---------- selection ----------
def automatic_pool(snapshot: StudySnapshot, ids: set[str], now: float) -> tuple[set[str], list]:
    """Exclude cooling reviews and recent templates whenever other material is available."""

    next_q = snapshot.next_q
    recent = snapshot.recent
    reviews = [r for r in snapshot.reviews if r["archetype"] in ids]
    cooling = {r["archetype"] for r in reviews if not is_due(r, next_q, now)}
    ready = ids - cooling
    spaced = ready - set(recent[-2:])
    last_seats = pf_seats(recent[-1]) if recent and recent[-1] in content.ARCHETYPES else set()
    varied = {i for i in spaced if not (pf_seats(i) & last_seats)}
    due = [r for r in reviews if r["archetype"] in spaced]
    due.sort(key=lambda r: (r["miss_at"], r["miss_q"], r["archetype"]))
    return varied or spaced or ready, due


EXAM_FIX_STREAK = 2  # correct answers in a row that clear a problem missed in the pass


def exam_seats(exam: dict, sections=ALL_SECTIONS) -> tuple[list[int], list[int], list[int]]:
    """Within the selected sections: (not yet answered in the pass, missed in the pass, missed and since fixed).
    Results for problems outside the sections are kept and count again when their section is selected."""
    results, fix = exam.get("results", {}), exam.get("fix", {})
    scope = section_seats(sections)
    remaining = [s for s in scope if str(s) not in results]
    missed = [s for s in scope if str(s) in results and not results[str(s)]["correct"]]
    fixed = [s for s in missed if fix.get(str(s), 0) >= EXAM_FIX_STREAK]
    return remaining, missed, fixed


def pick_exam(snapshot: StudySnapshot, rng: random.Random, skip: str | None, now: float,
              exam: dict) -> tuple[str, bool, str, dict | None]:
    """Exam Review. Pass: every practice-final standard problem once, in order 1-30, with no reviews mixed in.
    Then: only the problems missed in the pass, round-robin; a miss brings back the standard problem with new
    numbers, a correct answer moves on to one of its tweaks; EXAM_FIX_STREAK correct in a row clears the problem.
    Returns (archetype, is_review, reason, tag); the tag rides with the issued question so its answer is recorded."""
    skipped = set((skip or "").split(",")) - {""}
    families = by_seat()
    remaining, missed, fixed = exam_seats(exam, snapshot.sections)
    standard = {s: [a for a in families[s] if a.lever == 0] for s in families}
    remaining = [s for s in remaining if standard[s]]
    if remaining:
        # Skip moves to the next problem; a skipped one stays in the pass and comes back after the rest.
        deferred = {arch: i for i, arch in enumerate(exam.get("deferred", []))}
        seat = min(remaining, key=lambda s: deferred.get(standard[s][0].id, -1))
        scope = section_seats(snapshot.sections)
        done = sum(1 for s in scope if str(s) in exam.get("results", {}))
        return (standard[seat][0].id, False, f"Exam pass · Practice Final {seat} · {done + 1} of {len(scope)}",
                {"pass": exam.get("id"), "phase": "pass", "seat": seat})
    open_seats = [s for s in missed if s not in fixed and families[s]]
    if open_seats:
        fix = exam.get("fix", {})

        def pool(s: int) -> list:
            tweaks = [a for a in families[s] if a.lever > 0]
            return tweaks if fix.get(str(s), 0) > 0 and tweaks else (standard[s] or list(families[s]))

        usable = [s for s in open_seats if any(a.id not in skipped for a in pool(s))] or open_seats
        last = exam.get("last_seat")
        others = [s for s in usable if s != last] or usable
        seat = next((s for s in others if last is None or s > last), others[0])
        cands = [a for a in pool(seat) if a.id not in skipped] or pool(seat)
        fewest = min(snapshot.mastery[a.id]["n"] for a in cands)
        a = rng.choice([a for a in cands if snapshot.mastery[a.id]["n"] == fewest])
        left = len(open_seats)
        return (a.id, False, f"Missed in the pass · Practice Final {seat} · {left} left",
                {"pass": exam.get("id"), "phase": "fix", "seat": seat})
    a, review = pick_archetype(snapshot, rng, skip=skip, now=now)
    return a, review, "Scheduled review" if review else "Mixed practice", None


def warmup_pool(cands: list) -> list:
    """Standard (lever 0) items up to difficulty 1.6, or the topic's easiest standard item if none is that easy;
    a topic with no standard items (DBL) gives its easiest item."""
    from .difficulty import DIFFICULTY
    d = lambda a: DIFFICULTY.get(a.id, 2.0)
    pool = [a for a in cands if a.lever == 0] or cands
    cut = max(1.6, min(d(a) for a in pool))
    return [a for a in pool if d(a) <= cut]


def pick_archetype(snapshot: StudySnapshot, rng: random.Random, *, now: float, topic: str | None = None,
                   force: str | None = None, lever: int | None = None, skip: str | None = None,
                   easy: bool = False, study: bool = False, include_due: bool = True) -> tuple[str, bool]:
    """Returns (archetype id, is_review). Weight = (1 - mastery) x recency x exam weight x lever weakness."""
    if force and force in content.ARCHETYPES:
        return force, False
    # An explicitly chosen topic overrides the section selection; otherwise only the selected sections are drawn.
    allowed = {topic} if topic else section_topics(snapshot.sections)
    cands = [a for a in content.ARCHETYPES.values() if a.topic in allowed and lever in (None, a.lever)]
    if not cands and topic is None:
        cands = [a for a in content.ARCHETYPES.values() if lever in (None, a.lever)]
    if not cands:
        raise LookupError(f"no archetypes for topic {topic} lever {lever}")
    skipped = set((skip or "").split(",")) - {""}  # types skipped since the last answer (comma list)
    if skipped and any(a.id not in skipped for a in cands):  # "Skip" moves on, even past a due review
        cands = [a for a in cands if a.id not in skipped]
    if easy:  # warm-up: technique on the easiest standard items of the topic; no reviews, no weighting
        return rng.choice(warmup_pool(cands)).id, False
    if study and topic is None and lever is None:  # pinned topic/lever/archetype override the study order
        picked = pick_study(snapshot, rng, skipped, now)
        if picked:
            return picked
    ids = {a.id for a in cands}
    eligible, due = automatic_pool(snapshot, ids, now)
    if due and not include_due:
        due_ids = {r["archetype"] for r in due}
        ordinary, _ = automatic_pool(snapshot, ids - due_ids, now)
        if ordinary:
            eligible, due = ordinary, []
    if due:
        return due[0]["archetype"], True
    # A narrow filter can exhaust its pool. Fall back to the chosen scope.
    cands = [a for a in cands if a.id in eligible] or cands
    next_q = snapshot.next_q

    weights = []
    for a in cands:
        m = snapshot.mastery[a.id]
        last = m["last_q"]
        k = (next_q - last) if last is not None else None
        recency = 1.0 if k is None else max(0.02, 1 - 0.5 ** max(k - 1, 0))  # just answered: (almost) never next
        exam_w = BY_CODE[a.topic].weight / len(content.by_topic(a.topic))
        lever_w = 0.5 + (1 - snapshot.lever_estimates[a.lever])
        weights.append(max(0.05, 1 - m["m"]) * recency * exam_w * lever_w)
    return rng.choices([a.id for a in cands], weights=weights, k=1)[0], False
