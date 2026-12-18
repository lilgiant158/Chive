#!/usr/bin/env python3
"""Create experimental Medium (500), SemiBold (600) and ExtraBold (800) faces from the published Regular TTFs.
Requires fontTools and the native FreeType 2 library. No in-place edits.
"""
import argparse
import ctypes as C
import ctypes.util
from pathlib import Path
from array import array
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from fontTools.ttLib.tables.ttProgram import Program

class Vector(C.Structure):
    _fields_=[('x',C.c_long),('y',C.c_long)]
class Outline(C.Structure):
    _fields_=[('n_contours',C.c_short),('n_points',C.c_short),('points',C.POINTER(Vector)),('tags',C.POINTER(C.c_ubyte)),('contours',C.POINTER(C.c_short)),('flags',C.c_int)]

def library():
    path=C.util.find_library('freetype')
    if not path: raise RuntimeError('Native FreeType 2 library not found')
    ft=C.CDLL(path)
    ft.FT_Outline_Check.argtypes=[C.POINTER(Outline)]
    ft.FT_Outline_Check.restype=C.c_int
    ft.FT_Outline_EmboldenXY.argtypes=[C.POINTER(Outline),C.c_long,C.c_long]
    ft.FT_Outline_EmboldenXY.restype=C.c_int
    ft.FT_Init_FreeType.argtypes=[C.POINTER(C.c_void_p)]
    ft.FT_New_Face.argtypes=[C.c_void_p,C.c_char_p,C.c_long,C.POINTER(C.c_void_p)]
    ft.FT_Load_Glyph.argtypes=[C.c_void_p,C.c_uint,C.c_int32]
    ft.FT_Done_Face.argtypes=[C.c_void_p]
    ft.FT_Done_FreeType.argtypes=[C.c_void_p]
    return ft
FT=library()
STYLES={'Medium':(500,.008),'SemiBold':(600,.014),'ExtraBold':(800,.030)}

def embolden(coords,ends,flags,amount):
    if len(coords)>32767 or len(ends)>32767: raise ValueError('Outline too large')
    if any(int(f)&0x80 for f in flags): raise ValueError('Unexpected cubic glyph')
    points=(Vector*len(coords))(*(Vector(round(x*64),round(y*64)) for x,y in coords))
    tags=(C.c_ubyte*len(coords))(*(int(t)&1 for t in flags))
    contours=(C.c_short*len(ends))(*ends)
    o=Outline(len(ends),len(coords),points,tags,contours,0)
    if FT.FT_Outline_Check(C.byref(o)): raise ValueError('Invalid outline')
    error=FT.FT_Outline_EmboldenXY(C.byref(o),amount*64,amount*64)
    if error: raise ValueError(f'Embolden error {error}')
    return GlyphCoordinates((round(p.x/64-amount/2),round(p.y/64-amount/2)) for p in points)

def annotation_names(glyf,names):
    keep=set()
    def visit(n):
        if n in keep:return
        keep.add(n)
        if glyf[n].isComposite():
            for c in glyf[n].components:visit(c.glyphName)
    for n in names:
        if n.startswith('z_'): visit(n)
    if not keep:raise ValueError('Missing Bopomofo annotation glyphs')
    return keep

def bounds(g):return getattr(g,'xMin',0),getattr(g,'yMax',0)

def rename(font,family,prefix,style):
    weight,_=STYLES[style];ps=prefix+'-'+style
    n=font['name']; n.names=[r for r in n.names if r.nameID not in {1,2,3,4,6,16,17,18,20,21,22,25}]
    # IDs 16/17 maintain the shared typographic family. IDs 1/2 are
    # legacy RIBBI names: an independent upright family prevents old apps
    # that only recognize Regular/Bold/Italic/Bold Italic from collisions.
    vals={1:family+' '+style,2:'Regular',3:ps+';experimental-'+style.lower()+'-1',4:family+' '+style,6:ps,16:family,17:style}
    for i,v in vals.items():
        for lang in (0x409,0x404):n.setName(v,i,3,1,lang)
        n.setName(v,i,0,4,0)
    note=f'Experimental automated {style} derivative; main text emboldened from the original Regular, not from Bold. See accompanying licenses and notes.'
    for lang in (0x409,0x404): n.setName(note,10,3,1,lang)
    os=font['OS/2']; os.usWeightClass=weight
    os.fsSelection &= ~((1<<0)|(1<<5)|(1<<6)|(1<<9))
    font['head'].macStyle &= ~3
    if 'DSIG' in font:del font['DSIG']

