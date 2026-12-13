"""Mastery (Elo-style), weakness-weighted selection, spaced review, issuing + grading.
Same engine as the reference app, plus twist tagging (variant, lever) and per-lever statistics."""
from __future__ import annotations

import json
import math
import random
import re
import sqlite3
import time
import uuid

from . import content, families, saved_payloads, scheduler, teaching, videos
from .db import get_state, set_state, transaction
from .topics import BY_CODE, LEVER_SEED, LEVERS, MOCK_SEATS, PART_PAIRS, TOPICS, archetype_seed

LETTERS = "ABCDE"


# ---------- mastery ----------
def logit(p: float) -> float:
    p = min(max(p, 0.05), 0.95)
    return math.log(p / (1 - p))


def sigmoid(r: float) -> float:
    return 1 / (1 + math.exp(-r))


def k_factor(n: int) -> float:
    return max(0.35, 1.2 / (1 + n / 8))


def overrides(con) -> dict:
    return get_state(con, "seed_overrides", {}) or {}


def ensure_mastery(con: sqlite3.Connection) -> None:
    o = overrides(con)
    for a in content.ARCHETYPES.values():
        con.execute("INSERT OR IGNORE INTO mastery(archetype, topic, rating) VALUES(?,?,?)",
                    (a.id, a.topic, logit(archetype_seed(a.topic, a.lever, o))))


def mastery_map(con: sqlite3.Connection) -> dict[str, dict]:
    ensure_mastery(con)
    return {r["archetype"]: dict(r) | {"m": sigmoid(r["rating"])}
            for r in con.execute("SELECT * FROM mastery")}


def update_mastery(con: sqlite3.Connection, archetype: str, correct: bool, qnum: int | None) -> dict:
    ensure_mastery(con)
    row = con.execute("SELECT * FROM mastery WHERE archetype=?", (archetype,)).fetchone()
    p = sigmoid(row["rating"])
    rating = row["rating"] + k_factor(row["n"]) * ((1.0 if correct else 0.0) - p)
    streak = row["streak"] + 1 if correct else 0
    con.execute(
        """UPDATE mastery SET rating=?, n=n+1, n_correct=n_correct+?, streak=?,
           best_streak=MAX(best_streak, ?), last_q=COALESCE(?, last_q), updated_at=? WHERE archetype=?""",
        (rating, int(correct), streak, streak, qnum, time.time(), archetype),
    )
    return {"before": p, "after": sigmoid(rating), "streak": streak}


def topic_rings(con: sqlite3.Connection) -> list[dict]:
    mm = mastery_map(con)
    out = []
    for t in TOPICS:
        archs = content.by_topic(t.code)
        if archs:
            m = sum(mm[a.id]["m"] for a in archs) / len(archs)
            n = sum(mm[a.id]["n"] for a in archs)
        else:
            m, n = t.seed, 0
        out.append({"code": t.code, "name": t.name, "mastery": round(m, 4), "n": n, "num": t.num,
                    "sections": t.sections, "archetypes": len(archs), "period": t.period})
    return out


def lever_stats(con: sqlite3.Connection) -> list[dict]:
    """Accuracy by lever over every attempt (drill + mock), smoothed toward the starting seed."""
    o = overrides(con).get("levers", {})
    rows = {r["lever"]: r for r in con.execute(
        "SELECT lever, COUNT(*) n, COALESCE(SUM(correct),0) c FROM attempts WHERE mode IN ('drill', 'mock') AND choice BETWEEN 0 AND 4 GROUP BY lever")}
    out = []
    for lv, name in LEVERS.items():
        r = rows.get(lv)
        n, c = (r["n"], r["c"]) if r else (0, 0)
        seed = float(o.get(str(lv), LEVER_SEED[lv]))
        out.append({"lever": lv, "name": name, "n": n, "correct": c,
                    "acc": round(c / n, 4) if n else None, "est": round((c + 4 * seed) / (n + 4), 4)})
    return out


