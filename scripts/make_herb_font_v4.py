#!/usr/bin/env python3
"""Local static TrueType derivative generator using FreeType and fontTools."""
import argparse
import ctypes as C
from pathlib import Path
import shutil
from array import array
import freetype as ft
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

STYLES = {'Regular':(400,0), 'Medium':(500,.008), 'SemiBold':(600,.014), 'Bold':(700,.022), 'ExtraBold':(800,.030)}
FAMILY='Herb Study FT'
PS='HerbStudyFT'

def outline(coords, ends, flags, amount):
    if len(coords)>32767 or len(ends)>32767:
        raise ValueError('FreeType outline size limit')
    pts=(ft.FT_Vector*len(coords))(*(ft.FT_Vector(round(x*64),round(y*64)) for x,y in coords))
    tags=(C.c_ubyte*len(coords))(*(int(f)&1 for f in flags))
    contours=(C.c_short*len(ends))(*ends)
    o=ft.FT_Outline(len(ends),len(coords),pts,tags,contours,0)
    err=ft.FT_Outline_Check(C.byref(o))
    if err: raise ValueError(f'FT_Outline_Check: {err}')
    err=ft.FT_Outline_EmboldenXY(C.byref(o), C.c_long(amount*64), C.c_long(amount*64))
    if err: raise ValueError(f'FT_Outline_EmboldenXY: {err}')
    # Center added thickness around original layout.
    return GlyphCoordinates((round(p.x/64-amount/2),round(p.y/64-amount/2)) for p in pts)

def make(source, dest, style):
    weight, fraction=STYLES[style]
    with TTFont(source) as font:
        if 'glyf' not in font or 'fvar' in font:
            raise ValueError('A static TrueType glyf font is required')
        if any(t in font for t in ('COLR','SVG ','CBDT','sbix','VARC')):
            raise ValueError('Color/variable outlines are not supported')
        original_cmap=font.getBestCmap().copy()
        glyphs=font['glyf']; names=font.getGlyphOrder(); amount=round(font['head'].unitsPerEm*fraction)
        changed={}; count=0
        if amount:
            # Read all contours from the original glyph table before replacing any.
            for name in names:
                old=glyphs[name]; coords,ends,flags=old.getCoordinates(glyphs)
                if not ends: continue
                if any(int(f)&0x80 for f in flags): raise ValueError(f'Unsupported cubic glyph: {name}')
                try: newcoords=outline(coords,ends,flags,amount)
                except Exception as e: raise RuntimeError(f'{name}: {e}') from e
                g=Glyph(); g.numberOfContours=len(ends); g.coordinates=newcoords
                g.endPtsOfContours=list(ends); g.flags=array('B',(int(f)&1 for f in flags)); g.flags[0]|=0x40
                g.program=Program(); g.program.fromBytecode([])
                changed[name]=g; count+=1
                if count%2000==0: print(f'{style}: {count} outlines processed',flush=True)
            for name,g in changed.items():
                old=glyphs[name]; old.recalcBounds(glyphs) if not hasattr(old,'xMin') else None
                old_x=getattr(old,'xMin',0); old_y=getattr(old,'yMax',0)
                g.recalcBounds(glyphs)
                aw,lsb=font['hmtx'].metrics[name]; font['hmtx'].metrics[name]=(aw,lsb+g.xMin-old_x)
                if 'vmtx' in font:
                    ah,tsb=font['vmtx'].metrics[name]; font['vmtx'].metrics[name]=(ah,tsb+old_y-g.yMax)
            for name,g in changed.items(): glyphs[name]=g
            glyphs.removeHinting()
            for tag in ('fpgm','prep','cvt ','hdmx','LTSH','VDMX','DSIG'):
                if tag in font: del font[tag]
            # Some fonts use point-based GPOS/GDEF anchors; contour point order is retained.
        elif 'DSIG' in font: del font['DSIG']
        n=font['name']; legacy=FAMILY if style in ('Regular','Bold') else FAMILY+' '+style
        ps=PS+'-'+style
        records={1:legacy,2:'Bold' if style=='Bold' else 'Regular',3:ps+';local-v4',4:FAMILY+' '+style,6:ps,16:FAMILY,17:style}
        # Remove old family aliases (including WWS and variable PS prefixes).
        n.names=[r for r in n.names if r.nameID not in set(records)|{18,20,21,22,25}]
        for i,v in records.items():
            n.setName(v,i,3,1,0x409); n.setName(v,i,1,0,0)
        os2=font['OS/2']; os2.usWeightClass=weight
        os2.fsSelection=(os2.fsSelection & ~((1<<0)|(1<<5)|(1<<6)|(1<<9))) | ((1<<5) if style=='Bold' else (1<<6) if style=='Regular' else 0)
        font['head'].macStyle=(font['head'].macStyle & ~3)|(1 if style=='Bold' else 0)
        target=dest/(ps+'.ttf'); temp=dest/(ps+'.tmp.ttf')
        if target.exists() or temp.exists(): raise FileExistsError(target)
        try:
            font.save(temp)
            with TTFont(temp) as check:
                if check.getBestCmap()!=original_cmap or check.getGlyphOrder()!=names: raise ValueError('Glyph mapping changed')
                for name in names: check['glyf'][name].getCoordinates(check['glyf'])
                if check['OS/2'].usWeightClass!=weight: raise ValueError('Wrong weight')
            face=ft.Face(str(temp))
            for i in range(face.num_glyphs): face.load_glyph(i,ft.FT_LOAD_NO_SCALE|ft.FT_LOAD_NO_HINTING|ft.FT_LOAD_NO_BITMAP)
            del face
            temp.rename(target)
        finally:
            if temp.exists(): temp.unlink()
        print(f'Created and checked {target}: {len(names)} glyphs; {count} modified outlines.',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source',type=Path); p.add_argument('license',type=Path); p.add_argument('output',type=Path); p.add_argument('style',choices=[*STYLES,'all'],default='Bold',nargs='?'); a=p.parse_args()
    if not a.source.is_file() or a.source.suffix.lower()!='.ttf': p.error('Source TTF not found')
    if not a.license.is_file() or 'SIL OPEN FONT LICENSE' not in a.license.read_text(encoding='utf-8-sig').upper(): p.error('Original OFL.txt required')
    a.output.mkdir(parents=True,exist_ok=True); outlicense=a.output/'OFL.txt'
    if outlicense.exists() and outlicense.read_bytes()!=a.license.read_bytes(): p.error('Different license already exists in output folder')
    if not outlicense.exists(): shutil.copy2(a.license,outlicense)
    for s in STYLES if a.style=='all' else [a.style]: make(a.source,a.output,s)

if __name__=='__main__': main()
