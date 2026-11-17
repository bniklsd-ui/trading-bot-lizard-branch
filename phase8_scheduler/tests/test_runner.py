"""Module 10 (concept §10) — ``SchedulerRunner``: the loop / daemon orchestrator.

Fully deterministic: time and sleep come from a **real** :class:`~scheduler.clock.Clock` driven by
a stepping ``now_fn`` (one fixed instant per loop iteration — the runner calls ``clock.now()`` once
per iteration because every collaborator here is a fake that does not call it) and a recording
no-op ``sleep_fn``; the loop is bounded by ``max_iterations``. No network, no real sleep, no LLM.

The behaviours pinned: per-phase work (PRE_OPEN / WINDOW / POST_WINDOW / IDLE), Contract A (a
**bare** ``executor.run()``), the pre-cycle cap gate, kill-switch stop + shutdown, the backoff trip
(real :class:`~scheduler.backoff.BackoffTracker`), transient-failure recovery, the fail-closed
``preflight``, the reconcile throttle, and the package export.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from scheduler import SchedulerRunner as ExportedSchedulerRunner
from scheduler import command, killswitch
from scheduler.backoff import BackoffTracker
from scheduler.clock import Clock, Phase
from scheduler.config import SchedulerConfig
from scheduler.exceptions import PreflightError
from scheduler.research_tick import ResearchResult
from scheduler.runner import SchedulerRunner
from scheduler.safety import AutoConfirm
from scheduler.state import SchedulerState, StateStore

BERLIN = ZoneInfo("Europe/Berlin")


def _dt(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=BERLIN)


# Fixture instants (verified by ``test_fixture_times_classify_as_expected`` below):
#   2026-06-29 is a Monday (trading day), 2026-06-27 a Saturday (weekend).
_EARLY_T = _dt(2026, 6, 29, 7, 0)        # trading day, before the warm-up → IDLE
_PRE_OPEN_T = _dt(2026, 6, 29, 8, 55)    # inside the 08:50–09:00 warm-up
_WINDOW_T = _dt(2026, 6, 29, 10, 0)      # inside 09:00–17:30
_POST_WINDOW_T = _dt(2026, 6, 29, 18, 0)  # after close
_WEEKEND_T = _dt(2026, 6, 27, 12, 0)     # Saturday → IDLE


# --- fakes -----------------------------------------------------------------


class _SteppingNow:
    """A ``now_fn`` returning ``times[i]`` on the i-th call, clamping at the last entry."""

    def __init__(self, times: list[datetime]) -> None:
        self._times = times
        self.calls = 0

    def __call__(self) -> datetime:
        t = self._times[min(self.calls, len(self._times) - 1)]
        self.calls += 1
        return t


class _RecordingSleep:
    """A ``sleep_fn`` that records every requested duration without sleeping."""

    def __init__(self) -> None:
        self.sleeps: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.sleeps.append(seconds)


class _Result:
    """A tiny ``ExecutionResult`` stand-in (the ``state.CycleResult`` duck-type)."""

    def __init__(self, status: str, profit_loss: float | None = None) -> None:
        self.status = status
        self.profit_loss = profit_loss


class _Env:
    """A minimal stand-in for the Phase-1 ``Envelope`` dataclass — read by ATTRIBUTE.

    The real ``Envelope`` exposes ``.ok`` / ``.error`` attributes and has **no** ``.get()``; the
    runner reads ``env.ok``. The fake mirrors that shape so this matches the live contract — the
    earlier dict-returning fake hid the ``env.get("ok")`` bug that only surfaced on the first live
    run (see ``runner.py`` reconciliation 8 / the ``_EnvelopeLike`` protocol)."""

    def __init__(self, ok: bool, error=None) -> None:
        self.ok = ok
        self.error = error


class _FakeBroker:
    """Duck-typed Phase-1 broker: records connect/disconnect; returns an ``Envelope``-like object."""

    def __init__(self, *, connected: bool = False, connect_ok: bool = True) -> None:
        self._connected = connected
        self._connect_ok = connect_ok
        self.connect_calls = 0
        self.disconnect_calls = 0

    def is_connected(self) -> bool:
        return self._connected

    def connect(self) -> _Env:
        self.connect_calls += 1
        self._connected = self._connect_ok
        return _Env(self._connect_ok, None if self._connect_ok else "boom")

    def disconnect(self) -> _Env:
        self.disconnect_calls += 1
        self._connected = False
        return _Env(True)


class _FakeNetworkErrorBroker:
    """Duck-typed broker whose ``connect()`` fails with an **error envelope** (Phase 17 G-1).

    Mirrors the real Phase-1 shape: ``Envelope.error`` is a **dict**
    ``{"code", "message", "retryable"}`` (``broker_wrapper/envelope.py``) — the runner reads
    the code from it (``runner._envelope_error_code``). ``failures`` = how many of the first
    connects fail; after that the connect succeeds. ``code`` lets a test pin the
    *other* error codes (e.g. ``AUTH_ERROR`` ⇒ fail-closed, no retry).
    """

    def __init__(self, *, failures: int, code: str = "NETWORK_ERROR") -> None:
        self._failures = failures
        self._code = code
        self.connect_calls = 0
        self.disconnect_calls = 0
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def connect(self) -> _Env:
        self.connect_calls += 1
        if self.connect_calls <= self._failures:
            return _Env(False, {"code": self._code, "message": "boom", "retryable": True})
        self._connected = True
        return _Env(True)

    def disconnect(self) -> _Env:
        self.disconnect_calls += 1
        self._connected = False
        return _Env(True)


class _FakeExecutor:
    """Duck-typed Phase-5 executor: bare ``run()``; optionally raises on given (1-indexed) calls."""

    def __init__(self, *, result: _Result | None = None, raise_on: set[int] | None = None) -> None:
        self._result = result if result is not None else _Result("NO_TRADE")
        self._raise_on = raise_on or set()
        self.run_calls = 0

    def run(self) -> _Result:
        self.run_calls += 1
        if self.run_calls in self._raise_on:
            raise RuntimeError(f"executor boom on call {self.run_calls}")
        return self._result


class _FakeResearchTick:
    """Duck-typed ``ResearchTick``: real ``ensure_candidates`` always returns a
    ``ResearchResult`` (never ``None``, per the real contract in ``research_tick.py``) — the
    fake mirrors that shape so a runner bug reading ``.context_health`` off ``None`` would
    surface here, not only live (the same "fake diverges from real shape" lesson as
    reconciliation 8 in ``runner.py``)."""

    def __init__(self, *, result: ResearchResult | None = None) -> None:
        self._result = result if result is not None else ResearchResult(picked=False, n=0, reason=None)
        self.calls = 0

    def ensure_candidates(self, state: SchedulerState) -> ResearchResult:
        self.calls += 1
        return self._result


class _FakeReconciler:
    """Counts ``tick`` calls. Does NOT stamp ``last_reconcile_ts`` → throttle stays off in loop
    tests (the throttle is exercised directly in ``test_reconcile_throttle``)."""

    def __init__(self) -> None:
        self.tick_calls = 0

    def tick(self, state: SchedulerState):
        self.tick_calls += 1
        return None


class _FakeAutoConfirm:
    def __init__(self, *, ok: bool = True, reason: str | None = None) -> None:
        self._ok = ok
        self._reason = reason
        self.calls = 0

    def can_open(self, state: SchedulerState) -> tuple[bool, str | None]:
        self.calls += 1
        return self._ok, self._reason


class _FakeBackoff:
    def __init__(self) -> None:
        self.successes = 0
        self.failures = 0

    def record_success(self, state: SchedulerState) -> SchedulerState:
        self.successes += 1
        state.consecutive_failures = 0
        return state

    def record_failure(self, state: SchedulerState) -> SchedulerState:
        self.failures += 1
        state.consecutive_failures += 1
        return state

    def should_trip(self, state: SchedulerState) -> bool:
        return False

    def delay_s(self, state: SchedulerState) -> float:
        return 1.0


class _FakeBudget:
    def __init__(self, exhausted: bool = False) -> None:
        self._exhausted = exhausted

    def is_exhausted(self) -> bool:
        return self._exhausted


# --- builders --------------------------------------------------------------


def _config(tmp_path, **over) -> SchedulerConfig:
    base = dict(
        state_path=str(tmp_path / "scheduler_state.json"),
        kill_path=str(tmp_path / "KILL"),
        command_path=str(tmp_path / "cmd.json"),
        live_db_path=str(tmp_path / "db.sqlite"),
        observability_path=str(tmp_path / "research_health.jsonl"),
    )
    base.update(over)
    return SchedulerConfig(**base)


def _make_runner(
    tmp_path,
    *,
    times: list[datetime],
    config: SchedulerConfig | None = None,
    auto_confirm=None,
    backoff=None,
    research_tick=None,
    reconciler=None,
    executor=None,
    broker=None,
    preflight_fn=None,
    universe_refresher=None,
    paper_tracker=None,
    shadow_pair_scheduler=None,
    daily_health_check=None,
    max_iterations: int | None = 1,
    bar_stream=None,
):
    cfg = config or _config(tmp_path)
    sleep = _RecordingSleep()
    clock = Clock(cfg, now_fn=_SteppingNow(times), sleep_fn=sleep)
    store = StateStore(cfg.state_path)
    runner = SchedulerRunner(
        clock=clock,
        state_store=store,
        config=cfg,
        auto_confirm=auto_confirm or _FakeAutoConfirm(),
        backoff=backoff or _FakeBackoff(),
        research_tick=research_tick or _FakeResearchTick(),
        reconciler=reconciler or _FakeReconciler(),
        executor=executor or _FakeExecutor(),
        broker=broker or _FakeBroker(),
        preflight_fn=preflight_fn or (lambda: None),
        universe_refresher=universe_refresher,
        paper_tracker=paper_tracker,
        shadow_pair_scheduler=shadow_pair_scheduler,
        daily_health_check=daily_health_check,
        max_iterations=max_iterations,
        bar_stream=bar_stream,
    )
    return runner, sleep, store, cfg


# --- fixture-time sanity ---------------------------------------------------


def test_fixture_times_classify_as_expected(tmp_path) -> None:
    """Guard the date arithmetic the rest of the file relies on."""
    clock = Clock(_config(tmp_path))
    assert clock.classify(_PRE_OPEN_T) is Phase.PRE_OPEN
    assert clock.classify(_WINDOW_T) is Phase.WINDOW
    assert clock.classify(_POST_WINDOW_T) is Phase.POST_WINDOW
    assert clock.classify(_WEEKEND_T) is Phase.IDLE


# --- WINDOW happy path -----------------------------------------------------


def test_window_happy_path_runs_research_then_bare_execute(tmp_path) -> None:
    """can_open ok → research, then a BARE executor.run() (Contract A); OPEN bumps trades_today."""
    rt = _FakeResearchTick()
    ex = _FakeExecutor(result=_Result("OPEN"))
    runner, sleep, store, cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], research_tick=rt, executor=ex, max_iterations=1
    )

    runner.run()

    assert rt.calls == 1
    assert ex.run_calls == 1
    assert store.load().trades_today == 1                 # OPEN is a real trade (Contract E)
    assert cfg.cycle_interval_min * 60 in sleep.sleeps    # WINDOW sleeps one cycle interval


# --- universe refresher (Phase 9 / V2, Plan §8 Step 5) ----------------------


def test_universe_refresher_none_is_never_called(tmp_path) -> None:
    """Default (no wiring opt-in) -> today's behaviour, bit-identical: never called, no field set."""
    runner, _, store, _ = _make_runner(tmp_path, times=[_WINDOW_T], universe_refresher=None)
    runner.run()
    assert store.load().last_universe_refresh_ts is None