# ---------- review ----------
def _schedule(con, archetype: str, stage: int, miss_q: int, miss_at: float, *,
              reviewed_q: int | None = None, reviewed_at: float | None = None) -> None:
    deadline = scheduler.review_deadline(stage, miss_q, miss_at, reviewed_q=reviewed_q, reviewed_at=reviewed_at)
    if deadline is None:
        con.execute("DELETE FROM review WHERE archetype=?", (archetype,))
        return
    due_q, due_at = deadline
    con.execute(
        """INSERT INTO review(archetype, stage, miss_q, miss_at, due_q, due_at) VALUES(?,?,?,?,?,?)
           ON CONFLICT(archetype) DO UPDATE SET stage=excluded.stage, miss_q=excluded.miss_q,
           miss_at=excluded.miss_at, due_q=excluded.due_q, due_at=excluded.due_at""",
        (archetype, stage, miss_q, miss_at, due_q, due_at),
    )


def update_review(con, archetype: str, correct: bool, qnum: int, now: float) -> None:
    row = con.execute("SELECT * FROM review WHERE archetype=?", (archetype,)).fetchone()
    if not correct:
        _schedule(con, archetype, 0, qnum, now)
    elif row is not None and scheduler.is_due(row, qnum, now):
        _schedule(con, archetype, row["stage"] + 1, row["miss_q"], row["miss_at"],
                  reviewed_q=qnum, reviewed_at=now)


def exam_state(con) -> dict:
    """The current Exam Review pass: results per practice-final seat, then the fix streaks of the missed ones."""
    st = get_state(con, "exam_pass")
    if not st:
        st = new_exam_pass(con)
    return st


def new_exam_pass(con) -> dict:
    st = {"id": uuid.uuid4().hex[:12], "started_at": time.time(), "results": {}, "fix": {}, "last_seat": None,
          "completed_at": None}
    set_state(con, "exam_pass", st)
    return st


def record_exam(con, tag: dict, correct: bool, guided: bool) -> None:
    """Record an Exam Review answer. In the pass only the first answer to each problem counts, and help (a hint
    or worked example) counts as a miss. While fixing misses, a correct answer extends the streak and anything
    else resets it."""
    st = exam_state(con)
    if tag.get("pass") != st["id"]:
        return
    seat = str(tag["seat"])
    if tag["phase"] == "pass":
        if seat in st["results"]:
            return
        st["results"][seat] = {"correct": correct and not guided, "guided": guided}
        if len(st["results"]) == len(MOCK_SEATS):
            st["completed_at"] = time.time()
    else:
        st["fix"][seat] = st["fix"].get(seat, 0) + 1 if correct and not guided else 0
        st["last_seat"] = int(seat)
    set_state(con, "exam_pass", st)


def exam_progress(con) -> dict:
    st = exam_state(con)
    results = st["results"]
    chosen = sections(con)
    scope = scheduler.section_seats(chosen)
    remaining, missed, fixed = scheduler.exam_seats(st, chosen)
    phase = "pass" if remaining else ("fix" if set(missed) - set(fixed) else "done")
    seats = lambda f: [s for s in scope if str(s) in results and f(results[str(s)])]  # noqa: E731
    return {
        "phase": phase, "total": len(scope), "seats": scope,
        "answered": seats(lambda r: True), "correct": seats(lambda r: r["correct"]),
        "missed": missed, "guided": seats(lambda r: r["guided"]), "fixed": fixed,
        "streaks": {s: st["fix"].get(str(s), 0) for s in missed}, "fixStreak": scheduler.EXAM_FIX_STREAK,
    }


def study_step(con) -> dict | None:
    return next((r for r in scheduler.study_progress(mastery_map(con)) if r["built"] and not r["mastered"]), None)


