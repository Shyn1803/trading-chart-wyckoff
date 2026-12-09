"""Auditable production constants; studies compare overrides without changing live defaults."""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class AlgorithmPolicy:
    id: str = "wyckoff-price-structure-v1.1"
    entry_min_score: int = 60
    entry_min_rr: float = 1.5
    entry_max_risk_atr: float = 5
    entry_expiry_intervals: int = 12
    exit_structure_min_score: int = 65
    exit_pair_intervals: int = 12
    exit_mode: str = "structure"


POLICY = AlgorithmPolicy()


def policy_manifest():
    return asdict(POLICY) | {"experimental": True, "execution": False,
                           "entry_timing": "next-bar reference touch",
                           "structure_exit_timing": "next available closed-bar open after confirmation",
                           "volume_basis": "separate price structure and volume evidence",
                           "portfolio_slots": 1}
