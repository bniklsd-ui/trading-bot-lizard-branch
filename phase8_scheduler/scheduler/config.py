"""Tunables for the Phase 8 scheduler daemon (``SchedulerConfig``).

Every knob the clock, state store, auto-confirm gate, backoff tracker, token
budget, research tick, reconcile pass and the loop itself read lives here —
nothing is hard-coded into a logic module, so a single frozen config object
parameterises the whole daemon and tests can override freely. This mirrors the
Phase-5 ``ExecutionConfig`` pattern exactly (one immutable config per run).

The defaults are the locked concept §1 values (v1; tuned at real output, not now
— see the ``# v1`` notes), **with two documented concept↔code reconciliations**
(code = source of truth):

- **Trade window = full market ``09:00``–``17:30``** (operator decision 2026-06-28),
  held as ``HH:MM`` strings. The concept §1 draft defaulted to ``09:30``–``11:19``
  and called it "aus P5-Config" — but the real, live-verified Phase-5
  ``ExecutionConfig.trading_window_start`` / ``…_end`` are ``09:00`` / ``17:30``
  (and ``external_data.market_hours.is_market_open`` likewise runs ``09:00–17:30``).
  So the narrow morning window was neither from P5 nor what the executor enforces.
  The operator chose the full market window to maximise trade attempts = more real
  demo data (the phase mission). ``clock.py`` (next module) classifies the WINDOW
  phase against these strings; P5's Gate 1 independently re-checks ``09:00–17:30``.
- **Window held as ``str`` (``"09:00"``), not ``datetime.time``.** The concept §1
  typed the fields ``time``; the build note in ``phase8_scheduler/CLAUDE.md`` says
  "Zeitfenster (reuse P5-Strings)" and the source-of-truth sibling P5 stores the
  window as ``HH:MM`` strings parsed via ``gates._parse_hhmm``. Mirroring that keeps
  a single parsing idiom that ``clock.py`` reuses, instead of introducing a second
  time representation.

Types only / no logic / no I/O beyond a single startup WARNING — repo conventions
apply (``from __future__ import annotations``, type hints + docstrings). This module
imports nothing cross-phase.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger("scheduler.config")


@dataclass(frozen=True)
class SchedulerConfig:
    """All Phase-8 scheduler tunables (concept §1). Immutable; pass one per run.

    Time / window (``clock.py`` phase classification + the loop cadence):
        window_open / window_close: the daemon's trade window, ``HH:MM`` strings in
            ``tz``. Defaults ``09:00`` / ``17:30`` mirror the live-verified Phase-5
            ``ExecutionConfig`` window (operator: full market, see the module
            docstring reconciliation). The WINDOW phase is when the loop attempts a
            full research→execute cycle; outside it the loop idles/reconciles.
        tz: IANA zone the ``HH:MM`` window strings are interpreted in (Europe/Berlin,
            DST-aware via stdlib ``zoneinfo`` in ``clock.py`` — Python 3.11+, no dep).
        cycle_interval_min: cadence between trade cycles inside the WINDOW (Decision
            3). With an open position the Phase-5 ``monitor_position`` takes over.
        idle_poll_min: sleep granularity while IDLE / waiting for the next phase.
        pre_open_lead_min: how early before ``window_open`` to warm the IG session /
            token (PRE_OPEN), so the first WINDOW cycle does not pay a cold connect.

    Caps / safety (consumed by ``safety.py`` ``AutoConfirm`` + ``backoff.py``):
        account: the trading account tag. **HARD demo-lock lives in ``safety.py``**,
            not here — a non-``"demo"`` value is *constructable* (separation of
            concerns / testability), but ``AutoConfirm`` refuses to confirm anything
            ``!= "demo"`` (``logger.critical``). Default ``"demo"``.
        max_trades_per_day: per-day trade cap (Decision 6). Operator-confirmed v1 = 5.
        daily_loss_cap: the daily-loss circuit breaker threshold in account currency
            (Decision 10). ``None`` ⇒ **breaker inactive** → ``__post_init__`` emits a
            loud WARNING (you must set it consciously). The operator-confirmed
            production value (~€1800 on the ~30K demo ≈ 3× a trade's ``initial_risk``)
            is passed at the **wiring** step, not baked into the dataclass default, so
            forgetting to set it is loud, not silent. **v1, tune at real output.**
        max_consecutive_failures: consecutive cycle exceptions before the backoff
            tracker trips the kill-switch (``auto:backoff``) and stops cleanly
            (Decision 9). Operator-confirmed v1 = 3 (a transient blip should not kill
            the day; three in a row is structural — auth/keyring/DB).
        backoff_base_s / backoff_cap_s: exponential backoff schedule on cycle
            exceptions — ``min(base · 2^(n-1), cap)``.
        preflight_net_retry_interval_s / preflight_net_retry_attempts: the
            **startup network retry** (Phase 17 G-1, Plan §27). If the broker
            connect in the preflight fails with the envelope code ``NETWORK_ERROR``
            (DNS/timeout/connection refused), the runner retries the connect every
            ``preflight_net_retry_interval_s`` seconds, at most
            ``preflight_net_retry_attempts`` times **after** the first attempt.
            Defaults 30 s × 150 ≈ 75 min (a 07:30 start's last attempt lands ≈ 08:45,
            before the 09:00 open). **Every other envelope code and every keyring/DB
            error stays fail-closed without a retry** — only a transport failure is
            worth waiting out. Determined by an attempt counter (no clock query).

    Budget (consumed by ``budget.py``):
        daily_token_budget: per-day LLM token budget over the reused 8-field
            ``token_meter`` / ``llm_usage.json`` (Decision 12). Default ``300_000``
            (v1 runaway circuit breaker ≈ €1.2/day worst case at the Sonnet-research
            rate that dominates a stuck loop — armed by default so the daemon is
            cost-safe even if an operator forgets the flag). ``None`` ⇒ **explicitly
            disabled** (never exhausted); that WARNING lives in ``budget.py`` (§7),
            not here, to keep one warning per responsibility. Phase 16 C3
            (2026-09-05): raised from ``200_000`` — the prior default was hit daily at
            ~15:48 (77 research calls × ~2.6 k tokens), starving the bot of the last
            ~1h42m of market data each day. ``cache_system=True`` was considered and
            rejected (Plan §1 P3): the meter counts cache-reads fully
            (``budget.py:70-75``) and Sonnet 4.6 caches only above 1024 prefix
            tokens while the system prompt is ~250 → expected saving 0.

    Reconcile (consumed by ``reconcile.py``):
        reconcile_interval_min: cadence of the idempotent ``CLOSED_BY_BROKER`` P&L
            catch-up pass (Decision 11) — also run on startup + shutdown.

    Universe refresh (Phase 9 / V2, consumed by ``runner.py``'s injected
    ``universe_refresher`` — default ``None`` = today's behaviour, bit-identical):
        universe_refresh_interval_min: cadence of the discover/promote refresh pass
            (Plan §8 Step 5). Makes zero LLM calls; 240 min default is conservative
            against IG's per-instrument REST rate limits.

    Paths (gitignored ``data/`` tree, the layout Phase-2 ``init_db.py`` provisions):
        live_db_path: the **real** Phase-2 SQLite DB — ``data/trading_bot.sqlite``
            (matches the Phase-7 wiring ``_DB_PATH``; the concept's ``…/trading_bot.db``
            string was stale, reconciled in Phase 7 already).
        state_path: ``scheduler_state.json`` (trade count, loss accumulator, backoff
            counter, kill reason, last research/reconcile ts — Decision 18; atomic
            tmp+rename writes in ``state.py``).
        kill_path: the file-based kill-switch (Decision 8) — existence = truth; read
            by ``safety.py`` / every loop, written by the auto-trip and the UI.
        command_path: ``scheduler_command.json`` — the UI's start/stop control channel
            (Decision 14); the daemon polls it. Generic enough for later P10 actions.
        observability_path: ``research_health.jsonl`` — v1.6 (Phase-8 hotfix Step 0) append-only
            per-cycle diagnostic log (``scheduler/observability.py``): which brain-context
            signals were full/degraded/unavailable per epic, and the free-text reason behind
            each cycle's no-trade outcome. Diagnostic-only, gates nothing.
    """

    # --- time / window ---
    # HH:MM strings in `tz`; defaults mirror the live-verified Phase-5 window
    # (operator: full market 09:00–17:30 — see the module docstring reconciliation).
    window_open: str = "09:00"
    window_close: str = "17:30"
    tz: str = "Europe/Berlin"
    cycle_interval_min: int = 5            # v1 (Decision 3, testrun cadence)
    idle_poll_min: int = 5
    pre_open_lead_min: int = 10            # warm the session this early before open

    # --- caps / safety ---
    account: str = "demo"                  # HARD demo-lock is in safety.py, not here
    max_trades_per_day: int = 5            # operator-confirmed v1
    daily_loss_cap: float | None = None    # None ⇒ breaker inactive + loud WARNING
    max_consecutive_failures: int = 3      # operator-confirmed v1
    backoff_base_s: float = 30.0
    backoff_cap_s: float = 600.0
    # Phase 17 G-1 (Plan §27 G-1): the startup network retry. Only the envelope code
    # ``NETWORK_ERROR`` is retried (a DNS/timeout/connection failure is transient by
    # nature); every other code — and every keyring/DB error of the preflight_fn —
    # stays fail-closed without a retry. 150 attempts × 30 s ≈ 75 min: a 07:30 start
    # makes its last attempt ≈ 08:45, i.e. before the 09:00 open. The retry waits on
    # the injected clock (never a real sleep in tests) and is bounded by an attempt
    # counter — no clock query, so it stays deterministic.
    preflight_net_retry_interval_s: float = 30.0
    preflight_net_retry_attempts: int = 150

    # --- budget ---
    daily_token_budget: int | None = 300_000  # Phase 16 C3 (2026-09-05): raised from 200k — exhausted daily at ~15:48; None ⇒ explicitly disabled (WARNING in budget.py)

    # Phase 17 C-2 (T5/T17) + C-8 Flip 1 (2026-11-03) + **F-3 Flip 2 (2026-11-12)**:
    # LLM routing profile (scheduler/llm_profiles.py). A code default is the only
    # restart-proof switch (systemd ExecStart passes no flags).
    #   C-8 Flip 1 (2026-11-03): only the *research* role moved to MiniMax-M3
    #     (Abo/M Plan) after the C-7 family smoke PASSED — debate/lesson/instinct/
    #     reflect stayed on Anthropic.
    #   F-3 Flip 2 (2026-11-12, Nikinger-Entscheidung nach dem S1-FAIL an K6):
    #     **all** roles move to MiniMax-M3. Reason: under Flip 1 the Anthropic
    #     debate (3 calls ≈ 4 490 tokens) burned the 300-k cap on a full day
    #     (302 186 tokens, exhausted 17:19:13) — the Shakedown S1 FAIL criterion.
    #     Under "all_m3" no active model counts against the cap (T7), so K6 can
    #     no longer break; the LLM-health signal moves to K12 (Plan §26 F-1).
    # Rollback = this one line back to "research_m3" (or "anthropic").
    llm_profile: str = "all_m3"
    # Phase 17 D-1/C-2 (T7): calls of these models do NOT count against daily_token_budget (MiniMax
    # Abo/M Plan ⇒ Grenzkosten 0; Nikinger 2026-11-03). The model id is a literal in three places
    # (llm_profiles._M3.model, the price line in research/models.py, and this list) —
    # check_llm_profile names the forgotten one at startup.
    # Phase 17 E-2 (2026-11-04, Nikinger-Entscheidung): the exemption covers the **whole MiniMax
    # family** of the C-7 smoke — "MiniMax-M3" (active profile research_m3/all_m3) and
    # "MiniMax-M3.1-Flash" (reserve; the model choice M3 vs. Flash is still open, decided in E-5).
    # Matching is exact (budget.py / webui/api.py / autonomy_report.py all use ``model in …``),
    # so a *future* MiniMax model needs an entry here — check_llm_profile refuses the start and
    # names the missing id instead of silently counting it against the cap.
    budget_exempt_models: tuple[str, ...] = ("MiniMax-M3", "MiniMax-M3.1-Flash")

    # --- reconcile ---
    reconcile_interval_min: int = 15

    # --- universe refresh (Phase 9 / V2) ---
    universe_refresh_interval_min: int = 240

    # --- data path (Phase 9 / V2, consumed by scripts/wiring.py) ---
    # Phase 12 (Datenfundament) Step 4, D17 — replaces the old `enable_ig_bars` (which was
    # "gebaut, nie gelaufen": default off, never flipped on, the root cause traced in
    # PHASE11_DEFERRAL_HANDOVER.md). When True (default), the wiring builds a `BarService`
    # (archive-first, yFinance-first/IG-fallback, budget-aware — data_foundation/service.py)
    # and injects it as the research MarketDataFetcher's bar_provider, AND it's what the
    # paper tracker fetches through (data_foundation.BarService.get_window) instead of a raw
    # IG call. Default True is safe under the yF-first chain order (Nikinger decision,
    # docs/concepts/phase12_data_foundation_plan.md dated correction): it does not newly
    # enable any IG spend by default, it only adds an archive-read layer in front of the
    # yFinance path that already ran unconditionally before. False ⇒ the research fetcher is
    # built without a bar_provider (the original yFinance-only path, bit-identical) — real
    # off-switch via `--no-bar-service` on scheduler.run, not just a rename with nothing to
    # turn off.
    enable_bar_service: bool = True

    # --- Phase 10 (V3) abstain-/no-trade-lessons (Block A) ---
    # `enable_abstain_lessons` wires an `AbstainStore` + `AbstainLessonSink` into the
    # Executor's `abstain_sink` seam (default None ⇒ bit-identical); `enable_abstain_reflect`
    # additionally builds the Haiku `AbstainLLM` adapter (best-effort, capped) — off leaves
    # classification+persistence running but skips the one AI call. `reflect_daily_cap` is
    # the shared (abstain + WE-2 paper) daily reflect-call budget, DB-counted (restart-safe).
    enable_abstain_lessons: bool = True
    enable_abstain_reflect: bool = True
    reflect_daily_cap: int = 10

    # --- Phase 10 (V3) market_context + paper-trades (Block B) ---
    # `enable_context_persistence` wires a `MarketContextWriter` + `ContextRecorder` into the
    # Executor's `context_recorder` seam (default None ⇒ bit-identical) — regime snapshots
    # degrade to `data_source="quote_only"` (no extra IG calls; see `market_context/regime.py`).
    # `enable_paper_trades` builds a `PaperEngine` + `PaperTradeTracker` (Both-Sides-Shadow-
    # Tracking, triggered only on `REASON_DEBATE_ABSTAIN`) and injects the engine into the
    # abstain-lessons sink; `enable_paper_debate` (Council-Paper-Call) stays off — deferred
    # this session, plan §10.3/§14 drop-order #1.
    enable_context_persistence: bool = True
    enable_paper_trades: bool = True
    # Phase 16 D1: ON by default; `--no-paper-debate` disables (Plan §6 D1).
    enable_paper_debate: bool = True
    paper_debate_daily_cap: int = 3

    # --- Phase 11 (H1, 2026-08-01+): time-scheduled shadow pairs -----------------
    # Decouples paper-trade measurement from the collapsed research funnel
    # (phase10_v3/DATA_WEEK_REVIEW_2026-07-31.md §5 H1 — two data-weeks died on the same
    # "everything hangs off REASON_DEBATE_ABSTAIN" coupling: 1 debate-abstain in 366
    # cycles). Real IG-allowance cost (~130-136 extra quote-calls/day at the
    # 8-epic/30-min default). Requires enable_paper_trades — the
    # wiring only builds the scheduler closure when both are True.
    # Phase 16 D1: ON by default; `--no-shadow-schedule` disables (Plan §6 D1).
    enable_shadow_schedule: bool = True
    shadow_schedule_interval_min: int = 30

    # --- Phase 12 (Datenfundament) Step 6: measurement heartbeat + divergence sampler ---
    # `enable_measurement_heartbeat` wires an `assess_day` closure into the runner's
    # `daily_health_check` seam (default None ⇒ bit-identical); throttled to run once per
    # `health_check_interval_min` (20h — one call per POST_WINDOW, not one per cycle) so a
    # measurement-dead day pages CRITICAL the same day it happens (Plan §7 Requirement G),
    # not silently at the next Friday review. Read-only against the archive/DB, costs
    # nothing itself — on by default.
    enable_measurement_heartbeat: bool = True
    health_check_interval_min: int = 1200  # 20h
    # `enable_divergence_sampler` wires the once-per-epic-per-day IG-vs-yFinance cross-check
    # (D12) into the existing `universe_refresher` closure — no new runner seam, it rides
    # the same pass. Unlike the heartbeat, this DOES spend real IG budget (3 points/epic/day,
    # ~120/week for ~8 'ok' epics — inside the plan's <1500/week target, but still new spend).
    # Phase 16 D1: ON by default; `--no-divergence-sampler` disables (Plan §6 D1).
    enable_divergence_sampler: bool = True

    # Phase 13 §6 B3: `enable_bar_stream` arms the LSBarRecorder-adjacent
    # Lightstreamer candle subscription. The recorder is a **measurement**
    # arm (writes candles to ``data/bars.sqlite``); the daemon is fully usable
    # without it.
    # Phase 16 D1: ON by default; `--no-bar-stream` disables (Plan §6 D1).
    enable_bar_stream: bool = True

    # --- paths (gitignored data/ tree) ---
    live_db_path: str = "data/trading_bot.sqlite"          # the real P2 DB
    state_path: str = "data/state/scheduler_state.json"
    kill_path: str = "data/state/KILL"
    command_path: str = "data/state/scheduler_command.json"
    observability_path: str = "data/state/research_health.jsonl"

    def __post_init__(self) -> None:
        """Emit one loud WARNING when the daily-loss breaker is inactive.

        ``daily_loss_cap is None`` means the Decision-10 circuit breaker will not
        block — a deliberate "you must set this consciously" design, surfaced loudly
        rather than silently. Read-only (no attribute mutation), so it is safe on a
        frozen dataclass; it never raises (a missing cap is a configuration choice,
        not a crash).
        """
        if self.daily_loss_cap is None:
            logger.warning(
                "daily_loss_cap is None — the daily-loss circuit breaker is INACTIVE. "
                "Set it consciously at wiring (operator-confirmed v1 ≈ 1800 on the demo)."
            )
