---
name: noten-scan
description: "Converts sheet music (PDF scans or photos, multi-page too) into an ABC file (for MobileSheets and other ABC apps) and a MusicXML file with a preview image, using optical music recognition (OMR, homr). Use when the user uploads sheet music / a score and wants ABC or MusicXML, or calls /noten-scan. Auch für: Notenblatt scannen, Noten in ABC/MusicXML umwandeln, Notenerkennung."
---

# noten-scan: PDF/photo -> ABC + MusicXML

Workflow for sheet music uploaded by the user. Goal: one ABC file (importable into
MobileSheets) and one MusicXML file, as cheaply as possible - no unnecessary intermediate
steps, no detailed analysis unless asked. Reply in the language the user writes in.

`SKILL_DIR` is the directory containing this SKILL.md. Take the path from the skill
invocation output ("Base directory for this skill: ..."), do not guess it - it differs by
environment (e.g. `.claude/skills/noten-scan` or `/root/.claude/skills/synced/<id>/noten-scan`).
Run all scripts with `bash` (also `setup.sh` from `convert.sh`); no `chmod +x` needed, synced
copies have no execute bit.

## Requirements

Bash 4+, Python 3 with venv, poppler-utils (`pdfinfo`, `pdfimages`, `pdftoppm`) and network
access to `pypi.org`, `files.pythonhosted.org`, `github.com` and
`release-assets.githubusercontent.com` (models, ~140 MB on first run).
Optional, for the preview image: Node.js, Playwright with Chromium, and `registry.npmjs.org`.

If installation or model download fails for lack of network access: stop and tell the user
which domains must be allowed (on claude.ai: Settings -> Capabilities -> code execution,
additional allowed domains), or that the skill runs reliably in Claude Code. Never invent results.

## Legal notice

