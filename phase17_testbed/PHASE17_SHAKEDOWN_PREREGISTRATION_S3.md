---
status: locked (Nikinger-Freigabe T23 am 2026-11-17 abends, nach Review PASS ohne Blocker; committet vor dem Fenster, danach nicht geändert — nur der Aktiv-Block wird am D1-Morgen eingetragen)
purpose: Vorregistrierung des 2-Tage-Prüfstand-Fensters -S3 (Mi 2026-11-18 / Do 2026-11-19) — supersedes -S2, das nie gehandelt hat (Preflight-DNS-Fehlstart Mo 2026-11-16, Unit failed, formal FAIL an K1); Kriterien K1/K2/K5/K6/K7/K8/K9/K10/K11/K12 wörtlich aus -S2, K3/K4 nur berichtet; neu gepinnt: Preflight-Netz-Retry (G-1) + `RestartPreventExitStatus=2` (G-2) + abbrechendes Start-Skript (G-3)
read-when: D1-Morgen (Start + Aktiv-Block), Fr 2026-11-20 (Export + Report + Auswertung) — die Kriterien werden danach NICHT editiert
detail: L3
up: ../CLAUDE.md
down:
  - ./PHASE17_SHAKEDOWN_PREREGISTRATION_S2.md                    # 📕 -S2 (superseded durch diese Datei, Begründung unten)
  - ./PHASE17_SHAKEDOWN_PREREGISTRATION.md                       # 📕 S1 (FAIL an K6)
  - ../docs/concepts/phase17_testbed_plan.md                     # 📕 Plan §26 (Inhalt der Kriterien) · §27 (Block G, diese Datei = G-4)
  - ../phase16_activation/scripts/autonomy_report.py            # 🔧 Report: v5-Evaluatoren inkl. K12 + CLI-Flags
updated: 2026-11-17 (Sonnet 5.5, Claude Code — G-4 aus Plan §27; Kriterien **wörtlich** aus -S2 übernommen, nur Daten, Quelle/Supersedes-Abschnitt, gepinnte Neuwerte G-1/G-2/G-3 und Start/Aktiv-Block geändert; Anker am 2026-11-17 gegen den Code gemessen)
---
# PHASE17 SHAKEDOWN-PREREGISTRATION (-S3) — 2-Tage-Prüfstand-Fenster

> **Disziplin (T23, wie S1/S2):** dieses Dokument wird **vor** dem Fenster committet und danach
> **nicht** geändert. Korrekturen nur als **neue**, datierte, supersedende Vorregistrierung
> (`-S4`) mit Begründung. Einzige Ausnahme: der **Aktiv-Block** ganz unten wird am D1-Morgen
> **eingetragen** (Startzeitpunkt, HEAD, Positionsstand — nicht die Kriterien).
>
> **Warum:** ein nach dem Lauf geschriebenes Kriterium beweist nichts. Alle Messquellen sind
> **append-only** (`run_*.log`, `research_health.jsonl`, `llm_usage.json`, `llm_io.jsonl`,
> `trade_outcomes`, `bars`, Journal-Export).

## Supersedes S2 — Begründung

- **`-S2` (Mo 2026-11-16 / Di 2026-11-17) hat nie gehandelt.** Der Start-Timer löste am Mo 07:30 den Scheduler aus;
  der Preflight scheiterte dreimal (07:30:21 / 07:31:02 / 07:31:43) an `broker connect failed: NETWORK_ERROR …
  NameResolutionError demo-api.ig.com` (DNS-Störung im Heimnetz, laut eurofleet 2026-11-15 19:13 → 2026-11-16 12:54; nicht
  von hier gemessen). Exit 2, `Restart=on-failure` + `StartLimitBurst=3` ⇒ Unit `failed` seit 07:32:13. Es gab keinen Handelstag,
  keinen Zyklus, keinen LLM-Record. Plan §27 G-B1…G-B5.
- **Formal ist `-S2` FAIL an K1** (Scheduler-Start-Zeilen im Fenster = 3 > 2, mit `evaluate_k1` gemessen); K2/K7/K8 hätten keinen
  Handelstag. Die FAIL-Regel von `-S2` (Befund → Fix-Step → neue Vorregistrierung → neuer Lauf) gilt: dies ist die neue Vorregistrierung.
