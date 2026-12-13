"""Mock final: 30 questions in 2:00:00, one per seat of MOCK_SEATS (the 30 practice-final problems in order), no
feedback until submit. Seat i is practice-final problem i: it rolls standard vs twisted with the slot's twist_p, then
picks from that problem's family (families.py), tweaks weighted by past-final appearances. Seats whose family has no
archetype are reported as "unfilled" (not built yet) so the UI can say so. Results report by slot, by lever and standard vs twisted, and update
mastery and review."""
from __future__ import annotations

import random
import sqlite3
import time
import uuid

from . import content, engine, families, saved_payloads, videos
from .db import transaction
from .topics import BY_CODE, LEVERS, MOCK_SEATS, TOPICS

N_QUESTIONS = 30
DURATION_S = 2 * 60 * 60
PER_Q_S = DURATION_S // N_QUESTIONS   # 4 min a question, as on the final
TIME_MULTS = (1.0, 1.25, 1.5, 2.0)     # extended-time accommodations


def plan_mix(rng: random.Random | None = None) -> tuple[list[str], list[dict]]:
    """One archetype per filled seat, in MOCK_SEATS order; seat i is practice-final problem i and draws only from that
    problem's family (families.by_seat). With probability twist_p the seat takes a tweak (lever > 0), weighted by 1 + the
    number of past-final rows the tweak covers, else the lever-0 problem. An archetype is used at most once per mock, so the
    two-part pairs (13-14, 15-16, 23-24, 28-29) never repeat one. Returns (archetype ids, unfilled seats). An unfilled seat is
    {"seat": 1-based position on the exam, "slot": code, "num": slot number, "name": slot name}: its family has no archetype."""
    rng = rng or random.Random()
    picks, unfilled = [], []
    for i, code in enumerate(MOCK_SEATS):
        t = BY_CODE[code]
        archs = [a for a in families.by_seat()[i + 1] if a.id not in picks]
        if not archs:
            unfilled.append({"seat": i + 1, "slot": code, "num": t.num, "name": t.name})
            continue
        std = [a for a in archs if a.lever == 0]
        tw = [a for a in archs if a.lever > 0]
        pool = tw if tw and (not std or rng.random() < t.twist_p) else std
        w = [1 + families.past_final_rows(a.id) for a in pool]
        picks.append(rng.choices(pool, weights=w)[0].id)
    return picks, unfilled


def shorten(picks: list[str], n: int, rng: random.Random) -> list[str]:
    """n of the seats, evenly spread over the blueprint (random offset), so a short mock keeps exam order and roughly
    the full mock's share of each part of the course."""
    if n >= len(picks):
        return picks
    u, step = rng.random(), len(picks) / n
    return [picks[int((k + u) * step)] for k in range(n)]


def start(con: sqlite3.Connection, rng: random.Random | None = None, n: int = N_QUESTIONS, mult: float = 1.0) -> dict:
    """n questions (5–30) with n x 4 min x mult on the clock (mult: extended time, e.g. 1.5). Seats whose slot has no
    archetypes yet are skipped (and listed under "unfilled"), so the exam may have fewer than n questions."""
    rng = rng or random.Random()
    n = max(5, min(N_QUESTIONS, int(n)))
    mult = mult if mult in TIME_MULTS else 1.0
    picks, unfilled = plan_mix(rng)
    picks = shorten(picks, n, rng)
    with transaction(con):
        qs = [engine.issue(con, a, mode="mock", seed=rng.randrange(1 << 30)) for a in picks]
        mid = uuid.uuid4().hex[:12]
        mix = {}
        for a in picks:
            mix[content.ARCHETYPES[a].topic] = mix.get(content.ARCHETYPES[a].topic, 0) + 1
        payload = {"qids": [q["id"] for q in qs], "answers": {}, "flags": [], "mix": mix, "unfilled": unfilled,
                   "twisted": sum(1 for q in qs if q["lever"] > 0)}
        con.execute("INSERT INTO mock_exams(id, started_at, duration_s, payload) VALUES(?,?,?,?)",
                    (mid, time.time(), round(len(picks) * PER_Q_S * mult), saved_payloads.dump(payload)))
        return view(con, mid)