Use this skill only for sheet music that you own the rights to, that you are licensed to copy
and convert (e.g. with the rights holder's permission, or as far as your local law and licence
terms allow for private use), or that is in the public domain. Scans of printed music are
usually protected by copyright (composer, arranger, publisher's engraving), and the rules
differ by country. This is not legal advice, and the skill cannot verify rights.

**Copyright reminder (guardrail)**: while looking at the original pages (step 1 and step 3), check
whether a publisher's or rights holder's notice is recognizable, e.g. (c)/(C) with a year and
name, "all rights reserved" / "Alle Rechte vorbehalten", a publisher imprint, ISMN or plate
number, or a photocopying prohibition. If so, add **one short sentence at the start of the final
reply**, in the user's language, then deliver the result as usual. Example: "The score carries a
publisher's copyright notice - please use the conversion only if you hold the rights or a licence
for it." Rules: remind once per job, do not lecture, do not repeat it for each page, and do not
refuse on this basis alone. Stop and decline only if the user states that they want to distribute
the result without the rights. If the user has already said that they own the rights or that the
work is public domain, do not remind. No visible notice does not mean the work is free: the
legal notice above applies regardless.

## Workflow

1. **Determine inputs**: uploaded files (PDF, JPG, PNG) in page order. On claude.ai uploads
   are in `/mnt/user-data/uploads/` - look there directly. Title: given by the user, otherwise
   derived from the file name (e.g. `103ef09a-Morgenstimmung.pdf` -> `Morgenstimmung`). Do not
   ask if this is unambiguous.

2. **Convert** - a single call:
   ```bash
   bash "$SKILL_DIR/scripts/convert.sh" --title "Title" --out "<WORKDIR>/noten/<Title>" file1.pdf [file2.jpg ...]
   ```
   Use the scratchpad directory as working directory in Claude Code, otherwise a temp
   directory. On first run the script installs homr and downloads the models (~30-60 s),
   splits PDFs into pages, recognizes each page (~15 s/page), merges everything into one
   piece and renders a preview PNG if possible. Set a generous timeout (>= 600000 ms for many pages).

3. **Review and correct** (keep it cheap). Look at the preview PNG (if any) and **all**
   original pages once each and check for gross errors: missing staves/voices, wrong key or
   time signature, implausible measure count. Key/time changes often appear only on later pages
   or mid-system; also read `<key>`/`<time>` per measure from the merged MusicXML and compare
   with the original. Without a preview, check the ABC header (`M:`, `K:`, voices) and the
   measure count instead. `convert.sh` prints "Found N staffs" per page - strongly differing
   values between similar pages are a warning sign. Compare the last recognized measure number
   with the numbers printed in the original (boxed numbers at 5, 10, 15 ...) and report large deviations.

   - **Check measures**: compare the measure structure of the ABC with the original, system by
     system. Fix errors directly: surplus empty measures (typical after repeat signs or final
     bars), missing or doubled measures, measures whose note values do not fit the time
     signature (sum per measure and voice, e.g. with a short script or abcjs warnings).
     Renumber afterwards (`%measure-number` comments) and re-render the preview.
     **Every correction is made in both formats** (ABC and MusicXML) - MusicXML is not a
     lower priority.
   - **Empty first measure**: homr often delivers a first measure containing only
     `<attributes>`. It ends up in *every* voice as an extra `z8` in the ABC and as an empty
     `<measure>` in the MusicXML. If present, remove it in all voices and both formats (in the
     MusicXML move the `<attributes>` into the next measure, renumber). Never change only one
     voice or one format - that creates an offset between voices. After each correction count
     measures per voice and per format: all voices must have equal counts, ABC and MusicXML the
     same number. Do not state a cause ("offset in the piano") before comparing voices and
     original measure by measure; re-read the ABC after correcting. A note-by-note comparison
     (pitches, rhythms) only on request; obvious wrong notes noticed during the measure check
     may be fixed along the way.
   - **Header lines**: if the ABC contains only `T:`, read title and composer from the page
     head of the first original page and set `T:`/`C:` (e.g. `C:Edvard Grieg`) in the ABC
     header and `<work-title>`/`<creator type="composer">` in the MusicXML.
   - **Remove repeated clefs (mandatory, never skip, and do it before handing over)**:
     `mx2abc.py` concatenates pages and each follow-up page brings its own `<clef>`, so clefs
     appear at every former page break. Run after `convert.sh` and before any manual additions:
     ```bash
     python3 -I "$SKILL_DIR/scripts/fix_clefs.py" FILE.musicxml
     ```
     Afterwards list all `<clef>` with measure and staff as a check: only measure 0/1 and real
     changes are allowed (e.g. bass->treble in the right hand of the piano; a courtesy clef at
     the end of a measure that homr writes as last element is a real change and stays;
     mid-measure changes are placed correctly by homr - do not move them to the measure start).
     Nothing to do in ABC (only one `clef=` in the voice header).
   - **Ties, accidentals, clefs (mandatory)**: homr makes three recurring errors on piano
     scores with chords. Run `python3 -I "$SKILL_DIR/scripts/check.py" FILE.musicxml`, verify
     each hit **against the original page** (look at an enlarged crop, do not guess) and fix in
     MusicXML and ABC. See `references/known-issues.md`.
   - **Key and time signature changes (mandatory)**: always implement them correctly, never
     only report them. See `references/known-issues.md`.
   - **Elements from the original (default)**: chord symbols, tempo, dynamics, repeats, etc.
     that homr does not recognize are added by hand in **both formats**. **Chord symbols are
     always transferred** - even uncertain ones (correcting an existing symbol is much easier
     for the user than adding it from scratch); list uncertain ones in the result (e.g.
     "measure 11: Gm uncertain"). Look at all pages, not just the first. Only transfer what is
     printed. Notation and MusicXML equivalents: `references/notation.md`.

4. **Hand over**: provide the `.abc`, the `.musicxml` and, if present, the preview `.png` -
   with `SendUserFile` (status `normal`) when that tool is available (Claude Code, sessions
   with file delivery); otherwise copy to `/mnt/user-data/outputs/`. Add a short reply: pages,
   measures, findings from the review, known limitations only where relevant.

5. **Do not commit**: scans and results are usually copyrighted - put none of them in a repository.
   Do not publish or share them without the rights (see Legal notice).

## On request: corrections

If the user asks for corrections (e.g. "measure 12 melody: d c B instead of d B A"), edit the
ABC directly (measures are marked `%measure-number` at the line end), then re-render the
preview if available:
```bash
NODE_PATH="$(npm root -g)" node "$SKILL_DIR/scripts/render_abc.js" FILE.abc \
  ~/.cache/noten-scan/abcjs/node_modules/abcjs/dist/abcjs-basic-min.js FILE.png
```
Always carry corrections over to the MusicXML as well; both formats stay identical in content.

## Files

- `scripts/setup.sh` - idempotent install (homr 0.7.1, models, optional abcjs) into `~/.cache/noten-scan`
- `scripts/convert.sh` - the complete pipeline
- `scripts/mx2abc.py` - MusicXML pages -> one ABC piece + one merged MusicXML (clefs of follow-up pages remain; removed in step 3)
- `scripts/fix_clefs.py` - removes repeated clefs from the merged MusicXML
- `scripts/check.py` - reports suspicious ties/accidentals
- `scripts/mxlib.py` - helper functions for tie/accidental fixes
- `scripts/render_abc.js` - ABC preview with abcjs in Chromium (reports parser warnings)
- `references/known-issues.md` - homr limitations, tie/accidental rules, key/time changes
- `references/notation.md` - elements to transfer, ABC/MusicXML notation, ABC output notes (abcjs/MobileSheets)
