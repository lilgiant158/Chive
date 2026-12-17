#!/usr/bin/env python3
"""Build a local Regular/Bold Bopomofo font family from the original BpmfIansui ZIP."""
import argparse
import ctypes as C
import io
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
import freetype as ft

FAMILY = '芫荽注音（改）'
PREFIX = 'HerbStudyBpmfModified'
SOURCE = 'BpmfIansui-Regular.ttf'
LICENSES = ('LICENSE-Iansui.txt', 'LICENSE-2.0.txt', 'NOTICE.txt')
NAME_IDS = {1,2,3,4,6,16,17,18,20,21,22,25}

def name_font(f, style):
    n = f['name']; ps = PREFIX + '-' + style
    n.names = [r for r in n.names if r.nameID not in NAME_IDS]
    vals = {1:FAMILY,2:style,3:ps+';local-bpmf-1',4:FAMILY+' '+style,6:ps,16:FAMILY,17:style}
    for i,v in vals.items():
        for lang in (0x409,0x404): n.setName(v,i,3,1,lang)
        n.setName(v,i,0,4,0)  # Unicode names; avoid lossy MacRoman encoding
    note = 'Modified from Bpmf Iansui by local automated outline emboldening; pronunciation components retained. See accompanying licenses and MODIFICATIONS.txt.'
    for lang in (0x409,0x404): n.setName(note,10,3,1,lang)
    # Preserve upstream attribution in the font itself as well as the included notices.
    copyright_note = 'Copyright 2022 But Ko (Bpmf Iansui); Copyright 2020 But Ko (Bopomofo IVS Font Specification); Iansui: Copyright But Ko; Klee One: Copyright 2020 The Klee Project Authors.'
    for lang in (0x409,0x404): n.setName(copyright_note,0,3,1,lang)
    b=style=='Bold'; os=f['OS/2']; os.usWeightClass=700 if b else 400
    os.fsSelection=(os.fsSelection & ~((1<<0)|(1<<5)|(1<<6)|(1<<9))) | ((1<<5) if b else (1<<6))
    f['head'].macStyle=(f['head'].macStyle & ~3) | int(b)
    if 'DSIG' in f: del f['DSIG']

def embolden(coords,ends,flags,amount):
    if len(coords)>32767 or len(ends)>32767: raise ValueError('Outline too large')
    points=(ft.FT_Vector*len(coords))(*(ft.FT_Vector(round(x*64),round(y*64)) for x,y in coords))
    tags=(C.c_ubyte*len(coords))(*(int(t)&1 for t in flags))
    contours=(C.c_short*len(ends))(*ends)
    o=ft.FT_Outline(len(ends),len(coords),points,tags,contours,0)
    if ft.FT_Outline_Check(C.byref(o)): raise ValueError('Invalid outline')
    err=ft.FT_Outline_EmboldenXY(C.byref(o),C.c_long(amount*64),C.c_long(amount*64))
    if err: raise ValueError(f'FreeType error {err}')
    return GlyphCoordinates((round(p.x/64-amount/2),round(p.y/64-amount/2)) for p in points)

def annotations(glyf,names):
    keep=set()
    def visit(n):
        if n in keep: return
        keep.add(n); g=glyf[n]
        if g.isComposite():
            for c in g.components: visit(c.glyphName)
    for n in names:
        if n.startswith('z_'): visit(n)
    if not keep: raise ValueError('Expected named Bopomofo annotation components not found')
    return keep

def bounds(g):
    return getattr(g,'xMin',0),getattr(g,'yMax',0)

def build(raw,target,style,fraction):
    with TTFont(io.BytesIO(raw),lazy=True,recalcBBoxes=False,recalcTimestamp=False) as f:
        name_font(f,style)
        if style=='Bold':
            f.recalcBBoxes=True
            glyf=f['glyf']; names=f.getGlyphOrder(); keep=annotations(glyf,names)
            old_bounds={n:bounds(glyf[n]) for n in names}
            amount=round(f['head'].unitsPerEm*fraction); count=0
            for n in names:
                g=glyf[n]
                if n in keep or g.isComposite() or g.numberOfContours<=0: continue
                g.coordinates=embolden(g.coordinates,g.endPtsOfContours,g.flags,amount)
                # Retain original point order and composite structure; mark overlap.
                g.flags[0]|=0x40
                count+=1
                if count%2000==0: print(f'Bold: {count} outlines processed',flush=True)
            glyf.removeHinting()
            for tag in ('fpgm','prep','cvt ','hdmx','LTSH','VDMX'):
                if tag in f: del f[tag]
            # Recompute the bounds of composites, but do not move their components.
            for n in names:
                g=glyf[n]; g.recalcBounds(glyf)
                old_x,old_y=old_bounds[n]; new_x,new_y=bounds(g)
                aw,lsb=f['hmtx'][n]; f['hmtx'][n]=(aw,lsb+new_x-old_x)
                if 'vmtx' in f:
                    ah,tsb=f['vmtx'][n]; f['vmtx'][n]=(ah,tsb+old_y-new_y)
            print(f'Bold: {count} modified simple outlines; {len(keep)} annotation glyphs preserved.',flush=True)
        with target.open("wb") as out: f.save(out)
    validate(raw,target,style)

