"""MusicXML (homr output, one file per page) -> one ABC tune + one merged MusicXML.

Usage:
  python3 mx2abc.py --title=NAME [--abc=OUT.abc] [--musicxml=OUT.musicxml] page1.musicxml page2.musicxml ...

Key and time signature are taken from the first page (homr guesses them per page and is
often wrong on follow-up pages, which usually carry no time signature).
"""
import copy
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from collections import defaultdict

KEYS_MAJ = {-7: "Cb", -6: "Gb", -5: "Db", -4: "Ab", -3: "Eb", -2: "Bb", -1: "F", 0: "C",
            1: "G", 2: "D", 3: "A", 4: "E", 5: "B", 6: "F#", 7: "C#"}
SHARP_ORDER = "FCGDAEB"


def key_alters(fifths):
    alt = {s: 0 for s in "CDEFGAB"}
    if fifths > 0:
        for s in SHARP_ORDER[:fifths]:
            alt[s] = 1
    else:
        for s in SHARP_ORDER[::-1][:-fifths]:
            alt[s] = -1
    return alt


def abc_pitch(step, octave):
    if octave >= 5:
        return step.lower() + "'" * (octave - 5)
    return step.upper() + "," * (4 - octave)


def abc_len(q):  # q = length in quarter notes; L:1/8 -> units of eighths
    u = q * 2
    if u == 1:
        return ""
    if u.denominator == 1:
        return str(u.numerator)
    if u.numerator == 1:
        return {2: "/", 4: "//", 8: "///"}.get(u.denominator, f"/{u.denominator}")
    return f"{u.numerator}/{u.denominator}"


def read_pages(files):
    """parts: {part_id: [measure]}; measure = {(staff, voice): [(onset, dur, pitches|None, tie)]}"""
    parts, meta = defaultdict(list), {}
    for fi, f in enumerate(files):
        root = ET.parse(f).getroot()
        for pl in root.iter("score-part"):
            meta.setdefault("names", {}).setdefault(pl.get("id"), pl.findtext("part-name") or pl.get("id"))
        for part in root.findall("part"):
            pid, div = part.get("id"), 1
            for m in part.findall("measure"):
                t, events = Fraction(0), defaultdict(list)
                for el in m:
                    if el.tag == "attributes":
                        if el.findtext("divisions"):
                            div = int(el.findtext("divisions"))
                        if fi == 0:
                            if el.find("time") is not None and "time" not in meta:
                                meta["time"] = (int(el.findtext("time/beats")), int(el.findtext("time/beat-type")))
                            if el.find("key") is not None and "fifths" not in meta:
                                meta["fifths"] = int(el.findtext("key/fifths"))
                            for c in el.findall("clef"):
                                meta.setdefault("clefs", {})[(pid, c.get("number") or "1")] = c.findtext("sign")
                    elif el.tag == "backup":
                        t -= Fraction(int(el.findtext("duration")), div)
                    elif el.tag == "forward":
                        t += Fraction(int(el.findtext("duration")), div)
                    elif el.tag == "note":
                        d = Fraction(int(el.findtext("duration") or 0), div)
                        key = (el.findtext("staff") or "1", el.findtext("voice") or "1")
                        tie = any(x.get("type") == "start" for x in el.iter("tie")) or \
                            any(x.get("type") == "start" for x in el.iter("tied"))
                        pitch = None
                        if el.find("pitch") is not None:
                            p = el.find("pitch")
                            pitch = (p.findtext("step"), int(p.findtext("octave")), int(float(p.findtext("alter") or 0)))
                        if el.find("chord") is not None and events[key]:
                            on, dd, notes, tt = events[key][-1]
                            if notes is not None and pitch:
                                notes.append(pitch)
                            events[key][-1] = (on, dd, notes, tt or tie)
                            continue
                        events[key].append((t, d, [pitch] if pitch else None, tie))
                        t += d
                parts[pid].append(events)
    return parts, meta


