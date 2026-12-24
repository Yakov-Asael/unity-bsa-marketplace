#!/usr/bin/env python3
"""Adds the Unity "build in reading order" animation layer to a .pptx.

Usage: animate.py INPUT.pptx OUTPUT.pptx [--stagger MS] [--fast-stagger MS] [--fade MS]

Per slide it adds:
  - <p:transition spd="med"><p:fade/></p:transition>   (soft fade between slides)
  - <p:timing> with one fade entrance (presetID 10) per shape, all "withEffect",
    delay = unit index x stagger, so the slide builds itself with no clicks.

A "unit" is every shape sharing the same objectName U001, U002, ... (set at build time,
in reading order). Shapes without a U### name (chrome: tracker, title, subtitle, slide
number) are never animated. Slides with no U### shapes get the transition only.
Slides that already carry a <p:timing> tree are left untouched.
"""
import argparse
import re
import sys
import zipfile
from xml.dom import minidom

SLIDE = re.compile(r'ppt/slides/slide\d+\.xml$')
NAMED = re.compile(r'<p:cNvPr\b[^>]*>')
ATTR = lambda tag, key: (re.search(rf'\b{key}="([^"]*)"', tag) or [None, None])[1]


def units_of(xml):
    order, by_unit = [], {}
    for tag in NAMED.findall(xml):
        name, sid = ATTR(tag, 'name'), ATTR(tag, 'id')
        if not (name and sid and re.fullmatch(r'U\d{3}', name)):
            continue
        if name not in by_unit:
            by_unit[name] = []
            order.append(name)
        by_unit[name].append(sid)
    return [by_unit[u] for u in order]


def effect(ids, delay, fade):
    a, b, c = ids
    return (
        f'<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="withEffect">'
        f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
        f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{{sp}}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
        f'<p:to><p:strVal val="visible"/></p:to></p:set>'
        f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="{fade}"/>'
        f'<p:tgtEl><p:spTgt spid="{{sp}}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        f'</p:childTnLst></p:cTn></p:par>'
    )


def timing(units, stagger, fade):
    next_id = [4]
    body = ''
    for index, ids in enumerate(units):
        for sp in ids:
            trio = (next_id[0] + 1, next_id[0] + 2, next_id[0] + 3)
            next_id[0] += 3
            body += effect(trio, index * stagger, fade).replace('{sp}', sp)
    return (
        '<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        '<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
        '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
        '<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
        + body +
        '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
        '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
        '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'
    )


def inject(xml, payload):
    """Schema order is cSld, clrMapOvr, transition, timing, extLst."""
    after_cSld = xml.find('</p:cSld>')
    ext = xml.find('<p:extLst>', after_cSld)
    if ext != -1:
        return xml[:ext] + payload + xml[ext:]
    return xml.replace('</p:sld>', payload + '</p:sld>')


def process(xml, stagger, fast_stagger, fade):
    if '<p:timing' in xml or '<p:transition' in xml:
        return xml, None
    units = units_of(xml)
    step = fast_stagger if len(units) > 12 else stagger
    payload = '<p:transition spd="med"><p:fade/></p:transition>'
    if units:
        payload += timing(units, step, fade)
    return inject(xml, payload), len(units)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--stagger', type=int, default=250)
    ap.add_argument('--fast-stagger', type=int, default=230)
    ap.add_argument('--fade', type=int, default=450)
    args = ap.parse_args()

    report = []
    with zipfile.ZipFile(args.src) as zin, zipfile.ZipFile(args.dst, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if SLIDE.match(item.filename):
                xml, count = process(data.decode('utf8'), args.stagger, args.fast_stagger, args.fade)
                minidom.parseString(xml.encode('utf8'))
                report.append((item.filename, count))
                data = xml.encode('utf8')
            zout.writestr(item, data)

    for name, count in sorted(report, key=lambda r: int(re.search(r'(\d+)', r[0].rsplit('/', 1)[1]).group(1))):
        label = 'skipped (already animated)' if count is None else f'{count} units'
        print(f'{name.rsplit("/", 1)[1]}: {label}')
    print('done')


if __name__ == '__main__':
    sys.exit(main())
