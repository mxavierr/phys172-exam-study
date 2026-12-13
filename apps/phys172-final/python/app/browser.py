"""Local commands for the browser worker. Each command opens its own SQLite snapshot."""
from __future__ import annotations

import json
import random
import time
from pathlib import Path

from . import content, engine, mock
from .db import connect, export_all, import_all, transaction

DB = Path("/tmp/phys172-final.sqlite3")
RNG = random.Random()


def next_question(con, p):
    topic, arch, lever, skip = (p.get(k) for k in ("topic", "archetype", "lever", "skip"))
    if p.get("mode") == "exam" and topic is None and lever is None and not arch:
        arch, review, reason, tag = engine.pick_exam(con, RNG, skip, time.time())
        return engine.issue(con, arch, is_review=review, reason=reason, exam=tag, seed=(tag or {}).get("seed"))
    arch, review = engine.pick_archetype(con, RNG, topic=topic, force=arch, lever=lever, skip=skip,
                                         easy=p.get("easy", False), study=p.get("mode") == "study")
    return engine.issue(con, arch, is_review=review, manual=bool(p.get("archetype")))


def answer(con, p):
    choice = p["choice"]
    guided = p.get("guided", False)
    if not 0 <= choice < 5 and not (guided and choice == -1):
        raise ValueError("Invalid answer choice")
    row = con.execute("SELECT mode FROM questions WHERE id=?", (p["id"],)).fetchone()
    if row is None or row["mode"] != "drill":
        raise ValueError("This drill question is no longer available")
    return {**engine.answer_drill(con, p["id"], choice, p["ms"], guided=guided), "state": engine.summary(con)}


def dispatch(con, action, p):
    if action == "state":
        return engine.summary(con)
    if action == "archetypes":
        return [{"id": a.id, "topic": a.topic, "name": a.name, "variant": a.variant, "lever": a.lever,
                 "video": None} for a in content.ARCHETYPES.values()]
    if action == "next":
        return next_question(con, p)
    if action == "answer":
        return answer(con, p)
    if action == "newPass":
        engine.new_exam_pass(con)
        return engine.summary(con)
    if action == "sections":
        engine.set_sections(con, p)
        return engine.summary(con)
    if action == "history":
        return engine.history(con, max(1, min(p, 300)))
    if action == "export":
        return export_all(con)
    if action == "import":
        import_all(con, p)
        return {"state": engine.summary(con)}
    if action == "diagnostic":
        applied = engine.apply_diagnostic(con, p)
        return {"applied": applied, "state": engine.summary(con)}
    if action == "mockCurrent":
        return {"exam": mock.current(con), "history": mock.history(con)}
    if action == "mockStart":
        return mock.current(con) or mock.start(con, RNG, n=p["n"], mult=p["mult"])
    if action == "mockView":
        return mock.view(con, p)
    if action == "mockSave":
        mock.save(con, p["id"], p["answers"], p["flags"])
        return None
    if action == "mockSubmit":
        result = mock.submit(con, p["id"], p["answers"], p["flags"])
        return {**result, "state": engine.summary(con)}
    raise ValueError("Unknown study action")


def run(action, raw):
    con = connect(DB, journal_mode="DELETE")
    try:
        with transaction(con):
            value = dispatch(con, action, json.loads(raw))
            response = {"value": value}
            if action in ("mockSubmit", "import"):
                best = max((item["results"]["score"] for item in
                            (mock.view(con, row[0]) for row in con.execute(
                                "SELECT id FROM mock_exams WHERE submitted_at IS NOT NULL"))
                            if item["results"]["total"] == mock.N_QUESTIONS), default=None)
                response["best"] = best
            return json.dumps(response, allow_nan=False)
    finally:
        con.close()
