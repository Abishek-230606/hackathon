"""
dispatch.py
-----------
Curtailment-risk detection + flexible-load matching engine.

WHAT THIS IS (be upfront about this in your pitch):
  - Curtailment-risk detection is straightforward threshold logic — this is intentional
    for the MVP stage. The "AI" in the system lives in forecasting.py; this layer
    turns that forecast into a grid-operator decision.
  - Load matching here is a simple GREEDY priority-order allocator (not a full
    optimization solver). That's a clearly labeled next-step for after the 30% stage
    — mention it as your roadmap item, don't oversell it as optimization now.
"""

from forecasting import FEEDER_CAPACITY_MW

# Flexible loads available on this simulated feeder, in priority order.
# priority=1 means "matched first" (e.g. cheapest/fastest to activate).
FLEXIBLE_LOADS = [
    {"name": "Battery Storage (BESS)", "capacity_mw": 3.0, "priority": 1},
    {"name": "EV Charging Hub",        "capacity_mw": 2.0, "priority": 2},
    {"name": "Industrial Cold Storage", "capacity_mw": 2.5, "priority": 3},
]


def check_curtailment_risk(predicted_generation_mw: float, feeder_capacity_mw: float = FEEDER_CAPACITY_MW):
    """
    Returns whether the forecasted generation exceeds what the feeder can safely
    carry, and by how much (the amount that would otherwise be curtailed).
    """
    excess = predicted_generation_mw - feeder_capacity_mw
    return {
        "at_risk": excess > 0,
        "excess_mw": round(max(0.0, excess), 2),
    }


def match_flexible_loads(excess_mw: float):
    """
    Greedily allocates the at-risk surplus (excess_mw) across FLEXIBLE_LOADS,
    in priority order, until the surplus is fully absorbed or loads run out.
    """
    remaining = excess_mw
    allocations = []
    for load in sorted(FLEXIBLE_LOADS, key=lambda l: l["priority"]):
        if remaining <= 0:
            break
        allocated = min(load["capacity_mw"], remaining)
        if allocated > 0:
            allocations.append({
                "load_name": load["name"],
                "allocated_mw": round(allocated, 2),
            })
            remaining -= allocated

    return {
        "allocations": allocations,
        "unresolved_mw": round(max(0.0, remaining), 2),
        "fully_resolved": remaining <= 0.001,
    }


def evaluate_hour(predicted_generation_mw: float, feeder_capacity_mw: float = FEEDER_CAPACITY_MW):
    """Combines risk check + load matching into one result for a single forecast hour."""
    risk = check_curtailment_risk(predicted_generation_mw, feeder_capacity_mw)
    if not risk["at_risk"]:
        return {
            **risk,
            "allocations": [],
            "unresolved_mw": 0.0,
            "fully_resolved": True,
        }
    match_result = match_flexible_loads(risk["excess_mw"])
    return {**risk, **match_result}