def validate(src,dst,bpmf,family,prefix,style):
    weight,_=STYLES[style]
    with TTFont(src,lazy=True) as a,TTFont(dst,lazy=True) as b:
        names=a.getGlyphOrder();assert names==b.getGlyphOrder()
        for tag in ('cmap','GSUB','GPOS','GDEF'):
            if tag in a:assert a.reader[tag]==b.reader[tag],f'{tag} changed'
        for tag in ('hmtx','vmtx'):
            if tag in a:assert all(a[tag][n][0]==b[tag][n][0] for n in names),f'{tag} advances changed'
        ga,gb=a['glyf'],b['glyf']
        if bpmf:
            keep=annotation_names(ga,names)
            for n in names:
                g,h=ga[n],gb[n]
                assert g.isComposite()==h.isComposite(),n
                if g.isComposite():assert [c.__dict__ for c in g.components]==[c.__dict__ for c in h.components],n
                if n in keep:
                    ac,ae,_=g.getCoordinates(ga); bc,be,_=h.getCoordinates(gb)
                    assert ac==bc and ae==be,n
            print(f'{len(keep)} annotation glyphs unchanged')
        for n in names:gb[n].getCoordinates(gb)
        assert b['OS/2'].usWeightClass==weight
        assert not b['head'].macStyle&3
        for lang in (0x409,0x404):
            for i,v in {1:family+' '+style,2:'Regular',6:prefix+'-'+style,16:family,17:style}.items():assert b['name'].getName(i,3,1,lang).toUnicode()==v
    lib=C.c_void_p(); face=C.c_void_p()
    if FT.FT_Init_FreeType(C.byref(lib)):raise RuntimeError('Could not init FreeType')
    try:
        if FT.FT_New_Face(lib,str(dst).encode(),0,C.byref(face)):raise RuntimeError('Could not read TTF')
        try:
            for i in range(len(names)):
                e=FT.FT_Load_Glyph(face,i,1|2|8)
                if e:raise RuntimeError(f'Invalid glyph {i}: {e}')
        finally:FT.FT_Done_Face(face)
    finally:FT.FT_Done_FreeType(lib)
    print(f'Validated {len(names)} glyphs, weight {weight}, shared typographic family, cmap/layout/advances.',flush=True)

def build(src,dst,bpmf,style):
    weight,fraction=STYLES[style]
    if dst.exists():raise FileExistsError(dst)
    with TTFont(src,recalcTimestamp=False) as f:
        assert f['OS/2'].usWeightClass==400 and 'glyf' in f and 'fvar' not in f
        family=f['name'].getDebugName(16);prefix=f['name'].getDebugName(6).removesuffix('-Regular')
        g=f['glyf'];names=f.getGlyphOrder();amount=round(f['head'].unitsPerEm*fraction)
        count=0
        if bpmf:
            keep=annotation_names(g,names); old={n:bounds(g[n]) for n in names}
            for n in names:
                x=g[n]
                if n in keep or x.isComposite() or x.numberOfContours<=0:continue
                x.coordinates=embolden(x.coordinates,x.endPtsOfContours,x.flags,amount);x.flags[0]|=0x40;count+=1
                if count%4000==0:print(f'{family}: {count} contours',flush=True)
            for n in names:
                x=g[n];x.recalcBounds(g); ox,oy=old[n];nx,ny=bounds(x);aw,lsb=f['hmtx'][n];f['hmtx'][n]=aw,lsb+nx-ox
                if 'vmtx' in f:
                    ah,tsb=f['vmtx'][n];f['vmtx'][n]=ah,tsb+oy-ny
        else:
            changed={}
            for n in names:
                x=g[n]; coords,ends,flags=x.getCoordinates(g)
                if not ends:continue
                y=Glyph();y.numberOfContours=len(ends);y.coordinates=embolden(coords,ends,flags,amount);y.endPtsOfContours=list(ends);y.flags=array('B',(int(v)&1 for v in flags));y.flags[0]|=0x40; y.program=Program();y.program.fromBytecode([]);changed[n]=y;count+=1
                if count%4000==0:print(f'{family}: {count} contours',flush=True)
            for n,y in changed.items():
                x=g[n]
                if not hasattr(x,'xMin'):x.recalcBounds(g)
                ox,oy=bounds(x);y.recalcBounds(g);nx,ny=bounds(y);aw,lsb=f['hmtx'][n];f['hmtx'][n]=aw,lsb+nx-ox
                if 'vmtx' in f:
                    ah,tsb=f['vmtx'][n];f['vmtx'][n]=ah,tsb+oy-ny
            for n,y in changed.items():g[n]=y
        g.removeHinting()
        for tag in ('fpgm','prep','cvt ','hdmx','LTSH','VDMX'):
            if tag in f:del f[tag]
        rename(f,family,prefix,style)
        dst.parent.mkdir(parents=True,exist_ok=True)
        f.save(dst)
    print(f'{dst}: {count} modified outlines, strength {fraction}, {amount} units',flush=True)
    validate(src,dst,bpmf,family,prefix,style)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('regular',type=Path);p.add_argument('output',type=Path);p.add_argument('--bpmf',action='store_true');p.add_argument('--style',choices=STYLES,required=True);a=p.parse_args()
    build(a.regular,a.output,a.bpmf,a.style)
if __name__=='__main__':main()
