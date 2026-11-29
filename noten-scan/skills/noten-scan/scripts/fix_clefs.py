#!/usr/bin/env python3
"""Remove repeated clefs from a merged MusicXML file (in place).

mx2abc.py concatenates pages, and every follow-up page brings its own <clef> in its first
measure. Remove every <clef> that equals the last valid clef of the same staff (`number`);
real clef changes stay. Empty <attributes> are deleted afterwards.

Usage: python3 fix_clefs.py FILE.musicxml
"""
import sys
import xml.etree.ElementTree as ET

f = sys.argv[1]
tree = ET.parse(f)
n = 0
for p in tree.getroot().findall('part'):
    active = {}
    for m in p.findall('measure'):
        for a in list(m.findall('attributes')):
            for c in list(a.findall('clef')):
                k = c.get('number') or '1'
                v = (c.findtext('sign'), c.findtext('line'), c.findtext('clef-octave-change'))
                if active.get(k) == v:
                    a.remove(c)
                    n += 1
                else:
                    active[k] = v
            if len(a) == 0:
                m.remove(a)
tree.write(f, encoding='utf-8', xml_declaration=True)
print('removed clefs:', n)
