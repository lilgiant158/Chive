#!/usr/bin/env python3
"""Pair the original regular and existing FreeType bold as one static font family."""
import argparse
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from fontTools.ttLib import TTFont

FAMILY = '芫荽（改）'
POSTSCRIPT = 'HerbStudyModified'
STYLES = ('Regular', 'Bold')
REPLACED = {1,2,3,4,6,16,17,18,20,21,22,25}

def check_license(license_path, regular):
    text = license_path.read_text(encoding='utf-8-sig')
    if 'SIL OPEN FONT LICENSE' not in text.upper():
        raise ValueError('Please supply the original OFL.txt.')
    # RFNs, if declared, appear with the copyright, not in generic OFL text.
    header = re.split(r'(?im)^\s*SIL OPEN FONT LICENSE\s+Version', text, maxsplit=1)[0]
    with TTFont(regular) as f:
        for n in f['name'].names:
            if n.nameID == 0:
                header += '\n' + n.toUnicode(errors='replace')
    if re.search(r'reserved\s+font\s+names?', header, re.I) and re.search(r'iansui|芫荽', header, re.I):
        raise ValueError('This source may declare a reserved font name. Use the current official version with its matching OFL, or choose a distinct name with --family and --ps-prefix.')

def names(font, family, prefix, style):
    ps = prefix + '-' + style
    table = font['name']
    table.names = [r for r in table.names if r.nameID not in REPLACED]
    values = {1:family,2:style,3:ps+';local-family-1',4:family+' '+style,6:ps,16:family,17:style}
    for i,value in values.items():
        # Keep the default and Traditional Chinese family identical. Use Unicode
        # records rather than lossy MacRoman encodings for the Chinese name.
        for lang in (0x0409,0x0404):
            table.setName(value,i,3,1,lang)
        table.setName(value,i,0,4,0)
    os2 = font['OS/2']
    os2.usWeightClass = 700 if style == 'Bold' else 400
    os2.fsSelection &= ~((1<<0)|(1<<5)|(1<<6)|(1<<9))
    os2.fsSelection |= (1<<5) if style == 'Bold' else (1<<6)
    font['head'].macStyle = (font['head'].macStyle & ~3) | (1 if style == 'Bold' else 0)
    if 'DSIG' in font:
        del font['DSIG']

def make(source, target, family, prefix, style):
    # Preserve the existing outline, metric, cmap and OpenType layout tables.
    with TTFont(source, lazy=True, recalcBBoxes=False, recalcTimestamp=False) as font:
        names(font,family,prefix,style)
        font.save(target)
    with TTFont(source, lazy=True) as a, TTFont(target, lazy=True) as b:
        for tag in a.reader.keys():
            if tag not in ('name','head','OS/2','DSIG') and a.reader[tag] != b.reader[tag]:
                raise ValueError(f'{style}: unexpectedly changed {tag}')
        for lang in (0x0409,0x0404):
            for nid,expected in ((1,family),(2,style),(16,family),(17,style)):
                assert b['name'].getName(nid,3,1,lang).toUnicode() == expected
        assert b['OS/2'].usWeightClass == (700 if style=='Bold' else 400)
        assert bool(b['OS/2'].fsSelection & 32) == (style=='Bold')
        assert bool(b['OS/2'].fsSelection & 64) == (style=='Regular')
        assert bool(b['head'].macStyle & 1) == (style=='Bold')
    print(f'Validated {style}: outlines, metrics and layout tables unchanged.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('regular',type=Path)
    p.add_argument('bold',type=Path)
    p.add_argument('license',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--family',default=FAMILY)
    p.add_argument('--ps-prefix',default=POSTSCRIPT)
    a=p.parse_args()
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9-]{0,45}',a.ps_prefix): p.error('Invalid ASCII PostScript prefix')
    if not all(x.is_file() for x in (a.regular,a.bold,a.license)): p.error('Check input paths.')
    if a.output.exists(): p.error('Output folder already exists; choose a new folder to avoid overwriting.')
    if a.family == FAMILY or re.search('iansui|芫荽',a.family+' '+a.ps_prefix,re.I): check_license(a.license,a.regular)
    else:
        if 'SIL OPEN FONT LICENSE' not in a.license.read_text(encoding='utf-8-sig').upper(): p.error('Original OFL.txt required')
    with TTFont(a.regular) as r, TTFont(a.bold) as b:
        if any('glyf' not in f or 'fvar' in f for f in (r,b)): p.error('Two static TTF files are required')
        if r.getBestCmap()!=b.getBestCmap() or r.getGlyphOrder()!=b.getGlyphOrder() or r['head'].unitsPerEm!=b['head'].unitsPerEm: p.error('Regular and Bold must derive from the same original font.')
        if b['OS/2'].usWeightClass != 700: p.error('Second file must be the generated Bold (700).')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=a.output.parent) as tmp:
        stage=Path(tmp)/'family'; stage.mkdir()
        for src,style in zip((a.regular,a.bold),STYLES):
            make(src,stage/(a.ps_prefix+'-'+style+'.ttf'),a.family,a.ps_prefix,style)
        shutil.copy2(a.license,stage/'OFL.txt')
        stage.rename(a.output)
    print('Family:',a.family,'\nCreated:',a.output.resolve())

if __name__=='__main__': main()
