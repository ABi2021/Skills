# noten-scan

*Deutsche Version: [README.de.md](README.de.md)*

A Claude skill that converts sheet music (PDF scans or photos, multi-page too) into an
**ABC file** (e.g. for [MobileSheets](https://www.zubersoft.com/mobilesheets/)) and a
**MusicXML file**, plus a preview image. Recognition is done by the open-source OMR engine
[homr](https://github.com/liebharc/homr); the skill adds a structured review and correction
workflow on top (measure check, repeated clefs, tie/accidental errors, key and time changes,
chord symbols and other elements homr does not detect).

## Installation

**As a skill** (Claude Code): copy `skills/noten-scan` to `~/.claude/skills/noten-scan`.

**As a plugin** (Claude Code): add this repository as a plugin (`.claude-plugin/plugin.json`).

**claude.ai**: zip the folder `skills/noten-scan` (so that `SKILL.md` is inside the top-level
folder) and upload it under Settings -> Capabilities -> Skills. Code execution must be enabled
and the domains listed below must be allowed.

## Usage

Upload sheet music and ask for ABC or MusicXML, or call `/noten-scan`. On first run
`scripts/setup.sh` installs homr (CPU) and the models (~140 MB) into `~/.cache/noten-scan`
(override with `NOTEN_SCAN_CACHE`).

## Requirements

- Linux or macOS with **Bash 4+** (on macOS: `brew install bash`; on Windows use WSL)
- Python 3 with `venv`, poppler-utils (`pdfinfo`, `pdfimages`, `pdftoppm`)
- Network access to `pypi.org`, `files.pythonhosted.org`, `github.com`,
  `release-assets.githubusercontent.com` (installation and models)
- Optional, for the preview image: Node.js, Playwright with Chromium, `registry.npmjs.org`

## Known limitations

OMR is not perfect. Handwriting is practically not recognized, and skewed or dark photos
degrade the result. The skill therefore reviews the output against the original and fixes
typical homr errors, but you should still proof-read the result. Details:
[`skills/noten-scan/references/known-issues.md`](skills/noten-scan/references/known-issues.md).

## Legal notice

Use this skill only for sheet music that you own the rights to, that you are licensed to copy
and convert, or that is in the public domain. Scans of printed music are usually protected by
copyright, and the rules differ by country. This is not legal advice.

As a guardrail, the skill reminds you briefly when it recognizes a publisher's copyright notice
on the scanned pages. The reminder is a prompt-level instruction to Claude, not a technical
safeguard, and it cannot verify rights. Do not commit scans or conversion results to public
repositories.

## Third-party components

The skill does not bundle any third-party code; it downloads at first run:
[homr](https://github.com/liebharc/homr) (AGPL-3.0, installed via pip into a local venv),
[abcjs](https://www.abcjs.net/) (MIT, preview only) and Playwright (optional). Please observe
their licenses.

## License

MIT - see [LICENSE](LICENSE).