def _study_snapshot(con) -> scheduler.StudySnapshot:
    return scheduler.StudySnapshot(
        mastery=mastery_map(con),
        lever_estimates={row["lever"]: row["est"] for row in lever_stats(con)},
        reviews=[dict(row) for row in con.execute("SELECT * FROM review")],
        recent=get_state(con, "recent", []),
        next_q=get_state(con, "qcount", 0) + 1,
        sections=tuple(sections(con)),
    )


def sections(con) -> list[int]:
    """The sections (topics.PERIODS) selected for practice; all three by default."""
    return get_state(con, "sections", list(scheduler.ALL_SECTIONS))


def set_sections(con, chosen: list[int]) -> list[int]:
    chosen = sorted(set(chosen))
    if not chosen or not set(chosen) <= set(scheduler.ALL_SECTIONS):
        raise ValueError("choose at least one of sections 1, 2, 3")
    set_state(con, "sections", chosen)
    return chosen


def pick_archetype(con, rng: random.Random, topic: str | None = None, force: str | None = None,
                   now: float | None = None, lever: int | None = None, skip: str | None = None,
                   easy: bool = False, study: bool = False) -> tuple[str, bool]:
    return scheduler.pick_archetype(_study_snapshot(con), rng, topic=topic, force=force,
                                    now=time.time() if now is None else now, lever=lever, skip=skip,
                                    easy=easy, study=study)


def pick_exam(con, rng: random.Random, skip: str | None, now: float) -> tuple[str, bool, str, dict | None]:
    st = exam_state(con)
    # Keep skipped standard problems at the back of this pass, including after reload.
    if skip:
        deferred = st.setdefault("deferred", [])
        for arch_id in skip.split(","):
            if arch_id in deferred:
                deferred.remove(arch_id)
            deferred.append(arch_id)
        set_state(con, "exam_pass", st)
    arch, review, reason, tag = scheduler.pick_exam(_study_snapshot(con), rng, skip, now, st)
    if tag and content.get(arch).lever == 0 and tag["seat"] in PART_PAIRS:
        seed = _partner_seed(con, st, arch, tag)
        if seed is not None:
            tag["seed"] = seed
    return arch, review, reason, tag


def _pair_matches(arch: str, spec: dict, partner: str, partner_spec: dict) -> bool:
    if {arch, partner} == {"clk.argument", "clk.equation"}:  # symbolic pair: same object, on the clock pendulum
        eq_, arg = (spec, partner_spec) if arch == "clk.equation" else (partner_spec, spec)
        return eq_["obj"] == arg["obj"] and eq_["c"] == arg["c"] and eq_.get("scene", 0) == 0
    return spec == partner_spec


def _quick_clk_equation(rng: random.Random) -> dict:
    from .content import clk
    return clk.draw_equation(rng)


_QUICK_SPEC = {"clk.equation": _quick_clk_equation}


def paired_seed(arch: str, partner: str, partner_seed: int) -> int | None:
    """A seed for `arch` that describes the same situation as `partner` built from `partner_seed`. The numeric pairs
    share their draw, so the partner's own seed works; otherwise search a few seeds derived from it."""
    partner_spec = content.generate(partner, partner_seed).meta["spec"]
    quick = _QUICK_SPEC.get(arch)  # the setup draw alone, so the search skips building whole questions
    for k in range(400):
        seed = partner_seed if k == 0 else (partner_seed * 1_000_003 + k) % 2**31
        if quick and not _pair_matches(arch, quick(random.Random(seed)), partner, partner_spec):
            continue
        if _pair_matches(arch, content.generate(arch, seed).meta["spec"], partner, partner_spec):
            return seed
    return None


