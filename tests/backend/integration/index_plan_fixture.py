"""Closed EXPLAIN properties; never include SQL predicates or financial values."""


def plan_property(value, key):
    if isinstance(value, list):
        return {item for child in value for item in plan_property(child, key)}
    if isinstance(value, dict):
        selected = {value[key]} if isinstance(value.get(key), str) else set()
        return selected | {item for child in value.values() for item in plan_property(child, key)}
    return set()
