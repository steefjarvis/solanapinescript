# Strategy JSON Schema — Design (Phase 1A)

Date: 2026-04-22
Status: Approved (brainstorm)
Scope: Foundation schema for JARVIS strategies. Blocks all downstream Phase 1 work (seeds, Pine generator, LLM lint, UI editor).

## Purpose

Define the canonical shape of a JARVIS trading strategy: a JSON structure that captures entry logic, exit logic, and sizing with enough expressiveness to cover the 5 seed strategies, while staying simple enough that the Pine generator, UI editor, and LLM lint pass remain tractable.

The schema is the contract between five subsystems:

- Strategy UI editor (Next.js) — renders forms from the schema
- Pine v5 generator (Jinja2) — walks the config and emits valid TradingView code
- LLM lint pass (Claude Sonnet) — reviews generated Pine against the config
- Runtime signal evaluator (Phase 3) — evaluates conditions on live data
- Execution bridge (Phase 4) — reads sizing + exit for order placement

Changing this schema later is expensive. Get it right before writing any downstream code.

## Non-goals (explicitly deferred)

- SMC event-detection blocks (`liquidity_sweep`, `fvg_reclaim`) → Phase 1.5
- Additional technical/context blocks beyond the V1 ten (`macd_cross`, `correlation`, `funding_zscore`, `oi_change`, `price_vs_ema`, `session`, `time_of_day`) → Phase 1.5
- Recursive boolean composition (nested AND/OR/NOT) → Phase 2+ if a real setup demands it
- Per-setup exit policies → Phase 2+
- Position pyramiding / averaging / scale-in → Phase 2+
- Soft-scoring / weighted composition → not planned (rules, not ML)
- Per-strategy risk override beyond `sizing` block → handled in `settings` globals

## Design

### Top-level shape

```json
{
  "schema_version": 1,
  "meta": {
    "name": "BTC-trend SOL follower",
    "description": "Long SOL when BTC shows HTF uptrend and SOL has RS",
    "tags": ["trend-follow", "multi-asset"],
    "notes": "free text"
  },
  "asset": "SOLUSDT",
  "timeframe": "1h",
  "entry":  { ... },
  "exit":   { ... },
  "sizing": { ... }
}
```

- `schema_version` — integer, starts at 1. Migrations run on load (see Versioning).
- `meta` — display-only. `name` is required (non-empty string), rest optional.
- `asset` — canonical DB form: uppercase A-Z0-9 only, regex `^[A-Z0-9]+$`, no separators, no suffix (e.g. `SOLUSDT`, `BTCUSDT`). Matches the `candles.symbol` column. **No `.P` suffix** — the Pine generator appends `.P` and the `BINANCE:` exchange prefix when emitting TradingView code. Used as default `source` for blocks that don't specify one.
- `timeframe` — enum `{1m, 5m, 15m, 1h, 4h, 1d}`. Default `tf` for blocks that don't specify one.

**Strict mode**: all Pydantic models use `extra = "forbid"` — unknown fields anywhere in the config raise a validation error with the field path. Catches typos early.

### Entry — DNF (setups OR, conditions AND)

```json
"entry": {
  "setups": [
    {
      "name": "primary long",
      "side": "long",
      "all_of":  [ /* trigger blocks */ ],
      "filters": [ /* context blocks */ ]
    }
  ]
}
```

- `setups` is a non-empty array (≥ 1 setup). Strategy fires on a bar if **any** setup evaluates true.
- Each setup's `name` must be non-empty and unique within the strategy.
- `all_of` is a non-empty array (≥ 1 block). `filters` can be empty (no context constraints).
- A setup evaluates true if **all** its `all_of` and `filters` evaluate true on the current bar.
- `side` is per-setup so a single strategy can have both long and short setups.
- `all_of` vs `filters` split is purely for UI clarity (two columns: "triggers" vs "context"). Semantically identical AND.
- **Evaluation semantics**: blocks evaluate on the close of their `tf` bar. For MTF blocks (block `tf` higher than strategy `tf`), the block holds its last-computed value until a new HTF bar closes. The strategy tf sets the cadence at which setups are evaluated.

Rationale: DNF (disjunctive normal form) matches how traders describe strategies ("I have 2 setups: a trend-follow long and a mean-reversion long"). It supports the common multi-setup case without the complexity of a full boolean tree. Every one of the 5 seeds maps cleanly to DNF with 1-2 setups.

