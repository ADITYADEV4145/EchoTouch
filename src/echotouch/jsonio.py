"""Bounded configuration parsing shared below runtime/model/policy boundaries."""

import json
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate config key {key}")
        result[key] = value
    return result


def loads(text):
    return json.loads(
        text,
        object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(ValueError(f"nonfinite JSON {x}")),
    )


def read_json(path):
    with Path(path).open("rb") as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise ValueError("configuration size limit")
    return loads(data)
