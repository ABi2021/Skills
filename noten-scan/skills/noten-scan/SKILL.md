---
name: "noten-scan"
description: "Wandelt Notenblätter (PDF-Scans oder Fotos, auch mehrseitig) per Notenerkennung (OMR, homr) in eine ABC-Datei für MobileSheets und eine MusicXML-Datei um, mit Vorschaubild. Verwenden, wenn der Nutzer Noten hochlädt und ABC oder MusicXML haben möchte, oder /noten-scan aufruft."
---

# Noten-Scan: PDF/Foto → ABC + MusicXML

Ablauf für Notenblätter, die der Nutzer hochlädt. Ziel: eine ABC-Datei (Import in
MobileSheets) und eine MusicXML-Datei, so günstig wie möglich – keine unnötigen
Zwischenschritte, keine ausführliche Analyse, wenn nicht verlangt.

`SKILL_DIR` ist das Verzeichnis, in dem diese SKILL.md liegt. Den Pfad aus der Ausgabe des
Skill-Aufrufs („Base directory for this skill: …“) übernehmen, nicht raten – er ist je nach
Umgebung verschieden (z. B. `.claude/skills/noten-scan` oder
`/root/.claude/skills/synced/<id>/noten-scan`). Alle Skripte werden mit `bash` aufgerufen
(auch `setup.sh` aus `convert.sh`), ein `chmod +x` ist nicht nötig; synchronisierte Kopien
haben keine Ausführrechte.

## Voraussetzungen

Bash, Python 3 mit venv, poppler-utils (`pdfinfo`, `pdfimages`, `pdftoppm`) und
Netzwerkzugriff auf `pypi.org`, `files.pythonhosted.org`, `github.com` und
`release-assets.githubusercontent.com` (Modelle, ~140 MB beim ersten Lauf).
Optional für das Vorschaubild: Node.js, Playwright mit Chromium und `registry.npmjs.org`.

Scheitert die Installation oder der Modell-Download an fehlendem Netzwerkzugriff:
abbrechen und dem Nutzer sagen, welche Domains freigegeben werden müssen
(auf claude.ai: Einstellungen → Fähigkeiten → Code-Ausführung, zusätzliche erlaubte Domains),
oder dass der Skill in Claude Code (claude.ai/code) zuverlässig läuft.
Keine Ergebnisse erfinden.

## Ablauf

1. **Eingaben bestimmen**: hochgeladene Dateien (PDF, JPG, PNG) in der Reihenfolge der
   Seiten. Uploads liegen auf claude.ai unter `/mnt/user-data/uploads/` – dort direkt
   nachsehen, nicht im Dateisystem suchen. Titel: vom Nutzer genannt, sonst aus dem Dateinamen ableiten (z. B.
   `103ef09a-Morgenstimmung.pdf` → `Morgenstimmung`). Nicht nachfragen, wenn das eindeutig ist.

2. **Umwandeln** – ein einziger Aufruf:
   ```bash
   bash "$SKILL_DIR/scripts/convert.sh" --title "Titel" --out "<ARBEITSVERZEICHNIS>/noten/<Titel>" datei1.pdf [datei2.jpg ...]
   ```
   Als Arbeitsverzeichnis in Claude Code das Scratchpad-Verzeichnis verwenden, sonst ein
   temporäres Verzeichnis. Das Skript installiert beim ersten Lauf homr und lädt die Modelle
   (ca. 30–60 s), zerlegt PDFs in Seiten, erkennt jede Seite (~15 s/Seite), fügt alles zu
   einem Stück zusammen und rendert, falls möglich, eine Vorschau (PNG).
   Timeout großzügig setzen (≥ 600000 ms bei vielen Seiten).

