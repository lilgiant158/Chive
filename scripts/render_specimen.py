#!/usr/bin/env python3
"""Render the static preview with Pillow, NumPy and Noto Sans CJK in Linux."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,features
import numpy as np
assert features.check('raqm'), 'Pillow with libraqm is needed to render Unicode variation selectors'
W,H=1400,1175
im=Image.new('RGB',(W,H),'#f8f7f3');d=ImageDraw.Draw(im)
label='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';label_b='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
f=lambda s,b=False:ImageFont.truetype(label_b if b else label,s,index=3)
d.text((48,28),'韭菜｜五種字重',font=f(38,True),fill='#1e3628')
d.text((48,85),'改造自芫荽及注音芫荽 · 非官方衍生字型',font=f(22),fill='#5f645b')
d.text((290,142),'韭菜',font=f(29,True),fill='#1e3628')
d.text((820,142),'韭菜注音',font=f(29,True),fill='#1e3628')
styles=[('Regular',400,'一般'),('Medium',500,'中等'),('SemiBold',600,'半粗體'),('Bold',700,'粗體'),('ExtraBold',800,'特粗體')]
project=Path(__file__).resolve().parents[1];root=project/'fonts'; families=[('Chive','ChiveStudy',290),('ChiveBpmf','ChiveStudyBpmf',820)]
ink={folder:[] for folder,_,_ in families}
for i,(style,weight,zh) in enumerate(styles):
 y=193+i*188
 d.rounded_rectangle((48,y,1350,y+174),radius=12,fill='#fff',outline='#dadfd5',width=1)
 d.text((70,y+27),style,font=f(26,True),fill='#263d30')
 d.text((72,y+67),f'{weight} · {zh}',font=f(21),fill='#697467')
 d.line((800,y+15,800,y+159),fill='#e9e9e5',width=1)
 for folder,prefix,x in families:
  path=root/folder/(prefix+'-'+style+'.ttf');font=ImageFont.truetype(str(path),58)
  # Explicitly select 樂 (ㄩㄝˋ) using the existing IVS in the Bopomofo font.
  sample = '臺灣音樂\U000E01E1課' if folder == 'ChiveBpmf' else '臺灣音樂課'
  for j,line in enumerate([sample,'學體觀藝鬱']):
   box=d.textbbox((x,y+16+j*72),line,font=font)
   assert box[2] < (800 if x==290 else 1350)-12,(folder,style,box)
   d.text((x,y+16+j*72),line,font=font,fill='#22241e')
  # Compare total sampled ink area at a common raster size; only for these phrases.
  m=Image.new('L',(1120,600));md=ImageDraw.Draw(m);ff=ImageFont.truetype(str(path),100)
  for j,line in enumerate(['臺灣音樂教育','學體觀聽藝鬱','芫荽教案學生','我們一起練習']):md.text((25,10+j*135),line,font=ff,fill=255)
  coverage=int(np.asarray(m).sum()/255);ink[folder].append(coverage)
for name,vals in ink.items():
 print(name,vals); assert all(a<b for a,b in zip(vals,vals[1:])), (name,vals)
im.save(project/'images'/'chive-weights.png',optimize=True)