### Block structure

All blocks share the same envelope:

```json
{
  "type": "<discriminator>",
  "tf":     "<optional, defaults to strategy.timeframe>",
  "source": "<optional asset symbol, defaults to strategy.asset>",
  "params": { /* type-specific */ }
}
```

Two common cross-cutting concerns are lifted to top-level:

- `tf` — enum `{1m, 5m, 15m, 1h, 4h, 1d}`. This block evaluates on this timeframe. Enables MTF (e.g. 4h EMA filter on a 1h strategy). **Timeframe ordering**: `1m < 5m < 15m < 1h < 4h < 1d`. Constraint: block `tf` must be >= strategy's `timeframe` (no sub-timeframe blocks; enables batching `request.security` calls in Pine). Defaults to strategy `timeframe`.
- `source` — DB-form symbol string, regex `^[A-Z0-9]+$` (same as `asset`). Enables cross-asset (e.g. BTC EMA on a SOL strategy). Defaults to strategy `asset`.

**Convention for `lookback*` params**: all lookback values across blocks (`lookback_bars`, `lookback`, `zscore_lookback`, etc.) are expressed in **bars on the block's own `tf`**. A block with `tf: "4h"` and `lookback_bars: 20` looks back 20 × 4h = ~3.3 days.

Everything else goes in `params` per type. Fields explicitly *not* hoisted:

- `negate` — expressible with params directly; adds UI cognitive load.
- `lookback_bars` — only some blocks use it; per-block `params` keeps semantics clear.
- `enabled` / `weight` — YAGNI.

### V1 block catalog (10 types)

All numeric params are validated for type and range. Each block below gives the truth formula evaluated on the close of the block's `tf` bar.

**1. `ema_alignment`** — `source` uses default. Computes EMAs on `close`.
- `fast: int ≥ 2`, `slow: int ≥ 3`, `direction: "up" | "down"`
- Constraint: `fast < slow`
- Truth (up): `EMA(close, fast) > EMA(close, slow)`; (down): `<`

**2. `rsi_range`** — `source` uses default.
- `period: int ≥ 2` (default 14), `min: float ∈ [0, 100]`, `max: float ∈ [0, 100]`
- Constraint: `min < max`
- Truth: `min ≤ RSI(close, period) ≤ max`