- **Der Aktiv-Block der `-S2`-Datei bleibt unverändert stehen** (gelockt, Commit `fc1af6e`) und ist **nicht gewertet**: das
  Start-Skript trug ihn ein, obwohl der Daemon 11 s später starb (Befund G-B3, behoben in G-3).
- **Fix-Step (Nikinger 2026-11-17, Plan §27):** **G-1** Preflight-Netz-Retry im Prozess (nur `NETWORK_ERROR`) · **G-2** Unit
  `RestartPreventExitStatus=2` · **G-3** Start-Skript bricht bei rotem Preflight ab (kein Aktiv-Block) und ist parametrisiert
  (`S2_PREREG`, neuer Timer `tradingbot-s3-start.timer`). **Kein Kriterium geändert** (T3/T23).
- **Fremdlast:** Scheduler seit 2026-11-17 18:30 im Hold (`inactive`/`disabled`); der Start-Timer löst ihn.

## Vorgeschichte (aus -S2 übernommen; S1 und Generalprobe)

- **S1 (Mo 2026-11-09 / Di 2026-11-10) = FAIL an K6** (Plan §25): unter Flip 1 (`research_m3`) lief
  die Debatte weiter auf Anthropic; D2 erschöpfte das 300-k-Cap um 17:19:13 (302 186 Tokens).
  Alle anderen bewertenden Kriterien PASS.
- **Fix (Nikinger 2026-11-11, Plan §26):** Flip 2 `llm_profile = "all_m3"` (alle Rollen MiniMax-M3,
  `54a45d9`) + Eingabe-Rekorder `data/state/llm_io.jsonl` (`7f8bd83`) + Kriterium **K12
  „LLM-Verfügbarkeit"** im Report (`6e8ec57`).
