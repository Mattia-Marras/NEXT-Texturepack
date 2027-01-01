#!/usr/bin/env python3
"""V5: single enclosed drum per cabinet, rank-only card art, no old IDs changed."""
import argparse,base64,copy,hashlib,itertools,json,math
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from fix_rig import FILES, MODEL, atlas, resolve
P="custom:item/props/casino/rig/"
M=MODEL+"rig/"
ART=Path(__file__).with_name("v5_art.json")
def raw(o): return (json.dumps(o,separators=(",",":"))+"\n").encode()
def face(t,uv=[0,0,16,16]):return {"texture":"#"+t,"uv":uv}
def box(lo,hi,faces):return {"from":lo,"to":hi,"faces":faces}
def allfaces(t):return {d:face(t) for d in ("north","south","east","west","up","down")}
def drum(values):
    tex={"dark":P+"reel_dark","particle":"#dark"}
    for i in range(6):tex[f"s{i}"]=P+f"symbol_{i}"
    elements=[];r=1.80;half=r*math.tan(math.pi/8)
    dirs=("north","up","south","down")
    def slab(d,radius,h,cx,xhalf,t,angle):
        lo=[8+cx-xhalf,8-h,8-radius];hi=[8+cx+xhalf,8+h,8-radius]
        if d=="south":lo[2]=hi[2]=8+radius
        elif d=="up":lo[1]=hi[1]=8+radius;lo[2]=8-h;hi[2]=8+h
        elif d=="down":lo[1]=hi[1]=8-radius;lo[2]=8-h;hi[2]=8+h
        e=box(lo,hi,{d:face(t)})
        if angle:e["rotation"]={"origin":[8,8,8],"axis":"x","angle":angle}
        return e
    for i in range(8):
        d=dirs[i//2];a=45 if i%2 else 0
        elements.append(slab(d,r,half,0,6.65,"dark",a))
        # North reads +X to -X, south reads -X to +X. Both show same logical sequence.
        for j,value in enumerate(values):
            x=(1-j)*4.10 if i<4 else (j-1)*4.10
            elements.append(slab(d,r+.012,half*.92,x,half*.92,f"s{(value+i%4)%6}",a))
    elements.append(box([1.34,7.2,7.2],[14.66,8.8,8.8],{"east":face("dark"),"west":face("dark")}))
    return {"textures":tex,"elements":elements}
def slot_body(base):
    obj=copy.deepcopy(base)
    # Remove six original full screen blocks. Preserve button console and all cabinet supports.
    excluded={45,49,93,95,112,114}
    obj["elements"]=[e for i,e in enumerate(base["elements"]) if i not in excluded]
    for cx in (-7.9,8,23.9):
        x0=cx-7.5;x1=cx+7.5
        # Original case material on sides, top and bottom; exact original screen envelope.
        for lo,hi in [([x0,15.5,7.9],[x0+.50,21,12.1]),([x1-.50,15.5,7.9],[x1,21,12.1]),
                      ([x0+.50,15.5,7.9],[x1-.50,15.82,12.1]),([x0+.50,20.68,7.9],[x1-.50,21,12.1])]:
            obj["elements"].append(box(lo,hi,allfaces("4")))
        # Thin front/back bezel, opening y=17.30..19.20. No solid panel behind drum.
        for z0,z1 in [(7.9,8.02),(11.98,12.1)]:
            for lo,hi,uv in [
                ([x0+.50,15.82,z0],[x1-.50,17.30,z1],[0,6.5,16,8.33333]),
                ([x0+.50,19.20,z0],[x1-.50,20.68,z1],[0,0,16,1.8]),
                ([x0+.50,17.30,z0],[x0+.95,19.20,z1],[0,1.8,2,6.5]),
                ([x1-.95,17.30,z0],[x1-.50,19.20,z1],[14,1.8,16,6.5])]:
                faces=allfaces("4");faces["north"]=face("1",uv);faces["south"]=face("1",uv)
                obj["elements"].append(box(lo,hi,faces))
    return obj
def patch(src,dst):
    with ZipFile(src) as z:
        assert not z.testzip();infos=z.infolist();before={i.filename:z.read(i) for i in infos}
    entries=dict(before)
    entries[M+"slot_body.json"]=raw(slot_body(json.loads(before[MODEL+"slotmachine.json"])))
    for name,png in json.loads(ART.read_text()).items():
        entries["assets/custom/textures/item/props/casino/rig/"+name+".png"]=base64.b64decode(png)
    coin=json.loads(before[M+"coin.json"])
    coin["textures"]["heads"]=P+"coin_heads";coin["textures"]["tails"]=P+"coin_tails"
    coin["elements"][0]["faces"]["up"]=face("heads")
    coin["elements"][0]["faces"]["down"]=face("tails")
    entries[M+"coin.json"]=raw(coin)
    models={}
    for a,b,c in itertools.product(range(6),repeat=3):
        cmd=1100+36*a+6*b+c; name=f"drum_{a}_{b}_{c}"
        obj=drum((a,b,c));models[cmd]=name;key=M+name+".json"
        assert all(len({atlas(resolve(obj["textures"],v["texture"])) for e in obj["elements"] for v in e["faces"].values()})==1 for _ in [0])
        entries[key]=raw(obj)
    modern=src.name.startswith("GCF")
    dispatchpath="assets/minecraft/items/gold_ingot.json" if modern else "assets/minecraft/models/item/gold_ingot.json"
    d=json.loads(before[dispatchpath]);collection=d["model"]["entries"] if modern else d["overrides"]
    get=lambda e:e["threshold"] if modern else e["predicate"]["custom_model_data"]
    for cmd,name in {**models,1316:"RESET"}.items():
        ref="custom:item/props/casino/rps" if name=="RESET" else P+name
        item={"threshold":float(cmd),"model":{"type":"minecraft:model","model":ref}} if modern else {"predicate":{"custom_model_data":cmd},"model":ref}
        old=[e for e in collection if get(e)==cmd];assert not old or old==[item],cmd
        if not old:collection.append(item)
    collection.sort(key=get);entries[dispatchpath]=raw(d)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(dst,"w",compression=ZIP_DEFLATED,compresslevel=7) as z:
        for i in infos:z.writestr(copy.copy(i),entries.pop(i.filename))
        for name,data in sorted(entries.items()):z.writestr(name,data)
    changed={M+"slot_body.json",M+"coin.json",dispatchpath}|{"assets/custom/textures/item/props/casino/rig/rank_"+str(n)+".png" for n in range(1,14)}
    with ZipFile(dst) as z:
        assert z.testzip() is None
        assert all(z.read(p)==b for p,b in before.items() if p not in changed)
        assert all(M+n+".json" in z.namelist() for n in models.values())
    print(src.name,len(models),"drum outcomes",hashlib.sha1(dst.read_bytes()).hexdigest(),flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    assert a.source.resolve()!=a.output.resolve()
    for name in FILES:patch(a.source/name,a.output/name)
if __name__=="__main__":main()