def _partner_seed(con, st: dict, arch: str, tag: dict) -> int | None:
    """Seed for the other part of a two-part problem. In the pass: whenever its partner was already shown in this
    pass. While fixing misses: only when the partner's standard problem was the question just before."""
    partner_seat = PART_PAIRS[tag["seat"]]
    partner = next((a.id for a in families.by_seat()[partner_seat] if a.lever == 0), None)
    if partner is None:
        return None
    for row in con.execute("SELECT archetype, seed, private FROM questions WHERE mode='drill' ORDER BY created_at DESC LIMIT 200"):
        ex = json.loads(row["private"]).get("exam")
        if not ex or ex.get("pass") != st["id"]:
            continue
        if row["archetype"] == partner and ex["seat"] == partner_seat and (tag["phase"] == "fix" or ex["phase"] == "pass"):
            return paired_seed(arch, partner, row["seed"])
        if tag["phase"] == "fix":
            return None
    return None


# ---------- issue + grade ----------
def issue(con, archetype: str, mode: str = "drill", is_review: bool = False, seed: int | None = None,
          reshuffle: bool = False, reason: str | None = None, manual: bool = False, exam: dict | None = None) -> dict:
    """reshuffle: same problem (seed) with the options in a new order (warm-up's exact reshow of a missed problem)."""
    if seed is None:
        recent_stems = {saved_payloads.question(row["payload"])["stem"] for row in con.execute(
            "SELECT payload FROM questions WHERE archetype=? AND mode=? ORDER BY created_at DESC LIMIT 6",
            (archetype, mode),
        )}
        for _ in range(12):
            seed = random.SystemRandom().randrange(2**31)
            q = content.generate(archetype, seed)
            if q.stem not in recent_stems:
                break
    else:
        q = content.generate(archetype, seed)
    opts, ci = q.shuffled(random.Random(random.SystemRandom().randrange(2**31) if reshuffle else seed ^ 0x5F3759DF))
    arch = content.get(archetype)
    qid = uuid.uuid4().hex[:12]
    public = {
        "id": qid, "archetype": archetype, "archetypeName": arch.name,
        "topic": q.topic, "topicName": BY_CODE[q.topic].name, "slot": BY_CODE[q.topic].num,
        "variant": arch.variant, "lever": arch.lever, "leverName": LEVERS[arch.lever],
        "stem": q.stem, "code": q.code, "given": q.given, "find": q.find,
        "options": [o.text for o in opts],
        "optionFigs": [o.fig for o in opts] if any(o.fig for o in opts) else None,
        "figure": q.figure, "isReview": is_review,
        "video": videos.url_for(archetype), "videoDark": videos.url_for(archetype, dark=True), "mode": mode,
    }
    private = {"worked": q.worked, "whys": [o.why for o in opts], "traps": [o.trap for o in opts], "seed": seed,
               "reveal": q.reveal, "method": q.method, "twist": q.twist,
               "source": q.source}
    if mode == "drill" and q.topic in teaching.HINTS:
        public["hint"] = teaching.HINTS[q.topic]
    if reason:
        public["studyReason"] = reason
    if manual:
        private["manual"] = True
    if exam:
        private["exam"] = exam
        public["examPhase"] = exam["phase"]
    con.execute(
        "INSERT INTO questions(id, archetype, topic, seed, payload, private, correct, variant, lever, mode, is_review, created_at)"
        " VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (qid, archetype, q.topic, seed, saved_payloads.dump(public), json.dumps(private), ci, arch.variant, arch.lever,
         mode, int(is_review), time.time()),
    )
    return public


def solution(private: dict, correct_index: int, archetype: str = "") -> dict:
    method = private.get("method", [])
    if archetype == "trq.disk_pull" and method and method[0].startswith("Torque about the axle"):
        method = [
            r"The string pulls down at the right rim, so the rotation is clockwise. The torque magnitude is $|\tau_z| = FR$.",
            r"Divide the torque magnitude by $I$ to find the angular acceleration magnitude, then multiply by $\Delta t$.",
        ]
    return {
        "method": method,
        "twist": private.get("twist") or "Standard version (archive-style)",
        "traps": [{"letter": LETTERS[i], "why": w} for i, w in enumerate(private["whys"]) if i != correct_index],
        "source": private.get("source", ""),
        "takeaway": teaching.TAKEAWAYS.get(archetype),
    }


