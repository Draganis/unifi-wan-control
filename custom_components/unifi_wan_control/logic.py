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


def configuration_signature(config):
    if not isinstance(config, dict) or config.get("mode") != "FAILOVER_ONLY":
        raise ValueError("Only FAILOVER_ONLY WAN mode is supported")
    interfaces = config.get("wan_interfaces")
    if not isinstance(interfaces, list) or len(interfaces) < 2:
        raise ValueError("Invalid WAN interface list")
    result = {}
    priorities = set()
    for item in interfaces:
        group, priority, mode, weight = (item[k] for k in ("wan_networkgroup", "priority", "mode", "weight"))
        if not isinstance(group, str) or group in result or type(priority) is not int or priority < 1 or priority in priorities or mode not in ("DISTRIBUTED", "FAILOVER_ONLY") or type(weight) is not int:
            raise ValueError("Invalid or ambiguous WAN configuration")
        priorities.add(priority)
        result[group] = (priority, mode, weight)
    if sum(v[1] == "DISTRIBUTED" for v in result.values()) != 1 or not any(v[:2] == (1, "DISTRIBUTED") for v in result.values()):
        raise ValueError("Expected exactly one primary WAN at priority 1")
    return result


def plan_configuration(config, group):
    from copy import deepcopy
    current = configuration_signature(config)
    if group not in current:
        raise ValueError("Selected WAN not in configuration")
    desired = deepcopy(config)
    old_primary = next(k for k, v in current.items() if v[1] == "DISTRIBUTED")
    if old_primary == group:
        return desired
    for item in desired["wan_interfaces"]:
        if item["wan_networkgroup"] == group:
            item["priority"], item["mode"] = 1, "DISTRIBUTED"
        elif item["wan_networkgroup"] == old_primary:
            item["priority"], item["mode"] = current[group][0], "FAILOVER_ONLY"
    configuration_signature(desired)
    return desired
