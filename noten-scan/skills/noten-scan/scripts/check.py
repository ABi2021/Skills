#!/usr/bin/env python3
"""Report suspicious ties and accidentals in a merged MusicXML file.

Usage: python3 check.py FILE.musicxml

Prints one line per suspect: tie into nothing, chord only partially tied, tie stop without
start, and measure transitions where the same chord degrees carry different accidentals
(possible accidental back-propagation). Every hit must be verified against the original page.
"""
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction

r = ET.parse(sys.argv[1]).getroot()
for p in r.findall('part'):
    div, ev = 1, {}
    for m in p.findall('measure'):
        t = Fraction(0)
        for a in m.findall('attributes'):
            if a.findtext('divisions'):
                div = int(a.findtext('divisions'))
        for el in m:
            if el.tag == 'backup':
                t -= Fraction(int(el.findtext('duration')), div)
            elif el.tag == 'forward':
                t += Fraction(int(el.findtext('duration')), div)
            elif el.tag == 'note':
                key = (el.findtext('staff'), el.findtext('voice'))
                d = Fraction(int(el.findtext('duration') or 0), div)
                q = el.find('pitch')
                pt = None if q is None else (q.findtext('step'), int(q.findtext('octave')), int(float(q.findtext('alter') or 0)))
                st = any(x.get('type') == 'start' for x in el.findall('tie'))
                sp = any(x.get('type') == 'stop' for x in el.findall('tie'))
                L = ev.setdefault(key, [])
                if el.find('chord') is not None and L and L[-1][0] == m.get('number'):
                    L[-1][3].append((pt, st, sp))
                    continue
                L.append([m.get('number'), t, d, [(pt, st, sp)]])
                t += d
    for key, L in ev.items():
        for i, (mn, on, d, ns) in enumerate(L):
            nxt = L[i + 1] if i + 1 < len(L) else None
            prv = L[i - 1] if i else None
            starts = [n for n in ns if n[1] and n[0]]
            allp = [n for n in ns if n[0]]
            if nxt:
                npit = {n[0] for n in nxt[3]}
                for n in starts:
                    if n[0] not in npit:
                        print(p.get('id'), key, 'measure', mn, 'tie into nothing', n[0])
                if starts and len(starts) < len(allp):
                    miss = [n[0] for n in allp if not n[1] and n[0] in npit]
                    if miss:
                        print(p.get('id'), key, 'measure', mn, 'chord only partially tied, missing:', miss)
                if nxt[0] != mn:  # measure transition: same degrees+octaves, different accidentals
                    for x in [n[0] for n in ns if n[0]]:
                        for y in [n[0] for n in nxt[3] if n[0]]:
                            if x[:2] == y[:2] and x[2] != y[2] and {a[0][:2] for a in ns if a[0]} == {b[0][:2] for b in nxt[3] if b[0]}:
                                print(p.get('id'), key, 'measure', mn, '->', nxt[0],
                                      'same chord degrees, different accidental', x, '->', y,
                                      '(accidental back-propagation? check the original)')
            for n in ns:
                if n[2] and n[0] and not (prv and any(q[1] and q[0] == n[0] for q in prv[3])):
                    print(p.get('id'), key, 'measure', mn, 'tie stop without start', n[0])
