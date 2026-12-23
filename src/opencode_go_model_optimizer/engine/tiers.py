"""Pareto tier allocator mapping benchmarked models to capability tiers."""

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace

from opencode_go_model_optimizer.engine.criteria import (
    SelectionCriteria,
    active_capability_gates,
    active_health_gates,
    capability_reasons,
    catalogue_eligibility_reason,
    effective_min_speed,
    exclusion_reasons,
    has_benchmark_data,
    health_reasons,
    is_strict_max_burn,
    passes_privacy,
)
from opencode_go_model_optimizer.engine.free_tier import rank_free_models, recency_key
from opencode_go_model_optimizer.engine.pareto import (
    compute_burn_pct,
    evaluate_pareto,
    filter_benchmarked_models,
    model_burn,
)
from opencode_go_model_optimizer.engine.pricing import apply_price_basis
from opencode_go_model_optimizer.ingest.models import (
    NormalizedModel,
    is_model_available,
    matches_any_id,
)

STANDARD_TIERS = ["heavy", "balanced", "light", "free"]
PAID_TIERS = tuple(STANDARD_TIERS[:-1])
HEAVY_QUALITY_RATIO = 0.9
BALANCED_QUALITY_RATIO = 0.6
LIGHT_QUALITY_RATIO = 0.4
MAX_MARGINAL_BURN_PER_PCT_QUALITY = 2.0
BOTTOM_UPGRADE_MAX_BURN_PER_PCT_QUALITY = 0.05
MIN_BOTTOM_UPGRADE_QUALITY_GAIN_PCT = 10.0


def _value(quality: float, burn: float) -> float:
    """Quality per unit of burn; zero burn with quality is perfect value."""
    if burn == 0.0 and quality > 0:
        return math.inf
    return quality / burn if burn > 0 and quality > 0 else 0.0


class BenchmarksUnavailableError(ValueError):
    """Pareto ranking has no eligible model with Artificial Analysis data.

    ``transient`` marks a rate limit/cooldown, 5xx, or network failure so the CLI can
    report it neutrally (exit 4) instead of treating it as a real failure (exit 1).
    """

    def __init__(self, message: str, *, transient: bool = False) -> None:
        super().__init__(message)
        self.transient = transient


class CapabilityGateError(ValueError):
    """The active capability gates leave no models to rank.

    This is a filter outcome, not an Artificial Analysis failure: it must not be
    reported (or exited) as a benchmark/transient error.
    """


class NoEligibleModelsError(ValueError):
    """Active selection filters eliminated all benchmarked models."""