def test_universe_refresher_called_once_in_preflight(tmp_path) -> None:
    calls: list[int] = []
    runner, _, _, _ = _make_runner(
        tmp_path, times=[_PRE_OPEN_T], universe_refresher=lambda: calls.append(1)
    )
    runner.preflight()
    assert calls == [1]


def test_universe_refresher_runs_in_window_when_never_run_before(tmp_path) -> None:
    calls: list[int] = []
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], universe_refresher=lambda: calls.append(1)
    )
    runner.run()
    # Once in preflight() (unconditional) + once in the WINDOW phase (never-run -> due).
    assert calls == [1, 1]
    assert store.load().last_universe_refresh_ts is not None


def test_universe_refresher_throttled_within_interval(tmp_path) -> None:
    calls: list[int] = []
    cfg = _config(tmp_path, universe_refresh_interval_min=240)
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T, _WINDOW_T + timedelta(minutes=5)],
        config=cfg, universe_refresher=lambda: calls.append(1), max_iterations=2,
    )
    runner.run()
    # preflight (1) + first WINDOW iteration (never-run -> due, 1) + second iteration only
    # 5 minutes later, well under the 240-minute interval -> not due again.
    assert calls == [1, 1]


def test_universe_refresher_runs_again_after_interval_elapses(tmp_path) -> None:
    calls: list[int] = []
    cfg = _config(tmp_path, universe_refresh_interval_min=1)  # 1 minute — trivially elapses
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T, _WINDOW_T + timedelta(minutes=5)],
        config=cfg, universe_refresher=lambda: calls.append(1), max_iterations=2,
    )
    runner.run()
    assert calls == [1, 1, 1]  # preflight + both WINDOW iterations (5 min > 1 min interval)


