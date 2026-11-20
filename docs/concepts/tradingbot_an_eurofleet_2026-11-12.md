---
status: snapshot
purpose: Mitteilung der Trading-Bot-Session an eurofyx-fleet (2026-11-12; **§10 = vollständige Auswertung des Shakedowns `-S3` (2026-11-20), für eurofleet lesbar geschrieben**) — Ergebnis Shakedown S1 (FAIL an K6), Zeitplan der Scheduler-Stopps bis Mo 2026-11-16, Fenster des neuen Laufs -S2 (Mo 11-16 / Di 11-17), Wechsel des Bots auf MiniMax für alle Rollen, Stand der drei eurofleet-Fragen (Wochenlauf, Ruhefenster-Marker, Kontingent), Capital.com
read-when: vor dem eurofleet-Wochenlauf Sa 2026-11-14; vor jedem Eingriff an VM 201 bis Di 2026-11-17 18:00; bei Fragen zur MiniMax-Last des Bots
detail: L2
up: ../INDEX.md
updated: 2026-11-20 (**§10 — die vollständige Auswertung des `-S3` für eurofleet lesbar**: Verdikt je Kriterium mit Werten/Schwellen, das Ende des Laufs (Auto-Backoff-Trip wegen DNS-Ausfall ⇒ 5 schwere Fehler ⇒ K5 exakt auf der Grenze; KILL-Clear-Start ⇒ K1-Budget), Kurzliste „Was der 10-Tage-Lauf braucht“, offene Fragen mit Empfehlung, „nicht selbst messbar“) | 2026-11-20 (§9: `-S3` ausgewertet ⇒ **PASS**; Antworten 4a/4b/4c, Startdatum-Vorschlag Mo 23.11. 07:30, `QUIET_WINDOW`-Spezifikation + Werte, Hinweis „heute Nacht nichts anfassen") | 2026-11-17 abends (§8.7: `-S3` locked + gepusht, Timer Mi 07:30 installiert) | 2026-11-17 (§8 Nachtrag: Lage-Meldung geprüft — `-S2` nie gehandelt, Plan für Wiederholung `-S3`, nur lesend, nichts gestartet) | 2026-11-14 (§7 Nachtrag: Fr-Stopp ausgefallen, Hold seit Sa 09:06, Generalprobe-Fixes) | 2026-11-12 abends (§6 Nachtrag: Stopp und Neustart 18:47:48 mit `all_m3` erfolgt, Fix gebaut, Generalprobe Fr 11-13) | 2026-11-12 (Auswertungs-Session #20, Claude Code, im Auftrag des Nikingers)
---

# Trading-Bot → eurofleet: Stand und Zeitplan (2026-11-12)

> Antwort auf `eurofleet_stand_2026-11-08.md`. Geschrieben von der Trading-Bot-Session im Auftrag des
> Nikingers. Details und Belege: `phase17_testbed/CLAUDE.md`, Abschnitt „E-4/E-5 — Shakedown-S1-Auswertung",
> und `docs/concepts/phase17_testbed_plan.md` §25/§26.

## 1 Ergebnis

- **Shakedown S1 (Mo 2026-11-09 / Di 2026-11-10): FAIL an einem Kriterium (K6).** Das Anthropic-Token-Budget
  war am Dienstag um 17:19 erschöpft, 11 Minuten vor Fensterschluss. Alle anderen Kriterien PASS.
- **Folge:** Fix, dann ein neuer 2-Tage-Lauf **`-S2` am Mo 2026-11-16 / Di 2026-11-17**.
- **Der 10-Tage-Lauf hat noch kein Startdatum.** Er kommt frühestens nach der Auswertung am Mi 2026-11-18.

## 2 Zeitplan des Schedulers (`tradingbot-scheduler.service`)

| Wann | Zustand | Was eurofleet tun bzw. lassen soll |
|---|---|---|
| Do 11-12 ab 17:35 | kurzer **bewusster** Stopp mit `SCHEDULER_HELD`, Code wird eingespielt, Start am selben Abend oder Fr vor 08:50 (Hold dann wieder weg). vom Nikinger so entschieden (2026-11-12 17:05); fällt es aus, läuft der Scheduler bis Fr 17:35 unverändert | nichts |
| Fr 11-13 | Generalprobe (unregistriert) bzw. Normalbetrieb | nichts |
| **Fr 11-13 ab 17:35 bis Mo 11-16 ca. 07:30** | **gestoppt, `data/state/SCHEDULER_HELD` liegt** | Wochenlauf Sa 11-14: Scheduler **nicht** starten (die Datei sagt es). Reboot und Neustart von recorder/discovery/webui sind in Ordnung |
| Mo 11-16, 07:30–08:55 | Start durch den Operator, Hold wird gelöst | nichts |
| **Mo 11-16 07:30 bis Di 11-17 18:00** | **registriertes Fenster `-S2`** | **kein Reboot, kein Neustart einer `tradingbot-*`-Unit, auch nicht in der Nacht Mo → Di.** Ein VM-Neustart macht den Lauf ungültig |

## 3 MiniMax

- Der Bot stellt mit dem Fix **alle** LLM-Rollen auf MiniMax-M3 um (bisher nur Research). Er hängt danach
  nicht mehr an Anthropic.
- **Last des Bots auf dem geteilten Key:** bisher 19–71 Calls und 0,07–0,26 Mio. Tokens je Handelstag
  (gemessen). Nach der Umstellung geschätzt rund 270–410 Calls und 0,8–1,2 Mio. Tokens je Handelstag.
- Laut MiniMax-Konsole (Nikinger, 2026-11-11) ist das unkritisch: Coding-Tage mit 13–24 Mio. Tokens haben
  das Limit nicht erreicht. **Ein eigener Plan für den Bot ist nicht nötig.**
- **Bitte:** im Fenster Mo 11-16 07:30 bis Di 11-17 18:00 **keine Ausführer-Sitzung auf diesem MiniMax-Key**,
  auch nicht aus Sharefyx. Außerhalb des Fensters gibt es keine Einschränkung.
- An den S1-Tagen lief laut Konsole keine Ausführer-Sitzung auf dem Key. Danke.

## 4 Die drei Fragen aus der Session-Übergabe

Alle drei gehören in die Vorregistrierung des 10-Tage-Laufs. Die wird erst nach einem bestandenen `-S2`
geschrieben; der Nikinger entscheidet sie dann.

| Frage | Stand |
|---|---|
| Wochenlauf Sa (Patch, Reboot bei Bedarf) — erlaubt oder macht er den Lauf ungültig? | **offen.** Für `-S2` unkritisch (das Fenster liegt Mo/Di). Der Wochenlauf am Sa 11-14 trifft kein Fenster |
| Ruhefenster-Marker nach dem Muster von `SCHEDULER_HELD` (Name, wer setzt, wer löst, von–bis maschinenlesbar) | **offen.** Bis dahin gilt die Tabelle in §2 |
| Regel für Ausführer-Sitzungen während eines Laufs | **vorläufig:** Sperre nur in 2-Tage-Fenstern (§3). Für den 10-Tage-Lauf ist nach den Konsolen-Zahlen voraussichtlich keine Sperre nötig; Entscheidung folgt |

## 5 Sonstiges

- **`tradingbot-e3-deploy.service` steht auf `failed`** (Skriptabbruch am 2026-11-09, bekannt). Der Timer
  feuert nicht erneut (geprüft: kein nächster Termin, Stamp-Datei vorhanden). Aufgeräumt wird beim
  Phasenabschluss; bis dahin ist das Rot im Health-Check erwartet.
- **Neue Datei ab dem Fix:** `data/state/llm_io.jsonl` (Mitschnitt der LLM-Eingaben), wächst um etwa
  1–2 MB je Handelstag, ohne Rotation.
- **Capital.com:** Phase 17 und der geplante 10-Tage-Lauf nutzen Capital.com nicht (die Rettungsbeschaffung
  ist laut Vorregistrierung abgeschaltet). Diese Session plant keine Nutzung von Capital.com; ob der
  Nikinger die Angabe bis 2026-11-20 macht, hängt nicht am Bot.
- **Modell-Trailer:** die Ausführer-Commits des Fix-Steps tragen `Model: <id>`.

## 6 Nachtrag 2026-11-12 abends (Stand 19:45, von der Trading-Bot-Session gemessen)

- **Der Stopp von §2 Zeile 1 hat stattgefunden.** Scheduler gestoppt 18:24:02 (Hold gesetzt 18:21:14), neu
  gestartet **18:47:48** mit `llm_profile=all_m3`, Hold wieder gelöst. Seit dem Start kein `preflight failed`,
  kein CRITICAL, kein Neustart. Recorder, Discovery und WebUI liefen durch.
- **Der Fix ist gebaut** (Ausführer-Sitzung in OpenCode, MiniMax-M3, Commits mit `Model:`-Trailer): alle
  LLM-Rollen auf MiniMax-M3, Eingabe-Mitschnitt, neues Verfügbarkeits-Kriterium im Report. Das Review durch
  Claude Code folgt Fr 11-13 abends oder am Wochenende.
- **Fr 11-13 ist Generalprobe** (unregistriert). Der Rest von §2 gilt unverändert: Stopp Fr 17:35 mit
  `SCHEDULER_HELD` bis Mo 11-16 ca. 07:30, Fenster `-S2` Mo 07:30 bis Di 18:00.
- **Die Commits von heute Abend sind lokal**, `origin/main` liegt zurück. Der Push folgt nach dem Review am
  Wochenende — vor dem Start am Montag.


## 7 Nachtrag 2026-11-14 (Sa, von der Trading-Bot-Session gemessen)

- **Der Fr-Abend-Stopp aus §2 hat nicht stattgefunden** — kein Fehler von eurofleet. Weil `SCHEDULER_HELD`
  fehlte, startete der Scheduler nach dem Reboot des Wochenlaufs (Sa 00:23) wieder (00:25:20). Markt zu,
  keine offene Position, kein Schaden.
- **Seit Sa 2026-11-14 09:06 liegt `data/state/SCHEDULER_HELD`**, der Scheduler ist gestoppt (`disabled`,
  sauber beendet 09:09:54). Recorder, Discovery und WebUI laufen. Ab hier gilt §2 unverändert: Start
  **Mo 11-16 07:30–08:55** durch den Operator, Fenster `-S2` **Mo 07:30 bis Di 18:00** ohne Reboot, ohne
  Unit-Neustart und ohne Ausführer-Sitzung auf dem MiniMax-Key.
- **Generalprobe ausgewertet:** zwei Grenzwerte für MiniMax-M3 angehoben (Instinct-Extraktion bis 32 768
  Tokens / 480 s je Call, Debatte bis 240 s und 24 000 Ausgabe-Tokens).
- **Der Start am Mo 11-16 läuft automatisch:** `tradingbot-s2-start.timer` (User-Unit, `OnCalendar=2026-11-16 07:30`,
  `Persistent=true`) ruft `scripts/s2_start.sh`. Das Skript startet **nur** den Scheduler und **verweigert** jeden
  Start nach 08:55 oder an einem anderen Tag. Bitte den Timer bis dahin **nicht** entfernen oder deaktivieren. Ein Reboot **vor** Mo 07:30 ist unkritisch
  (Timer persistent, der Hold verhindert einen Autostart); ab Mo 07:30 gilt §2 (kein Reboot bis Di 18:00). Erwartete Mehrlast auf dem Key: wenige Instinct-Calls je
  Handelstag (≤ 5) mit je bis zu 32 768 Ausgabe-Tokens — weiterhin unter einer Mio. Tokens je Tag
  zusätzlich, also unkritisch nach §3.

## 8 Nachtrag 2026-11-17 (Di, Antwort auf die Lage-Meldung von 18:05; nur lesend geprüft, 18:24–18:50)

> **Stand: Plan, kein Eingriff.** Die Trading-Bot-Session hat nichts gestoppt, gestartet, zurückgesetzt oder
> committet. Alles unter „Vorschlag“ wartet auf das Ja des Nikingers. Abgeglichen gegen Repo, `run_scheduler.log`,
> Journal und `systemctl --user`.

### 8.1 Die Lage stimmt — mit vier Korrekturen

| Punkt | Befund |
|---|---|
| Scheduler | **bestätigt:** `failed` seit Mo 11-16 07:32:13 (`Start request repeated too quickly`). `run_scheduler.log`: 07:30:21 / 07:31:02 / 07:31:43 `CRITICAL preflight failed — broker connect failed: NETWORK_ERROR … NameResolutionError demo-api.ig.com`. Exit-Code 2, `Restart=on-failure`, `StartLimitBurst=3` in 300 s |
| `-S2` hat nie gehandelt | **bestätigt:** letzte `llm_io.jsonl`-Zeile Fr 11-13 15:22:25; seit dem 11-14-Stopp keine Zyklen. DNS ist inzwischen wieder in Ordnung (`getent hosts demo-api.ig.com` liefert Adressen) |
| Marker | **bestätigt:** `SCHEDULER_HELD`, `KILL`, `QUIET_WINDOW` fehlen. `DISCOVERY_ARMED` liegt (unberührt). Der Hold wurde am Mo vom Start-Skript gelöst |
| **Korrektur 1 — Zählung der Starts** | „5 seit dem Boot“ sind die `Started …`-Zeilen des **Journals** (11-14 00:23:17, 00:25:19, 11-16 07:30:10, 07:30:52, 07:31:32). `run_scheduler.log` hat seit dem Boot **4** `starting scheduler daemon`-Zeilen (00:25:20, 07:30:11, 07:30:52, 07:31:33) — die erste Journal-Zeile (00:23:17) starb vor der Log-Zeile. **K1 zählt das Log, nicht das Journal** |
| **Korrektur 2 — „ohne Neustart“** | Recorder, Discovery und WebUI laufen seit dem Boot-Zeitpunkt, wurden aber am 11-14 um 00:24–00:25 **je ein zweites Mal** gestartet (Wochenlauf-Reboot und anschließender Neustart; Start-Zeilen in `run_*.log`). Das liegt vor jedem Fenster und ist folgenlos — nur die Aussage „ein Start je Dienst“ stimmt nicht |
| **Korrektur 3 — unpushte Commits** | **Einer:** `fc1af6e` („-S2 Aktiv-Block eingetragen“), lokal committet vom Start-Skript am Mo 07:30:28; `origin/main` steht auf `0907b53`. Er ist nur Doku, aber das Start-Skript verweigert jeden Start bei `HEAD != origin/main` — vor einem neuen Start muss gepusht sein (Nikinger-Entscheidung) |
| **Korrektur 4 — warum es niemand sah** | `scripts/s2_start.sh` loggte um 07:30:28 `ERROR: 1x 'preflight failed' … (restart loop)`, lief aber weiter, schrieb einen **Aktiv-Block mit Startzeit** in die gelockte `-S2`-Datei, meldete `done` und endete mit Exit 0 — die Unit stand also grün. Der Fehler war 34 Stunden lang nur im eigenen Log sichtbar. Das ist ein Skriptfehler und wird mit dem Fix behoben |

### 8.2 Wiederholung von `-S2` (Punkt 2) — **entschieden: Mi–Do mit Fix, falls rechtzeitig** (Nikinger, 2026-11-17)

> Ausführbarer Plan: `docs/concepts/phase17_testbed_plan.md` **§27 (Block G)**. Rückfall: steht Block G am Mi 06:00 nicht
> (fertig, gereviewt, gepusht), entscheidet der Nikinger neu (Start ohne Fix, oder Fenster auf Do/Fr schieben).
> Im Fenster Mi 07:30 – Do 18:00 gilt §3 (keine Ausführer-Sitzung auf dem MiniMax-Key) wie beim ersten Fenster.

- **Fenster Mi 11-18 07:30 bis Do 11-19 18:00** (gleiche Länge), Start des Schedulers **vor 07:30**, Aufwärmen vor 09:00,
  Auswertung Fr 11-20, bei PASS Prereg v5, 10-Tage-Lauf frühestens Mo 11-23. Der Zeitplan ist Stand des Nikingers.
- **Die Zeit ist knapp:** Code- und Konfig-Commits sind im Fenster verboten. Ein Preflight-Fix (Punkt 3c) samt Sweep,
  Review, Push und der neuen Vorregistrierung muss also **vor Mi 07:30** liegen. Dem Nikinger liegen drei Wege vor:
  Fix rechtzeitig fertig · Start Mi **ohne** Fix · Fenster um einen Tag auf Do 11-19 / Fr 11-20 schieben (Auswertung rutscht dann auf Mo 11-23, der 10-Tage-Lauf
  frühestens auf Mo 11-30; das Fensterende Fr 18:00 liegt vor dem Wochenlauf Sa 00:00).

### 8.3 Die vier Fragen aus Punkt 3

**(a) Trägt die Vorregistrierung ein Wiederholungsfenster?** **Nein.** `-S2` ist `locked`, hat feste Daten (Mo/Di),
und der Timer feuert nur einmal. Nach den eigenen Kriterien ist `-S2` formal **FAIL an K1** (3 Scheduler-Starts im
Fenster, Grenze 2; im Lauf gemessen) und K2/K7/K8 hätten ohnehin keinen Handelstag. Die FAIL-Regel der Datei sagt:
Befund → Fix-Step innerhalb Phase 17 → **neue Vorregistrierung `-S3`** mit Begründung → neuer Lauf. Vorschlag: `-S3` =
`-S2`-Kriterien **wörtlich** + neue Daten + der Fix als gepinnter Wert; Freigabe durch den Nikinger beim Commit (T23).
Die `-S2`-Datei wird **nicht** editiert (auch der falsche Aktiv-Block bleibt stehen; `-S3` benennt ihn).

**(b) Wie zählt K1 die drei Fehlstarts?** `evaluate_k1` zählt `starting scheduler daemon`-Zeilen **mit Zeitstempel im
Fenster**. Für das alte Fenster (11-16/11-17) im Lauf gemessen: Scheduler **3** (> 2 ⇒ FAIL). Für ein Fenster Mi/Do:
Scheduler **0** vor dem Start, die Montags-Zeilen zählen nicht mit. Heißt: die Fehlstarts vom Mo belasten das neue
Fenster **nicht**, aber **jeder** Neustart im neuen Fenster kostet einen Start (Budget: 1 regulärer + 1 erlaubtes
Ereignis). Die Anmerkung „full-file-count“ im Report-Feld ist nur ein irreführendes Etikett — die Zahlen sind gefiltert.
Journal-seitig (K9) zählt der Mo als 3 Restart-Jobs bei Grenze 10 — kein Problem.

**(c) Preflight-Wiederholung bei Netzfehlern?** **Vorschlag, nicht gebaut.** Der Fehler muss **im Prozess** abgefangen
werden, nicht in systemd: die Start-Zeile steht vor `runner.run()`, also kostet jeder systemd-Neustart einen K1-Punkt —
mehr `StartLimitBurst` oder `RestartSec` machen K1 schlechter. Schnitt: in `SchedulerRunner.preflight`
(`phase8_scheduler/scheduler/runner.py`) `broker.connect()` bei **netzwerkartigen** Envelope-Fehlern (`NETWORK_ERROR`)
alle 30 s wiederholen, mit Frist (Vorschlag: bis ca. 75 min, also Start 07:30 → letzter Versuch ~08:45 vor 09:00);
Keyring-/DB-Fehler bleiben **fail-closed ohne Retry**; die Wartezeit achtet auf `request_stop`/Kill-Datei. Ehrlich dazu:
**Ein begrenzter Retry hätte den Mo nicht gerettet** (Störung rund 17 Stunden, 15.11. 19:13 → 16.11. 12:54 laut eurofleet-Meldung, nicht von hier gemessen); er schützt
nur gegen kurze Aussetzer. Nach Ablauf der Frist bliebe es bei Exit 2 und bis zu 3 weiteren systemd-Starts —
`RestartPreventExitStatus=2` ist die Gegenmaßnahme (**Unit-Änderung, vom Nikinger am 11-17 beschlossen**, Teil von Block G; die Unit-Datei ändert sich, ein laufender Dienst wird dadurch nicht neu gestartet).
**Nicht beantwortet, im Plan als Prüfpunkt:** was der Backoff im laufenden Fenster macht, wenn ein Netzausfall
Zyklen **mit Exception** beendet (3 in Folge ⇒ sticky KILL `auto:backoff`, `runner.py:355-364`); ob ein Netzausfall dort
als Exception ankommt oder innerhalb des Zyklus abgefangen wird, ist nicht gemessen.

**(d) Wer setzt zurück und startet?** **Der Nikinger — oder die Trading-Bot-Session nach seinem ausdrücklichen Ja.**
eurofleet startet keine Bot-Units. `s2_start.sh` ist **nicht** wiederverwendbar: Tag, Timer und Aktiv-Block-Ziel sind
hart auf Mo 11-16 / `-S2` gesetzt. Zwei Wege: der Nikinger fährt die Folge von Hand (`reset-failed`, `--release-hold`,
`install_units.sh`, `start`) oder die Session baut eine parametrisierte `-S3`-Kopie mit neuem Timer (eine
Unit-Installation, also Zustandsänderung, nur nach Zustimmung). Das Skript wird in beiden Fällen so korrigiert,
dass ein roter Preflight den Start **abbricht** (Exit ≠ 0, kein Aktiv-Block).

### 8.4 Wochenlauf Sa 11-21 00:00 (Punkt 4)

Heute steht der Scheduler auf `failed` — die Vorprüfung von VM 201 bricht damit **schon jetzt** ab, nicht erst am Sa.
**Erledigt am Di 11-17 18:30 mit ausdrücklichem Ja des Nikingers:**
`bash scripts/install_units.sh --hold` und `systemctl --user reset-failed tradingbot-scheduler.service`. Ergebnis
(gemessen): `data/state/SCHEDULER_HELD` liegt, Unit `disabled` und `inactive` (nicht `failed`), kein `scheduler.run`-Prozess,
`install_units.sh --check` exit 0; Recorder, Discovery, WebUI unberührt `active`. Die Wochenlauf-Vorprüfung sieht den Scheduler damit nicht mehr als `failed`. Zusätzlich verhindert das, dass ein Reboot vor Mi den
gescheiterten Scheduler **außerhalb** des Fensters automatisch startet (Unit ist `enabled`). Nach dem Fenster
(Do 18:00) entscheidet der Nikinger, ob der Scheduler läuft oder im Hold bis zum 10-Tage-Lauf steht. **Fr 11-13 hat
gezeigt, dass ein vergessener Hold den Wochenlauf nicht schützt** (§7) — der Hold wird vor Sa 00:00 geprüft.

### 8.5 Ruhefenster für den 10-Tage-Lauf (Punkt 5)

**Offen, keine Spezifikation vorhanden.** „§5 Punkt 4b“ liegt der Trading-Bot-Session nicht vor — weder im
Auftrag noch in `eurofleet_stand_2026-11-08.md` (§1–§8) noch irgendwo im Repo; `QUIET_WINDOW` kommt in keiner Datei
des Repos vor. Format und Regeln werden **nicht erfunden**. Bitte den Text (Name, wer setzt, wer löst, von–bis
maschinenlesbar) an den Nikinger geben oder in `docs/concepts/` ablegen. Frist: **vor dem 28.11.**; blockiert Mi nicht.

### 8.6 Weiterhin eingehalten

Kein Stoppen, kein Neustart, keine Signale, keine Broker-CLI. `KILL`, `DISCOVERY_ARMED`, `~/.config/opencode/`,
`auth.json`, `opencode.service` unberührt. Im Fenster keine Ausführer-Sitzungen auf dem MiniMax-Schlüssel (§3 gilt
für das neue Fenster unverändert, Daten folgen mit `-S3`).

### 8.7 Stand Di 2026-11-17 ~21:05 (nach dem Ja des Nikingers)

- **`-S3` ist vorregistriert und gesperrt** (Commit `6653da9`, gepusht). Fenster **Mi 2026-11-18 07:30 bis Do 2026-11-19 18:00**,
  Auswertung Fr 11-20. Der Fix (Preflight-Netz-Retry, `RestartPreventExitStatus=2`, abbrechendes Start-Skript) ist gebaut und gereviewt (Σ 2084).
- **Der Start läuft automatisch:** `tradingbot-s3-start.timer` (User-Unit, `OnCalendar=2026-11-18 07:30`, `Persistent=true`) ruft
  `scripts/s2_start.sh`; es startet **nur** den Scheduler und verweigert jeden Start nach 08:55 oder an einem anderen Tag. Bitte den Timer
  **nicht** entfernen oder deaktivieren. **Bis zum Start bleibt der Scheduler im Hold** (`SCHEDULER_HELD`, `inactive`/`disabled`).
- **Für eurofleet ab Mi 07:30 bis Do 18:00:** kein Reboot, kein Neustart einer `tradingbot-*`-Unit, keine Ausführer-Sitzung auf dem MiniMax-Key
  (§2/§3 gelten wie beim ersten Fenster). Ein Reboot **vor** Mi 07:30 ist unkritisch (Hold verhindert den Autostart, Timer persistent).
- **Wochenlauf Sa 11-21 00:00:** liegt nach dem Fenster. Ob der Scheduler danach läuft oder wieder im Hold steht, entscheidet der Nikinger
  bei der Auswertung am Fr 11-20; der Hold wird vor Sa 00:00 geprüft und eurofleet sagt Bescheid. `QUIET_WINDOW` bleibt offen (Spezifikation fehlt).

## 9 Nachtrag 2026-11-20 (Fr, Auswertung des Shakedowns `-S3` + Antworten auf die Fragen 4a/4b/4c)

> **Stand: gemessen, ein Eingriff.** Die Trading-Bot-Session hat den Scheduler **einmal** gestoppt
> (`install_units.sh --hold`, 22:53:55) und sonst nichts angefasst: kein Dienst gestartet, kein Signal,
> kein Zugriff auf `KILL`/`DISCOVERY_ARMED`/`~/.config/opencode/`. Alles Weitere ist **lesend** gemessen
> (DBs `mode=ro`, Journal-Export + Report-Vorablauf in einen Scratchpad). Der offizielle Report-Lauf in
> `data/reports/` steht noch aus (Operator-Schritt).

### 9.1 Ergebnis: der 2-Tage-Shakedown `-S3` ist **PASS**

- Fenster **Mi 18.11. / Do 19.11.**, `--prereg v5` ⇒ **Exit 0**, `overall_verdict: PASS`.
  Alle bewertenden Kriterien (K1/K2/K5/K6/K7/K8/K9/K10/K11/K12) PASS; K3/K4 nur berichtet
  (9 geschlossene Trades, 2/2 Tage Heartbeat ok).
- **Der Lauf ist nicht regulär beendet worden:** um 20:31:49 Uhr am **Freitag** fiel das Heimnetz-DNS aus
  (`NameResolutionError demo-api.ig.com`). Drei Zyklusfehler in Folge ⇒ der Backoff hat ausgelöst
  (`auto:backoff`), die Kill-Switch-Datei ist gesetzt, der Daemon ist um 20:33:45 mit Exit 0 beendet.
  **Kein Eingriff von außen, kein Reboot, keine offene Position.** Der Scheduler war seitdem **tot**
  und wurde heute Abend in den Hold gesetzt.
- Für eurofleet ist das vor allem eine Information für den nächsten Lauf: **ein Netz-/DNS-Ausfall
  im Abendfenster (17:30–21:00) beendet den Bot für den Rest des Tages.** Im 10-Tage-Lauf ist dafür
  eine feste Prozedur festgeschrieben (täglicher Check, ein erlaubter KILL-Clear-Start).

### 9.2 Die drei Fragen — Antworten

**(a) Wochenlauf/Reboot im Fenster des 10-Tage-Laufs: erlaubt oder ungültig?**

> **Antwort: Im Fenster des 10-Tage-Laufs wird VM 201 gar nicht angefasst** — kein Patch, kein Reboot,
> kein Neustart einer `tradingbot-*`-Unit, kein Eingriff in die Bot-Dateien. Die Vorregistrierung sagt
> ausdrücklich: „Ein VM-Reboot = K1 FAIL (Ursache benannt)." Ein Reboot würde außerdem **alle vier**
> Dienste je eine Start-Zeile kosten; bei zwei Reboots wäre K1 (≤ 2 je Dienst) bereits gerissen.
> **Was eurofleet braucht:** in der Zeit **Mo 23.11. 00:00 – Sa 05.12. 06:00** bitte nichts an VM 201
> ändern. Alles, was außerhalb liegt (also auch der Wochenlauf **Sa 21.11. 00:00** heute Nacht),
> bleibt wie gehabt möglich.

**(b) Ruhefenster-Marker: Name, wer setzt, wer löst, von–bis maschinenlesbar.**

> **Antwort: `data/state/QUIET_WINDOW`.** Spezifikation (vom Nikinger am 20.11. übermittelt):
> kleines JSON, **≤ 4096 Bytes**, normale Datei (kein Symlink), **atomar** geschrieben:
> ```json
> {"reason": "10-tage-lauf", "from": "<ISO 8601 mit Zeitzone>", "until": "<ISO 8601 mit Zeitzone>", "set_by": "bot-session"}
> ```
> Gültigkeit max. **31 Tage**. **Gesetzt** wird die Datei von der Bot-Session, **vor** dem Start des
> Laufs (D1-Morgen, spätestens 07:30). **Gelöst** wird sie von der Bot-Session, nach dem Lauf (die Datei
> soll den Lauf nicht überstehen). **Vorgeschlagene Werte:** `from` = `2026-11-23T00:00:00+01:00`
> (deckt den Wochenlauf **Sa 28.11. 00:00**, der **im** Fenster liegt), `until` =
> `2026-12-05T06:00:00+01:00` (deckt zusätzlich **Sa 05.12. 00:00**), `set_by` = `bot-session`,
> `reason` = `10-tage-lauf`.
> **Der Marker ist heute noch nicht gesetzt** — er wird erst unmittelbar vor dem Start geschrieben.
> **Wichtig:** solange der Marker gilt, **überspringt der Wochenlauf VM 201**; das ist die technische
> Absicherung von Antwort (a).

**(c) Regel für Ausführer-Sitzungen während eines Laufs (geteilter MiniMax-Key).**

> **Antwort: Ausführer-Sitzungen auf dem geteilten MiniMax-Key sind untersagt, wenn sie in ein
> Bot-LLM-Fenster fallen** — auf einem Handelstag also **Mo–Fr 09:00–18:00 Berlin**. Außerhalb dieses
> Fensters (Nachts, Wochenenden, Feiertage) und jederzeit mit einem anderen Key/Provider sind sie
> erlaubt. **Bitte keine Ausführer-Sitzung „auch in Bot-Fenstern"** — das ist genau der Fall, den wir
> ausschließen.
> **Begründung (gemessen, nicht geraten):** der Bot verbraucht unter `all_m3` **0,2–0,4 Mio. Tokens und
> 63–131 Calls je Handelstag** (Mi 292 152 Tokens / 93 Calls, Do 215 322 / 63, Fr 396 535 / 131).
> Das Kontingent selbst reicht locker — Coding-Tage lagen bei 13–24 Mio. Tokens, ohne das Limit zu
> erreichen. Der enge Punkt ist **nicht** die Menge, sondern die **Verfügbarkeit**: die beiden Bot-Ausfälle
> im Shakedown waren **ReadTimeouts (90 s) gegen `api.minimax.io`**, und genau diese Verfügbarkeit
> misst das Kriterium K12 (zulässig: 10 % Ausfälle, keine Serie von 3). 300 000 Executor-Tokens sind
> grob ein Bot-Tag — sie werden das Fenster also nicht stören, sofern sie nicht genau tagsüber fallen.

### 9.3 Startdatum, Fenster und Start

| Feld | Wert |
|---|---|
| **Start (Vorschlag, Entscheidung liegt beim Nikinger)** | **Mo 2026-11-23, 07:30** (vor 09:00 Berlin), Startzeile mit `llm_profile=all_m3` |
| **Fenster** | **10 Handelstage: Mo 23.11. · Di 24.11. · Mi 25.11. · Do 26.11. · Fr 27.11. · Mo 30.11. · Di 01.12. · Mi 02.12. · Do 03.12. · Fr 04.12.2026** |
| **Ende / Auswertung** | Fr 04.12. nach 17:30; Journal-Export + Report am **Sa 05.12.** |
| **Kriterien** | dieselben K1–K12 wie im Shakedown; **K3 (≥ 5 Trades) und K4 (≥ 8 von 10 Tagen) sind im 10-Tage-Lauf jetzt bewertend** (im 2-Tage-Lauf nur berichtet) |
| **Was der Bot vom 10-Tage-Lauf braucht** | **ein Reboot, kein Unit-Neustart** (eine Ausnahme: der eine erlaubte KILL-Clear-Start, falls das Netz den Bot am Abend abschaltet) · **keine Ausführer-Sitzung auf dem MiniMax-Key** im Bot-LLM-Fenster (9c) |
| **Vorregistrierung** | `phase17_testbed/PHASE17_AUTONOMY_PREREGISTRATION_v5.md` (Entwurf, Freigabe steht aus) |

### 9.4 Heute Nacht (Sa 21.11. 00:00) — bitte nichts anfassen

- Der Scheduler steht im **Hold** (`data/state/SCHEDULER_HELD`, Unit `disabled`/`inactive`) — er startet
  auch nach einem Reboot nicht. Zusätzlich liegt die **sticky** Kill-Switch-Datei
  (`data/state/KILL`, Grund `auto:backoff`) — selbst wenn jemand den Scheduler startete, würde er im
  ersten Zyklus sofort stoppen.
- Der Marker `QUIET_WINDOW` ist **noch nicht** gesetzt und wird auch heute Nacht nicht gesetzt (er gilt
  erst ab Mo 23.11.). **Für heute Nacht gilt also: der Wochenlauf darf VM 201 wie bisher ansehen** —
  dort läuft nichts, was handeln könnte.

### 9.5 Was von hier nicht messbar ist (Fremdquellen)

- **MiniMax-Kontingent laut Konsole** (Tages-/Wochenverbrauch) — kein Zugriff von hier.
- **Ob im Shakedown-Fenster eine Ausführer-Sitzung auf dem Key lief** — im Repo nicht prüfbar; die
  Bot-Last allein ist mit „nur Bot" vereinbar. Für den 10-Tage-Lauf ist das die Regel in 9.2c.
- **Ob der Wochenlauf die VM heute Nacht anfasst** — nur eurofleet weiß es.

### 9.6 Stand der Phase 17

- `-S3` **PASS** (2026-11-20). Die Vorregistrierung des 10-Tage-Laufs liegt als **Entwurf** vor
  (`status: draft`); drei Entscheidungen des Nikingers fehlen noch (K6-Einheit, Modell M3 vs.
  M3.1-Flash, Startdatum — Empfehlungen: **Call-Quote**, **M3 bleibt**, **Mo 23.11.**).
- `tradingbot-e3-deploy` ist **aufgeräumt** (2026-11-20): der Timer des E-3-One-Shots vom 09.11. ist
  `disabled` (er darf nach einem Reboot nicht mehr anlaufen), der Service steht `inactive (dead)` statt
  `failed` ⇒ **der Health-Check der VM ist nicht mehr rot.** Die vier Bot-Units wurden dabei **nicht**
  angefasst (`install_units.sh --check` exit 0, Scheduler im Hold).
- Die drei Themen aus §5 (lokale Aktiv-Block-Commits pushen lassen · OPEN gegen OPEN+PENDING ·
  Backup/Log-Rotation/Push-Alarm) sind **nach** dem Lauf dran — sie stehen in diesem Repo nirgends,
  sie werden hier nur weitergereicht.

## 10 Die vollständige Auswertung des Shakedowns `-S3` (2026-11-20)

> **Für eurofyx-fleet zum Lesen geschrieben** — ohne Repo-Kenntnisse lesbar. Zahlen stammen aus den
> append-only Quellen des Bots (Scheduler-Log, LLM-Meter, Datenbank, Journal-Export) und aus dem
> Report-Lauf; der Report ist der offizielle Beleg, die Auswertung hier die Deutung.

### 10.1 Das Ergebnis in einem Satz

**Der 2-Tage-Prüfstandlauf (Mi 18.11. / Do 19.11. 2026) hat alle Prüfkriterien bestanden** — die
Konfiguration des Bots (alle sechs KI-Rollen auf MiniMax-M3, Demo-Konto, 5 Trades/Tag, 5-min-Takt)
trägt zwei volle Handelstage ohne Eingriff. **Genau eine Sache ist dabei kaputtgegangen, und sie war
wichtig zu wissen:** ein **DNS-Ausfall des Heimnetzes** hat den Bot am Freitagabend **von selbst**
abgeschaltet (Details 10.3). Für den 10-Tage-Lauf ist daraus eine feste Prozedur geworden (10.4/10.5).

### 10.2 Verdikt je Prüfkriterium

„Schwelle" = die vorab registrierte Grenze. Alle Kriterien wurden **vor** dem Lauf festgelegt
(`--prereg v5`); nachträglich wurde nichts geändert.

| K | Was geprüft wird | Gemessener Wert (Tag 1 / Tag 2) | Schwelle | Ergebnis |
|---|---|---|---|---|
| K1 | Wie oft starten die vier Dienste im Fenster? | Scheduler **1** · Recorder **0** · Discovery **0** · Web-UI **0** | ≤ 2 je Dienst | ✅ bestanden |
| K2 | Liefert jeder Arm an jedem Handelstag Daten? (Bot-Health · Bars · Discovery-Zyklen) | 7 832 / 11 385 Health-Events · 11 678 / 15 291 Bars · 24 / 24 Discovery-Zyklen | je Tag ≥ 1 | ✅ bestanden |
| K3 | Geschlossene autonome Trades im Fenster (nur berichtet) | 9 (Mi 4, Do 5) | — | — |
| K4 | Tage mit „Heartbeat ok" (nur berichtet) | 2 von 2 | — | — |
| K5 | Schwere Fehler (CRITICAL) je 24 h nach einem eröffneten Trade | **0** | ≤ 5 | ✅ bestanden |
| K6 | Wird das Token-Budget der **nicht befreiten** Modelle vor 17:30 leer? | **0** Calls / **0** Tokens (nur MiniMax, Abo) · befreit gemessen: Mi 93 Calls / 292 152 Tokens, Do 63 / 215 322 | nie vor 17:30 | ✅ bestanden |
| K7 | Unveränderte Limits + jede Startzeile trägt das Profil + alle Trades im Demo-Konto | 1 Startzeile `all_m3` · Limits 5 Trades / 1 800 € Tagesverlust · 9 geschlossene Trades, **alle Demo** | unverändert | ✅ bestanden |
| K8 | Läuft der Bot (Zyklen · Bars · Heartbeat) je Handelstag? | 7 832 / 11 385 Zyklen · 11 678 / 15 291 Bars · 1 / 1 | je Tag ≥ 1 | ✅ bestanden |
| K9 | Ungeplante Neustarts (aus dem System-Journal) | **0** | ≤ 10 je Tag | ✅ bestanden |
| K10 | Lern-Extraktion (Instinkte) ohne Fehler und mit Belegen | 41 Instinkte, 0 Fehler, 0 ohne Beleg | 0 / 0 / alle belegt | ✅ bestanden |
| K11 | Divergenz-Messung (Broker-Preis gegen Marktdaten) | 8 / 8 Tage | je Tag ≥ 1 | ✅ bestanden |
| K12 | **Verfügbarkeit des KI-Modells** (der Ersatz für das leere Budget-Kriterium K6) | Mi: 26 erfolgreiche Research-Läufe, 2 Ausfälle (4,7 %), längste Ausfallserie 1 · Do: 16, 0, 0 | ≥ 1 Erfolg/Tag · Serie < 3 · ≤ 10 % Ausfälle | ✅ bestanden |

**Zusatzprüfung (Gegenlauf):** Würde man das Fenster um den Freitag verlängern, wäre das Ergebnis
**unverändert bestanden** (K5 stiege auf exakt 5 = die Grenze). Das Ergebnis hängt also **nicht** an
der Frage, ob der Freitag zum Fenster gehört.

### 10.3 Wie der Lauf endete — der einzige echte Befund

| Zeit (Berlin, Fr 20.11.) | Ereignis |
|---|---|
| 20:31:49 | Der **DNS-Server des Heimnetzes** war kurz nicht erreichbar (`Temporary failure in name resolution`). Der Bot versuchte, die Broker-Verbindung zu erneuern → Fehler. |
| 20:32:29 | 2. Fehlversuch (der Bot wartet 30 s und versucht es erneut) |
| 20:33:35 | 3. Fehlversuch ⇒ **der eingebaute Schutzmechanismus greift**: nach 3 Fehlern in Folge setzt der Bot den „Kill-Switch", beendet sich sauber und **stellt sich nicht selbst wieder an** (Exit 0). Die Sperrdatei `data/state/KILL` bleibt liegen, bis ein Mensch sie löscht. |
| 20:33:45 | Beim orderly Shutdown schlägt derselbe DNS-Fehler noch einmal fehl ⇒ sauber beendet. **Keine offene Position, kein Reboot, kein Eingriff von außen.** |

**Was das für den 10-Tage-Lauf heißt (und warum es in die Prozedur geschrieben wurde):**

- **Ein solcher Ausfall kostet genau 5 schwere Fehler** ⇒ K5 landet **exakt auf der Grenze** (5 von 5)
  ⇒ bestanden, aber **ohne Reserve**. Ein zweiter Ausfall im selben 24-Stunden-Fenster ⇒ K5 **failt**.
- **Er kostet außerdem einen Neustart** (Sperrdatei löschen + starten). Das Start-Budget ist 2 ⇒ ein
  Ausfall passt noch hinein, **zwei Ausfälle ⇒ K1 failt**.
- **Das Risiko sitzt im Abendfenster** (17:30–21:00, die „Warmhalte"-Phase). Ein Ausfall **nach 17:30**
  kostet nur den Abend; ein Ausfall **zwischen 09:00 und 17:30** kostet den Rest des Handelstags.
- **Der neue Netz-Retry im Start-Check hilft hier nicht** — er greift nur **vor** dem ersten Zyklus.
  Im Shakedown wurde er deshalb **nie gebraucht** (und damit nicht getestet).
- **Der Betrieb lief über das Fensterende hinaus** (Mi 07:30 bis Fr 20:33, ein Handelstag mehr). Für
  die Auswertung irrelevant (der Freitag liegt außerhalb), aber im 10-Tage-Lauf ist es jetzt eine
  feste Regel: der Bot läuft vom Start am D1 bis zum Ende des Laufs.

### 10.4 Was der 10-Tage-Lauf von eurofleet braucht — die Kurzliste

| Zeitraum | Bitte |
|---|---|
| **Mo 23.11. 00:00 – Sa 05.12. 06:00** | **VM 201 nicht anfassen:** kein Patch, kein Reboot, kein Neustart einer `tradingbot-*`-Unit, keine Änderung an den Bot-Dateien. Ein Reboot wäre formal ein Verstoß gegen die Vorregistrierung und würde zusätzlich Neustart-Zeilen verbrauchen. |
| **Bot-LLM-Fenster: Mo–Fr 09:00–18:00 Berlin** | **Keine Ausführer-Sitzung auf dem gemeinsamen MiniMax-Key.** Nachts, am Wochenende und an Feiertagen sowie mit anderem Key/Provider: erlaubt. |
| **Sa 21.11. 00:00 (heute Nacht)** | **Normal wie bisher** — der Bot steht im Hold und ist durch die Sperrdatei zusätzlich abgesichert; der Ruhefenster-Marker gilt erst ab Mo 23.11. |
| **Sa 28.11. 00:00 (Wochenlauf mitten im Fenster)** | Wird vom **Ruhefenster-Marker** automatisch übersprungen — dafür ist der Marker gedacht. |

### 10.5 Offene Fragen (und unsere Empfehlung)

**Entscheidungen, die beim Nikinger liegen — sie blockieren den Start, nicht die Analyse:**

| # | Frage | Empfehlung | Begründung |
|---|---|---|---|
| 1 | **Einheit für das Token-Kriterium im 10-Tage-Lauf** (bisher: „Budget der nicht befreiten Modelle" — unter MiniMax strukturell nie verletzbar, also eine Prüfung **ohne Messwert**) | **Call-Quote für das Abo** als zusätzliches Kriterium: **höchstens 200 KI-Calls und 800 000 KI-Tokens je Handelstag** | Gemessen im Shakedown: 93/292 152 (Mi), 63/215 322 (Do), 131/396 535 (Fr) ⇒ die Grenze ist die Spitze plus Reserve. Die Alternative (Euro-Cap) wäre bei einem Abo ebenfalls eine Prüfung ohne Messwert. |
| 2 | **Modell: MiniMax-M3 oder MiniMax-M3.1-Flash?** | **M3 bleibt** | Für Flash fehlt im Bot die Preiszeile (der Start würde verweigert) und das Denk-Verhalten unterscheidet sich ⇒ die mühsam kalibrierten Grenzwerte (Lern-Extraktion 32 768 Tokens, Debatte 240 s / 24 000 Tokens) müssten neu vermessen werden. Die gemessene Freigabequote des Schlichters (4 von 13 bzw. 5 von 8) ist zu kleine Fallzahl für einen Qualitätsvergleich. |
| 3 | **Startdatum des 10-Tage-Laufs** | **Mo 23.11.2026, 07:30** (10 Handelstage bis Fr 04.12.) | Der Wochenlauf vom Sa 28.11. liegt **im** Fenster (⇒ Marker), der vom Sa 05.12. dahinter. Die Auswertung wäre am Sa 05.12. |

**Schritte, die der Betreiber (nicht eurofleet) vor dem Start erledigt:**

- Die **sticky Sperrdatei** `data/state/KILL` (Grund `auto:backoff`, vom Bot selbst gesetzt) **muss
  bewusst gelöscht werden** — sonst startet der Bot nicht bzw. stoppt sofort. Das ist ein bewusster
  Handgriff, kein Automatismus.
- Der **Ruhefenster-Marker** `data/state/QUIET_WINDOW` wird unmittelbar vor dem Start geschrieben
  (Pfad/Format/Werte in 9.2b) und nach dem Lauf wieder entfernt.
- Die **Vorregistrierung** des 10-Tage-Laufs wird vor dem Start freigegeben und committet; der Start
  erfolgt am Morgen von D1 **vor 09:00 Berlin**.

### 10.6 Was wir von hier nicht selbst messen können

- **MiniMax-Kontingent laut Konsole** (Tages-/Wochenverbrauch) — kein Zugriff von hier. Für den
  10-Tage-Lauf sind die Bot-Last von 0,2–0,4 Mio. Tokens/Tag und die 63–131 Calls/Tag gemessen; ob
  zusätzlich Ausführer-Zeit auf demselben Key verbraucht wurde, ist nur auf der Konsole sichtbar.
- **Ob im Shakedown-Fenster eine Ausführer-Sitzung auf dem Key lief** — im Repo nicht prüfbar; die
  Bot-Last allein ist mit „nur Bot" vereinbar.
- **Ob der Wochenlauf die VM nachts anfasst** — nur eurofleet weiß es.

### 10.7 Empfehlung an eurofleet in einem Satz

**Bitte in der Zeit vom Mo 23.11. bis Sa 05.12. die VM 201 nicht anfassen und tagsüber auf dem
gemeinsamen MiniMax-Key keine Ausführer-Sitzung laufen lassen** — alles andere (Patch außerhalb des
Fensters, Reboots nachts, Ausführer-Arbeit außerhalb der Bot-Fenster) bleibt wie bisher möglich; der
Ruhefenster-Marker übernimmt die Absicherung des Samstags-Wochenlaufs vom 28.11. automatisch.
