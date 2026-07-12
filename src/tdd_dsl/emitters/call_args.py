from __future__ import annotations

from tdd_dsl.ast import Case


def call_arg_values(case: Case) -> list[object]:
    args_step = case.step("given_args")
    if args_step is not None:
        if not isinstance(args_step.value, list):
            raise ValueError(f"case {case.name!r} given args must be a JSON array")
        return list(args_step.value)

    input_step = case.step("given_input")
    if input_step is None:
        raise ValueError(f"case {case.name!r} is missing given input or given args")
    return [input_step.value]


def has_given_args(case: Case) -> bool:
    return case.step("given_args") is not None