3. **Kurzprüfung** (günstig halten): Vorschau-PNG (falls vorhanden) und **alle**
   Originalseiten je einmal ansehen und auf grobe Fehler prüfen (Tonart-/Taktartwechsel stehen oft
   erst auf Folgeseiten oder mitten im System; dazu zusätzlich `<key>`/`<time>` je Takt in der
   zusammengefügten MusicXML auslesen und mit den Vorzeichen der Vorlage vergleichen): fehlende Notenzeilen/Stimmen,
   falsche Tonart oder Taktart, auffällig falsche Taktanzahl. Ohne Vorschau stattdessen den
   Kopf der ABC-Datei (M:, K:, Stimmen) und die Taktzahl prüfen. In der Ausgabe von
   convert.sh steht pro Seite „Found N staffs“ – stark abweichende Werte zwischen
   gleichartigen Seiten sind ein Warnsignal.
   Taktzahl als billige Plausibilitätsprüfung mit den Taktnummern der Vorlage vergleichen
   (viele Ausgaben haben Kästchen oder Zahlen bei 5, 10, 15 …): Weicht die letzte erkannte
   Taktnummer deutlich ab, im Ergebnis darauf hinweisen.
   **Takte prüfen und korrigieren**: Die Taktstruktur der ABC-Datei systemweise mit der Vorlage
   vergleichen (Takte pro System zählen). Gefundene Fehler direkt im ABC korrigieren: überzählige
   Leertakte (typisch nach Wiederholungszeichen oder Schlusstakten), fehlende oder doppelt
   erkannte Takte, Takte, deren Notenwerte nicht zur Taktart passen (Summe je Takt und Stimme
   prüfen, z. B. mit einem kurzen Skript oder den abcjs-Warnungen). Die Takte danach neu
   nummerieren (`%Taktnummer`) und die Vorschau neu rendern. Jede Korrektur wird **immer in beiden
   Formaten** gemacht (ABC und MusicXML); die MusicXML-Datei hat keine niedrigere Priorität.
   **Leertakt am Anfang prüfen**: homr liefert oft einen ersten Takt, der nur `<attributes>` enthält.
   Er landet in *jeder* Stimme als zusätzliches `z8` im ABC und als leerer `<measure>` in der MusicXML.
   Ist er vorhanden, in allen Stimmen und in beiden Formaten entfernen (in der MusicXML die
   `<attributes>` in den Folgetakt verschieben, Takte neu nummerieren). Nie nur eine Stimme oder nur ein
   Format ändern – das erzeugt einen Versatz zwischen den Stimmen. Nach jeder Korrektur die Taktzahl
   je Stimme und je Format zählen: alle Stimmen müssen gleich viele Takte haben, ABC und MusicXML
   dieselbe Anzahl. Eine Ursachenaussage (z. B. „Versatz im Klavier“) erst machen, wenn Stimmen und
   Vorlage taktweise verglichen wurden, und nach der Korrektur die ABC-Datei erneut lesen. Einen Takt-für-Takt-Vergleich der **Noten**
   (Tonhöhen, Rhythmen) nur machen, wenn der Nutzer darum bittet; offensichtliche Tonfehler, die
   bei der Taktprüfung auffallen, dürfen mitkorrigiert werden.

   Kopfzeilen ergänzen: Enthält die ABC-Datei nur `T:`, Titel und Komponist aus dem Seitenkopf
   der ersten Originalseite lesen und `T:` bzw. `C:` (z. B. `C:Edvard Grieg`) im ABC-Kopf
   setzen und in der MusicXML ebenso (`<work-title>`, `<creator type="composer">`).

   **Wiederholte Schlüssel entfernen (Pflicht, nie auslassen – bleibt der Schritt weg, stehen die Schlüssel wieder an jedem Seitenanfang, auch in Staff 2; er gehört vor die Übergabe, nicht in einen späteren Durchgang)**: `mx2abc.py` hängt die Seiten aneinander, und jede Folgeseite bringt
   in ihrem ersten Takt ein eigenes `<clef>` mit. Dadurch stehen in der MusicXML an jedem früheren
   Seitenwechsel (Takt 14, 29, 45, … je nach Vorlage) Schlüssel, die nicht in die Partitur gehören. Nach dem
   Zusammenfügen und vor allen Handnachträgen in der `.musicxml` jeden `<clef>` entfernen, der dem zuletzt
   gültigen Schlüssel derselben Stimme (`number`) entspricht; ein echter Schlüsselwechsel bleibt stehen.
   Leere `<attributes>` danach löschen. Im ABC kommt das nicht vor (nur ein `clef=` im Stimmenkopf), dort
   nichts tun. Aufruf nach `convert.sh`, mit dem Python-Snippet:
   ```python
   import sys, xml.etree.ElementTree as ET
   f = sys.argv[1]; tree = ET.parse(f); n = 0
   for p in tree.getroot().findall('part'):
       active = {}
       for m in p.findall('measure'):
           for a in list(m.findall('attributes')):
               for c in list(a.findall('clef')):
                   k = c.get('number') or '1'
                   v = (c.findtext('sign'), c.findtext('line'), c.findtext('clef-octave-change'))
                   if active.get(k) == v: a.remove(c); n += 1
                   else: active[k] = v
               if len(a) == 0: m.remove(a)
   tree.write(f, encoding='utf-8', xml_declaration=True); print('entfernte Schlüssel:', n)
   ```
   Zur Kontrolle danach alle `<clef>` mit Takt und Staff auflisten: erlaubt sind nur Takt 0/1 und echte Wechsel (z. B. Bass→Violin in der rechten Hand des Klaviers; ein Courtesy-Schlüssel am Taktende, den homr als letztes Element des Takts schreibt, ist ein echter Wechsel und bleibt). Mitten im Takt stehende Wechsel (homr setzt sie an die richtige Stelle zwischen die Noten) nicht an den Taktanfang verschieben.