**3. `breakout`** — `source` uses default.
- `lookback_bars: int ≥ 2`, `direction: "up" | "down"`
- Truth (up): `close > highest(high, lookback_bars)[1]` (previous N bars' high, excluding current bar); (down): `close < lowest(low, lookback_bars)[1]`

**4. `volume_spike`** — `source` uses default.
- `period: int ≥ 2` (default 20), `factor: float > 1.0` (typically 1.5–3.0)
- Truth: `volume > factor × SMA(volume, period)`

**5. `bb_width_zscore`** — `source` uses default. Measures how compressed/expanded current BB width is relative to its own history.
- `period: int ≥ 5` (BB window, default 20), `zscore_lookback: int ≥ 20` (z-score window, default 100)
- `lt: float | null`, `gt: float | null` — exactly one must be provided
- `width = (BB_upper − BB_lower) / SMA(close, period)`
- `z = (width − mean(width, zscore_lookback)) / stdev(width, zscore_lookback)`
- Truth: `z < lt` OR `z > gt` depending on which was provided

**6. `relative_strength`** — `source` is the asset whose RS is measured (typically = strategy asset).
- `vs: string` (reference symbol, e.g. `BTCUSDT`), `lookback: int ≥ 2`, `min_ratio: float > 0`
- RS formula: `(close_source / close_source[lookback]) / (close_vs / close_vs[lookback])`
- Truth: `RS ≥ min_ratio`. Constraint: `vs ≠ source`.

**7. `funding_threshold`** — `source` is the perp symbol whose funding is checked.
- `gt: float | null`, `lt: float | null` — **exactly one** must be provided (direction unambiguous)
- `consecutive: int ≥ 1` (default 1) — must hold for N consecutive funding periods (Binance funding period = 8h)
- Truth (gt only): funding > gt for `consecutive` consecutive latest periods; (lt only): funding < lt for `consecutive` latest periods

**8. `macro_trend`** — no `source` (`series_id` in params replaces it).
- `series_id: string` — enum `{DXY, BTC_DOM, SPX, ETHBTC}` (fixed V1 set, extensible as macro ingestion grows)
- `direction: "up" | "down"`, `lookback_bars: int ≥ 2`
- Truth (up): `value[0] > value[lookback_bars]`; (down): `<`. Evaluated on the block's `tf` (defaults to `1d` for macro).
- If the series isn't yet ingested at evaluation time, block returns `false` with a warning logged.

**9. `regime`** — no `source`, no `tf` override (regime is per-strategy-asset-and-tf).
- `allowed: string[]` — non-empty subset of `{trending_up, trending_down, range_lo_vol, range_hi_vol, vol_spike}` (V1 enum, locked)
- Truth: current regime (from classifier) ∈ `allowed`. In Phase 1 (before regime classifier exists), block returns `true` with a warning logged (so strategies using it don't silently block-all).

**10. `news_blackout`** — no `source`, no `tf` override.
- `minutes_before: int ≥ 0` — veto if any high-impact news item was published in `[now − minutes_before, now]`
- `minutes_after: int ≥ 0` — **V2+** only (requires economic-calendar feed not in V1). Accepted at schema level, no-op at runtime in V1, warning logged at strategy load.
- `impact_min: "low" | "med" | "high"` — minimum item impact to count
- Truth: no news item with `impact ≥ impact_min` in the lookback window

---

**Source defaulting table** (quick reference):

| Block | Uses `source`? | Default |
|---|---|---|
| ema_alignment, rsi_range, breakout, volume_spike, bb_width_zscore | yes | strategy.asset |
| relative_strength | yes | strategy.asset |
| funding_threshold | yes | strategy.asset |
| macro_trend | no (uses `series_id`) | — |
| regime, news_blackout | no | — |

Coverage against the 5 seeds:

- Seed 1 (BTC-trend follower): 1, 6, 2, 9, 10 → covered
- Seed 2 (Funding fade): 7, + a rsi/price condition for LTF reversal (use 2 + 3) → covered
- Seed 3 (SMC sweep+FVG): needs `liquidity_sweep` + `fvg_reclaim` → **deferred to 1.5**
- Seed 4 (Breakout + volume): 5, 3, 4 → covered
- Seed 5 (Macro composite): 8 (DXY), 8 (BTC.D) composed with seeds 1/2 filters → covered

### Exit — strategy-global

```json
"exit": {
  "stop_loss": {
    "type": "atr",
    "params": { "period": 14, "mult": 1.5 }
  },
  "take_profit": [
    { "r_multiple": 1.5, "close_pct": 50 },
    { "r_multiple": 3.0, "close_pct": 50, "trail": true }
  ],
  "time_stop":  { "bars": 24 },
  "break_even": { "after_r": 1.0 }
}
```

- `stop_loss` types V1 (exactly one):
  - `atr` — `params: { period: int ≥ 2, mult: float > 0, tf?: timeframe }`. Distance = `mult × ATR(period)` computed on `tf` (defaults to strategy `timeframe`).
  - `fixed_pct` — `params: { value: float > 0 }`. Distance = `value%` of entry price.
  - `swing` — `params: { lookback_bars: int ≥ 2, tf?: timeframe }`. Long SL = `lowest(low, lookback_bars)`. Short SL = `highest(high, lookback_bars)`. Both excluding the entry bar itself.
- **SL price formulas** (computed at entry fill, then fixed unless `break_even` or `trail` moves it):
  - Long: `sl_price = entry − distance`
  - Short: `sl_price = entry + distance`
- **Initial R distance** = `abs(entry − sl_price)`. Used as the unit for TP `r_multiple` and `break_even.after_r`.
- `take_profit` is an ordered list of levels:
  - `r_multiple: float > 0` — TP price is `entry + r_multiple × R` (long) or `entry − r_multiple × R` (short). Must be strictly increasing across the list.
  - `close_pct: float ∈ (0, 100]` — fraction of remaining position closed at this level.
  - Constraint: either `sum(close_pct) == 100`, or the last level has `trail: true` (the remainder trails).
  - `trail: bool` — optional, defaults false. **Only legal on the last level.** When true, after the last TP is hit the remaining position stays open with a trailing stop, formula inherited from `stop_loss.type`:
    - `atr`: trails at `mult × ATR` below the high-water mark (long) / above low-water (short), re-evaluated each bar
    - `fixed_pct`: trails at `value%` retracement from high-water / low-water
    - `swing`: trails at the most recent swing low (long) / high (short) within `lookback_bars`
- `time_stop.bars: int ≥ 1` — optional. Close at market if neither TP nor SL hit within N bars (counted in strategy `timeframe`).
- `break_even.after_r: float > 0` — optional. When price reaches `entry + after_r × R` (long) / `entry − after_r × R` (short), move `sl_price` to `entry` (no further updates unless `trail` subsequently activates).

Exit is strategy-global, not per-setup. If two setups need distinct exit policies, they must be split into two strategies. Keeps the generator and UI flat.

### Sizing

```json
"sizing": {
  "risk_pct": 1.0,
  "max_leverage": 5,
  "max_notional_pct_equity": 50
}
```

- `risk_pct: float ∈ [0.25, 2.0]` — required. % of equity risked per trade.
- `max_leverage: int ∈ [1, 10]` — required. Cap of the effective leverage used by sizing.
- `max_notional_pct_equity: float ∈ (0, 500]` — optional. Hard cap on position notional as % of equity. No default (omit → no per-strategy cap, but global settings floor still applies).

**Sizing formula** (fixed-risk, computed at entry):

```
risk_amount = (risk_pct / 100) × equity
raw_qty     = risk_amount / abs(entry − sl_price)
notional    = raw_qty × entry
leverage_used = notional / equity

if leverage_used > max_leverage:
    notional = max_leverage × equity
    raw_qty  = notional / entry

if max_notional_pct_equity set and notional > (max_notional_pct_equity / 100) × equity:
    notional = (max_notional_pct_equity / 100) × equity
    raw_qty  = notional / entry

qty = round_to_exchange_step(raw_qty)
```

Fixed-risk sizing only in V1 (no fixed-notional or fixed-contracts modes).

### Validation technology — Pydantic as source of truth

```
apps/api/src/strategies/schema.py          ← Pydantic v2 (SOURCE)
apps/api/scripts/export_schema.py          ← dumps JSON Schema Draft 2020-12
packages/shared/strategy-schema.json       ← generated, committed
packages/shared/strategy-schema.ts         ← generated via json-schema-to-typescript, committed
```

Pipeline:

1. Pydantic v2 classes in `apps/api/src/strategies/schema.py` are the single source of truth.
2. `StrategyConfig.model_json_schema()` exports JSON Schema.
3. `pnpm --filter @jarvis/shared schema:gen` runs `json-schema-to-typescript` against the exported JSON Schema.
4. Both generated artifacts are committed (no runtime code-gen in CI).

Blocks are a **discriminated union** keyed on `type`:

```python
class EmaAlignmentBlock(BaseBlock):
    type: Literal["ema_alignment"]
    params: EmaAlignmentParams

class RsiRangeBlock(BaseBlock):
    type: Literal["rsi_range"]
    params: RsiRangeParams

# ... 10 block classes total

Block = Annotated[
    Union[EmaAlignmentBlock, RsiRangeBlock, ...],
    Field(discriminator="type"),
]
```

This gives per-type `params` validation and IDE autocomplete on the TS side after codegen.

### Versioning

- `schema_version` field at strategy root. V1 = 1.
- When the schema changes in a breaking way, bump to 2 and add `apps/api/src/strategies/migrations/v1_to_v2.py` exporting `migrate(strategy: dict) -> dict`.
- On load, the loader reads `schema_version`, chains migrations up to current, then validates with Pydantic.
- No DB migration for strategies — the migration runs at read time. Strategies are few and reading them is cheap.

## File structure

```
apps/api/src/strategies/
├── __init__.py
├── schema.py                ← Top-level: StrategyConfig, Meta, Entry, Setup
├── blocks/
│   ├── __init__.py           (block registry + Block discriminated union)
│   ├── base.py               (BaseBlock envelope: type, tf?, source?, params)
│   ├── technical.py          (ema_alignment, rsi_range, breakout, volume_spike, bb_width_zscore)
│   ├── cross_asset.py        (relative_strength)
│   ├── derivatives.py        (funding_threshold)
│   ├── macro.py              (macro_trend)
│   └── context.py            (regime, news_blackout)
├── exit.py                  (StopLoss, TakeProfitLevel, TimeStop, BreakEven)
├── sizing.py                (Sizing)
├── loader.py                (load_strategy: applies migrations then validates)
└── migrations/
    └── __init__.py           (empty registry for v1)

apps/api/scripts/
└── export_schema.py         ← dumps Pydantic → packages/shared/strategy-schema.json

apps/api/tests/
└── test_schema.py           ← parse valid seeds + reject malformed inputs

packages/shared/
├── package.json              (script "schema:gen": json-schema-to-typescript)
├── strategy-schema.json      ← generated artifact, committed
└── strategy-schema.ts        ← generated artifact, committed
```

## Verification

Pre-requisites before starting 1B (seed templates):

1. `pytest apps/api/tests/test_schema.py` passes. Tests organized in 4 groups:

   **Happy path**
   - Each of the 10 block types parses with representative params
   - A full end-to-end strategy (all 3 covered seeds: BTC-trend, funding fade, breakout) parses cleanly
   - Block without `tf` / `source` defaults correctly from strategy-level values
   - Strategy with 2 setups (OR) parses

   **Structural errors**
   - Missing `schema_version`, `asset`, `timeframe`, `entry`, `exit`, `sizing` → error each
   - `schema_version: 999` without migration path → explicit `UnsupportedSchemaVersion` error
   - `entry.setups` empty → error
   - Duplicate setup names → error
   - Setup with empty `all_of` → error
   - Unknown field anywhere (`extra = "forbid"`) → error with path
   - Missing `type` on block → error
   - Unknown `type` on block → error listing the 10 valid types
   - `tf` not in `{1m,5m,15m,1h,4h,1d}` → error
   - Block `tf` < strategy `timeframe` → error

   **Per-block param errors**
   - `ema_alignment` with `fast >= slow` → error
   - `rsi_range` with `min >= max`, or values outside `[0, 100]` → error
   - `breakout` with `lookback_bars < 2` → error
   - `volume_spike` with `factor ≤ 1.0` → error
   - `bb_width_zscore` with neither `lt` nor `gt`, or both → error
   - `relative_strength` with `vs == source`, or `min_ratio ≤ 0` → error
   - `funding_threshold` with neither `gt` nor `lt`, or both → error
   - `funding_threshold` with `consecutive < 1` → error
   - `macro_trend` with unknown `series_id` → error
   - `regime` with unknown regime or empty `allowed` → error
   - `news_blackout` with negative `minutes_before` → error

   **Exit / sizing errors**
   - `stop_loss` unknown `type` → error
   - `stop_loss.atr` with `mult ≤ 0` → error
   - `take_profit` empty list → error
   - `take_profit` `close_pct` summing > 100 → error
   - `take_profit` `close_pct` summing < 100 without `trail: true` on last level → error
   - `take_profit` with non-strictly-increasing `r_multiple` → error
   - `take_profit` with `trail: true` on a non-last level → error
   - `time_stop.bars < 1` → error
   - `break_even.after_r ≤ 0` → error
   - `sizing.risk_pct` out of `[0.25, 2.0]` → error
   - `sizing.max_leverage` out of `[1, 10]` → error
2. `uv run python -m scripts.export_schema` generates `packages/shared/strategy-schema.json` without error.
3. `pnpm --filter @jarvis/shared schema:gen` generates `packages/shared/strategy-schema.ts` without error.
4. Generated `.ts` compiles cleanly (`tsc --noEmit`).
5. A sample malformed strategy JSON returns readable Pydantic errors with field paths.

## Risks & mitigations

- **Risk**: schema change late in Phase 1 requires rewriting seeds + Pine generator + UI.
  - *Mitigation*: 1A is brainstormed and locked before any of 1B/1C/1D/1E starts. No premature coupling.
- **Risk**: Pydantic → JSON Schema → TS codegen has quirks (discriminated unions often emit as `anyOf` with a `discriminator` annotation, and `json-schema-to-typescript` may not pick up the discriminator cleanly — it can fall back to a plain union type).
  - *Mitigation*: write `export_schema.py` and run the codegen on just 2 block types first. If output TS union is unusable, either (a) post-process the JSON Schema to inline `const` on `type` fields (so the generator emits a proper discriminated TS union), or (b) hand-write a tiny TS helper that narrows by `type`. Do not block Phase 1 on perfect TS narrowing — runtime Pydantic validation is the authoritative check.
- **Risk**: traders want conditions we haven't modeled (e.g. VWAP deviation, liquidation cascade detection).
  - *Mitigation*: catalog is explicitly scoped. New needs = new block type, additive, no schema breakage.

## Open questions

None blocking. Phase 1.5 will re-open the catalog for SMC blocks and any additional technicals that seed 3 requires.