def test_universe_refresher_failure_is_fail_soft(tmp_path) -> None:
    """A refresher exception must never crash the cycle or trip backoff."""
    def _boom() -> None:
        raise RuntimeError("promotion cycle exploded")

    backoff = _FakeBackoff()
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], universe_refresher=_boom, backoff=backoff,
    )
    runner.run()  # must not raise
    assert backoff.failures == 0
    assert store.load().kill_reason is None


# --- shadow-pair scheduler (Phase 11 / H1) ----------------------------------


def test_shadow_pair_scheduler_none_is_never_called(tmp_path) -> None:
    """Default (no wiring opt-in) -> today's behaviour, bit-identical: never called, no field set."""
    runner, _, store, _ = _make_runner(tmp_path, times=[_WINDOW_T], shadow_pair_scheduler=None)
    runner.run()
    assert store.load().last_shadow_pairs_ts is None


def test_shadow_pair_scheduler_runs_in_window_when_never_run_before(tmp_path) -> None:
    calls: list[int] = []
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], shadow_pair_scheduler=lambda: calls.append(1)
    )
    runner.run()
    # No preflight firing (unlike universe_refresher) — only the WINDOW-phase call.
    assert calls == [1]
    assert store.load().last_shadow_pairs_ts is not None


def test_shadow_pair_scheduler_throttled_within_interval(tmp_path) -> None:
    calls: list[int] = []
    cfg = _config(tmp_path, shadow_schedule_interval_min=240)
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T, _WINDOW_T + timedelta(minutes=5)],
        config=cfg, shadow_pair_scheduler=lambda: calls.append(1), max_iterations=2,
    )
    runner.run()
    # first WINDOW iteration (never-run -> due, 1); second iteration only 5 minutes
    # later, well under the 240-minute interval -> not due again.
    assert calls == [1]


def test_shadow_pair_scheduler_runs_again_after_interval_elapses(tmp_path) -> None:
    calls: list[int] = []
    cfg = _config(tmp_path, shadow_schedule_interval_min=1)  # 1 minute — trivially elapses
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T, _WINDOW_T + timedelta(minutes=5)],
        config=cfg, shadow_pair_scheduler=lambda: calls.append(1), max_iterations=2,
    )
    runner.run()
    assert calls == [1, 1]  # both WINDOW iterations (5 min > 1 min interval)


def test_shadow_pair_scheduler_not_run_outside_window(tmp_path) -> None:
    calls: list[int] = []
    runner, _, _, _ = _make_runner(
        tmp_path, times=[_PRE_OPEN_T], shadow_pair_scheduler=lambda: calls.append(1)
    )
    runner.run()
    assert calls == []


def test_shadow_pair_scheduler_failure_is_fail_soft(tmp_path) -> None:
    """A scheduler exception must never crash the cycle or trip backoff."""
    def _boom() -> None:
        raise RuntimeError("quote fetch exploded")

    backoff = _FakeBackoff()
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], shadow_pair_scheduler=_boom, backoff=backoff,
    )
    runner.run()  # must not raise
    assert backoff.failures == 0
    assert store.load().kill_reason is None


# --- daily health check (Phase 12 / Step 6, plan §6 Step 6) -----------------


def test_daily_health_check_none_is_never_called(tmp_path) -> None:
    """Default (no wiring opt-in) -> today's behaviour, bit-identical: never called, no field set."""
    runner, _, store, _ = _make_runner(tmp_path, times=[_POST_WINDOW_T], daily_health_check=None)
    runner.run()
    assert store.load().last_health_check_ts is None


def test_daily_health_check_runs_once_in_post_window(tmp_path) -> None:
    calls: list[int] = []
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_POST_WINDOW_T], daily_health_check=lambda: calls.append(1)
    )
    runner.run()
    assert calls == [1]
    assert store.load().last_health_check_ts is not None


def test_daily_health_check_not_run_in_window(tmp_path) -> None:
    """Only POST_WINDOW calls it — a WINDOW cycle must not trigger a same-day check early."""
    calls: list[int] = []
    runner, _, _, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], daily_health_check=lambda: calls.append(1)
    )
    runner.run()
    assert calls == []