4. **Übergeben**: die `.abc`, die `.musicxml` und ggf. die Vorschau-`.png` dem Nutzer
   bereitstellen – mit `SendUserFile` (status `normal`), wenn das Tool verfügbar ist (Claude Code,
   Sitzungen mit Dateiübergabe); nur wenn nicht, durch Kopieren nach `/mnt/user-data/outputs/`. Dazu eine kurze Antwort auf Deutsch: Seiten,
   Takte, Auffälligkeiten aus der Kurzprüfung, bekannte Grenzen nur, wenn hier relevant.

5. **Nicht committen**: Scans und Ergebnisse sind meist urheberrechtlich geschützt –
   nichts davon in ein Repository.

## Haltebögen, Vorzeichen, Schlüssel prüfen (Pflicht)

Drei homr-Fehler treten bei Klavierauszügen mit Akkorden regelmäßig auf. Vor der Übergabe `check.py` (unten) auf die zusammengefügte MusicXML laufen lassen, jeden Treffer **an der Originalseite** prüfen (vergrößerten Ausschnitt ansehen, nicht raten) und korrigieren – in MusicXML und ABC.

1. **Akkord-Haltebögen unvollständig**: homr bindet bei einem gebundenen Akkord nur *eine* Note (meist die obere). Regel: Hat ein Akkord irgendeine Haltebogen-Start-Note, werden alle Tonhöhen gebunden, die auch im folgenden Akkord der Stimme vorkommen (`tie_events`). Bei Doppelbögen (oben und unten) ist das der Normalfall; nur bei einzeln gebundenen Stimmen im Akkord in der Vorlage nachsehen.
2. **Haltebogen über Systemumbruch fehlt**: Der Bogen wird am Zeilenende halb gezeichnet, am Folgesystem steht eine „(“ vor dem ersten Akkord/der ersten Note. homr erkennt beides nicht. Prüfen: bei *jedem Systemanfang* (Takte aus der Vorlage; auch Seitenwechsel) die erste Note/den ersten Akkord jeder Stimme mit der Vorlage vergleichen – steht links eine Bogenhälfte, den letzten Akkord des Vortakts als Start und den ersten als Stop binden (`tie_events(vorletzter, erster)`).
3. **Vorzeichen-Rückwirkung**: Steht ein Vorzeichen erst vor einem späteren Akkord, überträgt homr es auch auf die *früheren, gebundenen* Akkorde desselben Takts (Beispiel: Takt 6, 14, 22 – die ersten beiden Akkorde der rechten Hand sind Fortsetzung des Vortakt-Akkords und natürlich; b/♯ stehen erst vor dem dritten Akkord). Erkennung: `check.py` meldet Taktübergänge, bei denen Vortakt-Schlussakkord und Takt-Anfangsakkord dieselben Stufen+Oktaven, aber andere Vorzeichen haben. Korrektur: den früheren Noten das Vorzeichen des Vortakt-Akkords geben (`set_alter`); das Vorzeichen steht nur dort, wo es gedruckt ist. Die ABC-Vorzeichen danach neu berechnen (Taktzustand beachten), nie von Hand umschreiben.

Hilfsfunktionen (in ein Python-Skript kopieren; `P2` = Part-Element der MusicXML):
```python
from collections import defaultdict
import xml.etree.ElementTree as ET
def pitch_of(n):
    q = n.find('pitch')
    return None if q is None else (q.findtext('step'), int(q.findtext('octave')), int(float(q.findtext('alter') or 0)))
def set_alter(n, a):
    q = n.find('pitch'); al = q.find('alter')
    if a == 0:
        if al is not None: q.remove(al)
    else:
        if al is None: al = ET.Element('alter'); q.insert(1, al)
        al.text = str(a)
def set_tie(n, start=None, stop=None):
    st = any(t.get('type') == 'start' for t in n.findall('tie')) or bool(start)
    sp = any(t.get('type') == 'stop' for t in n.findall('tie')) or bool(stop)
    for t in n.findall('tie'): n.remove(t)
    nt = n.find('notations')
    if nt is None: nt = ET.SubElement(n, 'notations')
    for t in nt.findall('tied'): nt.remove(t)
    pos = list(n).index(n.find('duration')) + 1
    for j, k in enumerate((['stop'] if sp else []) + (['start'] if st else [])):
        n.insert(pos + j, ET.Element('tie', type=k)); nt.insert(j, ET.Element('tied', type=k))
def streams(part):  # {(staff,voice): [{'mi': Takt-Index, 'notes': [Akkord-Noten]}]}
    out = defaultdict(list)
    for mi, m in enumerate(part.findall('measure')):
        for n in m.findall('note'):
            key = (n.findtext('staff'), n.findtext('voice'))
            if n.find('chord') is not None and out[key] and out[key][-1]['mi'] == mi: out[key][-1]['notes'].append(n)
            else: out[key].append({'mi': mi, 'notes': [n]})
    return out
def tie_events(a, b):  # alle gemeinsamen Tonhöhen von Akkord a nach Akkord b binden
    pb = {pitch_of(n): n for n in b['notes'] if pitch_of(n)}
    for n in a['notes']:
        if pitch_of(n) in pb and pitch_of(n): set_tie(n, start=True); set_tie(pb[pitch_of(n)], stop=True)
# Regel 1 (nach den manuellen Korrekturen von 2 und 3 ausführen):
for part in parts:
    for L in streams(part).values():
        for i in range(len(L) - 1):
            if any(t.get('type') == 'start' for n in L[i]['notes'] for t in n.findall('tie')): tie_events(L[i], L[i + 1])
```

`check.py` (liest die MusicXML, gibt Verdachtsfälle aus):
```python
import sys, xml.etree.ElementTree as ET
from fractions import Fraction
r = ET.parse(sys.argv[1]).getroot()
for p in r.findall('part'):
    div, ev = 1, {}
    for m in p.findall('measure'):
        t = Fraction(0)
        for a in m.findall('attributes'):
            if a.findtext('divisions'): div = int(a.findtext('divisions'))
        for el in m:
            if el.tag == 'backup': t -= Fraction(int(el.findtext('duration')), div)
            elif el.tag == 'forward': t += Fraction(int(el.findtext('duration')), div)
            elif el.tag == 'note':
                key = (el.findtext('staff'), el.findtext('voice')); d = Fraction(int(el.findtext('duration') or 0), div)
                q = el.find('pitch'); pt = None if q is None else (q.findtext('step'), int(q.findtext('octave')), int(float(q.findtext('alter') or 0)))
                st = any(x.get('type') == 'start' for x in el.findall('tie')); sp = any(x.get('type') == 'stop' for x in el.findall('tie'))
                L = ev.setdefault(key, [])
                if el.find('chord') is not None and L and L[-1][0] == m.get('number'): L[-1][3].append((pt, st, sp)); continue
                L.append([m.get('number'), t, d, [(pt, st, sp)]]); t += d
    for key, L in ev.items():
        for i, (mn, on, d, ns) in enumerate(L):
            nxt = L[i + 1] if i + 1 < len(L) else None; prv = L[i - 1] if i else None
            starts = [n for n in ns if n[1] and n[0]]; allp = [n for n in ns if n[0]]
            if nxt:
                npit = {n[0] for n in nxt[3]}
                for n in starts:
                    if n[0] not in npit: print(p.get('id'), key, 'Takt', mn, 'Bogen ins Leere', n[0])
                if starts and len(starts) < len(allp):
                    miss = [n[0] for n in allp if not n[1] and n[0] in npit]
                    if miss: print(p.get('id'), key, 'Takt', mn, 'Akkord nur teilweise gebunden, fehlt:', miss)
                if nxt[0] != mn:  # Taktübergang: gleiche Stufen+Oktaven, andere Vorzeichen
                    for x in [n[0] for n in ns if n[0]]:
                        for y in [n[0] for n in nxt[3] if n[0]]:
                            if x[:2] == y[:2] and x[2] != y[2] and {a[0][:2] for a in ns if a[0]} == {b[0][:2] for b in nxt[3] if b[0]}:
                                print(p.get('id'), key, 'Takt', mn, '->', nxt[0], 'gleiche Akkordstufen, anderes Vorzeichen', x, '->', y, '(Vorzeichen-Rückwirkung? Vorlage prüfen)')
            for n in ns:
                if n[2] and n[0] and not (prv and any(q[1] and q[0] == n[0] for q in prv[3])): print(p.get('id'), key, 'Takt', mn, 'Stop ohne Start', n[0])
```
Zusätzlich die Systemumbrüche der Vorlage einzeln ansehen (Regel 2); das Skript kann einen fehlenden Bogen dort nur indirekt über Regel 3 anzeigen.

## Bekannte Grenzen von homr

- Akkordsymbole, Tempo, Dynamik, Liedtext, Wiederholungszeichen/Volten werden von homr nicht erkannt (Nachtrag per Hand in ABC **und** MusicXML, siehe „Elemente aus der Vorlage übernehmen“).
- Haltebögen bei Akkorden (nur eine Note gebunden), über Systemumbrüche und die daraus folgende Vorzeichen-Rückwirkung: siehe „Haltebögen, Vorzeichen, Schlüssel prüfen“.
- `mx2abc.py` füllt einen Auftakt mit Pausen auf, schreibt Ganztaktpausen als Summe (`z6 z2`), kennt keine Triolen (`B2/3` ist in ABC nicht darstellbar), keine Schlüsselwechsel und keine taktweise Tonart. Deshalb ABC **aus der korrigierten MusicXML** mit eigenem Generator erzeugen (Beachten: siehe „ABC-Ausgabe (abcjs/MobileSheets)“).
- `mx2abc.py` übernimmt Taktart und Tonart nur von Seite 1 und gibt im ABC genau ein `M:`/`K:` aus;
  Wechsel mitten im Stück gehen dabei verloren, obwohl homr sie meist erkennt und die
  zusammengefügte MusicXML sie enthält. homr rät Tonart/Taktart auf Folgeseiten aber auch oft falsch.
  Deshalb gilt: Tonart- und Taktartwechsel werden immer korrekt umgesetzt (siehe unten), nie nur gemeldet.

## Tonart- und Taktartwechsel umsetzen (Pflicht)

1. **Wechsel feststellen**: Wechselstellen aus der MusicXML auslesen (Takt, `fifths`/`beats`) und
   gegen die Originalseiten prüfen (neue Vorzeichen am Zeilenanfang oder mitten im System,
   Seitenanfang übernimmt meist die Tonart vom Vorseitenende). Falsch geratene Werte (homr auf
   Folgeseiten) in der MusicXML korrigieren. Die Wechselstelle als Taktnummer notieren und im
   Ergebnis nennen; nie eine Taktnummer ohne Prüfung an der Vorlage angeben.
2. **MusicXML ist die Quelle**: `<key>`/`<time>` in `<attributes>` des ersten Takts des neuen
   Abschnitts in jedem Part setzen. Die Tonhöhen (`step`/`alter`) bleiben unverändert, denn sie sind
   bereits die klingenden Höhen.
3. **ABC daraus ableiten, nicht per Hand umschreiben**: In jeder Stimme am Beginn des Wechseltakts
   (direkt nach dem Taktstrich) `[K:F]` bzw. `[M:3/4]` setzen. Die Vorzeichen ab dort neu berechnen:
   ABC-Vorzeichen sind die Abweichung von der *jeweils gültigen* Tonart. Dazu `mx2abc.py` (nur
   Seite-1-Werte) per kurzem Python-Skript um die taktweise gültige Tonart erweitern oder die ABC
   dafür neu aus der MusicXML erzeugen; vor dem Wechsel nötige `=A`/`_B` und nach dem Wechsel
   überflüssig gewordene Vorzeichen dürfen nicht stehen bleiben. Handnachträge (Akkorde, Tempo,
   Dynamik) danach erneut einfügen bzw. vorher sichern.
4. **Prüfen**: Vorschau neu rendern, im Wechseltakt und danach auf Vorzeichen achten (keine
   Dauer-Vorzeichen in der neuen Tonart, keine fehlenden), abcjs-Warnungen auswerten.
- Handschrift wird praktisch nicht erkannt; schräge/dunkle Handyfotos verschlechtern die Erkennung.
- Mehrstimmigkeit innerhalb einer Notenzeile: sich überlappende Noten derselben Stimme werden
  im ABC übersprungen.

## Elemente aus der Vorlage übernehmen (standardmäßig)

**Akkordsymbole werden immer übernommen** – nicht erst auf Nachfrage und nicht nur, wenn sie
sicher lesbar sind: Eine Korrektur vorhandener Symbole ist für den Nutzer viel einfacher als die
Neuanlage. Unsichere Symbole trotzdem eintragen und im Ergebnis kurz benennen (z. B. „Takt 11: Gm
unsicher“). Mehrseitige Vorlagen: alle Seiten ansehen, nicht nur die erste.

Alles, was Claude beim Blick auf die Vorlage findet und homr nicht erkannt hat, wird standardmäßig
per Hand in **beide Formate** übernommen (ABC und MusicXML), soweit ABC es darstellen kann: Akkordsymbole (z. B. `Eb`, `Cm`),
Tempo- und Vortragsangaben (z. B. ♩ = 70, „Spiritoso“), Dynamik, Crescendo/Decrescendo,
Wiederholungszeichen und Volten, Fingersätze. Notation:

- Dynamik: `!f!`, `!p!`, `!mf!` direkt vor die Note; Crescendo `!crescendo(!` … `!crescendo)!`
- Vortragstext: `"^cresc."` vor die Note
- Wiederholungen: `|:` und `:|`, Volten `[1` und `[2`
- Fingersätze: `!1!` … `!5!` vor die Note (nur wenn die Vorschau sie darstellt, sonst weglassen)
- Tempo/Charakter: `Q:"Spiritoso"` bzw. `Q:1/4=70` im Kopf. **Nur übernehmen, was gedruckt steht** – keine eigenen Wörter ergänzen (z. B. kein „Swing“, wo die Vorlage nur die Swing-Gleichung zeigt). Zwei übereinander stehende Angaben (Gleichung und ♩ = 108) bleiben zwei Angaben: ABC `Q:"♫ = ♩³♪" 1/4=108`; MusicXML je ein `<direction>` (Gleichung zuerst, dann Tempo).

Zusätzlich: Akkord als `"Eb"` direkt vor die
Note, Tempo als `Q:1/4=70` im Kopf. Das erfordert einen Takt-für-Takt-Blick auf die Vorlage –
das gehört zur Standardprüfung. Bei anderen unleserlichen Stellen (nicht Akkorde) weglassen statt raten und das im Ergebnis kurz erwähnen.

MusicXML-Entsprechungen (mit `xml.etree` direkt in die Datei einfügen, vor die Note, auf die sich das
Element bezieht):
- Akkord: `<harmony><root><root-step>E</root-step><root-alter>-1</root-alter></root><kind text="9">dominant-ninth</kind></harmony>`
  (bzw. `major`, `minor`, `dominant`, `suspended-fourth`, …; `text` enthält die Schreibweise der Vorlage)
- Tempo: `<direction><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>80</per-minute></metronome></direction-type><sound tempo="80"/></direction>`
- Swing-/Triolengleichung (zwei Achtel = Viertel+Achtel als Triole) als eigener `<metronome>` ohne `<sound>`: `<metronome><metronome-note><metronome-type>eighth</metronome-type><metronome-beam number="1">begin</metronome-beam></metronome-note><metronome-note><metronome-type>eighth</metronome-type><metronome-beam number="1">end</metronome-beam></metronome-note><metronome-relation>equals</metronome-relation><metronome-note><metronome-type>quarter</metronome-type><metronome-tuplet type="start" bracket="yes"><actual-notes>3</actual-notes><normal-notes>2</normal-notes></metronome-tuplet></metronome-note><metronome-note><metronome-type>eighth</metronome-type><metronome-tuplet type="stop" bracket="yes"><actual-notes>3</actual-notes><normal-notes>2</normal-notes></metronome-tuplet></metronome-note></metronome>`
- Segno/Coda/D.S.: `<direction><direction-type><segno/></direction-type><sound segno="segno"/></direction>` (Segno am Taktanfang), `<coda/>` mit `<sound tocoda="coda"/>` am Ende des Takts vor dem „To Coda“-Zeichen bzw. `<sound coda="coda"/>` am Taktanfang der Coda, `<words>D.S. al Coda</words>` mit `<sound dalsegno="segno"/>` am Taktende. ABC: `!segno!`, `!coda!`, `"^D.S. al Coda"` an der passenden Note.
- Wiederholungen: `<barline><repeat direction="forward|backward"/></barline>`, Volten über `<ending>`
- Dynamik: `<direction><direction-type><dynamics><f/></dynamics></direction-type></direction>`

Tonartwechsel mitten im Stück (z. B. nach F-Dur) in beiden Formaten als echten Wechsel setzen
(Inline-Feld `[K:F]` im ABC, `<key>` in `<attributes>` der MusicXML) und die dann
überflüssigen Vorzeichen (`=A` usw.) entfernen.

## ABC-Ausgabe (abcjs/MobileSheets)

Erfahrungen aus der Vorschau mit abcjs (gilt für den eigenen Generator aus der korrigierten MusicXML):
- **Auftakt**: nicht mit Pausen auffüllen; ABC-Takt unvollständig lassen, in der MusicXML `number="0" implicit="yes"` und danach wie in der Vorlage nummerieren (Kästchenzahlen = Taktnummern). Zeilenumbrüche wie die Systeme der Vorlage.
- Takte, die nur aus Pausen bestehen: `z8` statt `z6 z2` (homr schreibt Ganztaktpausen mit falscher Dauer, in der MusicXML auf volle Taktlänge und `<rest measure="yes"/>` korrigieren).
- Triolen als `(3abc` (Längen nach L:, nicht `2/3`).
- Haltebögen in Akkorden je Note: `[E,-B,-]8`.
- **Schlüssel am Zeilenanfang**: abcjs verwirft ein inline `[K:… clef=…]` am Anfang einer neuen Zeile (die Noten erscheinen dann im falschen Schlüssel, z. B. Violin-Akkorde auf dem Bassschlüssel). Vor jeder Zeile, deren Schlüssel vom Stimmenkopf abweicht, eine Zeile `V:<id> clef=<treble|bass>` einfügen; Wechsel mitten in der Zeile als `[K:<Tonart> clef=<…>]` an der Wechselstelle.
- **Akkordsymbole mit „/“** (`C7/9`, `Em6/9`): abcjs deutet den Teil nach dem Schrägstrich als Bassnote und lässt die Zahl weg. Als `C7(9)`, `Em6(9)`, `Ab7(6)` schreiben und das im Ergebnis erwähnen.
- `Z:` erscheint in der Vorschau als „Transcription:“; Bearbeiter in die `C:`-Zeile (`C:Henry Mancini, Bearbeitung: A. Himmer`).
- abcjs zeigt am Anfang von Zeilen nach einem Tonartwechsel manchmal ein zusätzliches Auflösungszeichen im Vorzeichenblock; nur Vorschau, kein Notenfehler.

## Korrekturen auf Wunsch

Bittet der Nutzer um Korrekturen (z. B. „Takt 12 Melodie: d c B statt d B A“), die ABC-Datei
direkt bearbeiten (die Takte sind im ABC am Zeilenende mit `%Taktnummer` markiert), danach
die Vorschau neu rendern, falls verfügbar:
```bash
NODE_PATH="$(npm root -g)" node "$SKILL_DIR/scripts/render_abc.js" DATEI.abc \
  ~/.cache/noten-scan/abcjs/node_modules/abcjs/dist/abcjs-basic-min.js DATEI.png
```
Korrekturen immer auch in der MusicXML-Datei nachziehen; beide Formate bleiben deckungsgleich.

## Dateien

- `scripts/setup.sh` – idempotente Installation (homr 0.7.1, Modelle, optional abcjs) nach `~/.cache/noten-scan`
- `scripts/convert.sh` – kompletter Ablauf
- `scripts/mx2abc.py` – MusicXML-Seiten → ein ABC-Stück + eine zusammengefügte MusicXML (die Schlüssel der Folgeseiten bleiben dabei stehen und werden in Schritt 3 entfernt)
- `scripts/render_abc.js` – ABC-Vorschau mit abcjs in Chromium (meldet Parserwarnungen)