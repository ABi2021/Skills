# noten-scan

Claude-Skill: wandelt Notenblätter (PDF-Scans oder Fotos, auch mehrseitig) per Notenerkennung (OMR, [homr](https://github.com/liebharc/homr)) in eine **ABC-Datei** (für MobileSheets) und eine **MusicXML-Datei** um, inklusive Vorschaubild.

## Installation

Als Skill: Ordner `skills/noten-scan` nach `~/.claude/skills/noten-scan` kopieren.

Als Plugin: dieses Repo als Plugin in Claude Code einbinden (`.claude-plugin/plugin.json`).

## Nutzung

Noten hochladen und ABC bzw. MusicXML anfordern, oder `/noten-scan` aufrufen. Beim ersten Lauf installiert `scripts/setup.sh` homr (CPU) und die Modelle (~140 MB) nach `~/.cache/noten-scan`.
