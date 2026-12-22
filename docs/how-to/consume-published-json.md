# Consume the published JSON

Run Optimizer refreshes the published picks every eight hours (07:00, 15:00 and 23:00 UTC) and on
pushes to `main`. You do not need to install the CLI to use them.

## Read the primary payload

`select.json` is the consumer contract. One response contains every OpenCode plan. The canonical
URL is <https://ogmo.dev/ogmo/select.json>: the `ogmo.dev` domain belongs to the organization
site and serves each repository's Pages site under its repository path (see
[Source repository]({{REPO_URL}})). A fork publishes at its own Pages base URL instead —
conventionally `https://<owner>.github.io/ogmo/select.json`, where `<owner>` is the repository
owner:

```bash
curl -s https://ogmo.dev/ogmo/select.json \
  | jq '.plans | with_entries(.value = {tiers: .value.tiers, fallbacks: .value.fallbacks})'
```

`select.json`, `models.json` and `free-matrix.json` have v1 JSON Schemas:
<https://ogmo.dev/ogmo/schemas/v1/select.v1.schema.json>,
<https://ogmo.dev/ogmo/schemas/v1/models.v1.schema.json> and
<https://ogmo.dev/ogmo/schemas/v1/free-matrix.v1.schema.json>. Each root is open - additive keys never
fail - and the object roots and every array row carry `required` entries that catch a removed
contract key.

The shape is one versioned envelope with a map of plans:

```json
{
  "schema_version": 1,
  "plan": "go",
  "tiers": {"heavy": "opencode-go/model-a", "balanced": "opencode-go/model-b", "light": "opencode-go/model-c", "free": "opencode-go/model-d"},
  "snapshot": {"source": "live", "benchmark_source": "aa_live"},
  "generated_at": "YYYY-MM-DDTHH:MM:SSZ",
  "plans": {
    "go": {"plan": "go", "tiers": {"heavy": "opencode-go/model-a", "balanced": "opencode-go/model-b", "light": "opencode-go/model-c", "free": "opencode-go/model-d"}},
    "go-plus": {"plan": "go-plus", "tiers": {"heavy": "opencode-go/model-e", "balanced": "opencode-go/model-b", "light": "opencode-go/model-c", "free": "opencode-go/model-d"}},
    "go-teams": {"plan": "go-teams", "tiers": {"heavy": "opencode-go/model-f", "balanced": "opencode-go/model-b", "light": "opencode-go/model-c", "free": "opencode-go/model-d"}}
  }
}
```

Model IDs and names are illustrative. Each `plans.<plan>` value has the same schema as the old
single-plan payload; common fields such as `snapshot` and `settings` are repeated inside each entry
so a plan can be consumed on its own. The top-level `plan`, `tiers`, `names`, `fallbacks`,
`explanations` and `excluded` fields mirror the primary plan for older consumers. New code should
read `plans` and ignore plan keys it does not recognise.

For every field, see the [JSON output reference](../reference/outputs.md). In practice,
`plans.<plan>.tiers`, `names` and `fallbacks` are all a consumer needs. Read
`plans.<plan>.snapshot` before showing benchmark-derived claims, and `settings` before comparing
two runs.

## Use fallbacks

The CI publisher runs `select --format json --explain --top-n 3`, so each paid tier normally has an
ordered fallback chain. The examples below read a local `select.json`, so download it once:

```bash
curl -s -O https://ogmo.dev/ogmo/select.json
```

```bash
jq -r '.plans["go-plus"].fallbacks.heavy[]?' select.json
```

Try the primary pick first. Move to the next candidate when the primary is unavailable in your
client, or when you want to spread work across providers. A tier can share its primary model with
another tier; the fallback chain is still ordered by the same ranking rules.

<!-- recipe: fallback-chain -->
```bash
jq -c '.plans.go.fallbacks.heavy // []' select.json
```

The chain is primary-first: element `[0]` equals the tier's own value, followed by its fallbacks in
published order.

## Filter free picks by ZDR eligibility

`free-matrix.json` is a bare array with one row per privacy and region flag combination. Download
it first:

```bash
curl -s -O https://ogmo.dev/ogmo/free-matrix.json
```

