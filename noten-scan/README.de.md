# noten-scan

*English version: [README.md](README.md)*

Claude-Skill, der Notenblätter (PDF-Scans oder Fotos, auch mehrseitig) in eine **ABC-Datei**
(z. B. für [MobileSheets](https://www.zubersoft.com/mobilesheets/)) und eine **MusicXML-Datei**
umwandelt, inklusive Vorschaubild. Die Erkennung übernimmt die Open-Source-OMR-Engine
[homr](https://github.com/liebharc/homr); der Skill ergänzt einen strukturierten Prüf- und
Korrekturablauf (Taktprüfung, wiederholte Schlüssel, Haltebogen-/Vorzeichenfehler, Tonart- und
Taktartwechsel, Akkordsymbole und weitere Elemente, die homr nicht erkennt).

## Installation

**Als Skill** (Claude Code): Ordner `skills/noten-scan` nach `~/.claude/skills/noten-scan` kopieren.

**Als Plugin** (Claude Code): dieses Repo als Plugin einbinden (`.claude-plugin/plugin.json`).

**claude.ai**: Ordner `skills/noten-scan` als ZIP packen (`SKILL.md` liegt im Hauptordner des
ZIPs) und unter Einstellungen -> Fähigkeiten -> Skills hochladen. Code-Ausführung muss aktiv
und die unten genannten Domains müssen freigegeben sein.

## Nutzung

Noten hochladen und ABC bzw. MusicXML anfordern, oder `/noten-scan` aufrufen. Beim ersten Lauf
installiert `scripts/setup.sh` homr (CPU) und die Modelle (~140 MB) nach `~/.cache/noten-scan`
(änderbar über `NOTEN_SCAN_CACHE`).

## Voraussetzungen

- Linux oder macOS mit **Bash 4+** (macOS: `brew install bash`; Windows: WSL)
- Python 3 mit `venv`, poppler-utils (`pdfinfo`, `pdfimages`, `pdftoppm`)
- Netzwerkzugriff auf `pypi.org`, `files.pythonhosted.org`, `github.com`,
  `release-assets.githubusercontent.com` (Installation und Modelle)
- Optional für das Vorschaubild: Node.js, Playwright mit Chromium, `registry.npmjs.org`

## Bekannte Grenzen

Notenerkennung ist nicht perfekt. Handschrift wird praktisch nicht erkannt, schräge oder dunkle
Fotos verschlechtern das Ergebnis. Der Skill prüft die Ausgabe gegen die Vorlage und korrigiert
typische homr-Fehler; das Ergebnis sollte trotzdem Korrektur gelesen werden. Details (englisch):
[`skills/noten-scan/references/known-issues.md`](skills/noten-scan/references/known-issues.md).

## Rechtlicher Hinweis

Den Skill nur für Noten verwenden, an denen du die Rechte hast, die du lizenziert kopieren und
umwandeln darfst oder die gemeinfrei sind. Scans gedruckter Noten sind meist urheberrechtlich
geschützt, und die Regeln unterscheiden sich je nach Land. Das ist keine Rechtsberatung.

Als Schutzmaßnahme erinnert der Skill kurz an die Lizenzpflicht, wenn er auf den gescannten
Seiten einen Verlags-Copyright-Vermerk erkennt. Die Erinnerung ist eine Anweisung an Claude und
keine technische Sperre; sie kann Rechte nicht prüfen. Scans und Ergebnisse nicht in öffentliche
Repositories einchecken.

## Drittkomponenten

Der Skill enthält keinen fremden Code; beim ersten Lauf werden heruntergeladen:
[homr](https://github.com/liebharc/homr) (AGPL-3.0, per pip in ein lokales venv),
[abcjs](https://www.abcjs.net/) (MIT, nur Vorschau) und Playwright (optional). Bitte deren
Lizenzen beachten.

## Lizenz

MIT - siehe [LICENSE](LICENSE).
