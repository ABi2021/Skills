# Elements to transfer and notation (ABC / MusicXML)

Everything Claude finds on the original that homr did not recognize is transferred by
default into **both formats** (ABC and MusicXML), as far as ABC can represent it: chord
symbols (e.g. `Eb`, `Cm`), tempo and expression marks (e.g. quarter = 70, "Spiritoso"),
dynamics, crescendo/decrescendo, repeat signs and endings, fingerings. Unreadable passages
(other than chords) are left out rather than guessed, and mentioned briefly in the result.
This requires a measure-by-measure look at the original - it is part of the standard review.

## ABC notation

- Chord symbol: `"Eb"` directly before the note
- Dynamics: `!f!`, `!p!`, `!mf!` directly before the note; crescendo `!crescendo(!` ... `!crescendo)!`
- Expression text: `"^cresc."` before the note
- Repeats: `|:` and `:|`, endings `[1` and `[2`
- Fingerings: `!1!` ... `!5!` before the note (only if the preview renders them, otherwise omit)
- Tempo/character: `Q:"Spiritoso"` or `Q:1/4=70` in the header. **Only transfer what is
  printed** - add no words of your own (e.g. no "Swing" where the original only shows the
  swing equation). Two stacked indications (equation and quarter = 108) stay two indications:
  ABC `Q:"♫ = ♩³♪" 1/4=108`; MusicXML one `<direction>` each (equation first, then tempo).
- Segno/Coda/D.S.: `!segno!`, `!coda!`, `"^D.S. al Coda"` on the appropriate note.

## MusicXML equivalents

Insert with `xml.etree` directly into the file, before the note the element refers to:

- Chord: `<harmony><root><root-step>E</root-step><root-alter>-1</root-alter></root><kind text="9">dominant-ninth</kind></harmony>`
  (or `major`, `minor`, `dominant`, `suspended-fourth`, ...; `text` holds the spelling of the original)
- Tempo: `<direction><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>80</per-minute></metronome></direction-type><sound tempo="80"/></direction>`
- Swing/triplet equation (two eighths = quarter+eighth as triplet) as its own `<metronome>` without `<sound>`:
  `<metronome><metronome-note><metronome-type>eighth</metronome-type><metronome-beam number="1">begin</metronome-beam></metronome-note><metronome-note><metronome-type>eighth</metronome-type><metronome-beam number="1">end</metronome-beam></metronome-note><metronome-relation>equals</metronome-relation><metronome-note><metronome-type>quarter</metronome-type><metronome-tuplet type="start" bracket="yes"><actual-notes>3</actual-notes><normal-notes>2</normal-notes></metronome-tuplet></metronome-note><metronome-note><metronome-type>eighth</metronome-type><metronome-tuplet type="stop" bracket="yes"><actual-notes>3</actual-notes><normal-notes>2</normal-notes></metronome-tuplet></metronome-note></metronome>`
- Segno/Coda/D.S.: `<direction><direction-type><segno/></direction-type><sound segno="segno"/></direction>` (segno at measure start); `<coda/>` with `<sound tocoda="coda"/>` at the end of the measure before the "To Coda" sign, or `<sound coda="coda"/>` at the start of the coda measure; `<words>D.S. al Coda</words>` with `<sound dalsegno="segno"/>` at the measure end.
- Repeats: `<barline><repeat direction="forward|backward"/></barline>`, endings via `<ending>`
- Dynamics: `<direction><direction-type><dynamics><f/></dynamics></direction-type></direction>`

A key change mid-piece (e.g. to F major) is set as a real change in both formats (inline
field `[K:F]` in ABC, `<key>` in `<attributes>` of the MusicXML) and the then-redundant
accidentals (`=A` etc.) are removed. See `known-issues.md`.

## ABC output (abcjs/MobileSheets)

Experience from previews with abcjs (applies to your own generator working from the corrected MusicXML):

- **Anacrusis**: do not pad with rests; leave the ABC measure incomplete, in the MusicXML use
  `number="0" implicit="yes"` and number afterwards as in the original (boxed numbers = measure
  numbers). Line breaks like the systems of the original.
- Measures consisting only of rests: `z8` instead of `z6 z2` (homr writes full-measure rests
  with the wrong duration; in the MusicXML correct to the full measure length and
  `<rest measure="yes"/>`).
- Triplets as `(3abc` (lengths per `L:`, not `2/3`).
- Ties in chords per note: `[E,-B,-]8`.
- **Clef at line start**: abcjs discards an inline `[K:... clef=...]` at the start of a new
  line (the notes then appear in the wrong clef, e.g. treble chords on the bass clef). Before
  every line whose clef differs from the voice header insert a line `V:<id> clef=<treble|bass>`;
  changes mid-line as `[K:<key> clef=<...>]` at the change point.
- **Chord symbols with "/"** (`C7/9`, `Em6/9`): abcjs reads the part after the slash as a bass
  note and drops the number. Write `C7(9)`, `Em6(9)`, `Ab7(6)` and mention it in the result.
- `Z:` shows up as "Transcription:" in the preview; put the arranger in the `C:` line
  (`C:Henry Mancini, arr. Jane Doe`).
- After a key change abcjs sometimes shows an extra natural sign in the accidental block at
  the start of lines; preview only, not a note error.