def answer_drill(con, qid: str, choice: int, ms: int | None, mode: str = "drill", guided: bool = False) -> dict:
    with transaction(con):
        return _answer(con, qid, choice, ms, mode, guided)


def _answer(con, qid: str, choice: int, ms: int | None, mode: str, guided: bool) -> dict:
    q = con.execute("SELECT * FROM questions WHERE id=?", (qid,)).fetchone()
    if q is None:
        raise KeyError(qid)
    private = json.loads(q["private"])
    prev = con.execute("SELECT * FROM attempts WHERE question_id=?", (qid,)).fetchone()
    if prev is None and (guided or (mode == "mock" and choice == -1)):
        correct, delta = choice == q["correct"], None
        con.execute(
            """INSERT INTO attempts(question_id, archetype, topic, variant, lever, choice, correct,
               ms, mode, qnum, created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (qid, q["archetype"], q["topic"], q["variant"], q["lever"], choice, int(correct), ms,
             "guided" if guided else mode, get_state(con, "qcount", 0), time.time()),
        )
        if guided:
            set_state(con, "recent", (get_state(con, "recent", []) + [q["archetype"]])[-10:])
            if private.get("exam"):
                record_exam(con, private["exam"], False, True)
    elif prev is None:
        now = time.time()
        correct = choice == q["correct"]
        qnum = get_state(con, "qcount", 0) + 1
        set_state(con, "qcount", qnum)
        if mode == "drill":
            set_state(con, "recent", (get_state(con, "recent", []) + [q["archetype"]])[-10:])
        con.execute(
            "INSERT INTO attempts(question_id, archetype, topic, variant, lever, choice, correct, ms, mode, qnum, created_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (qid, q["archetype"], q["topic"], q["variant"], q["lever"], choice, int(correct), ms, mode, qnum, now),
        )
        delta = None
        if q["archetype"] in content.ARCHETYPES:
            delta = update_mastery(con, q["archetype"], correct, qnum)
            if not private.get("manual"):
                update_review(con, q["archetype"], correct, qnum, now)
        if q["mode"] == "drill" and private.get("exam"):
            record_exam(con, private["exam"], correct, False)
    else:
        choice, correct = prev["choice"], bool(prev["correct"])
        guided = prev["mode"] == "guided"
        delta = None
    ok_choice = 0 <= choice < len(private["whys"])
    return {
        "correct": correct, "guided": guided, "choice": choice, "correctIndex": q["correct"],
        "worked": private["worked"],
        "mistake": None if correct else (private["whys"][choice] if ok_choice else None),
        "trap": None if correct or not ok_choice else private["traps"][choice],
        "solution": solution(private, q["correct"], q["archetype"]),
        "lever": q["lever"], "variant": q["variant"],
        "video": videos.url_for(q["archetype"]), "videoDark": videos.url_for(q["archetype"], dark=True),
        "reveal": private.get("reveal"), "delta": delta,
    }


def history(con, limit: int = 100) -> list[dict]:
    """The last `limit` answered drill questions, oldest first: the question as it was shown, plus its graded result
    (answer_drill on an already-answered question only reads)."""
    rows = con.execute(
        "SELECT a.question_id, a.choice, q.payload FROM attempts a JOIN questions q ON q.id = a.question_id"
        " WHERE a.mode='drill' AND a.choice IS NOT NULL ORDER BY a.id DESC LIMIT ?", (limit,)).fetchall()
    # n = drill question number, matching summary()["answered"] (attempts.qnum also counts mock answers)
    total = con.execute("SELECT COUNT(*) c FROM attempts WHERE mode='drill'").fetchone()["c"]
    out = []
    for k, r in enumerate(rows):
        res = _answer(con, r["question_id"], r["choice"], None, "drill", False)
        out.append({"q": saved_payloads.question(r["payload"]), "sel": r["choice"], "res": res, "n": total - k})
    return out[::-1]


def summary(con) -> dict:
    recent = [dict(r) for r in con.execute(
        "SELECT correct, archetype FROM attempts WHERE mode='drill' ORDER BY id DESC LIMIT 20")][::-1]
    streak = 0
    for r in reversed(recent):
        if not r["correct"]:
            break
        streak += 1
    total = con.execute("SELECT COUNT(*) c, COALESCE(SUM(correct),0) s FROM attempts WHERE mode='drill'").fetchone()
    return {
        "topics": topic_rings(con), "levers": lever_stats(con),
        "recent": [bool(r["correct"]) for r in recent], "streak": streak,
        "answered": total["c"], "correct": total["s"],
        "reviewQueue": con.execute("SELECT COUNT(*) c FROM review").fetchone()["c"],
        "diagnostic": bool(overrides(con)),
        "study": scheduler.study_view(mastery_map(con), sections(con)), "exam": exam_progress(con),
        "sections": sections(con),
    }


# ---------- [NEW] diagnostic import ----------
LINE = re.compile(r"^\s*[-*]?\s*(?:lever\s*)?([A-Za-z]{3}|[0-5])\s*[:=]\s*([01](?:\.\d+)?|\d{1,3}\s*%)")


def parse_diagnostic(data) -> dict:
    """JSON {"format":"phys172-diagnostic","slots":{"SPH":0.4},"levers":{"3":0.3},"notes":{...}}
    or markdown lines like "SPH: 0.4 missed the cone" / "lever 3: 30%"."""
    if isinstance(data, dict):
        if data.get("format") != "phys172-diagnostic":
            raise ValueError("not a PHYS 172 diagnostic file")
        slots = {k.upper(): float(v) for k, v in (data.get("slots") or {}).items()}
        levers = {str(k): float(v) for k, v in (data.get("levers") or {}).items()}
        notes = data.get("notes") or {}
    else:
        slots, levers, notes = {}, {}, {}
        for ln in str(data).splitlines():
            m = LINE.match(ln)
            if not m:
                continue
            key, val = m.group(1), m.group(2).replace(" ", "")
            v = float(val[:-1]) / 100 if val.endswith("%") else float(val)
            if key.isdigit():
                levers[key] = v
            else:
                slots[key.upper()] = v
                notes[key.upper()] = ln[m.end():].strip(" -—")
    bad = [k for k in slots if k not in BY_CODE] + [k for k in levers if int(k) not in LEVERS]
    if bad:
        raise ValueError(f"unknown slot or lever: {', '.join(bad)}")
    if not slots and not levers:
        raise ValueError("no slot or lever scores found")
    clamp = lambda v: min(0.95, max(0.05, v))  # noqa: E731
    return {"slots": {k: clamp(v) for k, v in slots.items()}, "levers": {k: clamp(v) for k, v in levers.items()}, "notes": notes}


def apply_diagnostic(con, data) -> dict:
    """Re-seeds weights: untouched archetypes take the new seed; practised ones move halfway toward it."""
    d = parse_diagnostic(data)
    o = overrides(con)
    o = {"slots": {**o.get("slots", {}), **d["slots"]}, "levers": {**o.get("levers", {}), **d["levers"]},
         "notes": {**o.get("notes", {}), **d["notes"]}}
    set_state(con, "seed_overrides", o)
    ensure_mastery(con)
    changed = 0
    for a in content.ARCHETYPES.values():
        if a.topic not in d["slots"] and str(a.lever) not in d["levers"]:
            continue
        r = con.execute("SELECT rating, n FROM mastery WHERE archetype=?", (a.id,)).fetchone()
        new = logit(archetype_seed(a.topic, a.lever, o))
        rating = new if r["n"] == 0 else (r["rating"] + new) / 2
        con.execute("UPDATE mastery SET rating=? WHERE archetype=?", (rating, a.id))
        changed += 1
    return {"slots": d["slots"], "levers": d["levers"], "archetypes": changed}