def practical_frontier_indices(
    points: Sequence[tuple[float, float]],
    *,
    max_marginal_burn_per_pct_q: float = MAX_MARGINAL_BURN_PER_PCT_QUALITY,
    bottom_upgrade_max_burn_per_pct_q: float = BOTTOM_UPGRADE_MAX_BURN_PER_PCT_QUALITY,
    min_bottom_upgrade_quality_gain_pct: float = MIN_BOTTOM_UPGRADE_QUALITY_GAIN_PCT,
) -> list[int]:
    """Indices of ``(quality, burn)`` points passing the two-sided practical frontier walk.

    Walks ascending by ``(burn, -quality)``:
    - Top guardrail: advances the anchor only when marginal quota burn per ``+1%``
      relative quality gain stays within ``max_marginal_burn_per_pct_q``.
    - Bottom guardrail: steps past a low-quality cheap/free model when a stronger
      model above it gains at least ``min_bottom_upgrade_quality_gain_pct``% quality
      for at most ``bottom_upgrade_max_burn_per_pct_q`` extra burn per ``+1%`` quality.
    """
    if len(points) <= 1:
        return list(range(len(points)))
    order = sorted(range(len(points)), key=lambda i: (points[i][1], -points[i][0]))
    anchor_idx = order[0]
    anchor_q, anchor_burn = points[anchor_idx]
    if not math.isfinite(anchor_burn):
        return order
    accepted = [anchor_idx]
    for idx in order[1:]:
        q, burn = points[idx]
        if not math.isfinite(burn):
            continue
        # Keep exact (quality, burn) ties so downstream speed/recency tie-breakers still run.
        if q == anchor_q and burn == anchor_burn:
            accepted.append(idx)
            continue
        if q <= anchor_q:
            continue
        if anchor_q <= 0.0:
            accepted.append(idx)
            anchor_q, anchor_burn = q, burn
            continue
        pct_q_gain = (q - anchor_q) / anchor_q * 100.0
        marginal_cost = (burn - anchor_burn) / pct_q_gain
        if marginal_cost <= max_marginal_burn_per_pct_q + 1e-9:
            accepted.append(idx)
            anchor_q, anchor_burn = q, burn

    start = 0
    while start < len(accepted) - 1:
        cur_q, cur_burn = points[accepted[start]]
        if cur_q <= 0.0:
            break
        upgraded: int | None = None
        for j in range(start + 1, len(accepted)):
            q, burn = points[accepted[j]]
            if q <= cur_q:
                continue
            pct_q_gain = (q - cur_q) / cur_q * 100.0
            marginal_cost = (burn - cur_burn) / pct_q_gain
            if (
                pct_q_gain >= min_bottom_upgrade_quality_gain_pct - 1e-9
                and marginal_cost <= bottom_upgrade_max_burn_per_pct_q + 1e-9
            ):
                upgraded = j
                break
        if upgraded is None:
            break
        start = upgraded
    return accepted[start:]


def practical_frontier(
    frontier: Sequence[NormalizedModel],
    *,
    max_marginal_burn_per_pct_q: float = MAX_MARGINAL_BURN_PER_PCT_QUALITY,
    bottom_upgrade_max_burn_per_pct_q: float = BOTTOM_UPGRADE_MAX_BURN_PER_PCT_QUALITY,
    min_bottom_upgrade_quality_gain_pct: float = MIN_BOTTOM_UPGRADE_QUALITY_GAIN_PCT,
) -> list[NormalizedModel]:
    """Return the subset of Pareto-frontier models passing the two-sided value guardrails."""
    indices = practical_frontier_indices(
        [(m.effective_quality or 0.0, model_burn(m)) for m in frontier],
        max_marginal_burn_per_pct_q=max_marginal_burn_per_pct_q,
        bottom_upgrade_max_burn_per_pct_q=bottom_upgrade_max_burn_per_pct_q,
        min_bottom_upgrade_quality_gain_pct=min_bottom_upgrade_quality_gain_pct,
    )
    return [frontier[i] for i in indices]


def _apply_non_gate_filters(
    models: list[NormalizedModel], c: SelectionCriteria
) -> list[NormalizedModel]:
    """Apply privacy/region, context, output, output-cost, speed, and quota-burn constraints."""
    skips = c.skip_models
    min_ctx = c.min_context
    min_out = c.min_output
    max_cost = c.max_output_cost
    max_burn = c.max_burn
    explicit_min_speed = c.min_speed if c.min_speed is not None and c.min_speed > 0 else None

    return [
        m
        for m in models
        if catalogue_eligibility_reason(m, plan=c.plan) is None
        and (not skips or not matches_any_id(m, skips))
        and passes_privacy(m, c)
        and (min_ctx <= 0 or m.limit.context >= min_ctx)
        and (min_out <= 0 or m.limit.output >= min_out)
        and (max_cost is None or m.is_zero_cost or m.cost.output <= max_cost)
        and (max_burn is None or compute_burn_pct(m) <= max_burn)
        and (
            explicit_min_speed is None
            or (m.speed_tps is not None and m.speed_tps >= explicit_min_speed)
        )
    ]


def _apply_filters(models: list[NormalizedModel], c: SelectionCriteria) -> list[NormalizedModel]:
    """Apply privacy/region, capability, health, context, output, cost, speed, and burn constraints."""
    return [
        m
        for m in _apply_non_gate_filters(models, c)
        if not capability_reasons(m, c) and not health_reasons(m, c)
    ]


