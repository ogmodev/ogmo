"""Markdown renderer for the live Pareto analysis page (analysis.md)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from opencode_go_model_optimizer.engine.tiers import (
    BALANCED_QUALITY_RATIO,
    HEAVY_QUALITY_RATIO,
    LIGHT_QUALITY_RATIO,
    STANDARD_TIERS,
    practical_frontier_indices,
)
from opencode_go_model_optimizer.formatters.markdown import (
    format_allowance_value,
    format_burn,
    format_float,
    is_number,
    render_markdown_table,
    render_mermaid_flowchart,
    render_mermaid_xychart,
    sanitize_mermaid_id,
)

from .charts import generate_analysis_svgs
from .common import (
    _aa_source_lines,
    _explanation_values,
    _has_benchmarks,
    _join_lines,
    _model_burn_pct,
    _model_quality,
    _normalize_site_url,
    _render_full_catalog_section,
    _render_report_header,
    _short_model_id,
    _tier_parts,
    _tier_pick_id,
    stale_banner,
)


def _render_free_matrix_section(free_matrix: list[dict[str, Any]]) -> list[str]:
    # A missing pick is a visible placeholder, identical in the table and the graph:
    # never a word ("None") that reads like a model id.
    model_ids = [row.get("model_id") or "-" for row in free_matrix]
    # One label per row, shared by the table and the graph: a missing key and an
    # explicit null both fall back to a numbered setting, never to the literal "None".
    labels = [row.get("label") or f"Setting {i + 1}" for i, row in enumerate(free_matrix)]
    table_rows = [
        [
            labels[i],
            f"`{row.get('flags', '')}`",
            f"`{model_ids[i]}`",
        ]
        for i, row in enumerate(free_matrix)
    ]
    mids = [_short_model_id(model_id) for model_id in model_ids]
    nodes = [(f"S{i}", labels[i]) for i in range(len(free_matrix))]
    edges = [(f"S{i}", sanitize_mermaid_id(mid, "M_"), mid) for i, mid in enumerate(mids)]
    return [
        "",
        "---",
        "",
        "### 2. Live Free-Tier Picks Across Privacy/Region Flags",
        "",
        *render_markdown_table(["Setting", "CLI Flags", "Selected Free Model"], table_rows),
        "",
        *render_mermaid_flowchart(nodes, edges),
    ]


def _render_multi_plan_section(
    plan_payloads: dict[str, dict[str, Any]],
    generated_svgs: list[str],
    *,
    heading: str = "### 3. Multi-Plan Tier Selections & Top-3 Fallbacks",
    include_chart_image: bool = True,
) -> list[str]:
    table_rows: list[list[str]] = []
    nodes: list[tuple[str, str]] = []
    edges: list[tuple[str, str, str]] = []
    burn_items: list[tuple[str, float]] = []

    for p_name, p_data in plan_payloads.items():
        tiers_dict, explanations, fallbacks_map = _tier_parts(p_data)
        p_node = sanitize_mermaid_id(p_name, "Plan_")
        nodes.append((p_node, p_name))

        for tier in STANDARD_TIERS:
            if tier not in tiers_dict and tier not in explanations and tier not in fallbacks_map:
                continue
            ex = explanations.get(tier) or {}
            values = _explanation_values(ex)
            pick = _tier_pick_id(tier, explanations, tiers_dict)
            fallback_ids = [str(fb) for fb in fallbacks_map.get(tier) or []]
            fallback_str = ", ".join(f"`{fid}`" for fid in fallback_ids) if fallback_ids else "-"
            burn = ex.get("quota_burn_pct")
            table_rows.append(
                [
                    f"`{p_name}`",
                    f"**{tier}**",
                    f"`{pick}`",
                    fallback_str,
                    values["allowance"],
                    values["output"],
                    values["burn"],
                ]
            )

            tier_label = f"{tier}: {_short_model_id(pick)}"
            if fallback_ids:
                tier_label += f" (fb: {_short_model_id(fallback_ids[0])})"
            edges.append((p_node, sanitize_mermaid_id(f"{p_name}_{tier}", "T_"), tier_label))

            if is_number(burn):
                burn_items.append((f"{p_name}:{tier}", round(float(burn), 1)))

    lines = [
        "",
        "---",
        "",
        heading,
        "",
        *render_markdown_table(
            ["Plan", "Tier", "Pick", "Fallbacks", "Allowance", "Output Cost", "Burn %"],
            table_rows,
        ),
        "",
        *render_mermaid_flowchart(nodes, edges),
    ]

    if len(burn_items) >= 2:
        max_bar = max((item[1] for item in burn_items), default=0.0)
        y_max = max(100, math.ceil(max_bar / 10.0) * 10)
        lines.extend(
            [
                "",
                *render_mermaid_xychart(
                    "Quota Burn % Across Plans and Tiers",
                    [item[0] for item in burn_items],
                    y_axis=f'"Quota Burn %" 0 --> {y_max}',
                    bars=[[item[1] for item in burn_items]],
                ),
            ]
        )

    if include_chart_image and "multi-plan-comparison.svg" in generated_svgs:
        lines.extend(["", "![Multi-Plan Comparison](charts/multi-plan-comparison.svg)"])
    return lines


def _collect_pareto_models(
    rank_models: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], bool]:
    pareto_models = [m for m in rank_models if m.get("is_pareto")]
    pareto_models.sort(key=_model_quality, reverse=True)
    return pareto_models, any(_has_benchmarks(m) for m in rank_models)


def _pareto_rows(
    pareto_models: list[dict[str, Any]],
    heavy: float,
    balanced: float,
    light: float,
    top_pruned_ids: set[str] | None = None,
    bottom_pruned_ids: set[str] | None = None,
) -> list[list[str]]:
    top_pruned = top_pruned_ids or set()
    bottom_pruned = bottom_pruned_ids or set()
    rows: list[list[str]] = []
    for m in pareto_models:
        q = _model_quality(m)
        burn = _model_burn_pct(m)
        if burn == 0.0 and q > 0:
            value_str = "∞"
        else:
            value_str = format_float(
                q / burn if burn is not None and burn > 0 and q > 0 else 0.0, 2
            )
        if m["full_id"] in top_pruned:
            bands_str = "pruned (diminishing returns)"
        elif m["full_id"] in bottom_pruned:
            bands_str = "pruned (outclassed on value)"
        else:
            bands: list[str] = []
            if q >= heavy:
                bands.append("heavy")
            if q >= balanced:
                bands.append("balanced")
            if q >= light:
                bands.append("light")
            bands_str = ", ".join(bands) if bands else "-"
        values = _explanation_values(m)
        rows.append(
            [
                f"`{m['full_id']}`",
                values["iq"],
                values["engineering"],
                f"`{format_float(q, 1)}`",
                format_burn(burn),
                format_allowance_value(m.get("monthly_allowance")),
                value_str,
                bands_str,
            ]
        )
    return rows


def render_analysis_markdown(
    select_payload: dict[str, Any],
    rank_models: list[dict[str, Any]],
    plan_payloads: dict[str, dict[str, Any]] | None = None,
    free_matrix: list[dict[str, Any]] | None = None,
    run_url: str | None = None,
    charts_dir: str | Path | None = None,
    site_url: str | None = None,
    snapshot_payload: dict[str, Any] | None = None,
) -> str:
    """Render the comprehensive Pareto analysis markdown (analysis.md)."""
    site_base = _normalize_site_url(site_url)
    lines = stale_banner(select_payload, snapshot_payload)
    lines.extend(
        _render_report_header(
            "# OpenCode Go Model Optimizer — Live Pareto Analysis & Catalog",
            select_payload,
            run_url=run_url,
            site_base=site_base,
            include_pages_home=False,
        )
    )

    pareto_models, has_aa = _collect_pareto_models(rank_models)
    practical_idx = set(
        practical_frontier_indices(
            [(_model_quality(m), _model_burn_pct(m) or 0.0) for m in pareto_models]
        )
    )
    practical_models = [m for i, m in enumerate(pareto_models) if i in practical_idx]
    top_source = practical_models or pareto_models
    top_quality = max((_model_quality(m) for m in top_source), default=0.0)
    top_pruned_ids = {
        m["full_id"]
        for i, m in enumerate(pareto_models)
        if i not in practical_idx and _model_quality(m) > top_quality
    }
    bottom_pruned_ids = {
        m["full_id"]
        for i, m in enumerate(pareto_models)
        if i not in practical_idx and m["full_id"] not in top_pruned_ids
    }
    heavy_cutoff = HEAVY_QUALITY_RATIO * top_quality
    balanced_cutoff = BALANCED_QUALITY_RATIO * top_quality
    light_cutoff = LIGHT_QUALITY_RATIO * top_quality

    generated_svgs: list[str] = []
    if charts_dir:
        generated_svgs = generate_analysis_svgs(
            charts_dir=Path(charts_dir),
            pareto_models=pareto_models,
            rank_models=rank_models,
            plan_payloads=plan_payloads,
            top_quality=top_quality,
            heavy_cutoff=heavy_cutoff,
            balanced_cutoff=balanced_cutoff,
        )

    lines.extend(["", "---", "", "### 1. Live Pareto Frontier & Quality/Value Bands", ""])
    lines.extend(
        [
            f"- **Top Frontier Quality**: `{format_float(top_quality, 1)}`",
            f"- **Heavy Band Cutoff (≥ {HEAVY_QUALITY_RATIO:.0%})**: `{format_float(heavy_cutoff, 1)}`",
            f"- **Balanced Band Cutoff (≥ {BALANCED_QUALITY_RATIO:.0%})**: `{format_float(balanced_cutoff, 1)}`",
            "",
            *render_markdown_table(
                [
                    "Model ID",
                    "AA IQ",
                    "Engineering",
                    "Quality",
                    "Burn %",
                    "Allowance",
                    "Value",
                    "Eligible Bands",
                ],
                _pareto_rows(
                    pareto_models,
                    heavy_cutoff,
                    balanced_cutoff,
                    light_cutoff,
                    top_pruned_ids,
                    bottom_pruned_ids,
                ),
            ),
        ]
    )
    if "pareto-frontier.svg" in generated_svgs:
        lines.extend(["", "![Live Pareto Frontier Curve](charts/pareto-frontier.svg)"])

    if free_matrix:
        lines.extend(_render_free_matrix_section(free_matrix))
    if plan_payloads:
        lines.extend(_render_multi_plan_section(plan_payloads, generated_svgs))
    if rank_models:
        lines.extend(
            [
                "",
                "---",
                "",
                *_render_full_catalog_section(
                    "### 4. Full Ranked Catalog (`rank`)",
                    rank_models,
                    chart="catalog-ranking.svg"
                    if "catalog-ranking.svg" in generated_svgs
                    else None,
                ),
            ]
        )
    if has_aa:
        lines.extend(_aa_source_lines(rule=True))
    return _join_lines(lines, mode="keep")