def _row(con, mid):
    r = con.execute("SELECT * FROM mock_exams WHERE id=?", (mid,)).fetchone()
    if r is None:
        raise KeyError(mid)
    return r, saved_payloads.mock(r["payload"])


def view(con: sqlite3.Connection, mid: str) -> dict:
    r, p = _row(con, mid)
    qs = [saved_payloads.question(con.execute("SELECT payload FROM questions WHERE id=?", (qid,)).fetchone()["payload"]) for qid in p["qids"]]
    out = {"id": mid, "startedAt": r["started_at"], "durationS": r["duration_s"], "submitted": r["submitted_at"] is not None,
           "questions": qs, "answers": p["answers"], "flags": p["flags"], "mix": p["mix"], "unfilled": p.get("unfilled", [])}
    if r["submitted_at"] is not None:
        out["results"] = p.get("results")
    return out


def current(con: sqlite3.Connection) -> dict | None:
    r = con.execute("SELECT id FROM mock_exams WHERE submitted_at IS NULL ORDER BY started_at DESC LIMIT 1").fetchone()
    return view(con, r["id"]) if r else None


def save(con, mid: str, answers: dict[str, int], flags: list[str]) -> None:
    with transaction(con):
        r, p = _row(con, mid)
        if r["submitted_at"] is not None:
            return
        p["answers"] = {k: int(v) for k, v in answers.items() if k in p["qids"] and 0 <= v < 5}
        p["flags"] = [f for f in flags if f in p["qids"]]
        con.execute("UPDATE mock_exams SET payload=? WHERE id=?", (saved_payloads.dump(p), mid))


def submit(con, mid: str, answers: dict[str, int] | None = None, flags: list[str] | None = None) -> dict:
    with transaction(con):
        r, p = _row(con, mid)
        if r["submitted_at"] is None:
            if answers is not None:
                save(con, mid, answers, p["flags"] if flags is None else flags)
                r, p = _row(con, mid)
            per: dict[str, dict] = {}
            lev: dict[int, dict] = {}
            kind = {"standard": {"n": 0, "correct": 0}, "twisted": {"n": 0, "correct": 0}}
            misses, score = [], 0
            for i, qid in enumerate(p["qids"]):
                choice = p["answers"].get(qid, -1)
                res = engine.answer_drill(con, qid, choice, None, mode="mock")
                q = con.execute("SELECT archetype, topic, lever FROM questions WHERE id=?", (qid,)).fetchone()
                buckets = [per.setdefault(q["topic"], {"topic": q["topic"], "n": 0, "correct": 0}),
                           lev.setdefault(q["lever"], {"lever": q["lever"], "name": LEVERS[q["lever"]], "n": 0, "correct": 0}),
                           kind["twisted" if q["lever"] else "standard"]]
                for b in buckets:
                    b["n"] += 1
                    b["correct"] += int(res["correct"])
                if res["correct"]:
                    score += 1
                else:
                    misses.append({"n": i + 1, "id": qid, "archetype": q["archetype"], "topic": q["topic"], "choice": choice,
                                   "correctIndex": res["correctIndex"], "worked": res["worked"], "mistake": res["mistake"],
                                   "solution": res["solution"], "lever": q["lever"],
                                   "video": videos.url_for(q["archetype"]), "videoDark": videos.url_for(q["archetype"], dark=True)})
            results = {"score": score, "total": len(p["qids"]), "elapsedS": round(time.time() - r["started_at"]),
                       "unanswered": sum(m["choice"] == -1 for m in misses),
                       "topics": [{**per[t.code], "name": t.name, "num": t.num} for t in TOPICS if t.code in per],
                       "levers": [lev[k] for k in sorted(lev)], "kinds": kind, "misses": misses}
            p["results"] = results
            con.execute("UPDATE mock_exams SET submitted_at=?, score=?, payload=? WHERE id=?",
                        (time.time(), score / len(p["qids"]), saved_payloads.dump(p), mid))
        return view(con, mid)


def history(con) -> list[dict]:
    return [{"id": r["id"], "startedAt": r["started_at"], "score": r["score"]}
            for r in con.execute("SELECT id, started_at, score FROM mock_exams WHERE submitted_at IS NOT NULL ORDER BY started_at DESC LIMIT 20")]
