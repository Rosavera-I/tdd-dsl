from __future__ import annotations

import json
import re
from collections import OrderedDict
from typing import Any

from tdd_dsl.ast import Case, Document

_SLUG_MAX = 80
_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def case_to_vibrissa(case: Case) -> dict[str, Any]:
    tool = _tool_name(case)
    args = _args(case)
    expect = _expect(case)
    return OrderedDict(
        [
            ("name", case.name),
            ("tool", tool),
            ("args", args),
            ("expect", expect),
        ]
    )


def emit_vibrissa(document: Document, target_name: str = "vibrissa") -> str:
    _require_target(document, target_name)
    cases = [case_to_vibrissa(case) for case in document.cases]
    return json.dumps(cases, indent=2, ensure_ascii=False) + "\n"


def emit_vibrissa_files(document: Document, target_name: str = "vibrissa") -> list[tuple[str, str]]:
    _require_target(document, target_name)
    used: dict[str, int] = {}
    files: list[tuple[str, str]] = []
    for case in document.cases:
        filename = _unique_slug(case.name, used)
        payload = case_to_vibrissa(case)
        text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        files.append((filename, text))
    return files


def _require_target(document: Document, language: str) -> None:
    for target in document.targets:
        if target.language == language:
            return
    raise ValueError(f"document does not declare target {language!r}")


def _tool_name(case: Case) -> str:
    step = case.step("when_call")
    if step is None:
        raise ValueError(f"case {case.name!r} is missing when call")
    value = str(step.value)
    if not value:
        raise ValueError(f"case {case.name!r} has empty when call")
    return value


def _args(case: Case) -> dict[str, Any]:
    if case.step("given_args") is not None:
        raise ValueError(f"case {case.name!r} vibrissa does not support given args; use given input with a JSON object")
    step = case.step("given_input")
    if step is None:
        raise ValueError(f"case {case.name!r} is missing given input")
    if not isinstance(step.value, dict):
        raise ValueError(f"case {case.name!r} given input must be a JSON object for vibrissa")
    return step.value


def _expect(case: Case) -> Any:
    step = case.step("then_equals")
    if step is None:
        raise ValueError(f"case {case.name!r} is missing then equals")
    return step.value


def _unique_slug(name: str, used: dict[str, int]) -> str:
    base = _slugify(name)
    count = used.get(base, 0) + 1
    used[base] = count
    if count == 1:
        return f"{base}.json"
    return f"{base}-{count}.json"


def _slugify(name: str) -> str:
    slug = _NON_ALNUM.sub("-", name.lower()).strip("-")
    if not slug:
        slug = "case"
    if len(slug) > _SLUG_MAX:
        slug = slug[:_SLUG_MAX].rstrip("-")
    return slug or "case"