def render_voice(measures, key, mlen, beat, fifths):
    kalt = key_alters(fifths)
    bars = []
    for ev in measures:
        items, cur, acc = [], Fraction(0), {}  # items: (text, onset, dur, beamable)
        for on, d, notes, tie in sorted(ev.get(key, []), key=lambda e: e[0]):
            if on < cur:  # overlapping events in one voice: skip
                continue
            if on > cur:
                items.append(("z" + abc_len(on - cur), cur, on - cur, False))
            if notes is None:
                items.append(("z" + abc_len(d), on, d, False))
            else:
                toks = []
                for step, octv, alt in notes:
                    expected = acc.get((step, octv), kalt[step])
                    a = {-2: "__", -1: "_", 0: "=", 1: "^", 2: "^^"}[alt] if alt != expected else ""
                    acc[(step, octv)] = alt
                    toks.append(a + abc_pitch(step, octv))
                body = toks[0] if len(toks) == 1 else "[" + "".join(toks) + "]"
                items.append((body + abc_len(d) + ("-" if tie else ""), on, d, d < 1))
            cur = on + d
        if cur < mlen:
            items.append(("z" + abc_len(mlen - cur), cur, mlen - cur, False))
        out = ""
        for i, (txt, on, d, bm) in enumerate(items):
            if i:
                p_txt, p_on, p_d, p_bm = items[i - 1]
                same_beat = (p_on // beat) == (on // beat)
                out += "" if (bm and p_bm and same_beat) else " "
            out += txt
        bars.append(out)
    return bars


def to_abc(files, title):
    parts, meta = read_pages(files)
    beats, btype = meta.get("time", (4, 4))
    fifths = meta.get("fifths", 0)
    mlen = Fraction(beats * 4, btype)
    compound = btype == 8 and beats % 3 == 0 and beats > 3
    beat = Fraction(4, btype) * (3 if compound else 1)
    out = ["X:1", f"T:{title}", f"M:{beats}/{btype}", "L:1/8"]
    voices, score = [], []
    for pid, measures in parts.items():
        keys = sorted({k for m in measures for k in m}, key=lambda k: (int(k[0]), int(k[1])))
        staff_groups = defaultdict(list)
        for k in keys:
            vid = f"{pid}S{k[0]}V{k[1]}"
            staff_groups[k[0]].append(vid)
            clef = "bass" if meta.get("clefs", {}).get((pid, k[0])) == "F" else "treble"
            name = meta.get("names", {}).get(pid, pid) if k == keys[0] else ""
            voices.append((vid, clef, name, render_voice(measures, k, mlen, beat, fifths)))
        grp = ["(" + " ".join(v) + ")" if len(v) > 1 else v[0] for v in staff_groups.values()]
        score.append("{" + " | ".join(grp) + "}" if len(grp) > 1 else grp[0])
    if len(voices) > 1:
        out.append("%%score " + " ".join(score))
    out.append(f"K:{KEYS_MAJ[fifths]}")
    for vid, clef, name, bars in voices:
        out.append(f"V:{vid} clef={clef}" + (f' name="{name}"' if name else ""))
        lines = [" | ".join(bars[i:i + 4]) + " |" + (f" %{i + 1}" if i else "") for i in range(0, len(bars), 4)]
        if lines:
            lines[-1] = lines[-1].split(" %")[0][:-1] + "|]"
        out.extend(lines)
    return "\n".join(out) + "\n"


def merge_musicxml(files, title):
    """Concatenate pages part by part; follow-up pages lose their (guessed) time signature."""
    base = ET.parse(files[0])
    root = base.getroot()
    wt = root.find("work/work-title")
    if wt is not None:
        wt.text = title
    parts = {p.get("id"): p for p in root.findall("part")}
    for f in files[1:]:
        for part in ET.parse(f).getroot().findall("part"):
            target = parts.get(part.get("id"))
            if target is None:
                continue
            for i, m in enumerate(part.findall("measure")):
                m = copy.deepcopy(m)
                if i == 0:
                    for attr in m.findall("attributes"):
                        for tag in ("time", "key", "part-symbol", "staves"):
                            for x in attr.findall(tag):
                                attr.remove(x)
                        if len(attr) == 0:
                            m.remove(attr)
                target.append(m)
    for p in parts.values():
        for n, m in enumerate(p.findall("measure"), 1):
            m.set("number", str(n))
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


if __name__ == "__main__":
    title, abc_out, xml_out, files = "Untitled", None, None, []
    for a in sys.argv[1:]:
        if a.startswith("--title="):
            title = a[8:]
        elif a.startswith("--abc="):
            abc_out = a[6:]
        elif a.startswith("--musicxml="):
            xml_out = a[11:]
        else:
            files.append(a)
    if not files:
        sys.exit(__doc__)
    abc = to_abc(files, title)
    if abc_out:
        open(abc_out, "w").write(abc)
    else:
        sys.stdout.write(abc)
    if xml_out:
        open(xml_out, "w").write(merge_musicxml(files, title))
