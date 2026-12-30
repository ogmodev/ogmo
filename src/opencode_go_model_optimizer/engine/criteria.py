"""Selection criteria and shared eligibility rules."""

import math
from dataclasses import dataclass, field
from datetime import datetime

from opencode_go_model_optimizer.constants import PROVIDER_ID
from opencode_go_model_optimizer.ingest.models import (
    DEFAULT_PLAN,
    NormalizedModel,
    classify_catalog_model,
)

DEFAULT_MAX_BURN: float = 50.0
DEFAULT_FAST_MIN_SPEED: float = 150.0


@dataclass(frozen=True)
class SelectionCriteria:
    """Immutable bundle of filters and Pareto ranking parameters."""

    top_n: int = 1
    preferred_tiers: dict[str, str] = field(default_factory=dict)
    skip_models: frozenset[str] = frozenset()
    # OpenCode Go workspace privacy defaults. Everything is opt-in:
    # - Global-region models are blocked.
    # - Endpoints that train on request data are blocked:
    #   - All OpenCode Go provider models (including $0 ones) require allow_paid_training
    #     because OpenCode gates them behind "Allow paid endpoints that train on request data".
    #   - Non-Go free endpoints require allow_free_training.
    allow_global_region: bool = False
    allow_paid_training: bool = False
    allow_free_training: bool = False
    max_retention_days: int | None = None
    require_zdr: bool = False
    require_vision: bool = False
    require_tools: bool = False
    require_reasoning: bool = False
    exclude_outage: bool = False
    exclude_degraded: bool = False
    min_context: int = 0
    min_output: int = 0
    max_output_cost: float | None = None
    max_burn: float | None = DEFAULT_MAX_BURN
    strict_max_burn: bool = False
    min_speed: float | None = None
    profile: str = "general"
    weights: tuple[float, float] | None = None
    # Price multiplier basis: now | blended (7-day average) | worst (7-day max) | list (ignore).
    price_basis: str = "blended"
    at: datetime | None = None  # reference UTC time; None = current time
    plan: str = DEFAULT_PLAN  # active plan used for published allowance lookups


def is_strict_max_burn(c: SelectionCriteria) -> bool:
    """Return True when ``max_burn`` was explicitly supplied rather than defaulted."""
    return c.strict_max_burn or (c.max_burn is not None and c.max_burn != DEFAULT_MAX_BURN)


def effective_min_speed(c: SelectionCriteria) -> float | None:
    """Return the active minimum output speed floor (tok/s), or None when disabled."""
    if c.min_speed is not None:
        return c.min_speed if c.min_speed > 0 else None
    return DEFAULT_FAST_MIN_SPEED if c.profile == "fast" else None


def has_benchmark_data(
    m: NormalizedModel,
    *,
    profile: str = "general",
    weights: tuple[float, float] | None = None,
) -> bool:
    """Return whether a model has the headline AA index(es) required for scoring."""
    if weights is not None:
        return m.aa_iq is not None and m.aa_engineering is not None
    if profile == "engineering":
        return m.aa_engineering is not None
    return m.aa_iq is not None


def catalogue_eligibility_reason(m: NormalizedModel, *, plan: str) -> str | None:
    """Return why published catalogue data excludes a model, or None when classified."""
    kind, reason = classify_catalog_model(m, plan)
    return reason if kind == "dropped" else None


def privacy_reason(m: NormalizedModel, c: SelectionCriteria) -> str | None:
    """Return why privacy criteria exclude a model (applied after catalogue checks)."""
    p = m.privacy
    if p is None:
        if c.require_zdr or c.max_retention_days is not None:
            return "excluded by privacy criteria"
        return None
    if p.requires_global_region and not c.allow_global_region:
        return "requires Global workspace region (enable --allow-global-region)"
    if p.trains_on_data:
        free = classify_catalog_model(m, c.plan)[0] == "free"
        if free and m.provider_id != PROVIDER_ID:
            if not c.allow_free_training:
                return "free model trains on request data (enable --allow-free-training)"
        elif not c.allow_paid_training:
            if free:
                return "OpenCode Go model trains on request data (enable --allow-paid-training)"
            return "paid model trains on request data (enable --allow-paid-training)"
    if (c.require_zdr and p.zdr is not True) or (
        c.max_retention_days is not None
        and (p.retention_days is None or p.retention_days > c.max_retention_days)
    ):
        return "excluded by privacy criteria"
    return None


