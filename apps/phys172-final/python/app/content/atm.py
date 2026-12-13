"""Slot ATM: electron-atom collisions and photon emission (practice-final problem 30 and tweaks).

  atm.electron        PF 30   electron of kinetic energy K excites an atom with a table of levels: photons emitted + electron's energy after
  atm.electron_h      lever 1 same collision with hydrogen, E_N = -13.6/N^2 eV (F25 #30, S26 #30, which the PF's own "what you should be
                              able to do" sheet cites)

Past finals covered (finals.toml): PF26 #30 and F22 #27 (atm.electron), F25 #30 and S26 #30 (atm.electron_h).
Independent solver: tests/solver_atm.py (explicit level enumeration). Answers to the first two are choice strings.
"""
from __future__ import annotations

import random

from .base import Archetype, Option, Question, Retry, build, lever_name, right

HYD = 13.6      # |E_1| of hydrogen in eV (the PDF's E_N = -13.6/N^2)


def hydrogen_levels(n: int = 5) -> list[float]:
    return [-HYD / (k * k) for k in range(1, n + 1)]


def _fmt(photons, e: float) -> str:
    return "Light: " + ", ".join(f"{p:.2f}" for p in sorted(photons)) + f" eV; electron: {e + 0.0:.2f} eV"


def _photons(L: list[float], j: int) -> list[float]:
    """Every downward jump among the first j levels (j is 1-based)."""
    return [L[a] - L[b] for a in range(1, j) for b in range(a)]


def _gaps_ok(L: list[float]) -> bool:
    ds = sorted(abs(L[a] - L[b]) for a in range(len(L)) for b in range(a))
    return all(y - x > 0.05 for x, y in zip(ds, ds[1:]))


def draw_levels(rng: random.Random) -> list[float]:
    E1 = -round(rng.uniform(8.0, 13.0), 1)
    g = round(rng.uniform(2.8, 6.5), 1)
    L = [E1]
    for _ in range(4):
        L.append(round(L[-1] + g, 1))
        g = max(0.5, round(g * rng.uniform(0.5, 0.78), 1))
    if L[-1] > -0.4 or not _gaps_ok(L):
        raise Retry
    return L


def draw_electron(rng: random.Random) -> dict:
    L = draw_levels(rng)
    j = rng.choice([3, 3, 3, 4, 4])
    lo, hi = L[j - 1] - L[0], L[j] - L[0]
    if hi - lo < 0.7:
        raise Retry
    return {"levels": L, "K": round(rng.uniform(lo + 0.2, hi - 0.2), 2)}


def draw_electron_h(rng: random.Random) -> dict:
    L = hydrogen_levels()
    j = rng.choice([3, 3, 4])
    lo, hi = L[j - 1] - L[0], L[j] - L[0]
    return {"hydrogen": True, "K": round(rng.uniform(lo + 0.1, hi - 0.1), 2)}


def _top(L: list[float], K: float) -> int:
    return max(n + 1 for n in range(len(L)) if L[n] - L[0] <= K)


def _levels_text(L: list[float], hyd: bool) -> list[str]:
    if hyd:
        return [r"hydrogen atom, $E_N = -\dfrac{13.6}{N^2}\ \mathrm{eV}$ for $N = 1, 2, 3, \dots$"]
    return [f"$E_{n + 1} = {E:.1f}\\ \\mathrm{{eV}}$" for n, E in enumerate(L)]


