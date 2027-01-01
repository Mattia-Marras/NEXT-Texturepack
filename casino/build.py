#!/usr/bin/env python3
"""Add NextFootball casino animation models to the four existing resource packs.
Run python casino/build.py --output /some/empty/directory from the repo.
No original model or texture is modified; the source pack bytes stay untouched.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
MODEL = "assets/custom/models/item/props/casino/"
PREFIX = "custom:item/props/casino/animated/"
FILES = (
    "GCF 1.21.11 (Hypixel ball).zip", "GCF 1.21.11 (NextFB ball).zip",
    "GFC 1.21 (Hypixel ball)V3 (1).zip", "GFC 1.21 (NextFB ball)V3 (1).zip",
)
IDS = {1013: "roulette_wheel", 1014: "roulette_ball", 1015: "card_face",
       1016: "card_back", 1017: "coin", **{1017+i: f"die_{i}" for i in range(1,7)},
       1024: "reel_panel"}
def raw(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False)+"\n").encode()
def face(tex, uv):
    return {"texture": "#"+tex, "uv": uv}
def box(lo, hi, faces):
    return {"from": lo, "to": hi, "faces": faces}
def model(textures, elements):
    return {"textures": textures, "elements": elements}
def center_subset(src, indices, center):
    out = model(copy.deepcopy(src["textures"]), [])
    shift = [8-v for v in center]
    for index in indices:
        e = copy.deepcopy(src["elements"][index])
        for key in ["from", "to"]:
            e[key] = [round(a+b, 7) for a,b in zip(e[key],shift)]
        if "rotation" in e:
            e["rotation"]["origin"] = [round(a+b,7) for a,b in zip(e["rotation"]["origin"],shift)]
        out["elements"].append(e)
    return out
def cube(tex, uv, size):
    return box([8-size/2]*3, [8+size/2]*3,
               {d:face(tex,uv) for d in ("north","south","east","west","up","down")})
def make(entries):
    source = lambda name: json.loads(entries[MODEL+name+".json"])
    roulette = source("roulette")
    wheel = roulette["elements"][11]
    assert wheel["from"] == [18,14.5,3.5] and wheel["to"] == [27,15.5,12.5]
    assert wheel["faces"]["up"]["texture"] == "#4"
    # Thin circular wheel surface, sampled as non-overlapping strips. Same source
    # UV mapping as the original plate. Center pivot=(8,8,8); dimensions in pixels.
    u0,v0,u1,v1 = wheel["faces"]["up"]["uv"]
    strips=[]
    radius=4.48
    for i in range(24):
        z0=-radius+2*radius*i/24
        z1=-radius+2*radius*(i+1)/24
        half=math.sqrt(max(0,radius**2-((z0+z1)/2)**2))
        u=lambda x: u0+(x+4.5)*(u1-u0)/9
        v=lambda z: v0+(z+4.5)*(v1-v0)/9
        strips.append(box([8-half,8,8+z0],[8+half,8.06,8+z1],
                          {"up":face("wheel",[u(-half),v(z0),u(half),v(z1)])}))
    models={"roulette_wheel": model({"wheel": roulette["textures"]["4"]},strips),
            "roulette_ball":model({"ball":"minecraft:block/quartz_block_top"},[cube("ball",[0,0,16,16],0.45)])}
    cards=source("blackjack")
    tex=cards["textures"]["4"]
    for name, front in [("card_face",[0.18,2.8,7.6,13.2]),
                         ("card_back",[8.38,2.8,15.66,13.2])]:
        models[name]=model({"card":tex},[box([7.2,7.96,6.9],[8.8,8.04,9.1],
                         {"up":face("card",front),"down":face("card",[8.38,2.8,15.66,13.2])})])
    coin=source("coinflip")
    assert len(coin["elements"]) == 24 and coin["elements"][19]["faces"]["up"]["texture"]=="#1"
    models["coin"]=center_subset(coin,range(19,24),(8,18.5,8))
    # Reuse the dice atlas. Numbered top face matches the actual die result.
    dice=source("snakeeyes")["textures"]["3"]
    # centers of the six red faces on the supplied 1080x485 atlas
    def die_uv(n):
        x0=39+173*(n-1); x1=x0+136
        return [16*x0/1080,16*21/485,16*x1/1080,16*155/485]
    for n in range(1,7):
        others=[v for v in range(1,7) if v not in (n,7-n)]
        a=others[0]; b=next(v for v in others if v not in (a,7-a))
        numbers={"up":n,"down":7-n,"north":a,"south":7-a,"east":b,"west":7-b}
        sides={d:face("die",die_uv(v)) for d,v in numbers.items()}
        models[f"die_{n}"]=model({"die":dice},[box([7.15]*3,[8.85]*3,sides)])
    # Neutral backing tile for independently animated vanilla item icons.
    models["reel_panel"]=model({"panel":"minecraft:block/black_concrete"},
         [box([5.7,5.7,7.7],[10.3,10.3,8.3],{d:face("panel",[0,0,16,16]) for d in ("north","south","east","west","up","down")})])
    assert set(models)==set(IDS.values())
    for name, obj in models.items():
        path=MODEL+"animated/"+name+".json"
        data=raw(obj)
        reviewed=ROOT/"casino"/"models"/(name+".json")
        if reviewed.exists() and reviewed.read_bytes()!=data:
            raise ValueError(f"reviewed model mismatch: {name}")
        if path in entries and entries[path]!=data: raise ValueError(f"asset conflict: {path}")
        for e in obj["elements"]:
            assert all(-16 <= x <= 32 for x in e["from"]+e["to"]),name
            for f in e["faces"].values(): assert f["texture"][1:] in obj["textures"]
        for texture in obj["textures"].values():
            if texture.startswith("minecraft:"): continue
            ns,loc=texture.split(":",1)
            assert f"assets/{ns}/textures/{loc}.png" in entries, texture
        entries[path]=data
    return models

def patch(src, dst):
    modern=src.name.startswith("GCF")
    key="assets/minecraft/items/gold_ingot.json" if modern else "assets/minecraft/models/item/gold_ingot.json"
    with ZipFile(src) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(set(z.namelist())),src
        infos=z.infolist()
        before={i.filename:z.read(i) for i in infos}
    entries=dict(before)
    make(entries)
    dispatch=json.loads(entries[key])
    collection=dispatch["model"]["entries"] if modern else dispatch["overrides"]
    get_id=lambda e:e["threshold"] if modern else e["predicate"]["custom_model_data"]
    for cmd,name in IDS.items():
        ref=PREFIX+name
        item=({"threshold":float(cmd),"model":{"type":"minecraft:model","model":ref}} if modern
              else {"predicate":{"custom_model_data":cmd},"model":ref})
        found=[e for e in collection if get_id(e)==cmd]
        if found and found!=[item]: raise ValueError(f"{src.name}: ID conflict {cmd}")
        if not found: collection.append(item)
    # Range dispatch/legacy predicates select the highest threshold <= CMD.
    # Preserve the old mapping for every higher, unallocated gold-ingot CMD.
    previous_ref="custom:item/props/casino/rps"
    reset=({"threshold":1025.0,"model":{"type":"minecraft:model","model":previous_ref}} if modern
           else {"predicate":{"custom_model_data":1025},"model":previous_ref})
    found=[e for e in collection if get_id(e)==1025]
    if found and found!=[reset]: raise ValueError(f"{src.name}: ID conflict 1025")
    if not found: collection.append(reset)
    collection.sort(key=get_id)
    entries[key]=raw(dispatch)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(dst,"w",compression=ZIP_DEFLATED,compresslevel=7) as z:
        for i in infos: z.writestr(i,entries.pop(i.filename))
        for path,data in sorted(entries.items()): z.writestr(path,data)
    with ZipFile(dst) as z:
        assert z.testzip() is None
        for path,data in before.items():
            if path!=key: assert z.read(path)==data,path
        result=json.loads(z.read(key))
        actual=result["model"]["entries"] if modern else result["overrides"]
        for id,name in IDS.items():
            match=[e for e in actual if get_id(e)==id]
            assert len(match)==1
            assert (match[0]["model"]["model"] if modern else match[0]["model"])==PREFIX+name
            assert MODEL+"animated/"+name+".json" in z.namelist()
        for path in z.namelist():
            if path.startswith(MODEL+"animated/"): json.loads(z.read(path))
    print(src.name, "OK", len(IDS), "new models", hashlib.sha256(dst.read_bytes()).hexdigest())

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--source",type=Path,default=ROOT)
    args=parser.parse_args()
    if args.output.resolve()==args.source.resolve(): parser.error("output must differ from source")
    for filename in FILES: patch(args.source/filename,args.output/filename)

if __name__=="__main__": main()
