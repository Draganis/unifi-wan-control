"""Pure WAN ordering logic."""
from __future__ import annotations

FIELDS = ("wan_failover_priority", "wan_load_balance_type")


def primary(networks):
    active = [n for n in networks if n.get("wan_load_balance_type") == "weighted"]
    return active[0]["_id"] if len(active) == 1 else None


def plan(networks, selected):
    if len(networks) < 2:
        raise ValueError("At least two enabled WANs required")
    if selected not in {n["_id"] for n in networks}:
        raise ValueError("Unknown WAN")
    if primary(networks) is None:
        raise ValueError("Only single-primary failover mode is supported")
    if any(n.get("wan_failover_priority") is None for n in networks):
        raise ValueError("WAN priority missing")
    if len({n["wan_failover_priority"] for n in networks}) != len(networks):
        raise ValueError("Ambiguous WAN priorities")
    ordered = sorted(networks, key=lambda n: n["wan_failover_priority"])
    ordered.sort(key=lambda n: n["_id"] != selected)
    return {
        n["_id"]: {
            "wan_failover_priority": i,
            "wan_load_balance_type": "weighted" if i == 1 else "failover-only",
        }
        for i, n in enumerate(ordered, 1)
    }

