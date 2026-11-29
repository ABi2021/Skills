"""Helper functions for hand-correcting the merged MusicXML (ties, accidentals).

Usage (from a short script, with `parts = root.findall('part')`):
    import sys; sys.path.insert(0, SKILL_DIR + '/scripts')
    from mxlib import *
"""
from collections import defaultdict
import xml.etree.ElementTree as ET


def pitch_of(n):
    q = n.find('pitch')
    return None if q is None else (q.findtext('step'), int(q.findtext('octave')), int(float(q.findtext('alter') or 0)))


def set_alter(n, a):
    q = n.find('pitch')
    al = q.find('alter')
    if a == 0:
        if al is not None:
            q.remove(al)
    else:
        if al is None:
            al = ET.Element('alter')
            q.insert(1, al)
        al.text = str(a)


def set_tie(n, start=None, stop=None):
    st = any(t.get('type') == 'start' for t in n.findall('tie')) or bool(start)
    sp = any(t.get('type') == 'stop' for t in n.findall('tie')) or bool(stop)
    for t in n.findall('tie'):
        n.remove(t)
    nt = n.find('notations')
    if nt is None:
        nt = ET.SubElement(n, 'notations')
    for t in nt.findall('tied'):
        nt.remove(t)
    pos = list(n).index(n.find('duration')) + 1
    for j, k in enumerate((['stop'] if sp else []) + (['start'] if st else [])):
        n.insert(pos + j, ET.Element('tie', type=k))
        nt.insert(j, ET.Element('tied', type=k))


def streams(part):
    """{(staff, voice): [{'mi': measure index, 'notes': [chord notes]}]}"""
    out = defaultdict(list)
    for mi, m in enumerate(part.findall('measure')):
        for n in m.findall('note'):
            key = (n.findtext('staff'), n.findtext('voice'))
            if n.find('chord') is not None and out[key] and out[key][-1]['mi'] == mi:
                out[key][-1]['notes'].append(n)
            else:
                out[key].append({'mi': mi, 'notes': [n]})
    return out


def tie_events(a, b):
    """Tie every pitch shared by chord a and the following chord b."""
    pb = {pitch_of(n): n for n in b['notes'] if pitch_of(n)}
    for n in a['notes']:
        if pitch_of(n) in pb and pitch_of(n):
            set_tie(n, start=True)
            set_tie(pb[pitch_of(n)], stop=True)


def complete_chord_ties(parts):
    """Rule 1: if any note of a chord starts a tie, tie all pitches shared with the next chord.
    Run after the manual fixes for rules 2 and 3."""
    for part in parts:
        for L in streams(part).values():
            for i in range(len(L) - 1):
                if any(t.get('type') == 'start' for n in L[i]['notes'] for t in n.findall('tie')):
                    tie_events(L[i], L[i + 1])
