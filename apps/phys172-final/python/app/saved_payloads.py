"""Readers and writers for the JSON snapshots stored inside SQLite.

The embedded version is independent of the outer progress backup format.
Rows written before versioning have no marker and are read as version 1.
"""
import json

VERSION = 2


def dump(payload: dict) -> str:
    return json.dumps({**payload, "_version": VERSION})


def _read(raw: str) -> tuple[int, dict]:
    payload = json.loads(raw)
    version = payload.pop("_version", 1)
    if version not in (1, VERSION):
        raise ValueError(f"unsupported saved payload version: {version}")
    return version, payload


def question(raw: str) -> dict:
    version, payload = _read(raw)
    if version == 1 and payload["archetype"] in {"ext.jello_k", "ext.jello_eint"}:
        force = payload["given"][0].split(" (constant, horizontal)")[0]
        payload["stem"] = payload["stem"].replace(
            "with a constant horizontal force.",
            f"with a constant horizontal force {force}. Assume no thermal energy crosses the system boundary.",
        )
    return payload


def mock(raw: str) -> dict:
    _, payload = _read(raw)
    return payload
