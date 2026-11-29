# Known homr limitations and the required fixes

## Limitations

- homr does not recognize chord symbols, tempo, dynamics, lyrics, repeat signs/endings
  (add by hand in ABC **and** MusicXML, see `notation.md`).
- Ties on chords (only one note tied), across system breaks, and the resulting accidental
  back-propagation: see below.
- `mx2abc.py` pads an anacrusis with rests, writes full-measure rests as a sum (`z6 z2`), does
  not know triplets (`B2/3` is not representable in ABC), clef changes or per-measure keys.
  Therefore generate the ABC **from the corrected MusicXML** with your own generator
  (see "ABC output" in `notation.md`).
- `mx2abc.py` takes time and key signature only from page 1 and writes exactly one
  `M:`/`K:`; changes mid-piece are lost although homr usually recognizes them and the merged
  MusicXML contains them. homr also often guesses key/time wrongly on follow-up pages.
  So key/time changes are always implemented correctly (below), never just reported.
- Handwriting is practically not recognized; skewed/dark phone photos degrade recognition.
- Several voices within one staff: overlapping notes of the same voice are skipped in the ABC.

## Ties, accidentals, clefs (mandatory)

Run `check.py` on the merged MusicXML before handing over, verify each hit **against the
original page**, fix in MusicXML and ABC.

1. **Incomplete chord ties**: for a tied chord homr ties only *one* note (usually the top
   one). Rule: if any note of a chord starts a tie, tie all pitches that also occur in the
   following chord of the voice (`tie_events`). With double ties (above and below) this is
   the normal case; for individually tied voices within a chord check the original.
2. **Missing tie across a system break**: the tie is drawn half at the end of the line and a
   "(" stands before the first chord/note on the next system. homr recognizes neither.
   Check at *every system start* (measures from the original, also page breaks) the first
   note/chord of each voice against the original: a half-tie on the left means tie the last
   chord of the previous measure (start) to the first one (stop): `tie_events(second_to_last, first)`.
3. **Accidental back-propagation**: if an accidental stands only before a later chord, homr
   also applies it to the *earlier, tied* chords of the same measure (example: the first two
   right-hand chords are continuations of the previous measure's chord and natural; the flat
   or sharp is only before the third chord). Detection: `check.py` reports measure transitions
   where the last chord of the previous measure and the first chord of the measure have the
   same degrees+octaves but different accidentals. Fix: give the earlier notes the accidental
   of the previous measure's chord (`set_alter`); an accidental stays only where printed.
   Then recompute ABC accidentals (mind the measure state), never rewrite them by hand.

Helpers are in `scripts/mxlib.py` (`pitch_of`, `set_alter`, `set_tie`, `streams`, `tie_events`,
`complete_chord_ties`). Apply rule 1 (`complete_chord_ties(parts)`) after the manual fixes for
rules 2 and 3. Also look at each system break of the original individually (rule 2); the
script can show a missing tie there only indirectly via rule 3.

## Key and time signature changes (mandatory)

1. **Identify changes**: read change points from the MusicXML (measure, `fifths`/`beats`) and
   check them against the original pages (new accidentals at the line start or mid-system; a
   page start usually keeps the key from the previous page's end). Correct wrongly guessed
   values (homr on follow-up pages) in the MusicXML. Note the change as a measure number and
   name it in the result; never state a measure number without checking the original.
2. **MusicXML is the source**: set `<key>`/`<time>` in `<attributes>` of the first measure of
   the new section in every part. Pitches (`step`/`alter`) stay unchanged - they are already
   the sounding pitches.
3. **Derive ABC from it, do not rewrite by hand**: in every voice at the start of the change
   measure (right after the bar line) set `[K:F]` or `[M:3/4]`. Recompute accidentals from
   there: ABC accidentals are the deviation from the *currently valid* key. Extend `mx2abc.py`
   (page-1 values only) with the per-measure key via a short Python script, or regenerate the
   ABC from the MusicXML; accidentals needed before the change (`=A`/`_B`) and made redundant
   after it must not remain. Re-insert hand additions (chords, tempo, dynamics) afterwards or
   save them beforehand.
4. **Verify**: re-render the preview; check accidentals in and after the change measure (no
   permanent accidentals in the new key, none missing), evaluate abcjs warnings.