Its v1 schema is <https://ogmo.dev/ogmo/schemas/v1/free-matrix.v1.schema.json>.

`zdr_eligible` is tri-state: `true` means the picked model is zero-data-retention, `false` means it
is not, and `null` means the upstream did not publish it - or that the row has no picked model
(`model_id` is null, because the combination failed or had no free pick), in which case there is
nothing to judge. Treat `null` as unknown, never as eligible.

<!-- recipe: zdr-only -->
```bash
jq -r '.[] | select(.zdr_eligible == true) | .model_id' free-matrix.json
```

Keep the comparison at `== true`. `//` treats both `false` and `null` as absent, so
`select(.zdr_eligible // true)` would include every row - `false` and `null` alike - not just the
proven-ZDR ones, and bare truthiness would accept any non-empty string a future bug might write.

## Turn picks into OpenCode config

The two forms below read the same tiers and fallbacks. The agent name `build` is only an example:
any tier or agent name works. The named plugin is third-party, and this repository never installs
it or changes your config; pin the version you install yourself. The plugin-options shape is what
the plugin's README documented at the time of writing - check its options after upgrading.

The legacy v1 form uses the singular `agent` map:

<!-- recipe: v1-agent-config -->
```bash
jq '{agent: {build: {model: .plans.go.tiers.heavy, fallback_models: (.plans.go.fallbacks.heavy // [])}}}' select.json
```

The OpenCode v2 plugin-options form uses the plural `agents` map inside the plugin options:

<!-- recipe: v2-plugin-options -->
```bash
# Pin opencode-runtime-fallback to the version whose options you reviewed.
jq '{plugins: [{package: "opencode-runtime-fallback", options: {agents: {build: {fallback_models: (.plans.go.fallbacks.heavy // [])}}}}]}' select.json
```

`// []` is used only where the left side is an array. Never apply it to a tri-state boolean such
as `zdr_eligible`.

## Handle stale intelligence

Check `plans.<plan>.snapshot.benchmark_source` (or the top-level `snapshot` for the primary plan)
before treating a pick as fresh:

| Value | Meaning | What to do |
| --- | --- | --- |
| `aa_live` | Fetched from Artificial Analysis in this run | Fresh |
| `aa_cache` | Loaded from the AA cache within its TTL | Fresh enough for the configured TTL |
| `aa_stale` | Cached data used after a failed fetch, or older than the TTL | Keep serving, but label it stale and show `intelligence_fetched_at` |
| `none` | No benchmark data exists | Paid ranking should have failed; do not present paid picks as current |

A stale run still publishes valid picks. The site shows a stale-intelligence banner with the
cached timestamp, age and fetch error; the CLI prints the same information to stderr. If the data
is stale, tell your users instead of hiding the timestamp.

## Poll from code

Use a plain HTTP GET. The payload is public and needs no authentication. Point
`OGMO_SELECT_URL` at your own published copy (for example a fork's Pages site) to override the
canonical default:

```python
import json
import os
import urllib.request

URL = os.environ.get("OGMO_SELECT_URL", "https://ogmo.dev/ogmo/select.json")

with urllib.request.urlopen(URL, timeout=10) as response:
    payload = json.load(response)

for plan, selection in payload["plans"].items():
    heavy = selection["tiers"]["heavy"]
    if selection["snapshot"]["benchmark_source"] == "aa_stale":
        print(f"{plan}: warning: intelligence data is stale")
```

Cache the response for your own cadence. The publisher refreshes every eight hours; there is no
need to poll more often.

## Attribute Artificial Analysis

When you display `aa_iq`, `aa_engineering` or `speed_tps`, include:
"Source: Artificial Analysis (artificialanalysis.ai)."

`aa_engineering` is the Artificial Analysis Engineering Index. When AA publishes multiple
reasoning-effort rows for the same model family, the optimizer matches the canonical flagship
entry rather than letting a lower-effort variant overwrite it.

## See also

- [Choose models for a workload](choose-models-for-a-workload.md)
- [JSON output reference](../reference/outputs.md)
- [Data & freshness](../explanation/data-sources.md)