def validate(raw,target,style):
    with TTFont(io.BytesIO(raw),lazy=True) as src, TTFont(target,lazy=True) as dst:
        assert src.getGlyphOrder()==dst.getGlyphOrder(), 'Glyph order changed'
        for tag in ('cmap','GSUB'):
            assert src.reader[tag]==dst.reader[tag], f'{tag} changed (including IVS or pronunciation selection)'
        for tag in ('GPOS','GDEF'):
            if tag in src: assert src.reader[tag]==dst.reader[tag],f'{tag} changed'
        for tag in ('hmtx','vmtx'):
            if tag in src:
                assert all(src[tag][n][0]==dst[tag][n][0] for n in src.getGlyphOrder()),f'{tag} advance changed'
        if style=='Regular':
            for tag in src.reader.keys():
                if tag not in ('name','head','OS/2','DSIG','post'): assert src.reader[tag]==dst.reader[tag],f'Regular {tag} changed'
        else:
            a,b=src['glyf'],dst['glyf']; names=src.getGlyphOrder(); keep=annotations(a,names)
            for n in names:
                g,h=a[n],b[n]
                assert g.isComposite()==h.isComposite(),f'Composite changed: {n}'
                if g.isComposite(): assert [c.__dict__ for c in g.components]==[c.__dict__ for c in h.components],f'Components moved: {n}'
                if n in keep:
                    ac,ae,af=g.getCoordinates(a); bc,be,bf=h.getCoordinates(b)
                    assert ac==bc and ae==be,f'Annotation changed: {n}'
        for lang in (0x409,0x404):
            for nid, expected in ((1,FAMILY),(2,style),(16,FAMILY),(17,style),(6,PREFIX+'-'+style)):
                assert dst['name'].getName(nid,3,1,lang).toUnicode()==expected
        assert dst['OS/2'].usWeightClass==(700 if style=='Bold' else 400)
        assert bool(dst['OS/2'].fsSelection&32)==(style=='Bold')
        assert bool(dst['head'].macStyle&1)==(style=='Bold')
    face=ft.Face(str(target))
    for i in range(face.num_glyphs): face.load_glyph(i,ft.FT_LOAD_NO_SCALE|ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_NO_BITMAP)
    print(f'{style}: checked {face.num_glyphs} glyphs; cmap/IVS, GSUB and advances preserved.',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('zipfile',type=Path); p.add_argument('output',type=Path); p.add_argument('--strength',type=float,default=.022,help='Fraction of em added to main text (default .022)'); args=p.parse_args()
    if not .005<=args.strength<=.035: p.error('Strength must be between .005 and .035')
    if args.output.exists(): p.error('Output folder already exists. Choose a new folder to avoid overwriting.')
    with zipfile.ZipFile(args.zipfile) as z:
        raw=z.read(SOURCE); licenses={n:z.read(n) for n in LICENSES}
    if b'SIL OPEN FONT LICENSE' not in licenses['LICENSE-Iansui.txt'].upper(): p.error('Expected original license missing')
    with TTFont(io.BytesIO(raw)) as f:
        if 'glyf' not in f or 'fvar' in f or not any(t.format==14 for t in f['cmap'].tables) or 'GSUB' not in f: p.error('Expected static Bpmf Iansui IVS font')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        stage=Path(temp)/'family'; stage.mkdir()
        for style in ('Regular','Bold'): build(raw,stage/(PREFIX+'-'+style+'.ttf'),style,args.strength)
        for n,data in licenses.items(): (stage/n).write_bytes(data)
        (stage/'MODIFICATIONS.txt').write_text('芫荽注音（改） — derivative of Bpmf Iansui (Copyright 2022 But Ko).\nRegular: renamed, original glyph outlines retained. Bold: FreeType automated emboldening of main simple glyphs; original annotation components, IVS mappings, GSUB, and advances retained. Both faces share family and style-link metadata. Original copyright and license notices included.\n',encoding='utf-8')
        stage.rename(args.output)
    print('Created:',args.output.resolve())

if __name__=='__main__': main()
