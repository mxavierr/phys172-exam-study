"""Check all Final archetypes against independent physics solvers."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT))

from app import content, families, mock
from tests import solver

assert len(content.ARCHETYPES) == 63
seats = families.by_seat()
assert len(seats) == 30
assert all(any(a.lever == 0 for a in group) and any(a.lever > 0 for a in group)
           for group in seats.values())
picks, missing = mock.plan_mix()
assert len(picks) == len(set(picks)) == 30 and not missing
for arch in content.ARCHETYPES:
    for seed in range(4):
        question = content.generate(arch, seed)
        spec = question.meta["spec"]
        options = question.options
        assert len(options) == 5, arch
        assert solver.is_correct(arch, spec, options[0].value), (arch, seed)
        traps = solver.traps(arch, spec)
        for option in options[1:]:
            assert not solver.is_correct(arch, spec, option.value), (arch, seed, option.trap)
            assert solver.trap_matches(traps[option.trap], option.value), (arch, seed, option.trap)

print("PHYS 172 Final: 30 seats, 63 archetypes, 252 independent solver checks")

# Drive the same commands the production worker uses through a complete exam review.
from app.browser import dispatch
from app.db import connect

with connect(Path(":memory:"), journal_mode="MEMORY") as con:
    def practice():
        return dispatch(con, "next", {"mode": "exam"})

    def grade(question, guided=False):
        key = con.execute("SELECT correct FROM questions WHERE id=?", (question["id"],)).fetchone()[0]
        return dispatch(con, "answer", {
            "id": question["id"], "choice": -1 if guided else key, "ms": 1000, "guided": guided,
        })

    for seat in range(1, 31):
        issued = practice()
        assert f"Practice Final {seat} ·" in issued["studyReason"] and issued["lever"] == 0
        result = grade(issued, guided=seat == 1)
    assert result["state"]["exam"]["missed"] == [1]
    assert result["state"]["exam"]["phase"] == "fix"
    issued = practice()
    assert issued["lever"] == 0
    grade(issued)
    issued = practice()
    assert issued["lever"] > 0
    result = grade(issued)
    assert result["state"]["exam"]["fixed"] == [1]
    assert result["state"]["exam"]["phase"] == "done"
    prior = result["state"]["answered"]
    fresh = dispatch(con, "newPass", None)
    assert fresh["exam"]["answered"] == [] and fresh["answered"] == prior

    first = practice()
    second = dispatch(con, "next", {"mode": "exam", "skip": first["archetype"]})
    assert "Practice Final 2 ·" in second["studyReason"]
    grade(second)
    for seat in range(3, 31):
        issued = practice()
        assert f"Practice Final {seat} ·" in issued["studyReason"]
        grade(issued)
    assert practice()["archetype"] == first["archetype"]

print("PHYS 172 Final: ordered pass, guided miss, remediation streak, new pass and skips")
