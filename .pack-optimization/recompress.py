import pathlib,zipfile,io,zlib,struct,hashlib,copy,json,collections,time
from PIL import Image
import os
root=pathlib.Path(os.environ['OPTIMIZE_INPUT'])
out=pathlib.Path(os.environ['OPTIMIZE_WORK'])
Z=b'\x89PNG\r\n\x1a\n'
def chunks(data):
 if not data.startswith(Z):raise ValueError()
 i=8; chunks=[]
 while i<len(data):
  n=struct.unpack_from('>I',data,i)[0];k=data[i+4:i+8];d=data[i+8:i+8+n]
  chunks.append((k,d));i+=12+n
  if k==b'IEND':break
 if i!=len(data):raise ValueError('extra data')
 return chunks
def png(c):return Z+b''.join(struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff) for k,d in c)
def alter(c,idat):
 o=[];seen=False
 for k,d in c:
  if k!=b'IDAT':o.append((k,d))
  elif not seen:o.append((k,idat));seen=True
 return png(o)
def defsize(d):
 c=zlib.compressobj(9,zlib.DEFLATED,-15);return len(c.compress(d)+c.flush())
def p_opt(d):
 c=chunks(d);raw=zlib.decompress(b''.join(v for k,v in c if k==b'IDAT'));best=d
 def candidate(nd):
  nonlocal best
  if defsize(nd)<defsize(best):best=nd
 for strategy in [zlib.Z_DEFAULT_STRATEGY,zlib.Z_FILTERED,zlib.Z_RLE]:
  comp=zlib.compressobj(9,zlib.DEFLATED,15,9,strategy)
  candidate(alter(c,comp.compress(raw)+comp.flush()))
 # Refilter scanlines only when IHDR, palette and transparency are unchanged.
 if not any(k in (b'acTL',b'fcTL',b'fdAT') for k,v in c) and c[0][1][8]<=8:
  try:
   im=Image.open(io.BytesIO(d));im.load();b=io.BytesIO();im.save(b,format='PNG',optimize=True,compress_level=9)
   nc=chunks(b.getvalue())
   if [(k,v) for k,v in nc if k in (b'IHDR',b'PLTE',b'tRNS')]==[(k,v) for k,v in c if k in (b'IHDR',b'PLTE',b'tRNS')]:
    nd=alter(c,b''.join(v for k,v in nc if k==b'IDAT'))
    nim=Image.open(io.BytesIO(nd));nim.load()
    if im.mode==nim.mode and im.size==nim.size and im.tobytes()==nim.tobytes():candidate(nd)
  except Exception:pass
 if best!=d:
  assert [(k,v) for k,v in chunks(best) if k!=b'IDAT']==[(k,v) for k,v in c if k!=b'IDAT']
  # For unusual PNG bit depths, only exactly equal decompressed scanlines permitted.
  if c[0][1][8]>8:assert zlib.decompress(b''.join(v for k,v in chunks(best) if k==b'IDAT'))==raw
  else:
   a=Image.open(io.BytesIO(d));b=Image.open(io.BytesIO(best))
   assert a.size==b.size and a.mode==b.mode and a.tobytes()==b.tobytes()
 return best
cache={};result=[]
for p in sorted(root.glob('*.zip')):
 dst=out/(p.stem+'-lossless-measure.zip')
 with zipfile.ZipFile(p) as z,zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
  rows=[];jsons=0
  for i in z.infolist():
   d=z.read(i);nd=d
   if i.filename.endswith('.png'):
    k=hashlib.sha256(d).digest()
    if k not in cache:
     try:cache[k]=p_opt(d)
     except Exception as e: print('PNG skipped',i.filename,str(e)[:80],flush=True);cache[k]=d
    nd=cache[k]
   elif i.filename.endswith(('.json','.mcmeta')):
    try:
     obj=json.loads(d);minified=json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
     if json.loads(minified)==obj:jsons+=max(0,defsize(d)-defsize(minified))
    except:pass
   ni=copy.copy(i)
   zz.writestr(ni,nd,compress_type=i.compress_type,compresslevel=9)
   if nd!=d:rows.append((i.filename,i.compress_size,defsize(nd),len(d),len(nd)))
  zz.comment=z.comment
 with zipfile.ZipFile(dst) as zz:assert zz.testzip() is None
 r={'name':p.name,'original':p.stat().st_size,'optimized':dst.stat().st_size,'saved':p.stat().st_size-dst.stat().st_size,'pngs_changed':len(rows),'png_estimated':sum(r[1]-r[2] for r in rows),'json_extra_estimated':jsons,'top':sorted(rows,key=lambda a:-(a[1]-a[2]))[:10]}
 print(json.dumps(r),flush=True);result.append(r)
(out/'lossless-measure.json').write_text(json.dumps(result,indent=2))