def _active_filter_summary(c: SelectionCriteria, min_speed_tps: float | None) -> str:
    """Summarize active filters for ``NoEligibleModelsError`` messages."""
    parts: list[str] = []
    if c.max_burn is not None:
        parts.append(f"max_burn={c.max_burn:g}%")
    if min_speed_tps is not None:
        parts.append(f"min_speed={min_speed_tps:g} tok/s")
    if c.max_output_cost is not None:
        parts.append(f"max_output_cost=${c.max_output_cost:g}")
    if c.min_context > 0:
        parts.append(f"min_context={c.min_context}")
    if c.min_output > 0:
        parts.append(f"min_output={c.min_output}")
    if c.require_zdr:
        parts.append("require_zdr=True")
    if c.max_retention_days is not None:
        parts.append(f"max_retention_days={c.max_retention_days}")
    if c.skip_models:
        parts.append(f"skip={','.join(sorted(c.skip_models))}")
    if not c.allow_global_region:
        parts.append("global_region=blocked")
    if not c.allow_paid_training:
        parts.append("paid_training=blocked")
    return ", ".join(parts) if parts else "none"


def _excluded_models(
    models: list[NormalizedModel], c: SelectionCriteria
) -> list[dict[str, object]]:
    """Describe models that cannot occupy any tier under the effective criteria."""
    excluded: list[dict[str, object]] = []
    for m in sorted(models, key=lambda model: model.id):
        reasons = exclusion_reasons(m, c)
        if reasons:
            excluded.append({"model_id": m.full_id, "reasons": reasons})
    return excluded


@dataclass(frozen=True)
class TierSelection:
    """Primary picks and ordered candidates from the filtered, evaluated model pool."""

    primary: dict[str, str]
    candidates: dict[str, list[str]]
    models: list[NormalizedModel]
    tier_rankings: dict[str, list[NormalizedModel]]
    excluded: list[dict[str, object]]


def _is_unused(m: NormalizedModel, used: set[str]) -> bool:
    return not matches_any_id(m, used)


def _claim(selected: dict[str, str], used: set[str], tier: str, m: NormalizedModel) -> None:
    selected[tier] = m.full_id
    used.add(m.id)
    used.add(m.full_id)


def _pick_unused(ranked: list[NormalizedModel], used: set[str]) -> NormalizedModel | None:
    """First unused model, or the top one when every candidate is already claimed."""
    return next((m for m in ranked if _is_unused(m, used)), ranked[0] if ranked else None)


def _seed_selection(
    models: list[NormalizedModel],
    preferred: dict[str, str],
    free_ranked: list[NormalizedModel],
    plan: str,
) -> tuple[dict[str, str], set[str]]:
    """Apply pinned preferences, then pick the free tier."""
    selected: dict[str, str] = {}
    used: set[str] = set()
    for tier in STANDARD_TIERS:
        pref = preferred.get(tier)
        if pref:
            hit = next(
                (
                    m
                    for m in models
                    if pref in (m.full_id, m.id)
                    and catalogue_eligibility_reason(m, plan=plan) is None
                ),
                None,
            )
            if hit:
                _claim(selected, used, tier, hit)
    if "free" not in selected:
        free_pick = _pick_unused(free_ranked, used)
        if free_pick:
            _claim(selected, used, "free", free_pick)
    return selected, used


def _tie_tail(m: NormalizedModel, *, include_speed: bool = False) -> tuple[object, ...]:
    """Return optional negative speed followed by the deterministic recency key."""
    if include_speed:
        return (-(m.speed_tps or 0.0), recency_key(m))
    return (recency_key(m),)


def _pareto_rank_key(
    m: NormalizedModel,
    *,
    include_speed: bool = False,
) -> tuple[object, ...]:
    """Sort key for Pareto-evaluated models: BPE desc, quality desc, burn asc."""
    return (
        -(m.bpe or 0.0),
        -(m.effective_quality or 0.0),
        model_burn(m),
        *_tie_tail(m, include_speed=include_speed),
    )