def test_daily_health_check_throttled_within_interval(tmp_path) -> None:
    calls: list[int] = []
    cfg = _config(tmp_path, health_check_interval_min=1200)  # 20h default
    runner, _, store, _ = _make_runner(
        tmp_path,
        times=[_POST_WINDOW_T, _POST_WINDOW_T + timedelta(minutes=5)],
        config=cfg, daily_health_check=lambda: calls.append(1), max_iterations=2,
    )
    runner.run()
    # first POST_WINDOW entry (never-run -> due, 1); second one only 5 minutes later,
    # well under the 20h interval -> not due again.
    assert calls == [1]


def test_daily_health_check_runs_again_after_interval_elapses(tmp_path) -> None:
    calls: list[int] = []
    cfg = _config(tmp_path, health_check_interval_min=1)  # 1 minute — trivially elapses
    runner, _, store, _ = _make_runner(
        tmp_path,
        times=[_POST_WINDOW_T, _POST_WINDOW_T + timedelta(minutes=5)],
        config=cfg, daily_health_check=lambda: calls.append(1), max_iterations=2,
    )
    runner.run()
    assert calls == [1, 1]


def test_daily_health_check_failure_is_fail_soft(tmp_path) -> None:
    """A health-check exception must never crash the cycle or trip backoff."""
    def _boom() -> None:
        raise RuntimeError("assess_day exploded")

    backoff = _FakeBackoff()
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_POST_WINDOW_T], daily_health_check=_boom, backoff=backoff,
    )
    runner.run()  # must not raise
    assert backoff.failures == 0
    assert store.load().kill_reason is None


# --- paper tracker (Phase 10 (V3) Block B, plan §10.2) ----------------------


def test_paper_tracker_none_is_never_called(tmp_path) -> None:
    """Default (no wiring opt-in) -> today's behaviour, bit-identical: never called."""
    runner, _, _, _ = _make_runner(tmp_path, times=[_WINDOW_T], paper_tracker=None)
    runner.run()  # must not raise


def test_paper_tracker_ticked_once_per_window_cycle(tmp_path) -> None:
    calls: list[int] = []

    class _FakeTracker:
        def tick(self) -> None:
            calls.append(1)

    runner, _, _, _ = _make_runner(tmp_path, times=[_WINDOW_T], paper_tracker=_FakeTracker())
    runner.run()
    assert calls == [1]


def test_paper_tracker_not_ticked_outside_window(tmp_path) -> None:
    calls: list[int] = []

    class _FakeTracker:
        def tick(self) -> None:
            calls.append(1)

    runner, _, _, _ = _make_runner(tmp_path, times=[_PRE_OPEN_T], paper_tracker=_FakeTracker())
    runner.run()
    assert calls == []


def test_paper_tracker_failure_is_fail_soft(tmp_path) -> None:
    """A tracker exception must never crash the cycle or trip backoff."""
    class _BoomTracker:
        def tick(self) -> None:
            raise RuntimeError("tracker exploded")

    backoff = _FakeBackoff()
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], paper_tracker=_BoomTracker(), backoff=backoff,
    )
    runner.run()  # must not raise
    assert backoff.failures == 0
    assert store.load().kill_reason is None


def test_window_cycle_writes_one_observability_record(tmp_path) -> None:
    """v1.6 Step 0: a WINDOW cycle that passes the cap gate appends exactly one diagnostic
    record, carrying the ResearchResult's health/reason/detail through unchanged."""
    from scheduler import observability

    health = {"IX.D.DAX.IFMM.IP": {"status": "degraded", "missing": ["drift"], "errors": {}}}
    rt = _FakeResearchTick(
        result=ResearchResult(
            picked=False, n=0, reason="LLM_ABSTAIN",
            context_health=health, abort_detail="weak setup",
        )
    )
    runner, _sleep, _store, cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], research_tick=rt, max_iterations=1
    )

    runner.run()

    records = list(observability.iter_records(cfg.observability_path))
    assert len(records) == 1
    assert records[0]["context_health"] == health
    assert records[0]["picked"] is False
    assert records[0]["reason"] == "LLM_ABSTAIN"
    assert records[0]["abort_detail"] == "weak setup"


# --- Phase 17 B-5: monitor re-adoption seam (T8) ---------------------------


class _FakeResumableExecutor:
    """Duck-typed Phase-5 executor that ALSO implements ``resume_open_position()``.

    Distinct from ``_FakeExecutor`` so we can isolate the resume branch. ``resume_result``
    of ``None`` simulates "nothing to adopt" -> the runner's ``getattr(...callable(resume))``
    path falls through and the cycle behaves like the baseline.
    """

    def __init__(
        self,
        *,
        run_result: _Result | None = None,
        resume_result: _Result | None = None,
    ) -> None:
        self._run_result = run_result if run_result is not None else _Result("NO_TRADE")
        self._resume_result = resume_result
        self.run_calls = 0
        self.resume_calls = 0

    def run(self) -> _Result:
        self.run_calls += 1
        return self._run_result

    def resume_open_position(self) -> _Result | None:
        self.resume_calls += 1
        return self._resume_result


def test_window_without_resume_method_is_unchanged(tmp_path) -> None:
    """Phase 17 B-5: the default ``_FakeExecutor`` has no ``resume_open_position`` ->
    the runner's ``getattr(self._executor, "resume_open_position", None)`` returns ``None``,
    the WINDOW branch falls through, and the cycle is bit-identical to pre-B-5
    (research_tick + executor.run + the standard flow)."""
    rt = _FakeResearchTick()
    ex = _FakeExecutor(result=_Result("OPEN"))
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], research_tick=rt, executor=ex, max_iterations=1
    )

    runner.run()

    assert rt.calls == 1
    assert ex.run_calls == 1
    assert store.load().trades_today == 1


