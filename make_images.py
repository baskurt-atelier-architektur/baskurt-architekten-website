import os,sys,json
sys.path.insert(0,os.path.dirname(__file__))
from PIL import Image
from images import IMG
R=os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(R,'medien') if os.path.isdir(os.path.join(R,'medien')) else os.path.join(R,'..'))
out=os.path.join(R,'out','img');os.makedirs(out,exist_ok=True);meta={}
for k,lst in IMG.items():
  for i,(src,alt) in enumerate(lst,1):
    im=Image.open(src).convert('RGB');w,h=im.size;name=f'{k}-{i}'
    tiers=[W for W in (800,1400) if W<w*0.9]+[min(w,2400)]
    for W in tiers:
      c=im.copy()
      if w>W: c=c.resize((W,round(h*W/w)),Image.LANCZOS)
      c.save(f'{out}/{name}-{W}.webp','WEBP',quality=(86 if W>1400 else 84),method=6)
    meta[name]={'alt':alt,'w':w,'h':h,'t':tiers}
json.dump(meta,open(os.path.join(R,'imgmeta.json'),'w'),ensure_ascii=False,indent=0)
print(len(meta))
