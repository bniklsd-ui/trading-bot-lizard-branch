---
status: closed-phase
purpose: Phase-8 head — autonomous scheduler loop, caps/breakers, verified contracts (phase ✅ live-verified 2026-07-03)
read-when: working in phase8_scheduler/ — read this head + its newest Session-stopped block first
detail: L2
up: ../CLAUDE.md
down:
  - ./SESSIONS_ARCHIVE.md      # full session history (L3)
  - ./README.md
  - ../docs/concepts/phase8_scheduler_concept.md   # full concept/plan snapshot (L3)
updated: 2026-07-11 | 2026-11-17 (Phase-17 G-1 cross-phase edit — **Preflight-Netz-Retry** in `scheduler/runner.py`: nur `NETWORK_ERROR` wird wiederholt (30 s × 150, `SchedulerConfig`, injizierbarer `clock.sleep`, WARNING statt CRITICAL, Stop/Kill im Wartezeitraum ⇒ PreflightError; Keyring/DB + alle anderen Codes fail-closed ohne Retry; +4 P8-Tests, Σ 2077 → 2084) | 2026-11-12 (Phase-17 F-2 + F-3 cross-phase edit — **Eingabe-Rekorder** (`data/state/llm_io.jsonl`, fail-soft) + **Flip 2** `llm_profile="all_m3"`, additiv, Σ 2061 → 2069) | 2026-11-04 (Phase-17 E-2 cross-phase edit — Token-Budget-Ausnahme deckt die ganze MiniMax-Familie, additiv, Σ 2053) | 2026-10-19 (Phase-17 B-5 cross-phase edit, additiv, Σ 1985) | 2026-10-19 (Phase-17 B-6 cross-phase edit, additiv, Σ 1988) | 2026-11-03 (Phase-17 B-7 cross-phase edit, additiv, Σ 2004) | 2026-11-03 (Phase-17 C-1…C-6 cross-phase edit, additiv, Σ 2041) | 2026-11-03 (Phase-17 M-1 cross-phase edit — Bot-Provider MiniMax, additiv, Σ 2042) | 2026-11-03 (Phase-17 C-8 Flip 1 cross-phase edit — llm_profile=research_m3, additiv, Σ 2043) | 2026-11-04 (Phase-17 D-1 cross-phase edit — Token-Budget-Ausnahme an `budget_exempt_models`, additiv, Σ 2046)
---
# CLAUDE.md — Phase 8: Scheduler (`phase8_scheduler/`)

> Macht den Bot **autonom**: ein langlaufender Daemon, der unbeaufsichtigt echte
> Demo-Trades erzeugt. **Quelle der Wahrheit ist der Code, nicht dieses Dokument.**
> Vollständiges Design + alle 20 gelockten Entscheidungen + Modul-Plan:
> `../docs/concepts/phase8_scheduler_concept.md`.

## Mission (zuerst lesen)
Phase 8 heißt „Scheduler", aber das Ziel ist **autonome, unbeaufsichtigte Erzeugung
echter Demo-Trades** — alles danach (Confidence aus `INSUFFICIENT`, P9-Instinct-
Promotion) ist auf **reale Outcomes** gegatet. „Einen Cron-Job bauen" ist **nicht** die
Aufgabe. Der harte Pfad ist die **autonome Kandidaten-Generierung** über echtes
P4-Research (**nie** `seed_candidate.py`); ohne sie sammelt der Scheduler **null Daten**.

## AI-Grenze (Projekt-Kernprinzip)
„So wenig AI wie möglich, so viel AI wie nötig." **Phase 8 fügt KEINE neue AI hinzu** —
ein Scheduler ist reine Mechanik. AI bleibt exakt wo sie war: P4-Research-Pick,
(optionale) P6-Debatte, P7-Lesson — alle aus Vorphasen **unverändert** wiederverwendet.
Wer hier ein LLM „entscheiden/sizen/timen/vetoen" lassen will → **stop**, das ist Code.

## Scope
- **DRIN:** Marktzeiten-Daemon (injizierbares `now_fn`/`sleep_fn`), expliziter
  Research-Trigger (autonome Candidates), Auto-Confirm (`confirm_fn`-Ersatz, demo-only,
  fail-closed), Datei-Kill-Switch, Backoff/Trip, Tages-Loss-Breaker, Token-Budget,
  idempotenter Reconcile-Pass, `scheduler_state.json`, Wiring + Operator-Scripts,
  **zuletzt** eine read-mostly Web-UI.
- **DRAUSSEN (Carry-overs):** volles v3-Research-Signalmodell (nur `no_trade_reason`-
  Gerüst jetzt), Instinct→VETO-ECC / Council / `decision_context`-Befüllung (P9),
  Confidence gatet `risk_pct` (bleibt observe-only), UI-Auth, UI-Aktionen über start/stop
  hinaus (P10), `reflect()` Batch-API, volles systemd-Hardening, Live-Account.

## Build-Reihenfolge (verbindlich)
Cleanup → Verify → **autonome Candidates** → Auto-Confirm/Safety → Reconcile →
Loop/Daemon → **zuletzt** Web-UI. Unter Zeit-/Token-Druck fällt die UI weg, **nie** die
Safety. **Stand 2026-06-30: Module 1–12 gebaut + grün (181 Tests) — Phase 8 code-complete +
🟡 nach `main` gemerged** (ehrlich geflaggt, s. `## Session stopped — 2026-06-30`). Es fehlte
damals ein echter Mehr-Zyklen-/Mehr-Tage-Lauf, der (a) einen netto-neuen autonomen Trade in
**einem** sauberen Lauf öffnet+schließt und (b) die Safety-Breaker tatsächlich auslösen sieht —
**beides carried in den v1.5-Hotfix** (`PHASE8_V1.5_HOTFIX_HANDOVER.md`: der Bot abstained fast
immer → Variety + Clamp/Floor + echte Lessons). **Token-Budget by-default scharf** (Default
`200_000` ≈ €0.8/Tag; vorher `None`/aus).

> **✅ Update (2026-07-03): Phase 8 ABGESCHLOSSEN + live-verifiziert.** Beide oben genannten
> fehlenden Punkte sind jetzt bewiesen — der weiterlaufende Live-Test lieferte einen **zweiten**
> net-new autonomen open→close **und** einen tatsächlich **auslösenden Safety-Breaker** (das
> Tages-Token-Budget erschöpfte sich mitten im Lauf und blockierte weitere Trades, fail-closed,
> kein Crash). Nikinger-bestätigt. Der 🟡-Merge-Flag oben ist damit **historisch** (Stand
> 2026-06-30) — der aktuelle Stand ist ✅. Details: `## Session stopped — 2026-07-03 (✅
> Phase-8-Live-Beweis abgeschlossen)` unten. **Nächster Track = V2** (siehe
> `PHASE8_CLOSEOUT_HANDOVER.md`), noch nicht in Claude Code gestartet.

## Harte Regeln (nicht verhandelbar)
- **Demo-only strukturell, fail-closed.** Auto-Confirm gibt `True` **nur** bei: `account
  == "demo"` (aus der Config, **nicht** aus dem `OrderPlan` — der trägt kein `account`,
  s. Contract D) **und** Kill-Switch aus **und** unter Trade-Cap **und** über
  Loss-Breaker **und** Budget ok. Alles ≠ demo → `False` + `logger.critical`. Live-Auto-
  Confirm ist architektonisch gesperrt bis Profit-Validierung.
- **Kein manueller Seed im autonomen Pfad.** `research_tick` ruft **ausschließlich** das
  echte `Research.run()`. Der Marker `"MANUAL SEED (not a real research pick)"` (s.
  Contract C) darf in einem autonomen Candidate **nie** auftauchen (`test_no_manual_seed_marker`).
- **Naht-Treue (additiv, P5 bit-identisch):** der Scheduler verdrahtet `confirm_fn`/
  `reward_sink`/`research_runner` über die **bestehenden** Executor-Seams; er bekommt
  **nie** Broker-Write/Gate/VETO direkt → kann strukturell keinen VETO umgehen.
- **Determinismus:** `now_fn`/`sleep_fn` injiziert; **kein echter `sleep`/Netz/LLM** in
  Unit-Tests; die Loop wird über `now_fn` getrieben + nach K Iterationen abgebrochen.
- **Fail-closed Writes/State:** atomic `scheduler_state.json` (tmp+`os.replace`); jeder
  Cycle prüft den Kill-Switch; Cycle-Exception → Backoff, `max_consecutive_failures` in
  Folge → Kill `auto:backoff` + sauberer Stop.
- **Keyring nie in Dateien**; `get_credential` (Contract: `SERVICE_NAME="tradingbot"`).
  `turbo_candidates.json` NICHT umbenennen. Logging → **stderr**, stdout nur JSON.
  Atomic commits. Kein Subtask „done" ohne grünes `pytest` (gemockt).
- **Commit ⇒ Note-Update (zwingend).** Jeder Step-Abschluss-Commit aktualisiert im
  **selben** Commit die Modul-/Status-Tabelle **und** den `## Session stopped`-Block.

## Caps-Defaults (Testrun, am echten Output zu tunen — Operator-bestätigt 2026-06-27)
- `max_trades_per_day = 5`, `cycle_interval_min = 5`, `max_consecutive_failures = 3`.
- `daily_loss_cap ≈ 3× initial_risk eines Trades` → auf dem ~30K-Demo ≈ **€1800** (eine
  Verlustserie von ~3 pausiert den Tag); v1, am echten Wert tunen. Für ein ~€1K-Live-
  Konto bei Go-Live re-baselinen (≈ €60).
- `account = "demo"` **hart** (Auto-Confirm verweigert alles ≠ demo).

## Modul-Struktur (`scheduler` Paket) — Status pro Step
| Datei | Zweck | Status |
|---|---|---|
| `pyproject.toml` · `requirements.txt` · `README.md` · `CLAUDE.md` | Scaffold + Packaging (Step 2) | ✅ |
| `scheduler/__init__.py` | Paket-Marker (Exports wachsen pro Modul) | ✅ (leer) |
| `scheduler/config.py` | `SchedulerConfig` (frozen) — alle Tunables an einem Ort; **+ `llm_profile` + `budget_exempt_models`** (Phase 17 C-2) | ✅ (Modul 1, 10 Tests) |
| `scheduler/exceptions.py` | `SchedulerError`/`PreflightError`/… | ✅ (Modul 2, 6 Tests) |
| `scheduler/clock.py` | `now_fn`/`sleep_fn` injizierbar; Phasen-Klassifikation (config-Fenster + Weekday; `is_market_open` lazy via `market_is_open`) | ✅ (Modul 3, 19 Tests) |
| `scheduler/state.py` | `SchedulerState` ↔ `scheduler_state.json` (atomic); Tages-Rollover (Europe/Berlin) + `record_cycle` (Contract E) | ✅ (Modul 4, 18 Tests) |
| `scheduler/killswitch.py` | KILL-Datei lesen/setzen/löschen (von `safety` + `webui` geteilt) — fail-soft, atomic | ✅ (Modul 5, 12 Tests) |
| `scheduler/command.py` | Start/Stop-Command-Datei (`scheduler_command.json`) lesen/schreiben/löschen — von `webui` (Schreiber) + `runner` (Leser) geteilt; fail-soft, atomic; **soft** Pause/Resume (≠ hartem KILL) | ✅ (Modul 12, 10 Tests) |
| `scheduler/safety.py` | `AutoConfirm` `confirm_fn`: demo + kill + caps + loss-breaker + budget | ✅ (Modul 6, 18 Tests) |
| `scheduler/backoff.py` | konsekutive-Fehler-Tracking + Backoff-Schedule | ✅ (9 Tests) |
| `scheduler/budget.py` | Token-Budget-Gate (reuse `token_meter`/`llm_usage.json`); **+ Budget-Ausnahme** (`budget_exempt_models`, Phase 17 D-1) | ✅ (Modul 7, 15 Tests) |
| `scheduler/research_tick.py` | expliziter echter P4-Trigger + `no_trade_reason` (der Blocker); **+ `REASON_LLM_UNAVAILABLE` + Fehler-Streak** (Phase 17 C-5) | ✅ (Modul 8, 14 Tests) |
| `scheduler/observability.py` | v1.6 Step 0 — per-Zyklus JSONL-Diagnose-Log (`record_cycle`/`iter_records`), Sicherheitsnetz für Rückfälle | ✅ (v1.6, 9 Tests) |
| `scheduler/reconcile.py` | `CLOSED_BY_BROKER`-P&L-Nachzieh-Pass (idempotent) — reuse P5/P7 | ✅ (7 Tests) |
| `scheduler/runner.py` | die Loop / Daemon-Orchestrator + Preflight + Shutdown + `request_stop()` + optionaler `universe_refresher` (Phase 9/V2, Default `None` = bit-identisch); POST_WINDOW-Sleep seit 2026-07-11 gecappt (s. `## Session stopped — 2026-07-11`) | ✅ (Modul 10, 24 Tests — 18 + 6 v2) |
| `scheduler/run.py` | `python -m scheduler.run` Entry (in-package, lazy `scripts.wiring`, SIGTERM/SIGINT → `request_stop`) | ✅ (Modul 11, 6 Tests) |
| `scripts/wiring.py` | Composition Root `build_scheduler()` — voller P1–P7-Stack (Debatte + Reward in EINEN Executor), 3 Closures + `universe_refresher`-Closure (Phase 9/V2); **+ `_build_llm` (eine Bau-Funktion für alle Clients) + `_debate_config` + `_check_llm_profile`** (Phase 17 C-4) | ✅ (Modul 11, operator-run) |
| `scheduler/llm_profiles.py` | **NEU (Phase 17 C-1)** — Provider-Register: 9 `PROVIDERS` (Daten), `RoleSpec`, `LLM_PROFILES`, `role_spec`/`check_provider`/`client_kwargs`/`check_llm_profile` (rein, stdlib-only, importiert nichts cross-phase) | ✅ (C-1, 11 Tests) |
| `scripts/run_scheduler.sh` · `smoke_test.py` · `live_test.py` | Operator-Tools (Start-Script · offline Sim-Tag mit Fakes · echter unbeaufsichtigter IG-Demo-Zyklus) | ✅ (Modul 11, operator-run) |
| `webui/api.py` + `webui/static/*` + `scripts/run_webui.sh` | FastAPI read-mostly (DB `mode=ro` + `scheduler_state.json` + Kill/Command-Dateien) + statisches Dark-Neumorphism-Dashboard (GitHub-Dark, Monospace, Polling 7 s, kein Build-Step); Control **nur** Datei-Writes. **+ Token-Meter-Card** (`/api/token_usage`) **+ Last-Cycle-Reasoning** (`/api/last_cycle` zeigt jetzt Research-Pick + Bull/Bear/Judge-Transkript) — s. `## UI-Erweiterung — 2026-06-29`. **v1.7 (2026-07-02): `/api/status`s `trades_today`/`realized_pnl_today` DB-gespeist** (nicht mehr der lagging `scheduler_state.json`-Snapshot) — s. `## Session stopped — 2026-07-02 (v1.7: /api/status DB-gespeist)` | ✅ (Modul 12, 27 Tests) |
| `tests/*` | gemockt, kein Netz/LLM/echter sleep (**299**, Schwerpunkt `test_runner` + `test_safety` + `test_webui` + `test_wiring_*` + `test_llm_profiles`) | ✅ |

Repo-Konventionen: `from __future__ import annotations`, Type-Hints + Docstrings, eine
Datei = eine Verantwortung, eigene typisierte Exceptions, nie still schlucken, Logging →
stderr, `pytest` ohne Netz/echtes LLM, atomic commits.

## Step 0 / Step 0b — Housekeeping-Ergebnisse (2026-06-27)
- **Step 0 (Legacy-/Turbo-Cleanup) = dokumentierter No-Op (sauber).** `grep -rniE
  "\b(strike|otm|issuer|turbo_research)\b"` über alle `*.py` = **0 Treffer**; die
  `CALL`/`PUT`-Treffer sind ausschließlich (a) Guard-Kommentare/Tests, die die
  Options-Vokabel **ablehnen** (P4 `validator`/`prompt`, P5 `test_gates`), (b) der
  HTTP-Verb `PUT` im IG-Adapter und (c) der IG-`otc`-Endpoint. Der frozen
  `turbo_candidates.json`-Name bleibt (P2/P5-Gate-2-Contract) — nicht umbenennen. P8
  führt **keine** neue Turbo-Referenz ein.
- **Step 0b (Doku-Reconciliation) erledigt.** Root-`CLAUDE.md` „Current state" →
  **Phase 8 in Umsetzung** (Phase 7 ✅ + gemergt als historischer Block darunter);
  `README.md`-Statustabelle Zeile 7 (P7 ✅) + Zeile 8 (P8 🔄, Mission-Fußnote ⁵);
  `ROADMAP.md` Phase-8-Block auf das Konzept-Modell (Mission + reale Module +
  Done-Kriterium + Concept-Link). **Note (nicht gefixt):** der stale Modell-String in
  `the_council.jsx` (`claude-sonnet-4-20250514`) ist **P9-Scope** und liegt außerhalb des
  Repos.

## Verifizierte Contracts (Step 1 — gegen Live-Code gepinnt, 2026-06-27)
> Gepinnt gegen den Repo-Stand auf `phase7-reward`/`main`. ⚠ = Befund, der vom Konzept-
> Handover abweicht / es unter-spezifiziert und einen Build-Step formt. Diese ⚠-Befunde
> sind der Grund, warum die naive Konzept-Formulierung an diesen Stellen **nicht** 1:1
> baubar ist — vor Step Safety/Loop/Reconcile heranziehen.

**(A) ⚠ `confirm_fn` ist ein KONSTRUKTOR-Argument, NICHT ein `run()`-Argument**
(`phase5_execution/execution/executor.py:69`,:149,:229):
- Echte Signatur: `Executor(broker, db, state, exec_state, config, research_runner,
  confirm_fn, *, debate_runner=None, reward_sink=None, now_fn=datetime.now,
  sleep_fn=time.sleep)`; **`run()` ist arglos** → `run() -> ExecutionResult`.
- Der Konzept-Handover („Verifizierte geerbte Contracts") behauptete `run(confirm_fn=…)`
  und die Loop-Skizze macht `executor.run(confirm_fn=auto_confirm)` — **falsch.** ⇒ Der
  Executor wird in `wiring.py` **einmal** mit `confirm_fn=AutoConfirm` gebaut; die Loop
  ruft jeden Zyklus **bare `run()`**. `AutoConfirm.__call__` muss daher **live** State/
  Caps zur Aufruf-Zeit lesen (hält Referenzen auf `state_store` + `budget`, **kein**
  Snapshot). `config.require_confirm` ist default **True** (P5) → `AutoConfirm` wird
  tatsächlich aufgerufen; das Wiring darf es **nicht** auf `False` setzen.

**(B) ⚠ Gate-2-Freshness re-callt Research bei leerer Liste** (`gates.py:84`,
`phase2_persistence/persistence/state.py:150`):
- `gate_load_candidates`: `if not state.candidates_are_fresh(): research_runner()` → dann
  `load_candidates()`. Aber `candidates_are_fresh()` returnt `bool(data.get("candidates"))`
  → **`False` für `[]`**. ⇒ `save_candidates([])` bei Abstain verhindert den Re-Call
  **nicht** (Gate 2 würde Research **erneut** callen → doppelte LLM-Kosten).
- **Mechanismus (P7-Muster):** in den Executor einen **No-op-`research_runner`**
  (`_no_research` → `[]`) injizieren; das **echte** P4-Research läuft explizit in
  `research_tick` **vor** `run()`. Dann: Pick → frische Datei → `candidates_are_fresh()`
  True → No-op nie gerufen → Executor nutzt den Pick; Abstain → No-op läuft (tut nichts)
  → `load_candidates()` `[]` → `NO_TRADE`, **kein** zweiter Call.

**(C) Seed-Marker ist englisch** (`phase5_execution/scripts/seed_candidate.py:62`):
- `reasoning = "MANUAL SEED (not a real research pick): …"` (nicht die deutsche
  Handover-Vermutung). `test_no_manual_seed_marker` asserted: das `reasoning` eines
  echten (gemockten) P4-Picks enthält **nie** `"MANUAL SEED"`.

**(D) ⚠ `confirm_fn` bekommt einen `OrderPlan` ohne `account`-Feld** (`executor.py:229`,
`execution/models.py` `OrderPlan`):
- Aufruf: `confirm_fn(plan)`; `OrderPlan = {epic, direction, size, stop_level,
  limit_level, deal_reference, currency}`. ⇒ Der Konzept-`order_ctx.account == "demo"`-
  Doppel-Check ist aus dem Plan **nicht** verfügbar. Der Demo-Lock ist **strukturell im
  Wiring**: nur `get_broker("ig_demo")` bauen + `config.account = "demo"`; `AutoConfirm`
  liest `config.account` (nicht den Plan).

**(E) `run()` returnt `ExecutionResult(status, deal_id, plan, detail, close_level,
profit_loss)`** (`execution/models.py`, `executor.py`):
- `status ∈ {OPEN, CLOSED_BY_BROKER, TIME_STOP, NO_TRADE, ABORTED_BY_USER, ABORT}`.
  `record_cycle` keyt auf `status`: ein realer Trade = {OPEN, CLOSED_BY_BROKER,
  TIME_STOP} (inkrementiert `trades_today`); NO_TRADE/ABORTED_BY_USER/ABORT nicht.
- ⚠ `profit_loss` ist bei **TIME_STOP** gesetzt, bei **CLOSED_BY_BROKER** `None` (erst per
  Reconcile aufgelöst). ⇒ `realized_pnl_today` für den Loss-Breaker aus der **DB** lesen
  (heutige `trade_outcomes`/`reward_pts` über `session_date`), nicht nur aus dem
  Cycle-Result — sonst entgeht die broker-geschlossene P&L dem Breaker.

**(F) Reconcile-Reuse — nicht neu bauen:**
- `broker.reconcile_positions(expected_references=…).data = {broker_position_count,
  broker_deal_ids, present, missing, unexpected}`. **`reconcile_startup`
  (`execution/order.py`) läuft bereits in JEDEM `executor.run()`** (`executor.py:158`,
  orphan PENDING). P7 lieferte (Step 13b) **`reward_sink.reconcile_open_trades(deal_ids=
  None)`** — idempotenter `CLOSED_BY_BROKER`-P&L-Nachzieh über `get_trade_history`,
  fail-closed. ⇒ `reconcile.py` ist **Komposition** dieser beiden, **keine**
  Reimplementierung.
- `get_trade_history(days=30).data = {"transactions":[…]}` (`ig_adapter.py:555`): **kein
  `deal_id`**, `size` **vorzeichenbehaftet** (SELL negativ) — der P7-Resolver matcht
  heuristisch (Betrag + Level + Recency); v. a. **intraday erst nach Settlement gebucht**
  → der lag-freie Pfad ist der Close-Confirm (P7 13c). Das ist bereits P7-gelöst; P8 ruft
  nur `reconcile_open_trades` auf.

**(G) Composition Root — EINEN Broker für die warme Session** (`phase7_reward/scripts/
wiring.py:149` als Vorlage; `phase4_research/scripts/wiring.py:50`):
- P7-`build_executor` ist die Vorlage (ein geteilter Broker für Executor + `reward_sink`,
  `research_runner=_no_research`, tz-aware `now_fn`). P4-`build_research()` baut sich
  **einen eigenen** `get_broker("ig_demo")` → würde die warme IG-Session (Decision 1)
  brechen. ⇒ P8-`wiring.py` konstruiert `Research` **direkt aus dem `research`-Paket**
  (geteilter Broker/db/state), genau wie P7 den `Executor` direkt aus `execution` baut
  (umgeht zugleich die `scripts.wiring`-Namenskollision P4/P5/P6/P7/P8). `Research.run()
  -> list[Candidate]` (`research/research.py`).

**Bestätigt as-assumed (kein ⚠):**
- Momentum-VETO sourcet aus `broker.get_ohlcv` (IG-Echtzeit), **nie** P3-`get_momentum()`
  (`execution/vetos.py` / P5-CLAUDE) — kein Fix nötig.
- `token_meter.record(usage, model, config, path)` (`research/token_meter.py:120`) hängt
  8-Feld-Records (`ts`, `input_tokens`, `output_tokens`, `est_cost_eur`, …) an
  `data/state/llm_usage.json`. **Kein Reader** → `budget.py` summiert die heutigen
  Records selbst (Filter `ts`-Datum in Europe/Berlin).
- `external_data.market_hours.is_market_open(now=None) -> bool`
  (`external_data/market_hours.py:24`): Mo–Fr 09:00–17:30 Europe/Berlin, DST-aware, **kein
  Feiertagskalender** (Feiertage fallen in Broker-/VETO-fail-closed). ⟳ **2026-06-28
  (Modul 3, Code = Wahrheit):** das frühere „WINDOW nutzt P5 `trading_window_start/end`
  (09:30–11:19)" war stale — die echte P5-`ExecutionConfig` ist `09:00`/`17:30`
  (`execution/config.py:99-100`), bereits in Modul 1 übernommen. `clock.classify` nutzt
  daher `SchedulerConfig.window_open/close` (test-überschreibbar); `is_market_open` wird
  nur als **laufzeit-Markt-offen-Prädikat** via `Clock.market_is_open` reused (lazy Import,
  damit der heiße Klassifikations-Pfad stdlib-only bleibt).
- `broker_wrapper.credentials.get_credential(name)` (`credentials.py:56`,
  `SERVICE_NAME="tradingbot"`, wirft `CredentialNotFoundError`) für den Keyring-Preflight.

> 🔁 **Phase-10 (V3) additive edit (2026-07-19, Nikinger-beauftragt, code = source of truth):**
> `scheduler/run.py` gained `--enable-paper-debate` (mirrors `--enable-ig-bars` exactly:
> `store_true`, threads into `SchedulerConfig.enable_paper_debate`, default OFF unverändert) —
> the CLI arm for the already-built Council-Paper-Call (Phase 10 §10.3; wiring reads the config
> field since 2026-07-17). +1 test (`test_run.py`, **P8 221 → 222**). No other behaviour change.

> 🔁 **Phase-10 (V3) bugfix (2026-07-25, found during the first `--enable-paper-debate` data-week
> review, code = source of truth):** two silent 100%-failure-rate bugs in `scripts/wiring.py`,
> both live since Block B (2026-07-17), both root-caused against the week's logs
> (`phase10_v3/DATA_WEEK_REVIEW_2026-07-25.md` has the full forensic trail):
> - **`_build_paper_tracker`'s `bar_fetch`** called `broker.get_ohlcv(epic, "MINUTE_1", …)` —
>   `"MINUTE_1"` is not a valid IG resolution (`ig_adapter.VALID_RESOLUTIONS` has `"MINUTE"`, not
>   `"MINUTE_1"`). Every tick since the first paper trade went due (2026-07-20) raised and was
>   swallowed by the tracker's own best-effort guard (`logger.critical`, never crashes) — **422
>   consecutive failures over 5 days, 0 of 15 paper trades ever resolved.** Fixed: `"MINUTE"`
>   (two sites: docstring + the actual call). Confirmed the only occurrence repo-wide (grep). The
>   15 already-open paper trades from that week are **not** retroactively recoverable — a future
>   tick only fetches recent bars, not history back to their `created_utc` — the fix works
>   forward only.
> - **`_AbstainLLMAdapter._SCHEMA`** (the Haiku lesson-extraction call for `reflect_abstain`)
>   was missing `"additionalProperties": False` — Anthropic rejects Structured Outputs on an
>   `object`-type schema without it (HTTP 400, confirmed verbatim in this week's logs), so every
>   call fell back to a plain (non-JSON-constrained) completion; the prompt itself never asks for
>   JSON, so the German-prose fallback response failed `json.loads` at char 0 every time — **0
>   lessons extracted since this reflect path went live (2026-07-15), confirmed dead for its
>   entire lifetime, not just this week.** Fixed: added `"additionalProperties": False` (matches
>   the proven-working `phase7_reward/reward/brain.py` schema pattern) — no prompt change needed,
>   Structured Outputs constrains the output regardless of what the prompt literally says.
> - **Both fixes are additive, one-value corrections in already-V3-touched code**, applied
>   weekend/bot-stopped per the root `CLAUDE.md` "small necessary cleanup, note back to the
>   Nikinger" allowance — no gate/VETO/order-path touched. `scripts/wiring.py` has **no** dedicated
>   test file (documented "operator-run, not pytest-collected" convention, same as the
>   Council-Paper-Call session) — verified via `py_compile` (clean) + full regression (**P8 222 ·
>   P10 125, both unchanged** — the fixes touch only inline string/dict literals, no tested
>   module). A third finding from the same review — two `INSUFFICIENT_FUNDS` broker rejects this
>   week (refutes the earlier unconfirmed AEX-stop-distance hypothesis) — is **not** a code bug
>   and needs an operator `get_account`/`get_open_positions` check; see the review doc.

> ✅ **Phase-10 (V3) FINDING B1 — FIXED (2026-07-31, weekend bugfix session, bot stopped;
> full evidence: `phase10_v3/DATA_WEEK_REVIEW_2026-07-31.md` §4 B1):** `scripts/wiring.py:616`
> built `ExecutionConfig.point_values` from the **static** 4-epic `research.EXTENDED_UNIVERSE`,
> while research trades the **DB universe** (Phase 9 / V2, 8 active epics). Every epic outside
> those 4 silently fell back to `ExecutionConfig.point_value_for()`'s `1.0` default — for
> `IX.D.AEX.IFM.IP` the DB's own live-resolved value (`point_value_source='ig_fields'`) is
> **40.0** ("Niederlande 25 Kassa (40€)"). Result: **40× oversizing** — the 2026-07-30 order was
> sized 26.8 (intended risk 804 €, real risk at the 30-pt stop **32.160 € = 120 % of the
> account**, notional 1.18 M€); IG rejected it with `INSUFFICIENT_FUNDS`, as it did **all three**
> AEX orders ever placed (07-15, 07-20, 07-30). This also retroactively explains the 2026-07-15
> reject filed as "unrecoverably lost" in `phase5_execution/CLAUDE.md` — that note's AEX
> hypothesis pointed at the right instrument but the wrong constant (not stop distance,
> `point_value`).
> **Fixed, both parts** — the symptom fix alone would have left the next V2-promoted epic
> silently at 1.0: (a) `point_values` now sourced from `_build_universe_from_db()` (already
> existed **in this same file**, `wiring.py:105-129`, fail-soft fallback to `EXTENDED_UNIVERSE`
> included) instead of `EXTENDED_UNIVERSE`; and (b) `sizing.compute_size` (Phase-5 file, see
> `phase5_execution/CLAUDE.md`) now fails closed (`(0.0, "point_value_unmapped")`) for an epic
> absent from a **populated** `point_values` map, rather than silently sizing at 1.0 —
> `point_value_for()` itself is unchanged (its 1.0 default now only fires on an **empty** map,
> i.e. the feature genuinely unwired). No dedicated test file for `wiring.py` (documented
> "operator-run, not pytest-collected" convention) — verified via `py_compile` + unchanged
> P8 count (**222**, unaffected — the edit touches only an inline dict comprehension).

> 🟡 **Cross-phase bugfix (2026-08-26, Phase-14 EOD-Audit): `scripts/wiring.py:555`
> `window_ok` NameError on `record_event`.** Der Closure `window_ok` (in
> `_build_paper_tracker`, `wiring.py:508`) ruft `record_event(...)` als freie Funktion,
> aber das `from scheduler.observability import record_event` (wiring.py:164) lebt
> **innerhalb** der Funktion `_build_data_foundation` (wiring.py:143) — und ist damit
> nicht im Closure-Scope von `window_ok` (dessen enclosing function ist
> `_build_paper_tracker`, nicht `_build_data_foundation`). Beim ersten
> `not verdict.covered`-Aufruf ⇒ `NameError('record_event')` ⇒ caught by
> `paper.py:684-687` mit `logger.critical('PaperTradeTracker resolve failed for %s: %s', …)`,
> deshalb 88 CRITICAL-Logs heute (Erstauftreten 2026-08-25 14:05, nach Phase-10-Session-
> 10's `--enable-divergence-sampler`-Aktivierung) — ~26 h unentdeckt, **null
> Trading-Impact** (nur Paper-Tracker-Pfad, kein offener Trade heute, Loss-Breaker
> innerhalb Caps). **Fix:** Lazy-Import in `window_ok` analog zur dort bereits existenten
> `from data_foundation.coverage import assess_window`-Zeile. Cross-Phase-Edit mit
> expliziter Nikinger-Freigabe 2026-08-26 16:50 CEST (Phase-14-Freigabe-Liste
> `scripts/wiring.py` ist nicht enthalten — Phase 14 deckt Phase 8 nicht ab). Voll-
> forensic: [`../phase14_discovery/SESSIONS_ARCHIVE.md`](../phase14_discovery/SESSIONS_ARCHIVE.md),
> Session 12/13. Same convention wie 2026-07-25 (`scripts/wiring.py` hat keine
> pytest-Datei — verifiziert via `py_compile` + Integration-Smoke + full regression
> **P8 248 unverändert**, keine getesteten Module angefasst).

> 🔁 **Phase-17 (Prüfstand) B-5 edit (2026-10-19, Exec-Session #5 — additiv, code = source of truth):**
> `scheduler/runner.py` hat den **WINDOW-Zweig um die Monitor-Re-Adoption** erweitert
> (Phase-17-Block-B Sweep, D5, T8). **Additiv**, Phase-8 bleibt für Bestands-Wire-ups
> bit-identisch:
> - `_ExecutorLike` Protocol-Docstring (Z. 155–160) um „Optionally
>   ``resume_open_position() -> ExecutionResult | None`` (Phase 17 B-5) — read via
>   ``getattr``, so a fake without it keeps the runner bit-identical" ergänzt; der Protocol
>   hat jetzt **beide** Methoden-Signaturen (`run` + `resume_open_position`), aber die
>   Bestands-Fakes (`_FakeExecutor`, das echte Phase-5-`Executor`-Objekt) sind
>   unverändert — die strukturelle Bit-Identität kommt **erst durch das
>   ``getattr(self._executor, "resume_open_position", None)``-Pattern** (siehe nächster
>   Punkt).
> - WINDOW-Zweig (Z. 386–388: `elif phase is Phase.WINDOW`, `self._warm_session()`,
>   `self._maybe_reconcile(state, now)`) bekommt **direkt danach** einen 5-Zeilen-Block:
>   ```python
>   # Phase 17 B-5: a position left open by a restart is monitored first (T8).
>   resume = getattr(self._executor, "resume_open_position", None)
>   resumed = resume() if callable(resume) else None
>   if resumed is not None:
>       state = self._state_store.record_cycle(state, resumed)
>       self._clock.sleep(self._cycle_interval_s)
>       return
>   ```
>   Diese 5 Zeilen sitzen **vor** `_maybe_refresh_universe`, `_maybe_run_shadow_pairs`,
>   `auto_confirm.can_open`, `research_tick.ensure_candidates` und `executor.run()`
>   — sobald ein Re-Adopt einen reale Position zurückgibt, **überspringt** der
>   WINDOW-Zweig alle nachgelagerten Operationen (kein Research, kein Run); sonst
>   fällt er durch zum bestehenden Verhalten.
> - **+2 P8-Tests** (P8 264 → **266**, Σ-Baseline **1978** → **1985**): neue
>   `_FakeResumableExecutor`-Klasse (mit `resume_open_position()`) +
>   `test_window_without_resume_method_is_unchanged` (pinnt das `getattr(...,
>   None)`-Pattern; alle Fakes ohne die Methode bleiben unverändert grün) +
>   `test_window_runs_resumed_position_instead_of_research` (ein resumed-Ergebnis
>   → `executor.run_calls == 0`, `research_tick.calls == 0`, `trades_today == 1` mit
>   `realized_pnl_today` propagierend).
> - Kein Eingriff in `_run_phase` PRE_OPEN/POST_WINDOW/IDLE-Pfade, kein Eingriff in
>   `preflight`/`shutdown`/`request_stop`/Backoff; Scheduler-Loop-Top + Kill-Switch-,
>   Command-Datei- und Backoff-Pfad bit-identisch.
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §6 B-5 T13: Code in P5 + P8
>   freigegeben; `phase17_testbed/CLAUDE.md` Session-#5-Block). Commit `154f460`.
>   Push = Nikinger.

> 🔁 **Phase-17 (Prüfstand) B-6 edit (2026-10-19, Exec-Session #6 — additiv, code = source of truth):**
> `scripts/wiring.py` hat den **Tagesverlust-Breaker auf Worst-Case** umgestellt
> (Phase-17-Block-B Sweep, D6, T9). **Additiv**, Phase-8 bleibt für Bestands-Wire-ups
> bit-identisch (Reader-Aufruf-Seite unverändert, nur der Body ist „böser"):
> - **Neue** Top-Level-Funktion `_realized_pnl_today(conn: Any, session_date: str) -> float`,
>   einsortiert **direkt nach** dem B-2-Helper `_sampler_due` (B-Block-Helper-Section
>   bleibt zusammen). SQL: `SELECT COALESCE(SUM(CASE WHEN status='OPEN' THEN
>   -initial_risk ELSE profit_loss END), 0.0), COALESCE(SUM(status='OPEN' AND
>   initial_risk IS NULL), 0) FROM trade_outcomes WHERE session_date = ? AND
>   (profit_loss IS NOT NULL OR status='OPEN')`. Erste Spalte = die Worst-Case-
>   Tages-PnL (jeder OPEN mit `-initial_risk` gebunden, jeder CLOSED mit dem realen
>   `profit_loss`). Zweite Spalte zählt OPEN-Rows mit `initial_risk IS NULL`; ein
>   Wert `> 0` löst `raise RuntimeError("OPEN trade without initial_risk — the
>   breaker cannot bound today's loss")` aus (fail-closed Contract E — `AutoConfirm`
>   blockt + loggt critical). Filter Klausel schließt CLOSED-mit-NULL-`profit_loss`
>   (historisch-arTEFakthafte Orphans) ohne Verlust aus: sie matchen weder OPEN-
>   noch booked-CASE-Zweig.
> - Closure `realized_pnl_today(session_date)` (Z. 1066–1067 nach aktuellem Stand)
>   wird zum 2-Zeilen-Wrapper `return _realized_pnl_today(db.conn, session_date)`;
>   Docstring erweitert um „(Contract E + Phase 17 B-6 worst case)". Caller
>   `AutoConfirm(config, state_store, config.kill_path, budget, realized_pnl_today)`
>   bleibt funktional unverändert — der Übergabewert ist dieselbe `float`, nur
>   andere Quelle. Verhalten ändert sich **nur** für den OPEN-Worst-Case-Pfad
>   (= exakt T9 erwünschter Effekt) und für den OPEN-NULL-`initial_risk`-Fail-Case
>   (= exakt T9 gewünscht, pre-B-6 still missed).
> - **+3 P8-Tests** (P8 266 → **269**, Σ-Baseline **1985** → **1988**): neue Datei
>   `phase8_scheduler/tests/test_wiring_breaker.py` mit `:memory:`-DB +
>   `run_migrations()` pro Test (sqlite3 in-memory, eine Connection über das
>   Test-Lifetime — kein `tmp_path` nötig). `test_booked_pnl_only_when_no_open_rows`
>   pinnt den **Booking-Pfad bit-identisch zu pre-B-6** für den Fall ohne OPEN
>   (= wichtigste Regression, sonst hätte die Änderung den täglichen Buchungs-Trade
>   verfälscht). `test_open_row_counts_as_minus_initial_risk` zeigt genau den
>   T9-Misser, den pre-B-6 ein OPEN ohne bound risk verdeckt hätte. `test_open_row_without_initial_risk_raises`
>   exakt das Gegenteil — der ungebundene OPEN fail-closed vor dem SUM. Helper
>   `_seed_closed_trade` / `_seed_open_trade` decken das minimale Schema ab
>   (`currency='EUR'` NOT NULL, `status` per Insert-Default oder explizitem UPDATE).
> - **Drift-Konsolidierung (Anker):** Plan §6 B-6 spricht von Closure Z. 1009–1016,
>   der heute Z. 1066–1067 ist — ~$+57$ Zeilen, weil zwischen Plan-Snapshot
>   2026-10-17 und Session #6 B-3/B-5-Commits in P15/P8 zwischen Plan-Anker und
>   Closure gewachsen sind. **Kleiner Drift**, semantisch unverändert (grep +
>   visuell verifiziert in der Session). Folge-Sessions die den Plan-Anker nutzen,
>   müssen ihn re-verifizieren (gleiche Konvention wie B-7 Z. 758–760 heute).
> - Kein Eingriff in `AutoConfirm`-Konstruktion, in TokenBudget, Reconcile,
>   Research-Tick, Kill-Switch, Backoff, Preflight, Shutdown — alle Pfade
>   bit-identisch.
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §6 B-6 T13: Code in P8
>   ✓, keine Cross-Phase-Edits nötig — alle Module im selben P8-Baum;
>   `phase17_testbed/CLAUDE.md` Session-#6-Block). Commit `a0b2fb5`.
>   Push = Nikinger.

> 🔁 **Phase-17 (Prüfstand) B-7 edit (2026-11-03, Exec-Session #8 — additiv, code = source of truth):**
> `scripts/wiring.py` hat die **Abstain-Naht** geschlossen (Phase-17-Block-B Sweep, D7). **Additiv**,
> Phase-8 bleibt für Bestands-Wire-ups bit-identisch (nur ein Rückgabewert + die Wrapper-Reihenfolge):
> - **`_observed_abstain_sink` (`scripts/wiring.py`, Z. 830 ff.) reicht den `record_id` des inneren
>   Sinks durch.** Vorher war der Wrapper `-> None` und ließ `inner.on_no_trade(cycle_outcome)` auf
>   dem Boden liegen. Der Phase-5-Executor liest genau diesen Rückgabewert als `record_id` und
>   verlinkt ihn mit `decision_context.abstain_record_id` (`execution/executor.py:201`) — die
>   Verlinkung war auf **3 669 von 3 669** NO_TRADE-Zeilen NULL (gemessen 2026-10-17, Plan §3 D7).
>   Neu: `def on_no_trade(self, cycle_outcome: Any) -> Any:` → `record_id = inner.on_no_trade(...)` →
>   `return record_id` **nach** dem `try/except` (ein Observability-Fehler darf den Wert nicht
>   wieder verschlucken). Der Docstring-Satz „locked `AbstainSink.on_no_trade(cycle_outcome) -> None`
>   contract" war nach dem Fix falsch und wurde ersetzt.
> - **Reihenfolge im Composition Root (`build_scheduler`, Z. 1094 ff.) umgedreht:**
>   vorher `_observed_abstain_sink(_enrich_abstain_detail(sink, research), path)` → jetzt
>   `_enrich_abstain_detail(_observed_abstain_sink(sink, path), research)`. Vorher klassifizierte das
>   `abstain_recorded`-Event den **un**-angereicherten Zyklus (nur die Persistierung sah die
>   Anreicherung mit `research.last_no_pick_reasoning`); jetzt liegt die Anreicherung **vor** der
>   Klassifikation — dieselbe Reihenfolge, die ab **C-5** das `llm_unavailable`-Flag rechtzeitig in
>   die Klassifikation bringt.
> - **+2 P8-Tests** (P8 269 → **271**, Σ 2000 → **2004**): neue Datei
>   `phase8_scheduler/tests/test_wiring_abstain_seam.py` mit `test_observed_sink_returns_inner_record_id`
>   und `test_enriched_outer_wrapper_feeds_observed_classification` (Classifier-Spy — pinnt die
>   **Reihenfolge**, nicht nur den Rückgabewert: mit der Alt-Reihenfolge sieht der Classifier den
>   generischen Gate-2-String statt des Research-Textes). Negativ-Beweis: beide Tests mit dem
>   pre-B-7-`wiring.py` rot.
> - Kein Eingriff in `Executor`, `AbstainLessonSink`, `AbstainStore`, `classify_abstain`, Budget oder
>   Kill-Switch — nur die Wiring-Reihenfolge und ein Rückgabewert.
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §6 B-7 T13: Code in P8 ✓).
>   `phase17_testbed/CLAUDE.md` Session-#8-Block. Commit `5d02e7c`.
>   Push = Nikinger.

> 🔁 **Phase-17 (Prüfstand) Block C edit (2026-11-03, Exec-Session #9 — additiv, code = source of truth):**
> Der LLM-Anbieter ist jetzt **austauschbar** — ein Config-Wert statt sieben Code-Stellen.
> **Additiv**, Phase-8 bleibt für Bestands-Wire-ups bit-identisch (Default-Profil
> `anthropic` ⇒ dieselben Clients wie vor C-4):
> - **NEU `scheduler/llm_profiles.py`** (C-1, stdlib-only, importiert nichts cross-phase):
>   `ProviderSpec` (kind · base_url · Keyring-Namespace + **drei Request-Quirks**:
>   `max_tokens_field` · `send_temperature` · `extra_body` — provider-, **nie**
>   modellbezogen, weil Phase 6 `client.model` je Debatten-Rolle überschreibt),
>   **neun** `PROVIDERS` als reine Daten (anthropic · zai · minimax · openai · deepseek ·
>   qwen · kimi · openrouter · opencode_zen), `RoleSpec`, `LLM_PROFILES`
>   (`anthropic` · `research_glm` · `all_glm` — **seit M-1: `research_m3` · `all_m3`**),
>   `role_spec()` (KeyError-frei),
>   `check_provider()` (https · **kein „coding" im Host** — der Bot darf nie auf einen
>   Coding-Plan-Endpoint zeigen · Keyring-Namespace · Quirks-Feld),
>   `client_kwargs()` (**eine** ProviderSpec→Client-Abbildung, benutzt von `_build_llm`
>   **und** vom Operator-Smoke) und `check_llm_profile()` (vier Fehlerklassen).
> - **NEU `_build_llm(role, llm_profile, …)`** (C-4): die **einzige** Stelle, die einen
>   LLM-Client baut. Anthropic-Provider → `LLMClient` (Key aus `research.credentials`),
>   sonst → `OpenAICompatLLMClient` mit `**client_kwargs(provider)`. Die sieben früheren
>   Inline-`LLMClient(...)`-Aufrufe sind ersetzt — AK: `rg "\bLLMClient\(" wiring.py`
>   und `rg "OpenAICompatLLMClient\("` → je **genau 1** Treffer (beide in `_build_llm`).
> - **NEU `_debate_config(llm_profile)`** (C-4): Phase 6 überschreibt `client.model`
>   **je Rolle** aus der `DebateConfig` — ein Profil, das die Debatte umzieht, muss
>   Bull/Bear/Judge **umbenennen**, sonst ruft die Debatte Anthropic-Modelle auf dem
>   fremden Provider.
> - **NEU `_check_llm_profile(config)`** (C-4): läuft in `build_scheduler` **vor** jedem
>   Bau — unbekanntes Profil, claude-ID auf fremdem Provider, Modell ohne Preiszeile,
>   Modell ohne Budget-Ausnahme ⇒ `ValueError` beim Start statt im ersten LLM-Call des
>   Handelstags.
> - **Preflight Punkt 4** (C-4): jeder Nicht-Anthropic-Provider des aktiven Profils
>   braucht seinen Key im OS-Keyring — sonst startet der Daemon fröhlich und scheitert
>   um 09:00. Die Fehlermeldung nennt den exakten Seed-Befehl.
> - **Start-Zeile** (C-4): `starting scheduler daemon (…, llm_profile=…)` — der Report
>   (E-1) liest das Profil daraus.
> - **`SchedulerConfig`** (C-2): `llm_profile: str = "anthropic"` +
>   `budget_exempt_models: tuple[str, ...] = ("glm-5.3",)` (**seit M-1: `("MiniMax-M3",)`**).
>   Code-Defaults, keine Flags (die systemd-Unit übergibt keine → nur ein Code-Default ist restart-fest).
> - **`research_tick`** (C-5): `REASON_LLM_UNAVAILABLE` + Fehler-Streak — drei
>   aufeinanderfolgende LLM-Fehler loggen **genau einmal** `critical`; ein Pick
>   setzt den Streak zurück. D9: ein LLM-Ausfall ist damit von einem Modell-Abstain
>   unterscheidbar.
> - **`_enrich_abstain_detail`** (C-5): setzt das `llm_unavailable`-Flag **vor** der
>   Klassifikation — die Reihenfolge, die B-7 geschaffen hat.
> - **Tests P8 271 → 294** (+23): `test_llm_profiles.py` (11) · `test_config.py` (+1) ·
>   `test_llm_profiles.py::test_check_accepts_shipped_profiles` (+1) ·
>   `test_wiring_llm_routing.py` (7) · `test_research_tick.py` (+3).
> - **Noch nicht aktiv:** `llm_profile` steht auf `"anthropic"` — der Bot spricht noch
>   **nicht** mit MiniMax/GLM. Der Flip (C-7-Smoke → C-8) ist Operator-Arbeit.
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §6 C-1…C-6, T13: Code in P8 ✓).

> 🔁 **Phase-17 (Prüfstand) M-1 edit (2026-11-03, Exec-Session #10 — **additiv**, code = source of truth):**
> Der Bot-LLM-Anbieter ist **MiniMax** (Abo/M Plan) statt z.ai/GLM — der **Planwechsel**
> des Nikinger vom 2026-11-03. **Rein daten** (8 Dateien, 1 Commit `4d57d99`); das
> Default-Profil bleibt `"anthropic"`, Phase 8 läuft für Bestands-Wire-ups also
> **bit-identical**:
> - `PROVIDERS["minimax"]` bekommt den dokumentierten Quirk
>   `max_tokens_field="max_completion_tokens"` (MiniMax-Doku 2026-11-03: das Feld für
>   neue Integrationen; `max_tokens` = Legacy). `temperature`/`top_p` werden **ignoriert**,
>   nicht abgelehnt ⇒ `send_temperature` bleibt `True`. `base_url`
>   (`https://api.minimax.io/v1`) und Keyring-Namespace (`trading-bot-minimax-bot`) waren
>   seit C-1 bereits korrekt.
> - `_GLM` → `_M3 = RoleSpec(provider="minimax", model="MiniMax-M3", max_tokens=8192,
>   timeout_s=90.0)`. **8192 statt 4096**, weil MiniMax-M3 default **denkt** und die
>   Reasoning-Tokens gegen das Limit zählen (zu kleines Limit ⇒ `finish_reason=length`
>   + **leerer** `content` — Plan §15.6 Fehlgriffe).
> - Profile `research_m3` / `all_m3` (Plan-§6-Namen); `PROVIDERS["zai"]` bleibt als
>   **Reserve-Daten-Eintrag** (kein Profil).
> - `SchedulerConfig.budget_exempt_models = ("MiniMax-M3",)`; Preiszeile
>   `"MiniMax-M3": (0.0, 0.0)` in P4 (Abo ⇒ Grenzkosten 0; die Pay-per-use-Preise
>   $0.30/$1.20 pro Mtok stehen als Kommentar daneben).
> - **Tests P8 294 → 295** (+1: Quirks-Pin am MiniMax-Eintrag), Profile/Modell/
>   Base-URL/Token-Limit in P8 + P4 umgestellt. Σ 2041 → **2042** (16/16 grün).
> - **Frist 2026-11-15:** danach muss jedes Profil, das `minimax` nutzt,
>   zurückgeflippt werden (sicherer Default `anthropic`).
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §16, T13: Code in P8 + P4 ✓).
>   `phase17_testbed/CLAUDE.md` Session-#10-Block. Push = Nikinger.

> 🔁 **Phase-17 (Prüfstand) D-1 edit (2026-11-04, Exec-Session #13 — additiv, code = source of truth):**
> Die **Token-Budget-Ausnahme** ist jetzt im Code (T7): Calls der Modelle in
> `SchedulerConfig.budget_exempt_models` (MiniMax-M3, Abo/M Plan) zählen **nicht** gegen
> `daily_token_budget`. **Additiv**, Phase 8 bleibt für Bestands-Wire-ups bit-identisch
> (Anthropic-Records zählen unverändert, das Cap bleibt 300 k):
> - **`scheduler/budget.py` (`TokenBudget.consumed_today()`)**: ein `continue` vor der
>   Tages-Summe, wenn `rec.get("model") in self._config.budget_exempt_models` —
>   „Abo-Kontingent — measured, not capped". Der Docstring nennt die Ausnahme. **Nicht**
>   geändert: `_TOKEN_FIELDS` (bleibt modellblind), die fail-open-Semantik, `is_exhausted()`,
>   `daily_token_budget`.
> - **`webui/api.py` (`/api/token_usage`)**: die Exempt-Records landen in einem **eigenen**
>   Feld `exempt_tokens` (Return), die übrigen in `consumed_tokens` (⇒ `percent` bleibt die
>   Cap-Auslastung der bezahlten Modelle). **Kosten- und Call-Summen zählen weiter alle
>   Records** — die Ausnahme ist ein Cap, kein Blindfleck. `app.js` bleibt unverändert (das
>   Feld steht für `curl` und den Report bereit).
> - **Dritter Zählort ist NICHT dabei:** `phase16_activation/scripts/autonomy_report.py`
>   (`llm_usage_per_day()`) kennt die Ausnahme erst ab **E-1 (Block E)** — bis dahin weicht
>   die Report-Zahl von der Budget-Zahl ab (dokumentiert im Shakedown-Vermerk, Plan §17 D-1c).
> - **Tests P8 296 → 299** (+3): `test_budget.py::test_budget_ignores_exempt_model_records` ·
>   `test_budget.py::test_budget_counts_non_exempt_records` ·
>   `test_webui.py::test_webui_token_usage_separates_exempt_tokens`. Negativ-Beweis: mit dem
>   pre-D-1-Code sind der Budget- und der WebUI-Test **rot** (der dritte ist ein
>   Regressions-Pin und per Definition auch vorher grün). Σ 2043 → **2046** (16/16 grün).
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §17 D-1, T13: Code in P8 ✓).
>   `phase17_testbed/CLAUDE.md` Session-#13-Block. Push = Nikinger.

> 🔁 **Phase-17 (Prüfstand) C-8 Flip 1 edit (2026-11-03, Exec-Session #11 — additiv, code = source of truth):**
> Der **Bot-Flip 1** ist ausgeführt: `SchedulerConfig.llm_profile` steht jetzt auf
> **`"research_m3"`** (vorher `"anthropic"`). Nach dem C-7-Familien-Smoke (Operator:
> beide MiniMax-Modelle **PASS**, `MiniMax-M3` 751→164 Tokens, `finish_reason=stop`,
> 3.62 s) ist der Provider **beweisen**:
> - **Nur die Research-Rolle** wechselt auf **MiniMax-M3** (Abo/M Plan, `max_tokens=8192`,
>   `max_completion_tokens`, Denk-Modus an). Debatte, Lesson, Instinct, Reflect und
>   Paper-Debatte bleiben **Anthropic** (T5: eine Variable, eine Rolle — sonst wären
>   spätere Modellvergleiche unlesbar).
> - **Rollback = eine Zeile** (`"research_m3"` → `"anthropic"`).
> - **Inert bis E-3:** der Scheduler steht im HOLD (`disabled` + `data/state/SCHEDULER_HELD`)
>   ⇒ der Flip wirkt erst mit dem Deploy in E-3.
> - **Tests P8 295 → 296** (+1: der Default-Pin — nur `research` → `minimax`/`MiniMax-M3`,
>   alle anderen Rollen → `anthropic`); der Bestandstest auf den Default umbenannt.
>   Σ 2042 → **2043** (16/16 grün).
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §16/C-8, T13: Code in P8 ✓).
>   `phase17_testbed/CLAUDE.md` Session-#11-Block. Commit `2ee73e6`. Push = Nikinger.
>   `phase17_testbed/CLAUDE.md` Session-#9-Block. Commits `698e9ea` (C-1) · `145e80e`
>   (C-2) · `4190802` (C-3) · `1a61229` (C-4) · `edeeab8` (C-5) · `6d1f69d` (C-6).
>   Push = Nikinger.

> 🔁 **Phase-17 (Prüfstand) E-2 edit (2026-11-04, Exec-Session #16 — **additiv**, code = source of truth):**
> Die **Token-Budget-Ausnahme** deckt jetzt die **ganze MiniMax-Familie** der C-7-Smoke ab.
> **Rein daten** (3 Dateien, 1 Commit), Phase 8 bleibt für Bestands-Wire-ups bit-identisch
> (Anthropic-Records zählen unverändert, das Cap bleibt 300 k):
> - **`scheduler/config.py`** (Z. 150-160): `budget_exempt_models` ist jetzt
>   `("MiniMax-M3", "MiniMax-M3.1-Flash")` — vorher `("MiniMax-M3",)`. Grund: der **Nikinger**
>   hat am 2026-11-04 entschieden, **alle MiniMax-Modelle** auszunehmen (Rückfrage in der
>   Session). Das Matching ist im Code überall **Exakt-Match** (`budget.py:187`,
>   `webui/api.py:302`, `autonomy_report.py:494/509`, `llm_profiles.py:377`); eine Prefix-Regel
>   wäre ein Cross-Phase-Edit über P16 hinaus gewesen und wurde vom Nikinger verworfen.
> - **Warum das eine Datenzeile ist und kein Umbau:** die Ausnahme wirkt an **drei** P8- und
>   **einer** P16-Stelle, aber alle vier lesen **dieselbe** Quelle (`SchedulerConfig` bzw.
>   das `--exempt-model`-CLI). Ein Modell, das in der Liste fehlt, wird vom Startup-Check
>   `check_llm_profile` **laut benannt** (Start verweigert) — kein stilles Zählen gegen das Cap.
> - **Tests P8 299 → 299** (keine neue Testzahl, **zwei** Pins verschärft):
>   `test_budget.py::test_budget_ignores_exempt_model_records` prüft jetzt **beide** IDs
>   (der Flash-Record zählt nicht gegen das Cap) · `test_config.py::
>   test_llm_profile_default_is_research_m3_with_the_minimax_model_exempt` pinnt das Tupel.
>   **Negativ-Beweis:** mit dem Pre-Edit-`config.py` sind **beide** Tests rot.
> - **Bekannte Lücke (kein Blocker):** `MiniMax-M3.1-Flash` hat **noch keine Preiszeile** in P4
>   (`research/models.py`) ⇒ ein Modellwechsel M3 → Flash (Entscheidung in E-5) bräuchte
>   zusätzlich eine Preiszeile `(0.0, 0.0)` (Abo), sonst verweigert `check_llm_profile` den
>   Start („model has no price line"). **Bis dahin bleibt M3 aktiv.**
> - Cross-Phase-Edit autorisiert: Nikinger-Entscheidung 2026-11-04 (Rückfrage in dieser
>   Session) + Phase-17-Plan T13 (Code in P8 ✓). `phase17_testbed/CLAUDE.md` Session-#16-Block.


> 🔁 **Phase-17 (Prüfstand) F-2 + F-3 edit (2026-11-12, Exec-Session #21 — **additiv**, code = source of truth):**
> Der Bot-LLM-Anbieter ist jetzt für **alle** Rollen MiniMax-M3, und jeder LLM-Call wird
> mit seinem Eingabeprompt mitgeschrieben. **Rein daten + ein Wrapper**, Phase 8 bleibt für
> Bestands-Wire-ups bit-identisch (der Default-Flip ist eine Zeile, der Wrapper ist fail-soft):
> - **F-2 — Eingabe-Rekorder** (`scripts/wiring.py`, direkt nach `_build_llm`): die neue
>   Funktion `_record_llm_io(client, path, role)` wickelt `client.ask_candidate` **auf der
>   Instanz** und gibt **denselben** Client zurück — bewusst **keine Proxy-Klasse**: Phase 6
>   setzt `client.model` / `client.temperature` **je Rolle** auf genau diesem Objekt
>   (`phase6_debate/debate/llm_caching.py:90`), ein Proxy würde das Rollen-Renaming brechen;
>   beide Client-Klassen haben kein `__slots__` (geprüft). Je Call eine JSONL-Zeile nach
>   `data/state/llm_io.jsonl`: `ts` · `role` · `model`/`temperature` **zum Aufrufzeitpunkt** ·
>   `system` · `user` · `json_schema` · `answer` **oder** `error` (repr) · `usage`
>   (`client.last_usage`) · `finish_reason`. **Fail-soft:** der Original-Call läuft unverändert,
>   seine Exception wird unverändert weitergereicht, ein Schreibfehler des Rekorders bricht den
>   Call nie und loggt **genau einmal je Prozess** `critical` (sichtbar, aber kein K5-Rauschen).
>   Angewendet auf den **Debatten-Client** (`:553-562`) und den **Research-Client** (`:519`);
>   Lesson/Instinct/Reflect/Paper-Debatte: nicht (kein Bedarf benannt). Kein zusätzlicher
>   LLM-Call, kein Eingriff in Gates/VETOs/Order-Pfad. Wachstum ≈ 1–2 MB je Handelstag, keine
>   Rotation — `data/state/llm_io.jsonl` steht deshalb in der `.gitignore` (die listet
>   `data/state/*` Datei für Datei). **+3 P8-Tests** (299 → **302**, neue Datei
>   `tests/test_wiring_llm_recorder.py`): eine Zeile je Call mit dem Modell zum
>   Aufrufzeitpunkt · Fehlerfall schreibt `error` und reicht die Exception **unverändert**
>   durch · Schreibfehler bricht den Call nicht und loggt einmal `critical`.
> - **F-3 — Flip 2** (`scheduler/config.py:149`): `llm_profile` = `"research_m3"` → **`"all_m3"`**
>   (eine Zeile, Kommentar nachgezogen; Rollback = eine Zeile). Grund: der Shakedown S1
>   (Mo 2026-11-09 / Di 2026-11-10) **FAIL an K6** — unter Flip 1 lief die Debatte weiter auf
>   Anthropic (3 Calls ≈ 4 490 Tokens), an einem vollen Tag 302 186 Tokens gegen ein Cap von
>   300 000, erschöpft um 17:19:13. Unter `all_m3` zählt **kein** aktives Modell mehr gegen das
>   Cap (T7, Abo/M Plan) ⇒ K6 kann nicht mehr reißen; das LLM-Gesundheitssignal wandert in
>   **K12** (Phase-17 Plan §26 F-1, P16). Die Debatten-Rollen benennt `_debate_config`
>   (`wiring.py:402`) um, die übrigen Rollen folgen dem Profil über `_build_llm`.
>   **Pins verschärft** (keine neue Testzahl): `tests/test_config.py` — Default-Pin jetzt
>   `"all_m3"` und **alle** 6 Rollen → `minimax`/`MiniMax-M3`. In
>   `tests/test_wiring_llm_routing.py` gibt es **keine** Default-Annahme (dort wird das Profil
>   überall explizit übergeben) — nichts zu ändern. `check_llm_profile("all_m3")` offline grün.
> - **Bekanntes Risiko (Plan §26 F-26b, bewusst NICHT vorab geändert — „erst messen"):** die
>   Debatten-Caps sind für Haiku/Sonnet kalibriert. Unter `all_m3` gilt
>   `max_tokens_agent/judge = 8192` (M3 denkt), während `max_cumulative_output_tokens = 12 000`
>   und `wall_clock_timeout_s = 120 s` je Debatte **unverändert** bleiben. Reißt einer,
>   loggt die Debatte fail-closed (`DebateBudgetExceeded`) auf **WARNING** — für K5 unsichtbar,
>   für K12 ein Ausfall. Messung: Generalprobe Fr 2026-11-13; ein Fix wäre ein
>   `dataclasses.replace` in `_debate_config` (P8) — Nikinger-Entscheidung.
> - **Betrieb:** Der Bot wurde am 2026-11-12 18:47:48 mit `llm_profile=all_m3` neu gestartet
>   (Hold vorher gelöst; Start-Sequenz 4:31 min, 8/8 Symbole, Lightstreamer CONOK, `NRestarts=0`,
>   0 offene Positionen). Am 2026-11-12 16:01 lief noch der alte Anthropic-Pfad (1 Trade).
> - Cross-Phase-Edits im Phase-17-Plan autorisiert (Plan §26 F-2/F-3, T13: Code in P8 ✓).
>   Commits `7f8bd83` (F-2) · `54a45d9` (F-3) · `ec9335a` (`.gitignore`).
>   `phase17_testbed/CLAUDE.md` Session-#21-Block. Σ 2061 → **2069** (16/16 grün).

> 🔁 **Phase-17 (Prüfstand) G1 + G2 + G2b edit (2026-11-14, Review-Session #22 — Generalprobe-Fixes, code = source of truth):**
> Die Generalprobe Fr 2026-11-13 (`all_m3`, unregistriert) fand zwei Kalibrierungen, die für
> Haiku/Sonnet gesetzt waren; beide Fixes sind Nikinger-Entscheidungen vom 2026-11-14 (Plan §26.2):
> - **G1 — Instinct-Rolle** (`scheduler/llm_profiles.py`): neues `_M3_INSTINCT = RoleSpec(minimax,
>   MiniMax-M3, max_tokens=32_768, timeout_s=480.0)`, `all_m3["instinct"]` zeigt darauf; alle anderen
>   Rollen bleiben `_M3` (8 192 / 90 s). Grund: 4 von 5 Instinct-Calls endeten mit
>   `finish_reason=length` bei 8 192 (der eine Erfolg brauchte 8 026; Haiku beantwortet dieselbe
>   Eingabe mit 360–524 Tokens — der Rest ist M3-Denken) ⇒ `extractor returned ok=False` ⇒ K10 FAIL an
>   jedem CLOSE-Tag. Der Call läuft synchron im Close-Pfad (`phase7_reward/reward/recorder.py:461`):
>   ein langsamer Call verzögert nur den nächsten Zyklus. `anthropic`/`research_m3` unverändert.
> - **G2 + G2b — Debatten-Caps** (`scripts/wiring.py` `_debate_config`): `wall_clock_timeout_s=240.0`
>   (`e963fb9`) **und** `max_cumulative_output_tokens=24_000` (`26443fb`) für jedes Profil, das die
>   Debatte verlagert (heute nur `all_m3`); Input-/Call-Caps bleiben Phase-6-Defaults
>   (`phase6_debate/debate/models.py:139-144`). Grund: 2 von 24 M3-Debatten rissen die 120 s (Median
>   ≈ 45 s, p90 ≈ 110 s; Anthropic 15–25 s); die längste Debatte schrieb 10 096 Output-Tokens in 111 s ⇒
>   mit doppelter Wanduhr wäre das 12 000-Output-Cap das nächste bindende gewesen.
> - **+2 P8-Tests** (302 → **304**, `tests/test_wiring_llm_routing.py`):
>   `test_debate_config_all_m3_raises_the_wall_clock_and_output_caps` ·
>   `test_build_llm_all_m3_instinct_gets_room_to_think` (über `_build_llm` mit den echten
>   Call-Site-Werten); der Anthropic-Pin prüft zusätzlich Wanduhr und Output-Cap (unverändert 120 s / 12 000). Negativ-Beweis:
>   mit dem Pre-Fix-Code genau die 2 neuen Tests rot. Startup-Check (`_check_llm_profile`) offline grün.
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §26.2, T13: Code in P8 ✓).
>   `phase17_testbed/CLAUDE.md` Abschnitt „Block F — Review + Generalprobe" + Session-#22-Block.

> 🔁 **Phase-17 (Prüfstand) G-1 edit (2026-11-17, Exec-Session #23 — Preflight-Netz-Retry, code = source of truth):**
>   `scheduler/runner.py::preflight()` ruft den Broker-Connect jetzt **in einer Retry-Schleife** auf:
>   nur der Envelope-Code **`NETWORK_ERROR`** (Transport-Fehler: DNS/Timeout/refused) wird wiederholt —
>   `preflight_net_retry_interval_s` (30 s) × `preflight_net_retry_attempts` (150) aus
>   `SchedulerConfig` (`scheduler/config.py`, neben `backoff_*`; **keine** CLI-Flags). Die Wartezeit
>   läuft über den **injizierten** `self._clock.sleep` (in Tests deterministisch), der Zähler ist ein
>   **Versuchszähler** (keine Uhr-Abfrage). **Vor jedem Wiederholungs-Versuch** prüft der Runner
>   `self._stop_requested` (SIGTERM/SIGINT) und `killswitch.is_set(self._kill_path)` ⇒
>   `PreflightError("… stop requested/kill switch during preflight network retry")` — die Prüfung sitzt
>   bewusst **im Retry-Pfad**, damit ein Stop bei gesundem Broker weiterhin in die normale
>   Graceful-Shutdown der Loop führt. Die Wiederholungen loggen **`warning`** (K5 zählt CRITICALs).
>   **Fail-closed ohne Retry:** Keyring-/DB-Fehler (`preflight_fn`) und **jeder** andere Envelope-Code
>   (z. B. `AUTH_ERROR`) ⇒ sofort `PreflightError("broker connect failed: …")` wie bisher.
>   Hintergrund: Plan §27 G-B1 (2026-11-16, DNS-Störung ⇒ drei Sofort-Starts, Unit `failed`, je Start
>   eine K1-Startzeile). Modul-Docstring-Reconciliation **#10** in `runner.py` ergänzt.
> - **+4 P8-Tests** (304 → **308**, `tests/test_runner.py`): `NETWORK_ERROR` ×2 dann ok (3 connects,
>   2 × 30 s) · permanent ⇒ `PreflightError` nach `attempts+1` connects · `AUTH_ERROR` ⇒ 1 Connect,
>   kein Schlaf · Stop/Kill im Wartezeitraum ⇒ `PreflightError`, 0 Trades. Negativ-Beweis: mit dem
>   pre-G-1-Code sind 3 der 4 Tests rot.
> - **Nicht angefasst:** Loop, Gates/VETOs/Sizing, Kill-Switch-Semantik, `config_from_args`/CLI.
> - Cross-Phase-Edit im Phase-17-Plan autorisiert (Plan §27 G-1, T13: Code in P8 ✓).
>   `phase17_testbed/CLAUDE.md` Session-#23-Block + Plan §27.

---

---

## Session stopped — 2026-07-11 (Hotfix: POST_WINDOW-Sleep gecappt — Kill-Switch/SIGINT waren bis zu ~63h wirkungslos)

> **Auslöser:** kein Phase-8-Arbeitsauftrag — Nebenbefund am Anfang der Phase-10-V3-
> Weekend-Session. Der Nikinger meldete: `Strg+C` im Scheduler-Terminal + Web-UI-Kill-
> Switch zeigten nach 10 Minuten keine Wirkung, Vermutung "wartet bis zum nächsten Zyklus,
> der am Wochenende Tage dauert". Diagnose bestätigte das exakt; Fix + Kill nach
> Nikinger-Freigabe (AskUserQuestion, 2026-07-11) durchgeführt, außerhalb des
> Phase-10-Scopes aber **extrem notwendig** (Root-`CLAUDE.md` Working-Style-Regel
> "b) extremely necessary, nach Check mit dem Nikinger").

### Was (Befund)
- **Prozess:** `python -m scheduler.run --daily-loss-cap 1800 --max-trades 5` (PID
  19860), gestartet Do 2026-07-09 13:28 CEST, lief trotz zweifachem Stop-Versuch
  (Ctrl+C **und** Dashboard-Kill-Switch) unverändert weiter bis zum manuellen `kill -9`
  in dieser Session (Sa 2026-07-11 07:44 UTC).
- **Kill-Switch griff, aber zu spät:** `data/state/KILL` existierte bereits
  (`{"reason": "manual:dashboard", "ts": "2026-07-11T07:32:03Z"}`), 11 Min. vor der
  Diagnose — genau die vom Nikinger beobachteten "10 Minuten ohne Wirkung".
- **Prozesszustand:** `wchan = hrtimer_nanosleep` — echter `time.sleep()`, kein Hang/Bug
  im Sinne eines Deadlocks. `scheduler_state.json` zeigte den letzten Reconcile Fr
  2026-07-10 17:29:30 CEST (POST_WINDOW nach Handelsschluss 17:30).

### Wo (Root Cause)
- `scheduler/runner.py::_run_phase`, **POST_WINDOW**-Zweig (vor dem Fix Zeile 370):
  `self._clock.sleep(self._clock.seconds_until(Phase.PRE_OPEN, now))` — **ein einziger,
  ungecappter** `time.sleep()`-Call. Von Freitag-Handelsschluss aus berechnet
  `seconds_until(PRE_OPEN)` den nächsten **Handelstag** (Montag `pre_open_time` =
  08:50 CEST, `window_open` 09:00 minus `pre_open_lead_min` 10) → ein Sleep von **~63
  Stunden am Stück**.
- `request_stop()` (Ctrl+C/SIGTERM-Handler, :260-269) setzt nur ein **In-Memory-Flag**;
  der Loop prüft es (wie den Kill-Switch, :292/:295) **ausschließlich am Top jeder
  Iteration** — also erst, **nachdem** der laufende `clock.sleep()`-Call zurückkehrt.
  Pythons `time.sleep()` retryt einen durch ein Signal unterbrochenen Syscall automatisch
  bis zum vollen Rest (PEP 475) — der Handler feuert sofort, aber der Sleep selbst läuft
  ungestört zu Ende. Für **PRE_OPEN** (:339-341) und **IDLE** (:372) ist das harmlos, weil
  beide bereits mit `self._idle_poll_s` (Default 5 Min) gecappt sind — **nur der
  POST_WINDOW-Zweig hatte kein Cap.** Ein Freitagabend-Stop-Versuch traf damit exakt den
  einzigen ungecappten Pfad, und zwar in seiner längsten Ausprägung (Wochenende statt
  Übernacht-Lücke).
- **Kein Scope-Zufall, dass niemand das vorher sah:** der Daemon läuft seit Phase-8-
  Live-Verifikation (2026-07-03) unbeaufsichtigt durch — ein Stop mitten in POST_WINDOW
  wurde vorher nie gebraucht/versucht.

### Wie (Fix)
- `scheduler/runner.py` POST_WINDOW-Zweig auf exakt das PRE_OPEN-Muster umgestellt:
  ```python
  self._clock.sleep(
      min(self._clock.seconds_until(Phase.PRE_OPEN, now), self._idle_poll_s)
  )
  ```
  Reiner Additiv-Cap, keine neue Abstraktion (bereits im gleichen File als Muster
  vorhanden). `_run_phase`-Docstring ergänzt (Verweis auf diesen Block).
- `tests/test_runner.py::test_post_window_forces_reconcile_and_sleeps_to_next_pre_open`
  verschärft: statt der laxen `sleep.sleeps[-1] > 0` jetzt
  `sleep.sleeps[-1] == cfg.idle_poll_min * 60` — pinnt das Cap-Verhalten, damit eine
  Regression hier künftig ein rotes Pytest ist, kein stilles Wieder-Aufreißen.
- **Effekt:** ein zukünftiger Stop (Ctrl+C, SIGTERM, Kill-Switch) während POST_WINDOW
  greift jetzt binnen **max. 5 Minuten** statt bis zu ~63 Stunden — WINDOW (`cycle_interval_s`,
  Default 5 Min) und PRE_OPEN/IDLE waren bereits in dieser Größenordnung.

### Warum (Impact/Einordnung)
- Der Kill-Switch ist laut Root-`CLAUDE.md` Hard Rule 2 ("Never bypass VETOs") /
  Konzept §4 die letzte Handbremse — genau in der unbeaufsichtigten Wochenend-/
  Übernacht-Phase am wichtigsten, in der dieser Bug sie am längsten lahmlegte. Kein
  Trading-Risiko in diesem konkreten Vorfall (Markt zu, `account="demo"` strukturell
  gesperrt), aber ein struktureller Blind Spot im Shutdown-Pfad, der bei einer echten
  Not-Aus-Situation (z. B. ein Freitagabend-Fehlverhalten) real ~63h Wirkungslosigkeit
  bedeutet hätte.
- **Parallel-Login-Risiko geprüft (Nikinger-Auflage):** `kill -9` überspringt
  `shutdown()` (finaler Reconcile + `broker.disconnect()`). Laut
  `phase1_broker_wrapper/lightstreamer_integration_notes.md` ("Parallel-login auth
  trap") sind IG-Session-Tokens **nur In-Memory** (kein On-Disk-Session-File) — kein
  Reboot nötig, die Session heilt sich beim nächsten **solo** `connect()` selbst.
  `ps aux` nach dem Kill bestätigt: **kein** zweiter `scheduler.run`-/IG-Login-Prozess
  aktiv — kein aktuelles Parallel-Login-Risiko. Ein Restart sollte trotzdem, wie immer,
  **sequenziell** erfolgen (nicht parallel zu einem laufenden Live-/Diagnose-Skript).
- **KILL-Datei bewusst NICHT gelöscht** — sie ist der sticky, operator-gesetzte Halt
  (`manual:dashboard`, 2026-07-11 07:32 UTC) und bleibt bis der Nikinger den Bot bewusst
  neu startet (`clear_kill` ist ein Operator-Schritt, keiner, den diese Session
  eigenmächtig zieht).

### Verifiziert
- `pytest phase8_scheduler/tests -q` → **217 passed** (unverändert — ein Test verschärft,
  keiner hinzugefügt/entfernt).
- Volle Cross-Phase-Regression unverändert grün gegen die Phase-10-Step-1-Baseline: P1 87
  · P2 76 · P3 100 · P4 148 · P5 154 · P6 70 · P7 133 · P9 72 · meta_m1_harness 28 ·
  root 77 (Summe unverändert 1162 + P8 217).
- `ps aux` nach dem Kill: kein `scheduler.run`-Prozess mehr aktiv, keine verwaisten
  IG-Login-Prozesse.

### Next
- **Operator (Nikinger):** Restart des Schedulers ist ein bewusster, separater Schritt
  (KILL-Datei erst löschen, dann `python -m scheduler.run …`) — nicht Teil dieser
  Session. Bis dahin steht der Bot (Markt ohnehin am Wochenende zu).
- Advisor-Tool war diese Session **nicht erreichbar** (ein Aufruf, sofortiger Fehler,
  keine weiteren Details in der Tool-Antwort) — exakte Fehlermeldung geht an den
  Nikinger zur eigenen Recherche (s. Chat-Antwort dieser Session), kein Repo-Fix hier.
- Zurück zu Phase 10 V3 Block A (Migration 005 etc., s. `## Session stopped —
  2026-07-10` in `../phase10_v3/CLAUDE.md`) — dieser Hotfix war ein Zwischenstopp, keine
  Änderung am Phase-10-Plan.

### Offene Punkte / blockers
- Keine technischen. Eine Operator-Entscheidung offen: wann der Scheduler wieder
  gestartet wird (kein Blocker für die Phase-10-Arbeit selbst).

---


> **Ältere Session-Blöcke** (verbatim ausgelagert, newest-first): [SESSIONS_ARCHIVE.md](./SESSIONS_ARCHIVE.md) — Rotation per Doc-Layers-Konvention ([docs/DOC_LAYERS_CONVENTION.md](../docs/DOC_LAYERS_CONVENTION.md)).