def test_window_runs_resumed_position_instead_of_research(tmp_path) -> None:
    """Phase 17 B-5 (T8): a fake executor whose ``resume_open_position()`` returns a real
    cycle result -> the WINDOW branch records it, and the auto-confirm gate, the
    research tick and ``executor.run()`` are all skipped (a re-adopted position takes
    priority over new picks in the same WINDOW iteration)."""
    rt = _FakeResearchTick()
    ex = _FakeResumableExecutor(resume_result=_Result("TIME_STOP", profit_loss=-30.0))
    runner, _, store, _ = _make_runner(
        tmp_path, times=[_WINDOW_T], research_tick=rt, executor=ex, max_iterations=1
    )

    runner.run()

    assert ex.resume_calls == 1
    assert ex.run_calls == 0
    assert rt.calls == 0  # research never triggered
    assert store.load().trades_today == 1  # TIME_STOP counts as a real trade (Contract E)
    assert store.load().realized_pnl_today == pytest.approx(-30.0)


def test_cap_blocked_cycle_writes_no_observability_record(tmp_path) -> None:
    """A cap-blocked cycle never triggers research → nothing to log; no file is even created."""
    from scheduler import observability

    cfg = _config(tmp_path, max_trades_per_day=0)
    runner, _sleep, _store, _cfg2 = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg,
        auto_confirm=_FakeAutoConfirm(ok=False, reason="CAP_BLOCK"),
        max_iterations=1,
    )

    runner.run()

    assert list(observability.iter_records(cfg.observability_path)) == []


def test_no_trade_status_does_not_count_against_the_cap(tmp_path) -> None:
    """A NO_TRADE cycle still calls research + execute, but does not increment trades_today."""
    ex = _FakeExecutor(result=_Result("NO_TRADE"))
    runner, _sleep, store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], executor=ex, max_iterations=1
    )

    runner.run()

    assert ex.run_calls == 1
    assert store.load().trades_today == 0


# --- pre-cycle cap gate (real AutoConfirm) ---------------------------------


def test_cap_block_skips_research_and_execute(tmp_path) -> None:
    """A real AutoConfirm at the trade cap → no research, no execute, reason recorded."""
    cfg = _config(tmp_path, max_trades_per_day=0)  # cap reached at 0 trades
    real_ac = AutoConfirm(cfg, StateStore(cfg.state_path), cfg.kill_path, _FakeBudget(False), lambda d: 0.0)
    rt = _FakeResearchTick()
    ex = _FakeExecutor()
    runner, _sleep, store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, auto_confirm=real_ac,
        research_tick=rt, executor=ex, max_iterations=1,
    )

    runner.run()

    assert rt.calls == 0
    assert ex.run_calls == 0
    assert store.load().last_no_trade_reason == "CAP_BLOCK"


# --- PRE_OPEN / POST_WINDOW / IDLE ----------------------------------------


def test_pre_open_warms_and_reconciles_then_sleeps_until_window(tmp_path) -> None:
    rec = _FakeReconciler()
    ex = _FakeExecutor()
    broker = _FakeBroker()
    runner, sleep, _store, cfg = _make_runner(
        tmp_path, times=[_PRE_OPEN_T], reconciler=rec, executor=ex, broker=broker, max_iterations=1
    )

    runner.run()

    assert ex.run_calls == 0
    assert rec.tick_calls >= 1                 # startup + PRE_OPEN reconcile
    assert broker.connect_calls == 1           # preflight connected; warm-ups are no-ops after
    # Sleeps until WINDOW, capped by idle poll: 08:55 → 09:00 is 5 min == idle_poll default.
    assert min(300.0, cfg.idle_poll_min * 60) in sleep.sleeps


def test_post_window_forces_reconcile_and_sleeps_to_next_pre_open(tmp_path) -> None:
    rec = _FakeReconciler()
    ex = _FakeExecutor()
    runner, sleep, _store, cfg = _make_runner(
        tmp_path, times=[_POST_WINDOW_T], reconciler=rec, executor=ex, max_iterations=1
    )

    runner.run()

    assert ex.run_calls == 0
    assert rec.tick_calls >= 1
    # 2026-07-11 fix: capped by the idle poll (was an uncapped sleep-to-next-pre-open,
    # which over a weekend blocked request_stop()/kill-switch for ~63h — see CLAUDE.md).
    assert sleep.sleeps and sleep.sleeps[-1] == cfg.idle_poll_min * 60


def test_idle_only_sleeps_no_work(tmp_path) -> None:
    rec = _FakeReconciler()
    rt = _FakeResearchTick()
    ex = _FakeExecutor()
    runner, sleep, _store, cfg = _make_runner(
        tmp_path, times=[_WEEKEND_T], reconciler=rec, research_tick=rt, executor=ex, max_iterations=1
    )

    runner.run()

    assert ex.run_calls == 0
    assert rt.calls == 0
    # The only loop sleep is the idle poll (startup/shutdown do not sleep).
    assert sleep.sleeps == [cfg.idle_poll_min * 60]
    # Startup + shutdown still reconcile (forced), but the IDLE iteration does not add one.
    assert rec.tick_calls == 2


# --- full simulated day ----------------------------------------------------


def test_full_simulated_day(tmp_path) -> None:
    """IDLE → PRE_OPEN → WINDOW → POST_WINDOW across one trading day (no rollover)."""
    rec = _FakeReconciler()
    rt = _FakeResearchTick()
    ex = _FakeExecutor(result=_Result("OPEN"))
    runner, sleep, store, _cfg = _make_runner(
        tmp_path,
        times=[_EARLY_T, _PRE_OPEN_T, _WINDOW_T, _POST_WINDOW_T],
        reconciler=rec, research_tick=rt, executor=ex, max_iterations=4,
    )

    runner.run()

    assert ex.run_calls == 1                 # only the WINDOW iteration trades
    assert rt.calls == 1
    assert store.load().trades_today == 1
    # reconcile: startup + PRE_OPEN + WINDOW + POST_WINDOW(forced) + shutdown = 5 (IDLE adds none).
    assert rec.tick_calls == 5
    assert len(sleep.sleeps) == 4            # one sleep per iteration


# --- kill-switch -----------------------------------------------------------