def passes_privacy(m: NormalizedModel, c: SelectionCriteria) -> bool:
    """Return True when a model satisfies the privacy and region criteria."""
    return privacy_reason(m, c) is None


_CAPABILITY_GATES: tuple[tuple[str, str, str], ...] = (
    ("vision", "require_vision", "vision capability not proven (--require-vision)"),
    ("tool_calling", "require_tools", "tool_calling capability not proven (--require-tools)"),
    ("reasoning", "require_reasoning", "reasoning capability not proven (--require-reasoning)"),
)


def capability_reasons(m: NormalizedModel, c: SelectionCriteria) -> list[str]:
    """Named reasons for each required capability this model does not prove."""
    return [
        reason
        for field, flag, reason in _CAPABILITY_GATES
        if getattr(c, flag) and getattr(m, field) is not True
    ]


def active_capability_gates(c: SelectionCriteria) -> list[str]:
    """Return the CLI option name of every active capability gate, in gate order."""
    return [f"--{flag.replace('_', '-')}" for _, flag, _ in _CAPABILITY_GATES if getattr(c, flag)]


# Health gates are deliberately fail-open: only KNOWN-bad states match, and an
# unknown/missing state can never empty a tier.
_OUTAGE_STATES: frozenset[str] = frozenset({"outage", "major_outage", "partial_outage"})
_DEGRADED_STATES: frozenset[str] = frozenset({"degraded", *_OUTAGE_STATES})
_HEALTH_GATES: tuple[tuple[str, frozenset[str]], ...] = (
    ("exclude_outage", _OUTAGE_STATES),
    ("exclude_degraded", _DEGRADED_STATES),
)


def health_reasons(m: NormalizedModel, c: SelectionCriteria) -> list[str]:
    """Named reasons for active health filters matching a KNOWN state; unknown passes."""
    health = m.health
    state = (
        health.state.strip().lower() if health is not None and health.state is not None else None
    )
    if not state:
        return []
    return [
        f"health state {state} (--{flag.replace('_', '-')})"
        for flag, states in _HEALTH_GATES
        if getattr(c, flag) and state in states
    ]


def active_health_gates(c: SelectionCriteria) -> list[str]:
    """Return the CLI option name of every active health gate, in gate order."""
    return [f"--{flag.replace('_', '-')}" for flag, _ in _HEALTH_GATES if getattr(c, flag)]


def is_eligible_free(m: NormalizedModel, plan: str = DEFAULT_PLAN) -> bool:
    """Return whether published prices and allowances put a model in the free pool."""
    return classify_catalog_model(m, plan)[0] == "free"


def exclusion_reasons(m: NormalizedModel, c: SelectionCriteria) -> list[str]:
    """Why a model cannot take a paid or free tier slot, with the drop reason first."""
    kind, reason = classify_catalog_model(m, c.plan)
    if kind == "dropped":
        return [reason]
    privacy = privacy_reason(m, c)
    if privacy is not None:
        return [privacy]
    capabilities = capability_reasons(m, c)
    if capabilities:
        return capabilities
    health = health_reasons(m, c)
    if health:
        return health
    if kind == "free":
        return []
    if not has_benchmark_data(m, profile=c.profile, weights=c.weights):
        if m.aa_iq is None and m.aa_engineering is None:
            return ["no Artificial Analysis benchmark for Pareto paid tiers"]
        if c.weights is not None:
            return ["missing AA Intelligence or Engineering Index for custom weights"]
        if c.profile == "engineering":
            return ["no AA Engineering Index for 'engineering' profile"]
        return [f"no AA Intelligence Index for '{c.profile}' profile"]
    if c.max_burn is not None:
        from opencode_go_model_optimizer.engine.pareto import compute_burn_pct

        burn = compute_burn_pct(m)
        if not math.isfinite(burn):
            return ["no published request estimate (unbounded burn)"]
        if burn > c.max_burn:
            return [f"burn {burn:.1f}% exceeds max burn {c.max_burn:g}%"]
    min_spd = effective_min_speed(c)
    if min_spd is not None and (m.speed_tps is None or m.speed_tps < min_spd):
        return [f"speed below {min_spd:g} tok/s minimum"]
    return []
