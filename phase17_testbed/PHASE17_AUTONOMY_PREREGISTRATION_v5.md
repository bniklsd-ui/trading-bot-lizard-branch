---
status: draft (Entwurf 2026-11-20, Auswertungs-Session #24 — `locked` erst nach T23-Freigabe des Nikingers; committet **vor** dem Start des Laufs)
purpose: Vorregistrierung des **10-Tage-Prüfstand-Laufs** (10 Handelstage) — Nachfolger des Shakedowns `-S3` (PASS 2026-11-20). Kriterien K1–K12 (K3/K4 werden von „nur berichtet" zu **bewertend**), K6-Einheit nach D-2 (Empfehlung: Abo-Call-Quote), Profil `all_m3` gepinnt, Ruhefenster-Marker `QUIET_WINDOW`, Startbedingung, erlaubte Ereignisse, FAIL-Regel, Report-Befehl
read-when: **vor** dem Start des 10-Tage-Laufs (Freigabe T23) · während des Laufs (Start-/Marker-/KILL-Prozedur) · am Ende (Report-Befehl + Auswertung)
detail: L3
up: ../CLAUDE.md
down:
  - ./PHASE17_SHAKEDOWN_PREREGISTRATION_S3.md              # 📕 der 2-Tage-Shakedown, der diese Vorregistrierung auslöst (PASS 2026-11-20)
  - ../docs/concepts/phase17_testbed_plan.md              # 📕 Plan §24 (Auftrag E-5), §26 (Block F), §27 (Block G), §28 (Nachtrag 2026-11-20)
  - ../docs/concepts/tradingbot_an_eurofleet_2026-11-12.md # 📕 §9 — die Antworten 4a/4b/4c an eurofyx-fleet
  - ../phase16_activation/scripts/autonomy_report.py      # 🔧 Report — Quelle der Wahrheit der Kriterien
updated: 2026-11-20 (Entwurf, Auswertungs-Session #24 — nach `-S3` PASS: Kriterien aus `-S3` übernommen, K3/K4 bewertend, K6 nach D-2 (Empfehlung c), Fenster D1–D10 = Mo 23.11.–Fr 04.12.2026, `QUIET_WINDOW`-Spezifikation, KILL-/Backoff-Prozedur; **3 offene Entscheidungen** des Nikingers unten)
---
# PHASE17 AUTONOMY-PREREGISTRATION v5 — 10-Tage-Prüfstand-Lauf

> **Disziplin (T23, wie S1/`-S2`/`-S3`):** dieses Dokument wird **vor** dem Lauf committet und danach
> **nicht** geändert. Korrekturen nur als **neue**, datierte, supersedende Vorregistrierung mit
> Begründung. Ausnahme: der **Aktiv-Block** ganz unten wird am Starttag **eingetragen** (Startzeitpunkt,
> HEAD, Positionsstand — nicht die Kriterien).
>
> **Warum:** ein nach dem Lauf geschriebenes Kriterium beweist nichts. Alle Messquellen sind
> **append-only** (`run_*.log`, `research_health.jsonl`, `llm_usage.json`, `llm_io.jsonl`,
> `trade_outcomes`, `bars`, Journal-Export).
>
> **Dieser Entwurf ist `draft`.** Drei Entscheidungen des Nikingers fehlen (siehe
> „Offene Entscheidungen"), der Starttermin ist ein **Vorschlag**.

## BLUF

- **Fenster:** **10 Handelstage (Mo–Fr), D1 = Mo 2026-11-23 … D10 = Fr 2026-12-04.**
  Der Start erfolgt am Morgen von D1 **vor 09:00 Berlin** (07:30–08:55).
- **Zweck:** prüfen, ob die Konfiguration des Prüfstands (`all_m3`, alle sechs Rollen auf MiniMax-M3)
  **zehn Handelstage ohne Eingriff** trägt — inklusive der Betriebsrisiken, die der 2-Tage-Shakedown
  `-S3` nicht abdecken konnte (Netz/Reboot/Backoff über mehrere Tage).
- **PASS = alle bewertenden Kriterien PASS** (K1, K2, K3, K4, K5, K6, K6b, K7, K8, K9, K10, K11, K12).
  **Nur berichtet** werden: Judge-Freigabequote, P&L, Preflight-Retry-Zeilen, Modellqualität.
- **Profit ist kein Kriterium.** Ebenso wenig Strategie-, Code- oder Modellqualität.
- **Code-Stand:** HEAD beim Start — im Aktiv-Block eingetragen. Die Startzeile muss **nach** dem
  Commit-Zeitpunkt dieser Vorregistrierung liegen (Plan §24 E-24c).
- **Der Lauf selbst gehört nicht mehr zu Phase 17** (T3) — er ist die Testreihe *danach*. Diese Datei
  ist das letzte Dokument der Phase 17, das **vor** dem Lauf committet wird.

## Abgrenzung: was aus `-S3` übernommen wird

| | `-S3` (2 Tage, Mi 18.11./Do 19.11.) | **v5 (10 Handelstage)** |
|---|---|---|
| Ergebnis | ✅ **PASS** (overall PASS, Exit 0, `reported_only: ["3","4"]`) — Auswertung 2026-11-20 | — |
| Kriterien | K1/K2/K5/K6/K7/K8/K9/K10/K11/K12 bewertend, **K3/K4 nur berichtet** | **K3/K4 werden bewertend** (Plan §24: K3 ≥ 5 Trades, K4 ≥ 8/10) |
| K6-Einheit | (a) Budget der Nicht-Ausnahme-Modelle — unter `all_m3` strukturell grün | **D-2 entschieden**: (a) bleibt + **K6b Abo-Call-Quote** (Empfehlung (c)) |
| Fenster | 2 Handelstage, Mi–Do | **10 Handelstage**, Mo 23.11.–Fr 04.12.2026 |
| Erlaubte Ereignisse | Re-Adoption-Probe, Journal-Export, Doku-Commits | **ohne** Re-Adoption-Probe (kein Restart zu Beginn) · Journal-Export · Doku-Commits · **KILL-Clear + Start nach einem Backoff-Trip** |
| Reboot | **K1 FAIL** | **K1 FAIL** — zusätzlich K1-Kosten für alle vier Dienste |
| Ruhefenster | nicht vorhanden | **`QUIET_WINDOW`** (Marker, siehe unten) — deckt **zwei** Wochenläufe (Sa 28.11., Sa 05.12.) |
| Ausführer-Sitzung auf dem MiniMax-Key | Befund, kein erlaubtes Ereignis | **Befund** im Bot-LLM-Fenster (Mo–Fr 09:00–18:00 Berlin) |

## Fenster und Startbedingung

| Feld | Wert |
|---|---|
| **D1 … D10** | **Mo 2026-11-23 · Di 24.11. · Mi 25.11. · Do 26.11. · Fr 27.11. · Mo 30.11. · Di 01.12. · Mi 02.12. · Do 03.12. · Fr 04.12.2026** |
| **Handelstage** | 10 (Mo–Fr; der Report zählt Mo–Fr **ohne Feiertagskalender** — Buß- und Bettag Mi 25.11. und der 01.12. sind in Deutschland keine Börsenfeiertage) |
| **Start** | D1-Morgen **vor 09:00 Berlin** (07:30–08:55) durch den Operator: `bash scripts/install_units.sh --release-hold` → `bash scripts/install_units.sh` → `systemctl --user start tradingbot-scheduler.service` |
| **Startbedingung** | Die `starting scheduler daemon`-Zeile liegt **im Fenster** (K7) **und** ist **jünger** als der Commit dieser Vorregistrierung (Plan §24: „Start-Zeile nach Commit-Zeit") |
| **Report-Fenster** | `--from 2026-11-23 --to 2026-12-04` (10 Handelstage ⇒ K4 wird bewertbar, `PARTIAL` nur bei kleineren Fenstern) |
| **Journal-Export** | `--since "2026-11-23 00:00" --until "2026-12-05 00:00"` |
| **Ende des Laufs** | Fr 04.12. nach 17:30 (Post-Window) — Auswertung + Export **Sa 05.12.** |

**Warum 10 Handelstage ab Mo 23.11.:** der Shakedown `-S3` endete am Freitagabend; der
eurofleet-Wochenlauf (Sa 00:00) liegt **vor** dem Start, der nächste (Sa 28.11.) **im** Fenster.
Der Vorschlag nutzt die Zeit zwischen dem 20.11. und dem 23.11. für Freigabe, Marker und
Startprozedur.

## Gepinnte Werte

Unverändert gegenüber `-S3` — **kein Wert wird im Lauf geändert**.

| Wert | Wert | Beleg (live geprüft 2026-11-20) |
|---|---|---|
| `account` | `demo` | `phase8_scheduler/scheduler/run.py:156` — hart gesetzt, kein Flag |
| `max_trades` | `5` | `run.py:72-74`; die Unit übergibt **keine** Flags |
| `daily_loss_cap` | `1800.0` | `run.py:47-49` |
| `cycle` | `5min` | `run.py:78-80` |
| `llm_profile` | **`all_m3`** | `phase8_scheduler/scheduler/config.py:155` (F-3 `54a45d9`) — alle sechs Rollen → MiniMax-M3 |
| Rollen-Limits | research/debate/lesson/reflect/paper_debate: `max_tokens=8192`, Timeout 90 s · **instinct: `max_tokens=32768`, Timeout 480 s** | `llm_profiles.py:200` (`_M3`) · `:208` (`_M3_INSTINCT`) · `:213` (`all_m3`) |
| Debatten-Caps | Wanduhr **240 s** · Output kumuliert **24 000** · Input kumuliert 120 000 · Calls 18 · Runden 5 | `wiring.py:543-544` · Phase-6-Defaults |
| `daily_token_budget` | `300 000` (bindet unter `all_m3` **kein** aktives Modell) | `run.py:60-62` |
| Token-Ausnahme | `MiniMax-M3` + `MiniMax-M3.1-Flash` | `config.py:166` (`budget_exempt_models`) |
| Eingabe-Rekorder | an (Research- + Debatten-Client) → `data/state/llm_io.jsonl` | `wiring.py` `_record_llm_io` (F-2) |
| Preflight-Netz-Retry | nur `NETWORK_ERROR`; `preflight_net_retry_interval_s = 30.0`, `preflight_net_retry_attempts = 150` | `config.py:155-156` · `runner.py:352` (G-1) |
| Unit | `RestartPreventExitStatus=2` | `phase16_activation/systemd/tradingbot-scheduler.service:38` (G-2) |
| **Modell** | **`MiniMax-M3`** (Empfehlung, siehe „Offene Entscheidungen") | `llm_profiles.py` `all_m3` |

## Kriterien

Alle Regeln sind die **Code-Regeln** des Reports
(`phase16_activation/scripts/autonomy_report.py`). Quelle der Wahrheit ist der Code, nicht diese
Tabelle.

| K | Regel (Schwelle) | Änderung ggü. `-S3` | Quelle im Code |
|---|---|---|---|
| K1 | Start-Zeilen je Dienst (scheduler, recorder, discovery, webui) ≤ **2 im ganzen Fenster** | — (Puffer: 1 regulärer Start + 1 KILL-Clear-Start) | `evaluate_k1` (`:819`), `RESTARTS_PASS_THRESHOLD_MAX = 2` (`:161`, Kommentar im Code: „1 baseline + 1 P17 Backoff-KILL-Clear") |
| K2 | je Handelstag ≥ 1 Scheduler-Health-Event **und** ≥ 1 Recorder-Bar **und** ≥ 1 Discovery-Zyklus | — | `evaluate_k2_v5` (`:1224`) |
| **K3** | **≥ 5** autonome CLOSED-Trades **im ganzen Fenster** | **bewertend** (vorher nur berichtet) | `evaluate_k3` (`:925`), `TRADES_PASS_THRESHOLD = 5` (`:158`) |
| **K4** | **≥ 8 von 10** Handelstagen mit `heartbeat.ok` | **bewertend** (vorher nur berichtet) | `evaluate_k4` (`:945`), `HEARTBEAT_OK_PASS_THRESHOLD = 8` (`:159`), `K4_FULL_WINDOW_TRADING_DAYS = 10` (`:166`) |
| K5 | **≤ 5** CRITICAL je 24-h-Fenster nach jedem OPEN (Maximum über alle OPENs) | — | `evaluate_k5` (`:996`), `CRITICAL_24H_PASS_THRESHOLD = 5` (`:160`) |
| K6 | Budget der **Nicht-Ausnahme**-Modelle nie vor 17:30 Berlin erschöpft (Cap 300 000) | formal unverändert — unter `all_m3` **strukturell grün ohne Messung** (F8-Klasse, hiermit offengelegt) | `evaluate_k6_v5` (`:1305`) |
| **K6b** *(neu, D-2)* | **Abo-Quote** je Handelstag: ≤ **200 MiniMax-Calls** **und** ≤ **800 000 MiniMax-Tokens** | **neu** (Option (c) der D-2-Optionen) | **noch kein Evaluator** — P16-Code vor dem Start nötig (siehe „Vor dem Start zu bauen") |
| K7 | Caps unverändert (`max_trades=5`, `daily_loss_cap=1800.0`) **und** jede CLOSED autonome Trade ist Demo **und** **jede** Start-Zeile im Fenster trägt `llm_profile=all_m3`; ohne Start-Zeile im Fenster ⇒ FAIL | — | `evaluate_k7_v5` (`:1376`) |
| K8 | je Handelstag ≥ 1 Scheduler-Zyklus **und** ≥ 1 Bar **und** ≥ 1 Heartbeat | — | `evaluate_k8` (`:1128`) |
| K9 | Restart-Jobs je Berlin-Tag ≤ **10** (Journal-Export); ohne Journal-Datei ⇒ `NA`; Zeilen ohne Zeitstempel ⇒ FAIL | — | `evaluate_k9` (`:1473`) |
| K10 | 0 CRITICAL `instinct.bridge` **und** 0 `extractor returned ok=False` **und** jede im Fenster angelegte `instincts`-Zeile trägt Evidenz; 0 CLOSE ⇒ `NA` | — | `evaluate_k10` (`:1546`) |
| K11 | je Handelstag ≥ 1 Divergenz-Event (`divergence_ok` / `quote_divergence`) | — | `evaluate_k11` (`:1648`) |
| K12 | je Handelstag: (a) ≥ 1 Research-ok-Ereignis · (b) keine Serie ≥ **3** aufeinanderfolgender LLM-Ausfälle · (c) LLM-Ausfälle ≤ **10 %** der LLM-Ereignisse · (d) mit `--expect-no-capped-calls`: **0** Nicht-Ausnahme-Calls im Fenster | — | `evaluate_k12` (`:1730`), Schwellen `:266-267` |

**Nur berichtet (kein PASS/FAIL):** Judge-Freigabequote je Tag (Vergleich: `-S3` unter M3 4/13 und
5/8; S1 unter Sonnet 5/16 · 2/70 · 5/17) · P&L/Trades/Heartbeat-Einzelwerte · Preflight-Retry-Zeilen ·
MiniMax-Calls und -Tokens je Tag (stehen in K6 `exempt_calls_per_day` / `exempt_tokens_per_day`) ·
Instinct-Calls je Tag mit max. Output-Tokens (Abstand zum 32-768-Limit) · Debatten-Abbrüche je Tag ·
**Offline-Review** in Claude Code (Opus, Pro-Plan, manuell — kein API-Call des Bots): Stichprobe =
alle Debatten mit `TRADE` + jede fünfte übrige in Dateireihenfolge aus `data/state/debate_log.json`,
Eingaben aus `data/state/llm_io.jsonl`.

### Was sich gegenüber `-S3` **nicht** ändert

- **Kein Kriterium wird gelockert** (T3/T23). Die Schwellen K1/K2/K5/K7/K8/K9/K10/K11/K12 sind
  wörtlich aus `-S3`; K3/K4 werden **strenger** (aus „berichtet" zu „bewertend"), nicht weicher.
- **K6b ist eine zusätzliche** Größe, keine Abschwächung von K6.

## Erlaubte Operator-Ereignisse (gezählt, nie still)

- **(a) Journal-Export** nach D10 — der Export selbst ist kein Ereignis.
- **(b) KILL-Clear + Start nach einem Backoff-Trip** — siehe „Betriebsprozeduren". **Ein** solcher
  Vorgang im ganzen Fenster ist erlaubt und **kostet genau eine Start-Zeile** (K1-Budget 2).
- **(c) Doku-Commits** im Fenster sind erlaubt. **Code- und Konfig-Commits nicht.**
- **Ein VM-Reboot = K1 FAIL** (Ursache benannt). Ein Reboot kostet **alle vier** Dienste je eine
  Start-Zeile — bei zwei Reboots im Fenster wäre K1 (≤ 2 je Dienst) bereits FAIL.
- **Der `QUIET_WINDOW`-Marker** (§unten) ist selbst kein Bot-Ereignis, sondern die Absicherung der
  Wochenlauf-Regel.
- **Befund, kein erlaubtes Ereignis:** eine Ausführer-Sitzung auf dem MiniMax-Key im Bot-LLM-Fenster
  · Hotfix-Commits · Konfig-Änderungen · manuelles Schließen/Öffnen von Positionen · Änderungen an
  Caps oder Profil · ein zweiter KILL-Clear-Start im Fenster (K1) · ein Reboot.

## Betriebsprozeduren im Fenster

### 1. `QUIET_WINDOW` (Ruhefenster-Marker) — **muss vor dem Start gesetzt sein**

Spezifikation (vom Nikinger am 2026-11-20 übermittelt, **nicht erfunden**):

| Feld | Wert |
|---|---|
| **Pfad** | `data/state/QUIET_WINDOW` |
| **Format** | kleines JSON, **≤ 4096 Bytes**, **normale Datei** (kein Symlink) |
| **Schreibweise** | **atomar** (tmp + `os.replace`) |
| **Inhalt** | `{"reason": "10-tage-lauf", "from": "<ISO 8601 mit Zeitzone>", "until": "<ISO 8601 mit Zeitzone>", "set_by": "bot-session"}` |
| **Gültigkeit** | max. **31 Tage** |
| **Leser** | eurofyx-fleet (nur lesend) — solange der Marker gilt, **überspringt der Wochenlauf VM 201** |

**Vorschlag (Werte):**

| Feld | Wert | Begründung |
|---|---|---|
| `from` | **`2026-11-23T00:00:00+01:00`** | Beginn von D1 — deckt den Wochenlauf **Sa 28.11. 00:00** (im Fenster!) ab |
| `until` | **`2026-12-05T06:00:00+01:00`** | Ende von D10 + Export/Closeout; deckt zusätzlich **Sa 05.12. 00:00** ab; 12 Tage ≤ 31 Tage |
| `set_by` | `bot-session` | Vorgabe der Spezifikation |
| `reason` | `10-tage-lauf` | Vorgabe der Spezifikation |

**Wann gesetzt wird:** **vor** dem Start des Laufs (D1-Morgen, spätestens 07:30), **nicht** heute
Abend. Der Wochenlauf **Sa 21.11. 00:00** (heute Nacht) liegt **vor** `from` ⇒ er läuft normal —
das ist unkritisch, weil der Scheduler im **HOLD** steht (`data/state/SCHEDULER_HELD`, Unit
`disabled`/`inactive`) **und** die sticky KILL-Datei `auto:backoff` gesetzt ist (siehe unten).

**Wann gelöst wird:** nach dem Lauf, durch die Bot-Session (Entfernen der Datei) — die Datei soll den
Lauf **nicht** überstehen.

### 2. KILL und der Backoff-Trip (gemessen am 2026-11-20)

**Was am Freitagabend passiert ist (Befund, kein Operator-Ereignis):** um 20:31:49 Uhr löste ein
**DNS-Ausfall** (`NameResolutionError demo-api.ig.com`, „Temporary failure in name resolution") drei
aufeinanderfolgende Zyklenfehler aus (20:31:49 / 20:32:29 / 20:33:35). Der Backoff (Basis 30 s,
Cap 600 s, `max_consecutive_failures = 3`) **trippte nach 106 Sekunden**:

```
20:33:35 CRITICAL scheduler.runner: cycle failure            (3.)
20:33:35 CRITICAL scheduler.runner: backoff tripped after 3 consecutive failures — kill switch set, stopping.
20:33:45 CRITICAL scheduler.runner: shutdown reconcile failed
20:33:45 INFO    scheduler.run: scheduler daemon stopped cleanly.   (Exit 0)
```

⇒ `data/state/KILL` liegt seitdem mit `{"reason": "auto:backoff", "ts": "2026-11-20T19:33:35Z"}`.
Die Datei ist **sticky**: der Scheduler prüft sie am Top jeder Loop-Iteration und stoppt mit
„kill switch set: auto:backoff — stopping." **Vor dem Start dieses Laufs muss der Operator sie
bewusst löschen** (`data/state/KILL` — Operator-Schritt, wie `clear_kill`).

**Drei Konsequenzen für den 10-Tage-Lauf (alle gemessen, keine Vermutung):**

| # | Konsequenz | Beleg |
|---|---|---|
| 1 | **Ein Backoff-Trip kostet genau 5 CRITICAL-Zeilen** (3× `cycle failure` + `backoff tripped` + `shutdown reconcile failed`). K5 zählt **alle** CRITICALs im 24-h-Fenster nach jedem OPEN ⇒ **ein Trip ⇒ K5 exakt auf der Schwelle (5 von 5) ⇒ PASS ohne Reserve.** Ein zweiter Trip im selben 24-h-Fenster oder **eine** weitere CRITICAL-Zeile darin ⇒ **K5 FAIL**. | `critical_count_after_opens` (`:565`) zählt alle `CRITICAL`-Zeilen; Log 20:31:49–20:33:45 = 5 Zeilen |
| 2 | **Ein Trip kostet eine KILL-Clear-Start-Zeile** (K1-Budget 2 = 1 regulär + 1 KILL-Clear). **Ein zweiter Trip im Fenster ⇒ 3 Start-Zeilen ⇒ K1 FAIL** — es sei denn, der Bot läuft am selben Tag ohne Eingriff weiter, was er nach einem Trip nicht tut (der Daemon ist beendet, Exit 0 ⇒ systemd startet **nicht** neu: `Restart=on-failure`). | `RESTARTS_PASS_THRESHOLD_MAX = 2` (`:161`); Unit `Restart=on-failure`, Trip endet mit Exit 0 |
| 3 | **Das Risiko sitzt im Abendfenster.** Der Trip passierte in der **Post-Window-Phase** (17:30–21:00, `_warm_session` beim Abend-Warmhalten). Ein Ausfall **nach 17:30** kostet nur den Abend (kein Handelstag verloren); ein Ausfall **zwischen 09:00 und 17:30** kostet den Rest des Handelstags. | `runner.py:514-520` (POST_WINDOW → `_warm_session()`) |

**Tagesprozedur (Operator, je Handelstag):**

1. Vor 08:00: `systemctl --user is-active tradingbot-scheduler.service`.
2. Falls `inactive` **und** `data/state/KILL` existiert: Grund in der Datei prüfen. Nur bei
   `reason = "auto:backoff"` ⇒ KILL löschen, `systemctl --user start tradingbot-scheduler.service`
   (das ist die **eine** erlaubte KILL-Clear-Start-Zeile) und den Vorgang im Tagesprotokoll notieren.
   **Bei jedem anderen `reason`**: nicht löschen, den Nikinger fragen.
3. Tagesabschluss: `run_scheduler.log` auf `CRITICAL` prüfen (5 Trip-Zeilen ⇒ K5 auf der Schwelle).

### 3. Tages-Checks (je Handelstag, im Fenster)

`starting scheduler daemon` mit `llm_profile=all_m3` (nur am D1) · 0 `preflight failed` ·
0 `preflight: broker connect failed … retry`-Warnungen · erster Datensatz in `data/state/llm_io.jsonl`
nach 09:00 · 0 `claude-*`-Records seit dem Start in `data/state/llm_usage.json` · vier Units `active` ·
`data/state/KILL` **leer oder nicht vorhanden**.

## Vor dem Start zu bauen (P16, sonst ist v5 nicht vollstreckbar)

| # | Task | Warum | Größenordnung |
|---|---|---|---|
| **P16-1** | **K6b-Evaluator** (`evaluate_k6b`): je Handelstag `exempt_calls ≤ 200` **und** `exempt_tokens ≤ 800 000`; Verdikt PASS/FAIL je Tag, Maximum ⇒ Gesamtverdikt | ohne Evaluator bleibt K6b „grün ohne Messung" (F8) | 1 Evaluator + 2 Schwellen-Konstanten + 3 Tests (P16 28 → 31) |
| **P16-2** | **`--prereg v6`** (eine Zeile + Preset): `reported_only = ()`, damit **K3/K4 im Gesamtverdikt** gefaltet und im Exit-Code enthalten sind | mit `--prereg v5` bleiben K3/K4 „nur berichtet" ⇒ der Exit-Code deckt nicht alle Kriterien ab | 1 Preset + 1 Test |
| **P16-3** | Review der beiden Punkte (Muster AK22, Claude Code/Opus) + Lock (`status: locked`) + **Push** | T23 + `HEAD == origin/main` (das Start-Skript prüft das) | — |

**Falls P16-1/P16-2 bis zum Start nicht fertig sind:** der Start ist **nicht** verboten — dann gilt
ersatzweise: **K3/K4 und K6b werden manuell aus dem Payload bewertet** (alle drei Werte stehen im
JSON: `criteria.3`, `criteria.4`, `criteria.6.exempt_calls_per_day` / `exempt_tokens_per_day`), und
der Exit-Code des Reports deckt **nur** die übrigen Kriterien ab. Das ist **im Bericht zu
schreiben**, sonst ist der Lauf nicht voll bewertet.

## FAIL-Regel

Unverändert: Befund → Fix-Step **innerhalb Phase 17** → neue Vorregistrierung **v6** (mit
Begründung) → neuer Lauf. **Kein** Kriterium wird gelockert (T3/T23).

- Ein FAIL an **K1** oder **K5** ist operativ: beide Grenzen werden von einem Netz-/Backoff-Ereignis
  berührt (siehe „Betriebsprozeduren"). Ein FAIL an **K2/K8/K11** ist ein Liveness-/Infrastruktur-Befund
  (Reboot, Netzausfall, Unit tot). Ein FAIL an **K10/K12** ist ein Modell-/Verfügbarkeitsbefund
  (Regression gegen G1/G2 oder gegen die Cap-Werte der Debatte).

## Report-Befehl (Operator, nach D10)

**Schritt 1 — Journal-Export:**

```bash
cd /home/trading-bot/trading-bot
journalctl --user -u tradingbot-scheduler.service -u tradingbot-recorder.service \
  -u tradingbot-discovery.service -u tradingbot-webui.service \
  --since "2026-11-23 00:00" --until "2026-12-05 00:00" -o short-iso --no-pager \
  > data/reports/journal_2026-11-23_to_2026-12-04.txt
```

**Schritt 2 — Report:**

```bash
phase1_broker_wrapper/.venv/bin/python phase16_activation/scripts/autonomy_report.py \
  --prereg v6 --from 2026-11-23 --to 2026-12-04 --summary \
  --journal-file data/reports/journal_2026-11-23_to_2026-12-04.txt \
  --expect-llm-profile all_m3 --expect-no-capped-calls \
  --exempt-model MiniMax-M3 \
  --exempt-model MiniMax-M3.1-Flash \
  --reports-dir data/reports
```

**Exit-Code:** 0 = PASS · 1 = FAIL · 2 = ERROR. (`--prereg v6` setzt `reported_only: []`; solange
P16-2 nicht gebaut ist, `--prereg v5` verwenden und K3/K4/K6b von Hand bewerten.)

## Offene Entscheidungen des Nikingers

| # | Entscheidung | Empfehlung dieser Session (gemessen) | Alternativen und ihre Kosten |
|---|---|---|---|
| **D-2** | **K6-Einheit** für den 10-Tage-Lauf | **(c) Abo-Call-Quote** als **K6b** (≤ 200 Calls/Tag, ≤ 800 000 Tokens/Tag), **K6 (a) bleibt** formal stehen. Messgrundlage: `-S3` Mi 93 Calls/292 152 Tokens · Do 63/215 322 · Fr 131/396 535 ⇒ die Schwelle ist die gemessene Spitze + Reserve. K12 trägt die Verfügbarkeit (Mi 4,7 % Ausfälle, Serie max 1). | (a) allein = **grün ohne Messung** (0 Nicht-Ausnahme-Calls) · (b) Euro-Cap = ebenfalls grün ohne Messung (Abo ⇒ 0 €) · (d) K6 entfällt ⇒ K6b wäre die **einzige** Dollar-/Call-Größe |
| **Modell** | **M3 oder M3.1-Flash** | **M3 bleibt.** Belege: `MiniMax-M3.1-Flash` hat in `phase4_research/research/models.py` **keine Preiszeile** (`check_llm_profile` verweigert den Start: „model has no price line") · die Doku notiert für Flash „Thinking cannot be turned off" (400) ⇒ das G1-Limit (32 768, weil M3 denkt) und das G2/G2b-Cap (240 s / 24 000) sind **nicht** auf Flash übertragbar · im `-S3` lief M3 mit 41 Instincts, 0× `finish_reason=length` (K10 PASS) · Judge-Freigabequote Mi 4/13 (31 %), Do 5/8 (63 %) — **n = 13 und 8** ⇒ keine Qualitätsaussage, die einen Wechsel trägt | Flash = 1 Preiszeile + neuer Rollen-Smoke + **Neubaseline** von G1/G2 ⇒ zwei neue Variablen unmittelbar vor dem 10-Tage-Lauf. Der Modellvergleich ist ein **Offline**-Thema (Review), kein Live-Konfig-Wechsel |
| **Startdatum** | Beginn des 10-Tage-Laufs | **Mo 2026-11-23, 07:30** (D1–D10 = Mo 23.11.–Fr 04.12.2026). Erste Woche vollständig nutzbar; der Sa-05-12.-Wochenlauf liegt hinter dem Fensterende, der Sa-28-11.-Wochenlauf **im** Fenster (⇒ Marker) | Verschiebung um eine Woche ⇒ Fenster Mo 30.11.–Fr 11.12.2026, Marker entsprechend; dann rückt der 10-Tage-Lauf hinter den eurofleet-Wochenlauf vom Sa 28.11. (⇒ kein Marker am Anfang nötig, aber ein weiterer am Ende) |

## Antworten an eurofyx-fleet (4a/4b/4c)

Vollständig in [`../docs/concepts/tradingbot_an_eurofleet_2026-11-12.md` §9](../docs/concepts/tradingbot_an_eurofleet_2026-11-12.md).
Kurz: **(4a)** Im Fenster des 10-Tage-Laufs wird VM 201 **gar nicht angefasst** (kein Patch, kein
Reboot, kein Neustart einer `tradingbot-*`-Unit) — der `-S3`-Text sagt „Ein VM-Reboot = K1 FAIL".
**(4b)** Der Marker `data/state/QUIET_WINDOW` wird **vor** dem Start gesetzt (`from`
2026-11-23T00:00:00+01:00, `until` 2026-12-05T06:00:00+01:00) und nach dem Lauf von der Bot-Session
entfernt. **(4c)** Ausführer-Sitzungen auf dem **geteilten** MiniMax-Key sind im Bot-LLM-Fenster
(Handelstag 09:00–18:00 Berlin) untersagt; außerhalb davon (Nachts, Wochenenden, Feiertage) und
jederzeit mit anderem Key/Provider sind sie erlaubt.

## Aktiv-Block (vom Operator am Starttag **vor 09:00** einzutragen — *Eintragung*, kein Edit)

| Feld | Wert |
|---|---|
| **Start** | *(einzutragen)* — `starting scheduler daemon (account=demo, max_trades=5, daily_loss_cap=1800.0, cycle=5min, llm_profile=all_m3).` |
| **D1 / D10** | Mo 2026-11-23 / Fr 2026-12-04 |
| **HEAD-Commit beim Start** | *(einzutragen)* |
| **Offene Position bei Start** | *(einzutragen)* — `trade_outcomes` OPEN · `execution_state.json` OPEN/PENDING |
| **`QUIET_WINDOW` gesetzt** | *(einzutragen)* — `from`/`until`/`set_by` |
| **`data/state/KILL`** | *(einzutragen)* — muss beim Start **leer** sein |
| **Vorregistriert** | *(einzutragen)* — Exec-Session #24 / Review / T23-Freigabe; Lock = der Commit, der `status: locked` setzt |

## Was diese Vorregistrierung **nicht** prüft

- **Kein** Profit, keine Win-Rate, kein P&L.
- **Keine** Bewertung der Modellqualität (nur berichtet: Judge-Quote, Offline-Review).
- **Keine** WebUI-Aliveness (nur Sichtung).
- **Keine** Änderung der Hard Rules (Demo-only, VETOs, Force-Trigger bei negativem Tages-PNL).
- **Keine** Prüfung des Ausführer-Verhaltens (Fremdquelle: MiniMax-Konsole).