- **Generalprobe Fr 2026-11-13** (unregistriert, `all_m3`, Plan §26.2): K12 trocken PASS, aber
  **G1** — die Instinct-Extraktion lief auf M3 in 4 von 5 Calls in `finish_reason=length` (K10 wäre
  an jedem CLOSE-Tag FAIL) — und **G2** — 2 von 24 Debatten rissen das 120-s-Wanduhr-Cap.
  **Fixes (Nikinger 2026-11-14):** G1 = Instinct-Rolle unter `all_m3` 32 768 Tokens / 480 s ·
  G2 = Debatten-Wanduhr 240 s + G2b = Debatten-Output-Cap 24 000 für Profile, die die Debatte
  verlagern. **G1-Smoke PASS** (2026-11-14 12:29, Bot-Verdrahtung): 5 Instincts, `finish_reason=stop`,
  7 798 Output-Tokens, 49,2 s — dieselbe Eingabe, die am Fr bei 8 192 abgeschnitten wurde. Kein Kriterium geändert
  (F-26e: „Befunde der Generalprobe dürfen nur Code-Fixes auslösen").

## BLUF

- **Fenster:** **D1 = Mi 2026-11-18**, **D2 = Do 2026-11-19**. Scheduler-Start am D1-Morgen
  **vor 09:00 Berlin** (07:30–08:55): die `starting scheduler daemon`-Zeile liegt damit **im**
  Fenster (K7-v5) und K1 zählt genau den einen regulären Start.
- **Zweck:** prüfen, ob die Konfiguration des 10-Tage-Laufs (`all_m3`) zwei Handelstage **ohne
  Eingriff** trägt — inklusive des neuen K12 (das unter `all_m3` leere K6 ersetzt).
- **PASS = alle bewertenden Kriterien PASS** (K1, K2, K5, K6, K7, K8, K9, K10, K11, K12).
  **K3/K4 nur berichtet** (10-Tage-Kriterien).
- **Profit ist kein Kriterium.** Ebenso wenig Strategie-, Code- oder Modellqualität (die
  Modellqualität wird im Offline-Review nur **berichtet**).
- **Code-Stand:** HEAD beim Start — im Aktiv-Block eingetragen. Der Scheduler steht seit
  Di 2026-11-17 18:30 im **HOLD** (`data/state/SCHEDULER_HELD`, Unit `disabled`/`inactive`); der Start löst ihn.

## Vorregistrierte Werte (gepinnt)

Alle Werte **am 2026-11-14 (aus -S2) bzw. 2026-11-17 (neue Zeilen) gegen den Code geprüft** (nicht aus dem Plan abgeschrieben).

| Wert | Wert | Beleg (live geprüft 2026-11-14 / 2026-11-17) |
|---|---|---|
| `account` | `demo` | `phase8_scheduler/scheduler/run.py:156` — hart gesetzt, kein Flag |
| `max_trades` | `5` | `run.py:72-74` (`default=5`); die Unit übergibt **keine** Flags (`phase16_activation/systemd/tradingbot-scheduler.service:25` = `python -m scheduler.run`) |
| `daily_loss_cap` | `1800.0` | `run.py:47-49` (`default=1800.0`) |
| `cycle` | `5min` | `run.py:78-80` (`default=5`) |
| `llm_profile` | **`all_m3`** | `phase8_scheduler/scheduler/config.py:155` — Code-Default seit F-3 (`54a45d9`): **alle sechs Rollen** (research · debate · lesson · instinct · reflect · paper_debate) → MiniMax-M3 |
| Rollen-Limits unter `all_m3` | research/debate/lesson/reflect/paper_debate: `max_tokens=8192`, Timeout 90 s · **instinct: `max_tokens=32768`, Timeout 480 s** (G1) | `phase8_scheduler/scheduler/llm_profiles.py:200` (`_M3`) · `:208` (`_M3_INSTINCT`) · `:213` (`all_m3`) |
| Debatten-Caps | **Wanduhr 240 s** (G2) · **Output kumuliert 24 000** (G2b) · Input kumuliert 120 000 · Calls 18 · Runden 5 | `phase8_scheduler/scripts/wiring.py:543-544` (`_debate_config`) · Phase-6-Defaults `phase6_debate/debate/models.py:139-144` |
| `daily_token_budget` | `300 000` | `run.py:60-62` (`default=300_000`) — bindet unter `all_m3` **kein** aktives Modell |
| Token-Ausnahme | `MiniMax-M3` + `MiniMax-M3.1-Flash` | `config.py:166` (`budget_exempt_models`) |
| Eingabe-Rekorder | an (Research- + Debatten-Client) → `data/state/llm_io.jsonl` | `wiring.py` `_record_llm_io` (F-2, `7f8bd83`) |
| **Preflight-Netz-Retry** *(neu, G-1)* | nur Envelope-Code `NETWORK_ERROR`; `preflight_net_retry_interval_s = 30.0`, `preflight_net_retry_attempts = 150` (Versuche **nach** dem ersten; Wartezeit ≥ 75 min, bei ~10 s je DNS-Fehlversuch bis ≈ 100 min). WARNING-Zeilen `preflight: broker connect failed … retry n/150`, kein CRITICAL. Stop/Kill-Datei beenden das Warten mit `PreflightError`; Keyring-/DB-Fehler und jeder andere Code: fail-closed ohne Retry | `phase8_scheduler/scheduler/config.py:155-156` · `runner.py:352` (`_connect_with_network_retry`) |
| **Unit** *(neu, G-2)* | `RestartPreventExitStatus=2` in `[Service]` — ein Preflight-Exit (2) wird von systemd **nicht** neu gestartet | `phase16_activation/systemd/tradingbot-scheduler.service:38` (+ Pin `tests/test_scheduler_hold.py`) |
| **Start-Skript** *(neu, G-3)* | `scripts/s2_start.sh` mit `S2_DAY=2026-11-18` + `S2_PREREG=…_S3.md` (aus `tradingbot-s3-start.service`); roter Preflight oder < 4 aktive Units ⇒ **Abbruch** (Exit 1), kein Aktiv-Block | `scripts/s2_start.sh` · `phase17_testbed/systemd/tradingbot-s3-start.{service,timer}` |

**Unverändert aus S1/S2:** Demo-only · `RescueConfig.enable_gap_rescue=False` · Promotion-Bridge AN ·
`max_parallel_positions` 1 · keine Force-Trigger-Arbeit (Hard Rule 5).

## Kriterien

Alle Regeln sind die **Code-Regeln** des Reports (`phase16_activation/scripts/autonomy_report.py`,
`--prereg v5`). Quelle der Wahrheit ist der Code, nicht diese Tabelle.

| K | Regel | Quelle im Code |
|---|---|---|
| K1 | Start-Zeilen je Dienst (scheduler, recorder, discovery, webui) ≤ **2** im Fenster — 1 regulärer Start (Scheduler) + 1 erlaubtes Ereignis | `evaluate_k1` (`:819`), `RESTARTS_PASS_THRESHOLD_MAX = 2` (`:161`) |
| K2 | je Handelstag ≥ 1 Scheduler-Health-Event **und** ≥ 1 Recorder-Bar **und** ≥ 1 Discovery-Zyklus | `evaluate_k2_v5` (`:1224`), `count_discovery_cycles_per_day` (`:1196`) |
| K5 | **alle** CRITICALs ≤ **5** je 24-h-Fenster nach jedem OPEN (0 Trades ⇒ PASS, vakuös — Liveness tragen K2/K8) | `evaluate_k5` (`:996`), `CRITICAL_24H_PASS_THRESHOLD = 5` (`:160`) |
| K6 | Budget der **Nicht-Ausnahme**-Modelle nie vor 17:30 Berlin erschöpft (Cap 300 000). **Unter `all_m3` nicht verletzbar** — offen so geführt; das Verfügbarkeitssignal trägt K12 | `evaluate_k6_v5` (`:1305`), `DEFAULT_DAILY_TOKEN_BUDGET` (`:153`), `DEFAULT_WINDOW_CLOSE_HHMM` (`:155`) |
| K7 | Caps unverändert (`max_trades=5`, `daily_loss_cap=1800.0`) **und** jede CLOSED autonome Trade ist Demo **und** **jede** Start-Zeile im Fenster trägt **`llm_profile=all_m3`**. Ohne Start-Zeile im Fenster ⇒ **FAIL** | `evaluate_k7_v5` (`:1376`) |
| K8 | je Handelstag ≥ 1 Scheduler-Zyklus **und** ≥ 1 Bar **und** ≥ 1 Heartbeat | `evaluate_k8` (`:1128`) |
| K9 | Restart-Jobs je Berlin-Tag ≤ **10** (Journal-Export); ohne Journal-Datei ⇒ `NA`; Zeilen ohne Zeitstempel ⇒ FAIL | `evaluate_k9` (`:1473`), `RESTART_JOBS_PER_DAY_MAX = 10` (`:163`) |
| K10 | 0 CRITICAL `instinct.bridge` **und** 0 `extractor returned ok=False` **und** jede im Fenster angelegte `instincts`-Zeile trägt Evidenz; 0 CLOSE ⇒ `NA` | `evaluate_k10` (`:1546`) |
| K11 | je Handelstag ≥ 1 Divergenz-Event (`divergence_ok` / `quote_divergence`) | `evaluate_k11` (`:1648`) |
| **K12** *(neu)* | je Handelstag: (a) ≥ 1 Research-ok-Ereignis · (b) keine Serie ≥ **3** aufeinanderfolgender LLM-Ausfälle (Research `LLM_UNAVAILABLE` + Debatte `DebateLLMError`/`DebateBudgetExceeded`/`unexpected`, Log-Reihenfolge) · (c) LLM-Ausfälle ≤ **10 %** der LLM-Ereignisse · (d) mit `--expect-no-capped-calls`: **0** Nicht-Ausnahme-Calls im Fenster (jeder `claude-*`-Record = Rollen-Leck). `debate fail-closed (DebateError)` = Datenpfad: gezählt, kein Ausfall | `evaluate_k12` (`:1730`), `_k12_event_kind` (`:1707`), Schwellen `:266-267` |

**Hinweis zu K1 (neu, Klarstellung — Regel unverändert):** K1 zählt `starting scheduler daemon`-Zeilen **mit Zeitstempel im
Fenster** (`--from 2026-11-18`). Die drei Fehlstarts vom Mo 11-16 liegen davor und zählen **nicht**; ein **Retry innerhalb des
Preflights** (G-1) schreibt **keine** neue Start-Zeile. Jeder **Neustart** im Fenster kostet dagegen einen Start (Budget: 1 regulärer + 1 erlaubtes Ereignis).

**Nur berichtet (kein PASS/FAIL):**
- **K3** (CLOSED-Trades) · **K4** (Heartbeat-Tage) — 10-Tage-Kriterien.
- **Judge-Freigabequote je Tag** (Vergleich: S1 unter Sonnet 5/16 · 2/70 · 5/17; Generalprobe unter M3 5/22).
- **Preflight-Retry-Zeilen** (`preflight: broker connect failed … retry`): Anzahl und Zeitraum seit dem Start (Befund, wenn der Start erst nach 09:00 verbunden war).
- **MiniMax-Calls und -Tokens je Tag** (aus K6 `exempt_calls_per_day` / `exempt_tokens_per_day`).
- **Abbrüche je Tag:** `DebateError` (Datenpfad) · `DebateBudgetExceeded` (Wanduhr/Token, in K12 `debate_failed`).
- **Instinct-Calls je Tag:** Anzahl, max. Output-Tokens (Abstand zum 32 768-Limit aus G1; Smoke-Referenz 7 798, Fr 8 026 / 4 × ≥ 8 192), Dauer. Ein `finish_reason=length` unter 32 768 wäre eine stille Kappung durch MiniMax.
- **Offline-Review** in Claude Code (Opus, Pro-Plan, manuell — **kein** API-Call des Bots): Stichprobe =
  alle Debatten mit `TRADE` + jede fünfte übrige in Dateireihenfolge aus `data/state/debate_log.json`,
  Eingaben aus `data/state/llm_io.jsonl`; berichtet werden Übereinstimmung Reviewer/Judge und Fälle
  „Daten falsch gelesen".

**Hinweis zu K10:** die 29 Alt-Instincts (`[legacy-p16] `) und die 5 Instincts der Generalprobe
liegen vor dem Fenster — K10 zählt nur Zeilen, die **im Fenster** angelegt wurden.

## Erlaubte Operator-Ereignisse (gezählt, nie still)

- **(a) Re-Adoption-Probe** — einmal, nur wenn beim Start eine Position offen ist:
  `systemctl --user restart tradingbot-scheduler.service`; erwartet ≤ 2 Zyklen später
  `resume: re-adopting open position …` und danach ein regulärer Close.
- **(b) Journal-Export** nach D2 — der Export selbst ist kein Ereignis.
- **Doku-Commits im Fenster sind erlaubt** (S1-Befund N2). **Code- und Konfig-Commits nicht.**
- **Ein VM-Reboot = K1 FAIL** (Ursache benannt). Kein Neustart einer `tradingbot-*`-Unit aus anderen Gründen.
- **Befund, kein erlaubtes Ereignis:** eine Ausführer-Sitzung auf dem MiniMax-Key im Fenster
  (Mi 07:30 bis Do 18:00) · Hotfix-Commits · Konfig-Änderungen · manuelles Schließen/Öffnen von
  Positionen · Änderungen an Caps oder Profil.

## FAIL-Regel

Unverändert: Befund → Fix-Step **innerhalb Phase 17** → neue Vorregistrierung `-S4` (mit
Begründung) → neuer Lauf. **Kein** Kriterium wird gelockert (T3/T23). Bei FAIL an **K12** oder
**K10** ist der kleinste Fix der Revert von F-3 (eine Zeile, `all_m3` → `research_m3`) — dann
gilt wieder das K6-Risiko aus S1.

**§F2 (Flip-2-Tag) entfällt** — in `-S2` aufgegangen.

## Report-Befehl (Operator, Fr 2026-11-20)

**Schritt 1 — Journal-Export:**

```bash
cd /home/trading-bot/trading-bot
journalctl --user -u tradingbot-scheduler.service -u tradingbot-recorder.service \
  -u tradingbot-discovery.service -u tradingbot-webui.service \
  --since "2026-11-18 00:00" --until "2026-11-20 00:00" -o short-iso --no-pager \
  > data/reports/journal_2026-11-18_to_2026-11-19.txt
```

**Schritt 2 — Report:**

```bash
phase1_broker_wrapper/.venv/bin/python phase16_activation/scripts/autonomy_report.py \
  --prereg v5 --from 2026-11-18 --to 2026-11-19 --summary \
  --journal-file data/reports/journal_2026-11-18_to_2026-11-19.txt \
  --expect-llm-profile all_m3 --expect-no-capped-calls \
  --exempt-model MiniMax-M3 \
  --exempt-model MiniMax-M3.1-Flash \
  --reports-dir data/reports
```

**Exit-Code:** 0 = PASS · 1 = FAIL · 2 = ERROR. Der Payload trägt `"reported_only": ["3", "4"]`.

## Start am D1-Morgen (Mi 2026-11-18, 07:30–08:55)

**Automatisch:** `tradingbot-s3-start.timer` (`OnCalendar=2026-11-18 07:30`, `Persistent=true`) ruft `scripts/s2_start.sh`
(Guard: nur am 2026-11-18 vor 08:55; `HEAD == origin/main`; bricht bei rotem Preflight ab). **Von Hand (Fallback, Nikinger):**

```bash
cd /home/trading-bot/trading-bot
bash scripts/install_units.sh --release-hold
bash scripts/install_units.sh
systemctl --user start tradingbot-scheduler.service
```

`reset-failed` ist **nicht** nötig (am 2026-11-17 18:30 erfolgt, Unit `inactive`).

**Day-0-Checks (Plan F-26f, im Fenster):** Start-Zeile mit `llm_profile=all_m3` · 0 `preflight failed` seit dem Start · **0
`preflight: broker connect failed … retry`-Warnungen** (sonst wartet der Daemon noch auf das Netz — Befund, kein Abbruch) ·
erster Datensatz in `data/state/llm_io.jsonl` nach 09:00 · 0 `claude-*`-Records seit dem Start in `data/state/llm_usage.json` ·
vier Units `active`.

## Aktiv-Block (vom Operator am D1-Morgen **vor 09:00** einzutragen — *Eintragung*, kein Edit)

| Feld | Wert | Quelle |
|---|---|---|
| **Start** | **2026-11-18 07:30:03,138 Europe/Berlin** — `starting scheduler daemon (account=demo, max_trades=5, daily_loss_cap=1800.0, cycle=5min, llm_profile=all_m3).` (automatischer Start, `tradingbot-s3-start.timer`) | `data/state/run_scheduler.log`, Zeile `starting scheduler daemon (…, llm_profile=all_m3)` |
| **D1 / D2** | Mi 2026-11-18 / Do 2026-11-19 | Berlin-Kalender |
| **HEAD-Commit beim Start** | **`76c9ab4`** (== origin/main, im Pre-flight geprüft) | `git log -1` |
| **Offene Position bei Start** | **0** (`trade_outcomes` OPEN) · **0** (`execution_state.json` OPEN/PENDING) | `execution_state.json` + `trade_outcomes` (OPEN) |
| **Re-Adoption-Probe** | nicht anwendbar (keine offene Position beim Start) | (a) oben |
| **Vorregistriert** | Exec-Session #23 / Review (2026-11-17) — **Freigabe: Nikinger (T23), 2026-11-17**; Fix-Commit G-1…G-3 `b3a0e40` (Docs `a3b49ca`); Lock = der Commit, der `status: locked` setzt (`git log -1 -- phase17_testbed/PHASE17_SHAKEDOWN_PREREGISTRATION_S3.md` vor dem Start) | `git log` |

## Was diese Vorregistrierung **nicht** prüft

- **Kein** Profit, keine Win-Rate, kein P&L.
- **Keine** Bewertung der Modellqualität (nur berichtet: Judge-Quote, Offline-Review).
- **Keine** WebUI-Aliveness (nur Sichtung).
- **Keine** Änderung der Hard Rules (Demo-only, VETOs, Force-Trigger bei negativem Tages-PNL).