def test_kill_switch_stops_loop_and_runs_shutdown(tmp_path) -> None:
    cfg = _config(tmp_path)
    killswitch.set_kill(cfg.kill_path, "manual:test")
    ex = _FakeExecutor()
    broker = _FakeBroker()
    runner, _sleep, store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, executor=ex, broker=broker, max_iterations=5
    )

    with caplog_at(logging.CRITICAL):
        runner.run()

    assert ex.run_calls == 0                  # never traded
    assert store.load().kill_reason == "manual:test"
    assert broker.disconnect_calls == 1       # shutdown ran


# --- graceful stop (request_stop) ------------------------------------------


def test_request_stop_breaks_loop_and_runs_shutdown(tmp_path) -> None:
    """request_stop() before run() → loop breaks on the first iteration, shutdown runs, no trade."""
    ex = _FakeExecutor()
    broker = _FakeBroker()
    runner, _sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], executor=ex, broker=broker, max_iterations=5
    )

    runner.request_stop()
    runner.run()

    assert ex.run_calls == 0                   # stopped before any cycle work
    assert broker.disconnect_calls == 1        # shutdown ran


def test_request_stop_is_non_sticky(tmp_path) -> None:
    """A fresh runner has no stop pending (the flag is in-memory, not a sticky file)."""
    runner, _sleep, _store, _cfg = _make_runner(tmp_path, times=[_WINDOW_T])
    assert runner._stop_requested is False


# --- web-ui pause/resume (command file) ------------------------------------


def test_command_stop_pauses_iteration_without_trading(tmp_path) -> None:
    """A ``stop`` command makes each iteration a no-op idle: no research/execute, idle-poll sleep,
    the loop keeps running (a soft pause, NOT a hard stop) and shutdown still runs at the bound."""
    cfg = _config(tmp_path)
    command.write_command(cfg.command_path, "stop")
    rt = _FakeResearchTick()
    ex = _FakeExecutor(result=_Result("OPEN"))
    broker = _FakeBroker()
    runner, sleep, store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T, _WINDOW_T], config=cfg, research_tick=rt,
        executor=ex, broker=broker, max_iterations=2,
    )

    runner.run()

    assert ex.run_calls == 0                     # paused → never trades
    assert rt.calls == 0
    assert store.load().trades_today == 0
    assert sleep.sleeps == [cfg.idle_poll_min * 60, cfg.idle_poll_min * 60]  # idle each iteration
    assert broker.disconnect_calls == 1          # soft pause, but the bound ends → shutdown runs
    assert not killswitch.is_set(cfg.kill_path)  # pause is reversible — no KILL written


def test_command_start_runs_a_normal_cycle(tmp_path) -> None:
    """A ``start`` command (like a cleared file) leaves the cycle normal — research + bare execute."""
    cfg = _config(tmp_path)
    command.write_command(cfg.command_path, "start")
    ex = _FakeExecutor(result=_Result("OPEN"))
    runner, _sleep, store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, executor=ex, max_iterations=1
    )

    runner.run()

    assert ex.run_calls == 1                      # resumed → normal cycle
    assert store.load().trades_today == 1


# --- backoff trip (real BackoffTracker) ------------------------------------


def test_backoff_trip_sets_kill_and_stops(tmp_path) -> None:
    """Three consecutive executor exceptions → real backoff trips → KILL set 'auto:backoff'."""
    cfg = _config(tmp_path, max_consecutive_failures=3)
    ex = _FakeExecutor(raise_on={1, 2, 3})
    runner, _sleep, store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, backoff=BackoffTracker(cfg),
        executor=ex, max_iterations=10,
    )

    with caplog_at(logging.CRITICAL):
        runner.run()

    assert ex.run_calls == 3                   # tripped on the 3rd, no 4th attempt
    assert killswitch.is_set(cfg.kill_path)
    assert killswitch.read_reason(cfg.kill_path) == "auto:backoff"
    assert store.load().kill_reason == "auto:backoff"


def test_transient_failure_backs_off_then_recovers(tmp_path) -> None:
    """One executor exception (below the trip threshold) → backoff delay sleep, loop continues."""
    cfg = _config(tmp_path, max_consecutive_failures=3)
    ex = _FakeExecutor(result=_Result("NO_TRADE"), raise_on={1})
    runner, sleep, store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, backoff=BackoffTracker(cfg),
        executor=ex, max_iterations=2,
    )

    with caplog_at(logging.CRITICAL):
        runner.run()

    assert ex.run_calls == 2                    # failed once, then succeeded
    assert cfg.backoff_base_s in sleep.sleeps   # the n=1 backoff delay (30s default)
    assert not killswitch.is_set(cfg.kill_path)
    assert store.load().consecutive_failures == 0  # reset after the clean second cycle


# --- preflight -------------------------------------------------------------


def test_preflight_fn_failure_raises_and_never_loops(tmp_path) -> None:
    def boom() -> None:
        raise RuntimeError("keyring unreachable")

    ex = _FakeExecutor()
    runner, _sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], executor=ex, preflight_fn=boom, max_iterations=1
    )

    with pytest.raises(PreflightError):
        runner.run()
    assert ex.run_calls == 0


def test_preflight_broker_connect_failure_raises(tmp_path) -> None:
    ex = _FakeExecutor()
    runner, _sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], executor=ex, broker=_FakeBroker(connect_ok=False),
        max_iterations=1,
    )

    with pytest.raises(PreflightError):
        runner.run()
    assert ex.run_calls == 0


def test_broker_envelope_read_by_attribute_not_mapping(tmp_path) -> None:
    """Regression (2026-06-29 live-run bug): the broker return is read via ``.ok`` (attribute),
    never ``.get("ok")``. The fake Envelope has NO ``.get`` — so a dict-style read would raise
    ``AttributeError`` and fail the test, exactly as it did against the real Envelope live."""
    broker = _FakeBroker(connect_ok=True)
    assert not hasattr(broker.connect(), "get")        # the real Envelope shape: no mapping API
    ex = _FakeExecutor(result=_Result("OPEN"))
    runner, _sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], executor=ex, broker=_FakeBroker(connect_ok=True),
        max_iterations=1,
    )
    runner.run()  # preflight + warm-up read env.ok — must not raise AttributeError
    assert ex.run_calls == 1


