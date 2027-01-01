import copy,hashlib,io,json,pathlib,zipfile,struct,zlib,collections
from PIL import Image
import os
root=pathlib.Path(os.environ['OPTIMIZE_WORK']); repo=pathlib.Path.cwd()
P='assets/custom/textures/item/props/casino/'
dup={
'highcard_table/cardface.png':'blackjack_table/cardface.png',
'roulette_table/chips.png':'blackjack_table/chips.png',
'highcard_table/playingcards.png':'blackjack_table/playingcards.png',
'roulette_table/sandstone.png':'coinflip_table/sandstone.png',
'snake_eyes_table/sandstone.png':'coinflip_table/sandstone.png',
'slot_machine/granite.png':'roulette_table/granite.png',
}
songs={'custom:'+s for s in ('onemoretime','btmyh','oops_song','hungry')}
songfiles={'assets/custom/sounds/'+s.split(':')[1]+'.ogg' for s in songs}
sources=['IDLIST.txt','assets/minecraft/models/block/egg.bbmodel','assets/custom/textures/item/trophies/pepsi.jpg']
def texid(s):return 'custom:'+s.split('/textures/',1)[1][:-4]
def chunks(b):
 i=8;out=[]
 while i<len(b):
  n=struct.unpack_from('>I',b,i)[0]; k=b[i+4:i+8]; d=b[i+8:i+8+n];out.append((k,d));i+=12+n
 assert i==len(b)
 return out
def samepng(a,b):
 if a==b:return
 ca,cb=chunks(a),chunks(b)
 assert [(k,v) for k,v in ca if k!=b'IDAT']==[(k,v) for k,v in cb if k!=b'IDAT']
 if ca[0][1][8]>8:assert zlib.decompress(b''.join(v for k,v in ca if k==b'IDAT'))==zlib.decompress(b''.join(v for k,v in cb if k==b'IDAT'))
 else:
  x,y=Image.open(io.BytesIO(a)),Image.open(io.BytesIO(b));assert x.size==y.size and x.mode==y.mode and x.tobytes()==y.tobytes()
def rewrite(x,refs):
 if isinstance(x,str):return refs.get(x,x)
 if isinstance(x,list):return [rewrite(v,refs) for v in x]
 if isinstance(x,dict):return {k:rewrite(v,refs) for k,v in x.items()}
 return x
def all_strings(x):
 if isinstance(x,str):yield x
 if isinstance(x,list):
  for v in x:yield from all_strings(v)
 if isinstance(x,dict):
  for v in x.values():yield from all_strings(v)
def sndname(s):return s if isinstance(s,str) else s.get('name')
def sound_missing(data):
 missing=set()
 for n,v in data.items():
  if not n.endswith('/sounds.json'):continue
  for k,o in json.loads(v).items():
   for s in o.get('sounds',[]):
    if isinstance(s,dict) and s.get('type')=='event':continue
    label=sndname(s); ns,path=label.split(':',1) if ':' in label else (n.split('/')[1],label)
    if 'assets/'+ns+'/sounds/'+path+'.ogg' not in data:missing.add((n,k,label))
 return missing
results=[]
for src in sorted(repo.glob('*.zip')):
 base=root/src.name; optimized=root/(src.stem+'-lossless-measure.zip')
 assert src.read_bytes()==base.read_bytes()
 with zipfile.ZipFile(base) as z,zipfile.ZipFile(optimized) as oz:
  assert z.testzip() is None and oz.testzip() is None
  infos=z.infolist(); orig={i.filename:z.read(i) for i in infos}; data={i.filename:oz.read(i) for i in oz.infolist()}; assert orig.keys()==data.keys()
  for name in orig:
   if name.endswith('.png'):samepng(orig[name],data[name])
   else:assert orig[name]==data[name],name
  freed={}; refs={}; remap={}
  for a,b in dup.items():
   a,b=P+a,P+b
   if a not in data:continue
   assert orig[a]==orig[b] and data[a]==data[b],(a,b)
   assert a+'.mcmeta' not in data and b+'.mcmeta' not in data
   refs[texid(a)]=texid(b);remap[a]=b;freed[a]='duplicate';del data[a]
  for n in songfiles:
   if n in data:freed[n]='song';del data[n]
  for n in sources:
   if n not in data:continue
   archive=repo/'source-assets'/n
   archive.parent.mkdir(parents=True,exist_ok=True)
   if archive.exists():assert archive.read_bytes()==orig[n]
   else:archive.write_bytes(orig[n])
   freed[n]='source-only';del data[n]
  changes={}
  for n,b in list(data.items()):
   if not n.endswith(('.json','.mcmeta')):continue
   o=json.loads(b);new=rewrite(o,refs)
   if n.endswith('/sounds.json'):
    for k,v in list(new.items()):
     if not isinstance(v,dict):continue
     sounds=v.get('sounds',[])
     remain=[s for s in sounds if sndname(s) not in songs]
     if remain!=sounds:
      if remain:v['sounds']=remain
      else:del new[k]
     # Explicitly repair the sole obvious typo where the actual local sound exists.
     if k=='football.goalwhistle' and 'assets/custom/sounds/goalwhistle.ogg' in data:
      for i,s in enumerate(remain):
       if sndname(s)=='custom:goalwhsitle':
        if isinstance(s,str):remain[i]='custom:goalwhistle'
        else:s['name']='custom:goalwhistle'
      if k in new and remain!=sounds:new[k]['sounds']=remain
   if new!=o:
    data[n]=(json.dumps(new,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    changes[n]='manifest' if n.endswith('/sounds.json') else 'texture remap'
  # Verify structural equivalence of every changed JSON model, including all geometry/UVs.
  for n,v in data.items():
   if n.endswith(('.json','.mcmeta')) and not n.endswith('/sounds.json'):
    assert json.loads(v)==rewrite(json.loads(orig[n]),refs),n
    assert not(set(all_strings(json.loads(v))) & refs.keys()),n
   elif not n.endswith(('.png','.json','.mcmeta')):assert orig[n]==v,n
  assert set(orig)-set(data)==set(freed)
  assert all(data[b]==oz.read(a) for a,b in remap.items())
  assert not(sound_missing(data)-sound_missing(orig)),(src,sound_missing(data)-sound_missing(orig))
  assert all(x not in data for x in songfiles)
  assert all(not(set(all_strings(json.loads(v)))&songs) for n,v in data.items() if n.endswith('/sounds.json'))
  # Keep ZIP layout, pack.mcmeta, icon/atlas/animation metadata, filenames and compression method.
  tmp=src.with_suffix('.tmp')
  with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
   for i in infos:
    if i.filename in data:zz.writestr(copy.copy(i),data[i.filename],compress_type=i.compress_type,compresslevel=9)
   zz.comment=z.comment
  with zipfile.ZipFile(tmp) as zz:
   assert zz.testzip() is None and set(zz.namelist())==set(data) and len(zz.namelist())==len(set(zz.namelist()))
   assert all(zz.read(k)==v for k,v in data.items())
  tmp.replace(src)
  r={'pack':src.name,'before':base.stat().st_size,'after':src.stat().st_size,'saved':base.stat().st_size-src.stat().st_size,'removed':freed,'changes':changes,'remaining_missing_sounds':sorted(sound_missing(data)),'sha1':hashlib.sha1(src.read_bytes()).hexdigest(),'png_recompressed':sum(n.endswith('.png') and orig[n]!=data[n] for n in data)}
  results.append(r);print(json.dumps(r),flush=True)
(root/'results.json').write_text(json.dumps(results,indent=2))