def make_electron(sp_: dict, hyd: bool = False) -> Question:
    arch = "atm.electron_h" if hyd else "atm.electron"
    L = hydrogen_levels() if sp_.get("hydrogen") else list(sp_["levels"])
    K = sp_["K"]
    j = _top(L, K)
    if not 3 <= j <= 4 or abs(K - (L[j - 1] - L[0])) < 0.05 or abs(K - (L[j] - L[0])) < 0.05:
        raise Retry
    e = lambda jj: K - (L[jj - 1] - L[0])                                   # noqa: E731
    adj = lambda jj: [L[a] - L[a - 1] for a in range(1, jj)]                # noqa: E731
    gnd = lambda jj: [L[a] - L[0] for a in range(1, jj)]                    # noqa: E731
    key = _fmt(_photons(L, j), e(j))

    def mk(tag, why, ph, el):
        return Option(_fmt(ph, el), _fmt(ph, el), why, tag)
    A = [mk("all_lost", "Right photons, but gave the electron zero: it keeps whatever energy the atom did not absorb", _photons(L, j), 0.0),
         mk("keeps_all", "Right photons, but the electron's energy was left unchanged although the atom absorbed some", _photons(L, j), K),
         mk("last_photon", "Right photons, but subtracted only the top photon's energy from the electron instead of the whole excitation energy", _photons(L, j), K - (L[j - 1] - L[j - 2]))]
    B = [mk("ground_only", "Listed only the jumps down to the ground level and missed the jumps between excited levels", gnd(j), e(j)),
         mk("adjacent", "Listed only neighbouring-level jumps and missed the longer ones", adj(j), e(j)),
         mk("high", "Took the atom up one level too high (the electron does not have that much energy) when listing the photons", _photons(L, j + 1), e(j))]
    C = [mk("low", "Stopped the excitation one level too low, so the electron keeps too much", _photons(L, j - 1), e(j - 1)),
         mk("adj_zero", "Listed only neighbouring-level jumps and had the electron give up all its energy", adj(j), 0.0),
         mk("adj_keeps", "Listed only neighbouring-level jumps and left the electron's energy unchanged", adj(j), K),
         mk("high_zero", "Took the atom up one level too high and had the electron give up all its energy", _photons(L, j + 1), 0.0)]
    rng = random.Random(repr((L, K)))                        # order of the distractor pool only; options are shuffled later
    pool = [rng.choice(A), rng.choice(B)] + rng.sample(C, 2) + A + B + C
    stem = ("An electron of kinetic energy " + f"$K_i = {K:.2f}\\ \\mathrm{{eV}}$ collides with " +
            ("a hydrogen atom in its ground state; the energy levels are $E_N = -13.6/N^2$ eV for $N = 1, 2, 3, \\dots$. " if hyd else
             "an atom in its ground state, which has the energy levels " + ", ".join(f"$E_{n + 1} = {E:.1f}\\ \\mathrm{{eV}}$" for n, E in enumerate(L)) + ". ") +
            "Assume the atom is excited to the maximum possible energy level and all possible photon energies are emitted. "
            "What are the energies of the light emitted by the atom after the collision, and what is the energy of the electron after the collision? "
            "Select the closest answer.")
    given = [f"$K_i = {K:.2f}\\ \\mathrm{{eV}}$ (electron, before)"] + _levels_text(L, hyd) + ["atom starts in the ground state"]
    nm = lambda n: "E_{" + str(n) + "}"                                       # noqa: E731
    jumps = ",\\ ".join(f"{p:.2f}" for p in sorted(_photons(L, j)))
    lvl_j = f"{L[j - 1]:.2f}"
    return Question(
        archetype=arch, topic="ATM", stem=stem, given=given, find="light energies emitted and the electron's energy afterwards",
        options=build(right(key, text=key), pool),
        worked=(f"$\\G{{E_1}} + \\G{{K_i}} = {L[0]:.2f} + {K:.2f} = {L[0] + K:.2f}\\ \\mathrm{{eV}}$; the highest level at or below this is "
                f"${nm(j)} = {lvl_j}\\ \\mathrm{{eV}}$. The atom absorbs ${nm(j)} - E_1 = {L[j - 1] - L[0]:.2f}\\ \\mathrm{{eV}}$, so the electron keeps "
                f"$\\C{{{e(j):.2f}\\ \\mathrm{{eV}}}}$. Photons (every downward jump up to ${nm(j)}$): ${jumps}\\ \\mathrm{{eV}}$."),
        figure=None, answer=key, meta={"spec": dict(sp_)},
        source=("Practice Final 30 (hydrogen version: F25 and S26 #30)" if hyd else "Practice Final 30 (also PF26 #30, F22 #27)"),
        method=[r"The atom can only absorb an exact gap between two of its levels: find the highest level with $E_N \le E_1 + K_i$",
                r"Energy conservation: the electron keeps $K_f = K_i - (E_N - E_1)$",
                r"Every downward jump among the levels up to $E_N$ emits one photon of energy equal to the gap"],
        twist=(f"{lever_name(1)}: the levels follow the hydrogen formula instead of a table." if hyd else ""))


def gen_electron(rng):
    return make_electron(draw_electron(rng))


def gen_electron_h(rng):
    return make_electron(draw_electron_h(rng), hyd=True)


ARCHETYPES = [
    Archetype("atm.electron", "ATM", "Electron excites an atom: photons emitted and electron energy afterwards", gen_electron),
    Archetype("atm.electron_h", "ATM", "Same collision with hydrogen levels -13.6/N²", gen_electron_h, "hydrogen", 1),
]

DIFFICULTY = {"atm.electron": 1.8, "atm.electron_h": 2.4}