def test_preflight_pass_enters_loop(tmp_path) -> None:
    ex = _FakeExecutor(result=_Result("OPEN"))
    runner, _sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], executor=ex, max_iterations=1
    )
    runner.run()  # must not raise
    assert ex.run_calls == 1


# --- Phase 17 G-1: the preflight network retry (Plan §27 G-1) ----------------


def test_preflight_retries_a_network_error_until_the_connect_succeeds(tmp_path) -> None:
    """G-1: ``NETWORK_ERROR`` twice, then ok ⇒ 3 connects and 2 waits of the interval (30 s).

    The retry is the fix for the 2026-11-16 DNS outage (Plan §27 G-B1): the preflight used to
    connect **once**, so a transient transport failure killed the start (exit 2) and only
    systemd's restart brought the daemon back — one K1 start line per attempt.
    """
    cfg = _config(tmp_path)
    broker = _FakeNetworkErrorBroker(failures=2)
    runner, sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, broker=broker, max_iterations=1
    )

    runner.preflight()

    assert broker.connect_calls == 3
    assert sleep.sleeps == [cfg.preflight_net_retry_interval_s] * 2
    # The shipped defaults (the -S3 prereg pins them): 30 s × 150 ≈ 75 min, so a 07:30 start
    # makes its last attempt ≈ 08:45 — before the 09:00 open.
    assert cfg.preflight_net_retry_interval_s == 30.0
    assert cfg.preflight_net_retry_attempts == 150


def test_preflight_gives_up_after_the_configured_number_of_attempts(tmp_path) -> None:
    """G-1: a permanent ``NETWORK_ERROR`` ⇒ ``PreflightError`` after ``attempts + 1`` connects.

    The counter is the bound (no clock query): the first attempt plus
    ``preflight_net_retry_attempts`` retries, each preceded by one interval wait.
    """
    cfg = _config(tmp_path, preflight_net_retry_attempts=3)
    broker = _FakeNetworkErrorBroker(failures=99)
    ex = _FakeExecutor()
    runner, sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, broker=broker, executor=ex, max_iterations=1
    )

    with pytest.raises(PreflightError):
        runner.run()

    assert broker.connect_calls == cfg.preflight_net_retry_attempts + 1
    assert sleep.sleeps == [cfg.preflight_net_retry_interval_s] * cfg.preflight_net_retry_attempts
    assert ex.run_calls == 0  # never traded


def test_preflight_does_not_retry_other_error_codes(tmp_path) -> None:
    """G-1: only ``NETWORK_ERROR`` is retried — an ``AUTH_ERROR`` is fail-closed at once.

    An unverifiable credential is not a thing you wait out: one connect, no wait, fail-closed.
    """
    cfg = _config(tmp_path)
    broker = _FakeNetworkErrorBroker(failures=99, code="AUTH_ERROR")
    ex = _FakeExecutor()
    runner, sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, broker=broker, executor=ex, max_iterations=1
    )

    with pytest.raises(PreflightError):
        runner.run()

    assert broker.connect_calls == 1
    assert sleep.sleeps == []
    assert ex.run_calls == 0


def test_preflight_network_retry_is_interruptible_by_stop_and_kill_switch(tmp_path) -> None:
    """G-1: the waiting period ends on a stop request or a set kill-switch — and never trades.

    Both guards live **in the retry path** (not before the first connect): a stop that arrives
    while the broker is healthy must still end in the loop's normal graceful shutdown.
    """
    # (a) graceful stop (SIGTERM/SIGINT → request_stop) during the wait
    broker = _FakeNetworkErrorBroker(failures=99)
    ex = _FakeExecutor()
    runner, sleep, _store, _cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], broker=broker, executor=ex, max_iterations=1
    )
    runner.request_stop()

    with pytest.raises(PreflightError) as stop_exc:
        runner.run()
    assert "stop requested" in str(stop_exc.value)
    assert sleep.sleeps == []  # the stop ends the wait before the first sleep
    assert ex.run_calls == 0

    # (b) the sticky kill-switch file during the wait
    cfg = _config(tmp_path)
    killswitch.set_kill(cfg.kill_path, "manual:test")
    broker2 = _FakeNetworkErrorBroker(failures=99)
    ex2 = _FakeExecutor()
    runner2, sleep2, _store2, _cfg2 = _make_runner(
        tmp_path, times=[_WINDOW_T], config=cfg, broker=broker2, executor=ex2, max_iterations=1
    )

    with pytest.raises(PreflightError) as kill_exc:
        runner2.run()
    assert "kill switch" in str(kill_exc.value)
    assert sleep2.sleeps == []
    assert ex2.run_calls == 0


# --- reconcile throttle ----------------------------------------------------


def test_reconcile_throttle(tmp_path) -> None:
    """A recent ``last_reconcile_ts`` suppresses an unforced reconcile; ``force`` always runs."""
    rec = _FakeReconciler()
    runner, _sleep, _store, cfg = _make_runner(
        tmp_path, times=[_WINDOW_T], reconciler=rec, max_iterations=1
    )
    now = _WINDOW_T
    state = SchedulerState(date="2026-06-29")

    # 5 minutes ago, interval default 15 min → NOT due → no tick.
    state.last_reconcile_ts = (now - timedelta(minutes=5)).isoformat()
    runner._maybe_reconcile(state, now)
    assert rec.tick_calls == 0

    # force bypasses the throttle.
    runner._maybe_reconcile(state, now, force=True)
    assert rec.tick_calls == 1

    # 20 minutes ago → due → ticks.
    state.last_reconcile_ts = (now - timedelta(minutes=20)).isoformat()
    runner._maybe_reconcile(state, now)
    assert rec.tick_calls == 2

    # No prior reconcile → due.
    state.last_reconcile_ts = None
    runner._maybe_reconcile(state, now)
    assert rec.tick_calls == 3


# --- package export --------------------------------------------------------


