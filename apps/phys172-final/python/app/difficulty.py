"""Audit difficulty of each archetype, 1-5 (mean of the rubric: steps, concepts, setup, computation, recognition).
Used by the mock to favor harder archetypes within a slot. Each content module keeps its own DIFFICULTY dict next to its
archetypes (lever 0 about 2, a tweak about 3); they are merged here. tests/test_mock.py checks every archetype has one."""

DIFFICULTY: dict[str, float] = {}


def _merge_module_tables() -> None:
    import importlib
    from .content import MODULES
    for _n in MODULES:
        try:
            mod = importlib.import_module(f"{__package__}.content.{_n}")
        except ModuleNotFoundError as e:
            if e.name != f"{__package__}.content.{_n}":
                raise
            continue
        DIFFICULTY.update(getattr(mod, "DIFFICULTY", {}))


_merge_module_tables()
