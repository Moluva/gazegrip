# gazegrip

**Augen und Hände für KI-Agenten.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-6f42c1.svg)](https://modelcontextprotocol.io)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white)](https://discord.gg/M4sP3ytmFk)

[English](README.md) · [Türkçe](README.tr.md) · **Deutsch** · [Français](README.fr.md) · [Español](README.es.md) · [العربية](README.ar.md)

<p align="center">
  <a href="docs/images/gazegrip-demo.mp4"><img src="docs/images/gazegrip-demo.gif" width="900" alt="Ein KI-Agent oeffnet Discord, waehlt den Moluva-Server, oeffnet #general und markiert 14 OCR-Kaesten"></a>
</p>

*Elf Sekunden, ein reines Textmodell: Discord öffnen, Server finden, Kanal lesen, jeden markierten Kasten prüfen. [MP4 in voller Qualität](docs/images/gazegrip-demo.mp4).*

gazegrip ist ein lokaler [MCP](https://modelcontextprotocol.io)-Server, der einem
KI-Agenten Bildschirm, Maus, Tastatur und Fenster gibt. Er läuft unter Windows,
macOS und Linux, auf deinem Rechner, ohne Cloud und ohne Konto.

Der Agent braucht kein Bildmodell. OCR liefert Text mit Koordinaten, der
Windows-Barrierefreiheitsbaum liefert benannte Schaltflächen, und Template-Matching
findet Symbole. Ein reines Textmodell kann trotzdem "klicke Speichern, warte auf
den Dialog, lies das Ergebnis" ausführen.

```
[ KI-Agent ] ──MCP──> [ gazegrip ] ──> Bildschirm · Maus · Tastatur · Fenster · Zwischenablage
                                       OCR · Barrierefreiheitsbaum · Templates · Shell
```

![Ein annotierter Screenshot von gazegrip](docs/demo.png)

*Jeder OCR-Block trägt eine Nummer, damit der Agent oder ein Mensch die
Koordinaten vor dem Klick prüfen kann.*

## Was der Agent sieht

Eine Spiellobby ist ein normales Ziel. Der Agent fragt die Bedienelemente beim
Namen ab und bekommt ihre echten Grenzen zurück:

![Eine Spiellobby mit fünf markierten Zielen](docs/images/game-lobby.png)

*Play, Invite friend, der freie Gruppenplatz, der Servername und das Chatfeld.
Jeder Rahmen wurde aus dem Element selbst gemessen.*

Dieselbe Lobby hat zwei Schaltflächen mit der Aufschrift **Join**, eine für eine
Gruppeneinladung und eine für ein offenes Match. Den ersten Treffer zu nehmen
wäre ein Münzwurf:

![Zwei Join-Schaltflächen und eine Frage](docs/images/ambiguous-join.png)

*gazegrip gibt beide Zeilen zurück und fragt, welche gemeint ist. Bis zur Antwort
wird nichts angeklickt.*

Webseiten funktionieren genauso. Hier ist dieses Repository mit allen markierten
Bereichen:

![Die gazegrip-Repository-Seite mit allen markierten Bereichen](docs/images/github-repo.png)

*Kopfaktionen, Tabs, Branch-Leiste, Dateiliste, README, About, Releases und
Sprachen. Der Agent kann jeden Bereich über Label oder Index wählen.*

## Installation

Python 3.10 oder neuer. [uv](https://docs.astral.sh/uv/) ist der kürzeste Weg:

```bash
# ohne Installation starten
uvx gazegrip serve

# oder als Befehl installieren
pipx install gazegrip
gazegrip doctor
```

Vor der ersten PyPI-Version kannst du direkt aus dem Repository starten:

```bash
uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
```

`doctor` schreibt einen JSON-Bericht für Bildschirme, Cursor, Fenster,
Zwischenablage und die aktive OCR-Engine:

```json
{
  "version": "0.5.0",
  "platform": "win32",
  "checks": {
    "screen": { "ok": true, "value": [{ "index": 1, "width": 1920, "height": 1080 }] },
    "ocr": { "ok": true, "value": { "engine": "winrt", "languages": ["de"] } }
  }
}
```

`pip install gazegrip` funktioniert genauso.

## Agent verbinden

Der Befehl ist immer `uvx gazegrip serve` über stdio. `GAZEGRIP_SCOPES` in der
Umgebung wählt die Berechtigungen.

**Claude Desktop** liest `claude_desktop_config.json` unter
`~/Library/Application Support/Claude/` auf macOS oder `%APPDATA%\Claude\` unter
Windows:

```json
{
  "mcpServers": {
    "gazegrip": {
      "command": "uvx",
      "args": ["gazegrip", "serve"],
      "env": { "GAZEGRIP_SCOPES": "read,input" }
    }
  }
}
```

Unter Windows braucht der Client den vollen Pfad zu `uvx.exe`, wenn er `uvx`
nicht findet.

**Cline und Roo** lesen `cline_mcp_settings.json` mit derselben
`mcpServers`-Struktur.

**OpenCode** liest `~/.config/opencode/opencode.jsonc`:

```jsonc
{
  "mcp": {
    "servers": {
      "gazegrip": {
        "type": "local",
        "command": ["uvx", "gazegrip", "serve"],
        "environment": { "GAZEGRIP_SCOPES": "read,input" }
      }
    }
  }
}
```

**Cursor** liest `~/.cursor/mcp.json` oder `.cursor/mcp.json` im Projekt.

Für andere Clients: `uvx` mit den Argumenten `["gazegrip", "serve"]`, oder
`gazegrip serve --http --port 8000` für streamable HTTP (und SSE, wo der
Transport nicht unterstützt wird) auf `127.0.0.1`.

## Erster Lauf

Eine kleine Schleife, die in einen Editor schreibt und das Ergebnis prüft:

```
screen_info()                         # Bildschirmlayout einmal lesen
window_focus("Notepad")               # Editor nach vorn holen
type_text("Release-Checkliste")       # tippen
key_press("ctrl+s")                   # Speichern-Dialog öffnen
wait_for_window("Speichern unter", state="visible")
click_text("Speichern")               # OCR findet die Schaltfläche und klickt
wait_for_text("Release-Checkliste")
screenshot(mark="ocr", save="beweis.png")
```

Die Agent-Anweisungen im MCP-Handshake lehren diese Reihenfolge:

1. `window_focus` und `key_press`: Tastenkürzel sind der zuverlässigste Weg.
2. `ui_tree`, `ui_click` und `ui_set_value`: Elemente beim Namen ansprechen.
3. `find_text` und `click_text`: OCR, wenn es keinen Barrierefreiheitsnamen gibt.
4. `find_image` und `click_image`: Symbole und Canvas-Oberflächen.
5. `mouse_click`: rohe Koordinaten, letzte Wahl.

## Werkzeuge

Es gibt 33 Werkzeuge, alle über MCP. Die vollständige Tabelle mit allen
Parametern steht in der [englischen README](README.md#tools).

- **Sehen:** `screenshot`, `ocr`, `find_text`, `pick_text`, `ui_tree`, `ui_find`,
  `find_image`
- **Handeln:** `mouse_click`, `mouse_drag`, `mouse_scroll`, `type_text`,
  `key_press`, `window_focus`, `ui_click`, `ui_set_value`, `click_text`,
  `click_image`
- **Warten:** `wait_for_text`, `wait_for_change`, `wait_for_window`,
  `wait_for_image`, `wait_until_stable`
- **Fragen:** `ask_user`

## Warten, bis der Bildschirm so weit ist

Feste Pausen sind die übliche Ursache für unzuverlässige Oberflächenautomatisierung.
Diese Werkzeuge prüfen den Zustand und kehren zurück, sobald er sich ändert:

```json
{ "action": "wait_for_text", "text": "Gespeichert", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "Exportieren", "context": "PDF", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Notepad", "state": "focused" }
```

Bei Zeitüberschreitung kommt `ok: false, kind: "timeout"` mit `elapsed_s` und
`attempts` zurück. Der Agent kann reagieren, statt zu raten.

`wait_until_stable` ist für Menüs gedacht, die noch animiert werden. Es kehrt
zurück, wenn das Bild `quiet_s` Sekunden ruhig war. Eine halb gezeichnete Liste
erzeugt sonst fehlende oder verschmolzene OCR-Blöcke. Warten nimmt in jedem
Intervall ein frisches Bild auf, führt OCR aber nur bei geänderten Pixeln aus
(`ocr_runs`), deshalb bleibt `interval_s=0.2` günstig.

## Wenn zwei Bedienelemente gleich heißen

Jede Oberfläche kann dieselbe Beschriftung zweimal zeigen: ein "Speichern" im
Dialog und eines auf der Seite dahinter, zwei "Suchen"-Felder, ein
Schließen-Symbol auf jeder Karte, zwei "Join"-Schaltflächen in einer Lobby. Den
ersten Treffer zu nehmen ist ein Ratespiel.

Die Locator geben die Kandidaten zurück:

```python
pick_text("Exportieren")                    # found=True, ambiguous=True, zwei Zeilen
pick_text("Exportieren", context="PDF")     # eine Zeile: die mit PDF
ui_find("Speichern")                        # zwei Kandidaten: Button und Menüeintrag
find_image("icons/schliessen.png")          # jede Stelle des Symbols
```

Dann gezielt handeln:

```python
click_text("Exportieren", context="PDF")    # context muss in derselben Zeile stehen
click_image("icons/schliessen.png", index=2)
ui_click("Speichern", index=0)              # Barrierefreiheitsname plus Index
```

- `click_text`, `click_image`, `ui_click` und `ui_set_value` nutzen standardmäßig
  `require_unique=true`. Bei mehreren verschiedenen Treffern verweigern sie den
  Klick, geben `candidates` zurück und ändern nichts. `require_unique=false` ist
  nur richtig, wenn jeder Treffer akzeptabel ist.
- `context` wird in derselben sichtbaren Zeile gesucht. Das trennt zwei
  Menüeinträge mit gleichem Label. `index=N` wählt bewusst, wenn kein
  unterscheidender Text existiert.
- `find_text` liefert `rows`, `find_image` jeden Treffer, `ui_find` jedes Element
  mit Rolle und Grenzen. Der Aufrufer kann vor dem Klick wählen.
- Ein Tastenkürzel, ein Filterfeld oder ein Barrierefreiheitsname ist weiterhin
  das bessere Ziel, wenn es eines gibt.

Wenn ein Mensch anwesend ist, frag ihn. Eine Verweigerung trägt
`kind="needs_choice"` und eine fertige Frage mit einer Option pro Kandidat:

```python
click_text("Exportieren")                     # verweigert, Optionen: beide Zeilen
click_text("Exportieren", on_ambiguous="ask") # fragt und klickt die Antwort
ask_user("Welches Konto?", ["arbeit", "privat"])
```

`on_ambiguous="ask"` und `ask_user` nutzen MCP-Elicitation, wenn der Client sie
unterstützt. Sonst kommen die Optionen zurück, der Agent fragt im eigenen Chat
und versucht es mit `index=N` erneut. Ohne anwesenden Menschen ist die
Verweigerung das richtige Ergebnis.

Die vollständige Anleitung steht in
[`docs/AGENT_PLAYBOOK.md`](docs/AGENT_PLAYBOOK.md).

## Tempo und Token

Genauigkeit und Tempo geraten nur dann in Konflikt, wenn jede Prüfung den ganzen
Bildschirm neu liest. gazegrip hält einen Capture und einen OCR-Durchlauf für
`GAZEGRIP_CACHE_MS` (Standard 1000 ms) am Leben:

- `pick_text` → `click_text` → `find_text` auf unverändertem Bildschirm nutzen
  dasselbe OCR-Ergebnis und melden `cached: true`. Jede Eingabe (Klick, Taste,
  Tippen, Scrollen, Fokus) verwirft es sofort.
- Warten nimmt immer ein frisches Bild, überspringt OCR aber bei unveränderten
  Pixeln.
- Ein Wait kehrt bei der ersten erfüllten Prüfung zurück. Es gibt keine
  Mindestpause.

`GAZEGRIP_CACHE_MS=0` schaltet die Wiederverwendung ab.

### Wahrnehmung ausgeben, nicht Turns

Ein Screenshot ist ein Bild, das das Modell in jeder späteren Nachricht erneut
bezahlt. Text kostet fast nichts. Auf einem 1080p-Desktop kostet ein 1400-px-
Screenshot etwa 1.470 Token, 800 px etwa 480, ein karten großer Ausschnitt etwa
230, und dieselbe Region als OCR-Text etwa 200.

- Lies zuerst Text: `find_text`, `pick_text`, `ocr(region=...)`, `ui_find`.
- Nimm einen Screenshot für Layout, Aussehen oder Beweis, nicht vor und nach
  jeder Aktion. Schneide mit `region=` zu und begrenze mit `max_width=800..1024`.
- `screenshot(save="beweis.png", include_image=false)` schreibt Beweise für
  Menschen, ohne das Bild an das Modell zu senden.
- `ocr(compact=true)` liefert `text@x,y`-Zeilen statt voller Blöcke.
- `click_text(..., expect_text="Exportiert")` findet, klickt und prüft in einem
  Aufruf; `verified` ist der Beweis.
- `ask_user` und `on_ambiguous="ask"` machen aus einem Gleichstand eine Frage.

Die Messwerte und die ehrlichen Grenzen von OCR stehen in
[`docs/SPEED.md`](docs/SPEED.md).

## Prüfbarer Beweis

Lass nummerierte Rahmen um alles zeichnen, was OCR oder der UI-Baum gefunden hat:

```python
screenshot(mark="ocr", save="beweis.png")
```

Jeder Rahmen trägt seinen Index, und `ocr` oder `ui_tree` liefern denselben Text
und dieselben Koordinaten. Ein Mensch oder ein Bildmodell kann prüfen, ob der
Agent gleich das Richtige anklickt.

Über die CLI:

```bash
gazegrip snapshot beweis.png --mark ocr
gazegrip snapshot ui.png --mark ui --window "Notepad"
```

## Szenarien

Ein Szenario ist eine JSON-Datei mit Schritten und Zusicherungen. Einmal
ausführen, im Repository behalten, nach jeder Änderung erneut ausführen:

```json
{
  "name": "notepad tippen und prüfen",
  "defaults": { "timeout_s": 10 },
  "steps": [
    { "action": "wait_for_window", "query": "Notepad", "state": "visible" },
    { "action": "focus", "query": "Notepad" },
    { "action": "type", "text": "hallo von gazegrip" },
    { "action": "assert_text", "text": "hallo von gazegrip" },
    { "action": "screenshot", "save": "snapshots/notepad.png", "mark": "ocr" }
  ]
}
```

```bash
gazegrip run examples/notepad.json
```

`--json` liefert einen maschinenlesbaren Bericht, `--continue-on-error` macht nach
einem Fehler weiter. Ein Schritt kann `"optional": true` sein. Die Aktionen
umfassen Fokus, Maus, Tastatur, OCR, Warten, Zusicherungen, Screenshots, den
UI-Baum und Shell; die Liste steht in `ACTIONS` in
[`src/gazegrip/core/scenario.py`](src/gazegrip/core/scenario.py).

## Sicherheit

Berechtigungs-Scopes werden mit `GAZEGRIP_SCOPES` gesetzt (Standard
`read,input`):

| Scope | Erlaubt |
| --- | --- |
| `read` | Screenshots, Fensterliste, Zwischenablage lesen, OCR, UI-Baum |
| `input` | Maus, Tastatur, Zwischenablage schreiben, Fensterfokus |
| `system` | Shell-Befehle, immer mit Bestätigung |
| `files` | Dateioperationen (reserviert) |

Das Bestätigungsverhalten steuert `GAZEGRIP_APPROVAL`:

- `prompt` (Standard): riskante Aktionen zeigen einen Allow/Deny-Dialog.
- `auto`: ohne Nachfrage ausführen, nur auf vertrauenswürdigen Rechnern.
- `deny`: riskante Aktionen immer ablehnen.

Jede Entscheidung landet in `~/.gazegrip/audit.jsonl`. Getippter Text und
Zwischenablage werden standardmäßig geschwärzt; `GAZEGRIP_REDACT=0` schaltet das
ab. `GAZEGRIP_SHELL_ALLOWLIST` beschränkt `shell_exec` auf Befehlpräfixe.

> Text auf dem Bildschirm ist nicht vertrauenswürdig. Ein Agent, der eine Webseite
> lesen und Shell-Befehle ausführen kann, lässt sich zum Ausführen verleiten. Lass
> `system` beim Lesen fremder Inhalte aus und lies den Bestätigungsdialog. Siehe
> [SECURITY.md](SECURITY.md).

## Plattformen

| Funktion | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| Bildschirmaufnahme | ✅ | ✅ | ✅ |
| Maus und Tastatur | ✅ | ✅ | ✅ |
| Fensterliste und Fokus | ✅ Win32 | ✅ mit `pyobjc-framework-Quartz` | ✅ `wmctrl` oder `xdotool` |
| Barrierefreiheitsbaum | ✅ UI Automation | - | - |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |
| Live-Vorschau | ✅ | ✅ | ✅ |

Hinweise:

- **macOS** braucht Bildschirmaufnahme- und Bedienungshilfen-Berechtigung für die
  App, die gazegrip startet. Für die Fensterliste `pyobjc-framework-Quartz`
  installieren; normales `uvx` enthält es nicht.
- **Linux** unter Wayland beschränkt globale Eingabe und Aufnahme auf XWayland.
  Für vollen Umfang eine X11-Sitzung oder das Portal des Compositors nutzen.
- **Windows**: Ein nicht erhöhter Agent kann nicht in erhöhte Fenster tippen
  (UIPI), und der sichere UAC-Desktop ist absichtlich unerreichbar.

## OCR und Sprachen

gazegrip wählt die Engine automatisch (`GAZEGRIP_OCR_ENGINE=auto`):

1. **Windows OCR** (`Windows.Media.Ocr`) liest jedes installierte Sprachpaket mit
   vollem Unicode: Türkisch, Kyrillisch, Griechisch, Arabisch, Japanisch,
   Koreanisch, Chinesisch und mehr. Kein Modelldownload. Weitere Sprachen unter
   *Einstellungen → Zeit und Sprache*.
2. **RapidOCR** (gebündeltes PP-OCR ONNX) läuft unter macOS und Linux und als
   Rückfall. Das Wörterbuch ist Chinesisch und Englisch, deshalb können Akzente
   verloren gehen (`bağlılık` wird `baglllik`). Der Abgleich ignoriert Akzente,
   Suchen funktionieren also weiter.

Prüfen, was vorhanden ist:

```bash
gazegrip doctor | grep -A4 '"ocr"'
```

Für kleine UI-Texte in Menüs, Badges und Karten hochskalieren und Kontrast
erhöhen:

```
ocr(region="...", scale=2, enhance=True)
```

`scale` vergrößert vor der Erkennung und rechnet Koordinaten zurück. `enhance`
wendet CLAHE-Kontrastnormalisierung an. RapidOCR lässt sich mit
`GAZEGRIP_OCR_REC_MODEL`, `GAZEGRIP_OCR_KEYS` und `GAZEGRIP_OCR_DET_MODEL` auf
eigene Modelle zeigen.

## Konfiguration

Jede Einstellung ist eine Umgebungsvariable mit sicherem Standard.

| Variable | Standard | Bedeutung |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | Verzeichnis des Audit-Logs |
| `GAZEGRIP_SCOPES` | `read,input` | Aktive Berechtigungs-Scopes |
| `GAZEGRIP_APPROVAL` | `prompt` | `prompt`, `auto` oder `deny` |
| `GAZEGRIP_APPROVAL_TIMEOUT` | `120` | Timeout des Dialogs in Sekunden |
| `GAZEGRIP_AUDIT` | `1` | JSONL-Audit-Log schreiben |
| `GAZEGRIP_REDACT` | `1` | Text- und Zwischenablageargumente schwärzen |
| `GAZEGRIP_SHELL_ALLOWLIST` | leer | Mit `;` getrennte Befehlpräfixe |
| `GAZEGRIP_MAX_CAPTURE_WIDTH` | `1920` | Standardgrenze für Verkleinerung |
| `GAZEGRIP_MAX_OUTPUT_CHARS` | `20000` | Kürzung der Werkzeugausgabe |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto`, `winrt` oder `rapidocr` |
| `GAZEGRIP_OCR_LANG` | System | Windows-OCR-Sprachcode, zum Beispiel `de` |

## CLI

```bash
gazegrip serve [--http] [--host H] [--port P] [--preview [PORT]]
gazegrip doctor
gazegrip snapshot shot.png [--monitor N] [--region x,y,w,h] [--max-width N]
                          [--mark ocr|ui|auto] [--window QUERY]
gazegrip windows
gazegrip focus "Notepad"
gazegrip ui [--window QUERY] [--depth N] [--max-nodes N] [--text]
gazegrip ocr [--monitor N] [--region x,y,w,h] [--min-score F]
             [--scale F] [--enhance] [--engine auto|winrt|rapidocr]
gazegrip run scenario.json [--json] [--continue-on-error]
gazegrip watch [--host H] [--port P] [--fps N] [--max-width N] [--no-browser]
gazegrip audit [-n N]
```

## Grenzen

- **Electron- und Chromium-Apps** (VS Code, Slack, Teams) zeigen oft leere
  UIA-Bereiche. Dort ist OCR der zuverlässige Weg.
- **Barrierefreiheitsbäume** gibt es vorerst nur unter Windows. macOS AX und
  Linux AT-SPI stehen auf der Roadmap.
- **Windows OCR** braucht das Sprachpaket. Ohne es wird RapidOCRs lateinische
  Abdeckung genutzt. Das `winsdk`-Wheel endet derzeit bei Python 3.12, unter
  Python 3.13 nutzt gazegrip automatisch RapidOCR.
- **Erhöhte Fenster** lassen sich aus einem nicht erhöhten Prozess nicht
  automatisieren (UIPI), der sichere UAC-Desktop bleibt unberührt.
- **Wayland** beschränkt globale Aufnahme und Eingabe. X11 oder ein Portal nutzen.
- **macOS** braucht Bildschirmaufnahme- und Bedienungshilfen-Berechtigung sowie
  `pyobjc` für die Fensterliste.
- Das ist **keine Sandbox**. Es ist ein lokales Automatisierungswerkzeug für
  jemanden, der den Rechner ohnehin kontrolliert.

## Fehlersuche

| Symptom | Lösung |
| --- | --- |
| `screenshot` ist schwarz | macOS-Bildschirmaufnahme-Berechtigung oder Wayland |
| `window_focus` meldet `focused: false` | gleiche Integritätsstufe; der Fix für die Vordergrundsperre braucht die neueste Version |
| OCR findet nichts | Windows-Sprachpaket installieren oder `scale=2, enhance=True` versuchen |
| OCR verliert Akzente | bei RapidOCR normal; Windows OCR oder ein lateinisches Modell installieren |
| `ui_tree` liefert leere Bereiche | Electron-App; `find_text` oder `click_text` nutzen |
| `shell_exec` abgelehnt | `system`-Scope aktivieren und Dialog bestätigen, oder `GAZEGRIP_APPROVAL=auto` |
| MCP-Client zeigt keine Werkzeuge | den Befehl manuell starten: `uvx gazegrip serve` |
| Überall Timeouts | `wait_for_*` mit realistischem `timeout_s` nutzen und `elapsed_s` lesen |

Zuerst `gazegrip doctor` ausführen. Es prüft Bildschirm, Cursor, Fenster,
Zwischenablage und OCR in einem Durchlauf.

## Mitmachen

Fehlerberichte und Pull Requests sind willkommen. Beginne mit
[CONTRIBUTING.md](CONTRIBUTING.md); Sicherheitsprobleme gehen über einen privaten
Advisory ([SECURITY.md](SECURITY.md)). Änderungen stehen in
[CHANGELOG.md](CHANGELOG.md).

Fragen, Screenshots eurer Automatisierung und Ideen sind im
[Discord-Server](https://discord.gg/M4sP3ytmFk) willkommen.

## Lizenz

MIT. Siehe [LICENSE](LICENSE).

---

[English](README.md) · [Türkçe](README.tr.md) · **Deutsch** · [Français](README.fr.md) · [Español](README.es.md) · [العربية](README.ar.md)