def test_exported_from_package_root() -> None:
    assert ExportedSchedulerRunner is SchedulerRunner


# --- Phase 13 §6 B3: bar-stream lifecycle ---------------------------------


class _FakeBarStream:
    """Duck-typed stand-in for ``LSBarRecorder``. Records start/stop/restart."""

    def __init__(
        self, *, start_raises: bool = False, stop_raises: bool = False,
        restart_raises: bool = False,
    ) -> None:
        self.start_calls = 0
        self.stop_calls = 0
        self.restart_calls = 0
        self._start_raises = start_raises
        self._stop_raises = stop_raises
        self._restart_raises = restart_raises

    def start(self) -> None:
        self.start_calls += 1
        if self._start_raises:
            raise RuntimeError("boom")

    def stop(self) -> None:
        self.stop_calls += 1
        if self._stop_raises:
            raise RuntimeError("boom")

    def restart(self) -> None:
        self.restart_calls += 1
        if self._restart_raises:
            raise RuntimeError("boom")


def test_bar_stream_none_default_is_bit_identical(tmp_path) -> None:
    """The default ``bar_stream=None`` keeps pre-B3 behaviour: no start call,
    no restart, no shutdown attempt. A scheduler that doesn't pass a stream
    must not even look at one."""
    stream = _FakeBarStream()
    broker = _FakeBroker()
    runner, _, _, _ = _make_runner(
        tmp_path,
        times=[_WINDOW_T],
        broker=broker,
        preflight_fn=lambda: None,
        bar_stream=None,
    )
    runner.preflight()
    assert stream.start_calls == 0
    assert stream.stop_calls == 0
    assert stream.restart_calls == 0


def test_bar_stream_starts_in_preflight_after_universe_refresher(tmp_path) -> None:
    """preflight() must call ``bar_stream.start()`` exactly once, after the
    universe-refresh pass (so the recorder subscribes to the fresh epics,
    not the boot-time empty set)."""
    stream = _FakeBarStream()
    broker = _FakeBroker()
    call_order: list[str] = []
    def _refresh() -> None:
        call_order.append("refresh")
    runner, _, _, _ = _make_runner(
        tmp_path,
        times=[_WINDOW_T],
        broker=broker,
        universe_refresher=_refresh,
        preflight_fn=lambda: None,
        bar_stream=stream,
    )
    runner.preflight()
    assert stream.start_calls == 1
    assert call_order == ["refresh"]  # refresh came first


def test_bar_stream_restart_on_token_rotation(tmp_path) -> None:
    """A successful ``broker.connect()`` inside ``_warm_session`` (the
    token-rotation path) triggers exactly one ``bar_stream.restart()`` —
    the old LS subscription is on a stale CST/XST and would be auth-rejected
    on its next keepalive."""
    stream = _FakeBarStream()
    broker = _FakeBroker()  # starts disconnected → connect() runs
    runner, _, _, _ = _make_runner(
        tmp_path,
        times=[_WINDOW_T],
        broker=broker,
        preflight_fn=lambda: None,
        bar_stream=stream,
    )
    runner._warm_session()
    assert broker.connect_calls == 1
    assert stream.restart_calls == 1


def test_bar_stream_no_restart_when_already_connected(tmp_path) -> None:
    """If the broker is **already** connected (``is_connected()`` returns
    True), ``_warm_session`` is a no-op and so is the restart hook —
    a no-op connect must not trigger a needless LS teardown/rebuild."""
    stream = _FakeBarStream()
    broker = _FakeBroker(connected=True)  # already connected
    runner, _, _, _ = _make_runner(
        tmp_path,
        times=[_WINDOW_T],
        broker=broker,
        preflight_fn=lambda: None,
        bar_stream=stream,
    )
    runner._warm_session()
    assert broker.connect_calls == 0
    assert stream.restart_calls == 0


def test_bar_stream_stops_during_shutdown_even_if_reconcile_raised(tmp_path) -> None:
    """A reconcile that threw during ``shutdown()`` must not skip the
    bar-stream stop — both are guarded separately, both must run."""
    stream = _FakeBarStream()
    class _RaisingReconciler:
        def tick(self, _state) -> None:
            raise RuntimeError("reconcile boom")
    broker = _FakeBroker(connected=True)
    runner, _, _, _ = _make_runner(
        tmp_path,
        times=[_WINDOW_T],
        broker=broker,
        reconciler=_RaisingReconciler(),
        preflight_fn=lambda: None,
        bar_stream=stream,
    )
    state = SchedulerState(date="2026-08-19")
    runner.shutdown(state)
    assert stream.stop_calls == 1, "stream.stop must run even if reconcile raised"


def test_bar_stream_start_raises_does_not_kill_daemon(tmp_path) -> None:
    """A failed ``stream.start()`` (e.g. IG rate-limit) logs critical but
    does NOT crash the daemon. Same fail-soft contract as
    ``_run_universe_refresher`` and ``daily_health_check`` — measurement
    arm failures never bring down the safety arm."""
    stream = _FakeBarStream(start_raises=True)
    broker = _FakeBroker()
    runner, _, _, _ = _make_runner(
        tmp_path,
        times=[_WINDOW_T],
        broker=broker,
        preflight_fn=lambda: None,
        bar_stream=stream,
    )
    # Must not raise (preflight is fail-closed only for pref-light,
    # not for measurement-arm startup).
    with caplog_at(logging.CRITICAL):
        runner.preflight()
    assert stream.start_calls == 1


# --- helper ----------------------------------------------------------------


class caplog_at:
    """Context manager silencing expected CRITICAL logs (the loop logs them by design)."""

    def __init__(self, level: int) -> None:
        self._level = level
        self._logger = logging.getLogger("scheduler.runner")
        self._prev = self._logger.level

    def __enter__(self):
        self._logger.setLevel(self._level + 10)  # suppress at/below the expected level in test output
        return self

    def __exit__(self, *exc) -> None:
        self._logger.setLevel(self._prev)
