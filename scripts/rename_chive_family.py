#!/usr/bin/env python3
"""Rename the five tested Iansui derivative weights as 韭菜 / 韭菜注音.
Preserves outlines, character mapping, metrics, OpenType shaping and license records.
Usage: python rename_chive_family.py INPUT_DIRECTORY OUTPUT_DIRECTORY
INPUT_DIRECTORY has IansuiModified and BpmfModified directories, each with 5 TTFs.
"""
import argparse
from pathlib import Path
from fontTools.ttLib import TTFont
WEIGHTS={'Regular':400,'Medium':500,'SemiBold':600,'Bold':700,'ExtraBold':800}
FAMILIES=[('IansuiModified','HerbStudyModified','Chive','ChiveStudy','韭菜','Iansui (芫荽)'),('BpmfModified','HerbStudyBpmfModified','ChiveBpmf','ChiveStudyBpmf','韭菜注音','Bpmf Iansui (注音芫荽)')]
REPLACED={1,2,3,4,5,6,10,16,17,18,20,21,22,25}

def rename_file(src,dst,family,prefix,style,source_name):
    weight=WEIGHTS[style];ps=prefix+'-'+style
    legacy=family if style in ('Regular','Bold') else family+' '+style
    sub='Bold' if style=='Bold' else 'Regular'
    if dst.exists():raise FileExistsError(dst)
    with TTFont(src,lazy=True,recalcBBoxes=False,recalcTimestamp=False) as f:
        assert f['OS/2'].usWeightClass==weight
        t=f['name'];t.names=[r for r in t.names if r.nameID not in REPLACED]
        values={1:legacy,2:sub,3:ps+';ChiveStudy;0.2.0-preview',4:family+' '+style,5:'Version 0.200',6:ps,10:f'{family} is an unofficial derivative of {source_name}; automated weight extension. See original authors, licenses and MODIFICATIONS.txt.',16:family,17:style}
        for nid,v in values.items():
            for lang in (0x0409,0x0404):t.setName(v,nid,3,1,lang)
            t.setName(v,nid,0,4,0)
        f['head'].fontRevision=0.2
        if 'DSIG' in f:del f['DSIG']
        f.save(dst)
    with TTFont(src,lazy=True) as a,TTFont(dst,lazy=True) as b:
        for tag in a.reader.keys():
            if tag not in ('head','name','DSIG'):assert a.reader[tag]==b.reader[tag],f'{tag} changed'
        for nid in (0,7,8,9,11,12,13,14):
            original=[(r.platformID,r.platEncID,r.langID,r.toUnicode()) for r in a['name'].names if r.nameID==nid]
            final=[(r.platformID,r.platEncID,r.langID,r.toUnicode()) for r in b['name'].names if r.nameID==nid]
            assert sorted(original)==sorted(final),(nid,'attribution or licensing changed')
        for lang in (0x0409,0x0404):
            for nid,v in values.items():assert b['name'].getName(nid,3,1,lang).toUnicode()==v
        assert b['OS/2'].usWeightClass==weight and bool(b['head'].macStyle&1)==(style=='Bold')
        assert a.getGlyphOrder()==b.getGlyphOrder()
        print(f'{dst.name}: {weight}, {len(b.getGlyphOrder())} glyphs; all non-name/head tables and original attribution/license records unchanged',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    for directory,oldprefix,newdir,prefix,family,source_name in FAMILIES:
        dest=a.output/newdir;dest.mkdir(parents=True,exist_ok=True)
        for style in WEIGHTS:rename_file(a.input/directory/(oldprefix+'-'+style+'.ttf'),dest/(prefix+'-'+style+'.ttf'),family,prefix,style,source_name)
if __name__=='__main__':main()