def _pick_paid_tiers(
    selected: dict[str, str], used: set[str], tier_rankings: dict[str, list[NormalizedModel]]
) -> None:
    for tier in PAID_TIERS:
        if tier not in selected and tier_rankings[tier]:
            _claim(selected, used, tier, tier_rankings[tier][0])


def _pool(frontier: list[NormalizedModel], min_quality: float) -> list[NormalizedModel]:
    """Frontier members at or above ``min_quality``, or the whole frontier when none qualify."""
    return [m for m in frontier if (m.effective_quality or 0.0) >= min_quality] or frontier


def _rank_paid_tiers(
    evaluated: list[NormalizedModel],
    c: SelectionCriteria,
    *,
    min_speed_tps: float | None = None,
) -> dict[str, list[NormalizedModel]]:
    """Rank the practical Pareto frontier for each paid tier's objective."""
    benchmarked = filter_benchmarked_models(
        evaluated,
        c.skip_models,
        profile=c.profile,
        weights=c.weights,
        min_speed_tps=min_speed_tps,
    )
    if not benchmarked:
        raise BenchmarksUnavailableError(
            "Pareto ranking requires Artificial Analysis benchmarks, but no eligible "
            "models have benchmark data; AA data is missing or failed"
        )

    def value_key(m: NormalizedModel, *, include_speed: bool) -> tuple[object, ...]:
        q = m.effective_quality or 0.0
        burn = model_burn(m)
        value = _value(q, burn)
        return (
            not bool(m.is_pareto),
            -value,
            -q,
            burn,
            -(m.bpe or 0.0),
            *_tie_tail(m, include_speed=include_speed),
        )

    def light_key(m: NormalizedModel) -> tuple[object, ...]:
        return (
            not bool(m.is_pareto),
            model_burn(m),
            -(m.effective_quality or 0.0),
            -(m.bpe or 0.0),
            *_tie_tail(m, include_speed=True),
        )

    frontier = [m for m in benchmarked if m.is_pareto] or benchmarked
    practical = practical_frontier(frontier)
    best_quality = max((m.effective_quality or 0.0 for m in practical), default=0.0)
    heavy_pool = _pool(practical, best_quality * HEAVY_QUALITY_RATIO)
    balanced_pool = _pool(practical, best_quality * BALANCED_QUALITY_RATIO)
    # A zero-burn model is always the lowest-burn frontier member, so light needs a
    # quality floor or a much weaker free model would win it over a capable paid one.
    light_pool = _pool(practical, best_quality * LIGHT_QUALITY_RATIO)
    return {
        "heavy": sorted(heavy_pool, key=lambda m: value_key(m, include_speed=True)),
        "balanced": sorted(balanced_pool, key=lambda m: value_key(m, include_speed=False)),
        "light": sorted(light_pool, key=light_key),
    }


def _evaluate(
    models: list[NormalizedModel],
    c: SelectionCriteria,
    *,
    min_speed_tps: float | None = None,
) -> list[NormalizedModel]:
    return evaluate_pareto(
        models,
        profile=c.profile,
        skip_models=c.skip_models,
        weights=c.weights,
        min_speed_tps=0.0 if min_speed_tps is None else min_speed_tps,
    )


def _diversify_free_tier(selected: dict[str, str], free_ranked: list[NormalizedModel]) -> None:
    """Give the free tier the runner-up when a paid tier already claimed its pick."""
    paid_picks = {selected[tier] for tier in PAID_TIERS if selected.get(tier)}
    if selected.get("free") and selected["free"] in paid_picks:
        runner_up = next((m for m in free_ranked if m.full_id not in paid_picks), None)
        if runner_up is not None:
            selected["free"] = runner_up.full_id


def _allocate_tiers(
    models: list[NormalizedModel],
    c: SelectionCriteria,
    evaluated: list[NormalizedModel],
    *,
    min_speed_tps: float | None = None,
) -> tuple[dict[str, str], dict[str, list[NormalizedModel]], list[NormalizedModel]]:
    """Allocate tiers from one evaluated pool; paid tiers may share a model."""
    free_ranked = rank_free_models(evaluated, skip_models=c.skip_models, plan=c.plan)
    tier_rankings = _rank_paid_tiers(evaluated, c, min_speed_tps=min_speed_tps)
    selected, used = _seed_selection(models, c.preferred_tiers, free_ranked, c.plan)
    _pick_paid_tiers(selected, used, tier_rankings)
    if "free" not in c.preferred_tiers:
        _diversify_free_tier(selected, free_ranked)
    for tier in STANDARD_TIERS:
        selected.setdefault(tier, "")
    return selected, tier_rankings, free_ranked


def _resolve_filtered_pool(
    priced: list[NormalizedModel], c: SelectionCriteria
) -> tuple[list[NormalizedModel], SelectionCriteria, float | None]:
    """Apply filters and relax built-in defaults (fast speed floor, default max_burn) if empty."""
    gates = [*active_capability_gates(c), *active_health_gates(c)]

    def attempt(
        crit: SelectionCriteria,
    ) -> tuple[list[NormalizedModel], SelectionCriteria, float | None, bool, bool]:
        non_gate = _apply_non_gate_filters(priced, crit)
        filtered = [
            m for m in non_gate if not capability_reasons(m, crit) and not health_reasons(m, crit)
        ]
        speed_floor = effective_min_speed(crit)
        if filter_benchmarked_models(
            filtered,
            crit.skip_models,
            profile=crit.profile,
            weights=crit.weights,
            min_speed_tps=speed_floor,
        ):
            return filtered, crit, speed_floor, True, False
        if crit.min_speed is None and speed_floor is not None:
            relaxed_speed_crit = replace(crit, min_speed=0.0)
            if filter_benchmarked_models(
                filtered,
                crit.skip_models,
                profile=crit.profile,
                weights=crit.weights,
                min_speed_tps=None,
            ):
                return filtered, relaxed_speed_crit, None, True, False
        gates_removed = bool(
            gates
            and filter_benchmarked_models(
                non_gate,
                crit.skip_models,
                profile=crit.profile,
                weights=crit.weights,
                min_speed_tps=None,
            )
        )
        return filtered, crit, speed_floor, False, gates_removed

    def raise_gate_error(filtered: list[NormalizedModel]) -> None:
        reason = (
            "no models remain after filtering"
            if not filtered
            else "no benchmarked models remain after filtering"
        )
        raise CapabilityGateError(
            f"{reason} (active gates: {', '.join(gates)}); no tier can be ranked"
        )

    filtered, eff_c, paid_min_speed, ok, gates_removed = attempt(c)
    if ok:
        return filtered, eff_c, paid_min_speed
    if gates_removed:
        raise_gate_error(filtered)

    if c.max_burn is not None and not is_strict_max_burn(c):
        filtered, eff_c, paid_min_speed, ok, gates_removed = attempt(replace(c, max_burn=None))
        if ok:
            return filtered, eff_c, paid_min_speed
        if gates_removed:
            raise_gate_error(filtered)

    summary = _active_filter_summary(c, effective_min_speed(c))
    raise NoEligibleModelsError(
        f"No benchmarked models satisfy the active filters ({summary}); "
        "relax filters or pass --no-max-burn / --min-speed 0"
    )


def _prepare_and_resolve(
    models: list[NormalizedModel], c: SelectionCriteria, *, available_only: bool = False
) -> tuple[list[NormalizedModel], list[NormalizedModel], SelectionCriteria, float | None]:
    """Apply price basis, verify raw AA availability, filter, and relax defaults if needed."""
    priced = apply_price_basis(models, c.price_basis, c.at)
    gates = [*active_capability_gates(c), *active_health_gates(c)]
    if gates:
        gate_check_c = c if is_strict_max_burn(c) else replace(c, max_burn=None)
        if not _apply_filters(priced, gate_check_c):
            raise CapabilityGateError(
                f"no models remain after filtering (active gates: {', '.join(gates)}); "
                "no tier can be ranked"
            )
    raw_benchmarked = [
        m
        for m in priced
        if catalogue_eligibility_reason(m, plan=c.plan) is None
        and is_model_available(m)
        and has_benchmark_data(m, profile=c.profile, weights=c.weights)
    ]
    if not raw_benchmarked:
        raise BenchmarksUnavailableError(
            "Pareto ranking requires Artificial Analysis benchmarks, but no eligible "
            "models have benchmark data; AA data is missing or failed"
        )
    filtered, eff_c, paid_min_speed = _resolve_filtered_pool(priced, c)
    if available_only:
        filtered = [m for m in filtered if is_model_available(m)]
    return priced, filtered, eff_c, paid_min_speed


def select_tiers(models: list[NormalizedModel], c: SelectionCriteria) -> TierSelection:
    """Pick one model per tier plus up to ``c.top_n`` ordered candidates."""
    priced, filtered, eff_c, paid_min_speed = _prepare_and_resolve(models, c)
    evaluated = _evaluate(filtered, eff_c, min_speed_tps=paid_min_speed)
    selected, tier_rankings, free_ranked = _allocate_tiers(
        filtered, eff_c, evaluated, min_speed_tps=paid_min_speed
    )
    primary = {tier: selected.get(tier, "") for tier in STANDARD_TIERS}
    selected_ids = set(primary.values())
    excluded = [
        item for item in _excluded_models(priced, eff_c) if item["model_id"] not in selected_ids
    ]

    if c.top_n <= 1:
        return TierSelection(
            primary,
            {tier: ([primary[tier]] if primary[tier] else []) for tier in STANDARD_TIERS},
            evaluated,
            tier_rankings,
            excluded,
        )

    frontier = [m for m in evaluated if m.is_pareto]
    practical = practical_frontier(frontier)
    practical_ids = {m.full_id for m in practical}
    practical_paid = sorted(practical, key=lambda m: _pareto_rank_key(m, include_speed=True))
    remaining_frontier = sorted(
        [m for m in frontier if m.full_id not in practical_ids],
        key=lambda m: _pareto_rank_key(m, include_speed=True),
    )

    def fill(tier: str, pools: list[list[NormalizedModel]]) -> list[str]:
        candidates = [primary[tier]] if primary[tier] else []
        for ranked in pools:
            for m in ranked:
                if len(candidates) >= c.top_n:
                    break
                if m.full_id not in candidates:
                    candidates.append(m.full_id)
        return candidates

    candidates = {"free": fill("free", [free_ranked])}
    for tier in PAID_TIERS:
        candidates[tier] = fill(tier, [tier_rankings[tier], practical_paid, remaining_frontier])
    return TierSelection(
        primary,
        {tier: candidates[tier] for tier in STANDARD_TIERS},
        evaluated,
        tier_rankings,
        excluded,
    )


def rank_catalog(models: list[NormalizedModel], c: SelectionCriteria) -> list[NormalizedModel]:
    """Rank available models by Pareto metrics and annotate tier assignments."""
    _, available_models, eff_c, paid_min_speed = _prepare_and_resolve(
        models, c, available_only=True
    )
    evaluated = _evaluate(available_models, eff_c, min_speed_tps=paid_min_speed)
    ranked = sorted(evaluated, key=lambda m: _pareto_rank_key(m))
    tiers_map, _, _ = _allocate_tiers(
        available_models, eff_c, evaluated, min_speed_tps=paid_min_speed
    )
    tier_by_full_id: dict[str, str] = {}
    for tier_name, full_id in tiers_map.items():
        if full_id and full_id not in tier_by_full_id:
            tier_by_full_id[full_id] = tier_name

    return [
        m.model_copy(
            update={
                "rank": idx,
                "tier": tier_by_full_id.get(m.full_id),
                "effective_quality": m.effective_quality,
            }
        )
        for idx, m in enumerate(ranked, start=1)
    ]
