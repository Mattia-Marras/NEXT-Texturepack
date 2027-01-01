#!/usr/bin/env python3
"""Build a physical casino rig. Original static IDs and all GUI assets stay unchanged."""
import argparse, copy, hashlib, json, math, struct, zlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from build import FILES, MODEL, raw, face, box, model, center_subset
from fix_rig import DARK, DARK_PATH, dark_png, normalize_model
PREFIX="custom:item/props/casino/rig/"
PATH=MODEL+"rig/"
IDS={1030:"slot_body",1031:"roulette_body",1032:"dice_body",1033:"coin_body",1034:"blackjack_body",1035:"highcard_body",
     1036:"wheel",1037:"red_die",1038:"black_die",1039:"coin",
     **{1040+i:f"reel_{i}" for i in range(6)},**{1046+i:f"rank_{i+1}" for i in range(13)},1059:"card_back",1060:"chip"}
SYMBOLS=("yellow_dye","sweet_berries","emerald","gold_ingot","diamond","nether_star")
# The original game stores only rank, so do not invent suits.
FONT={"A":["010","101","111","101","101"],"2":["110","001","010","100","111"],"3":["110","001","010","001","110"],"4":["101","101","111","001","001"],"5":["111","100","110","001","110"],"6":["011","100","111","101","111"],"7":["111","001","010","010","010"],"8":["111","101","111","101","111"],"9":["111","101","111","001","110"],"1":["010","110","010","010","111"],"0":["111","101","101","101","111"],"J":["001","001","001","101","111"],"Q":["111","101","101","111","001"],"K":["101","110","100","110","101"]}
def rank_png(rank):
    s={1:"A",11:"J",12:"Q",13:"K"}.get(rank,str(rank))
    w,h=32,48
    pixels=[[(238,236,230,255) if 1<=x<w-1 and 1<=y<h-1 else (185,180,170,255) for x in range(w)] for y in range(h)]
    scale=3; width=(4*len(s)-1)*scale; left=(w-width)//2
    for i,c in enumerate(s):
        for y,row in enumerate(FONT[c]):
            for x,v in enumerate(row):
                if v=="1":
                    for a in range(scale):
                        for b in range(scale):pixels[16+y*scale+a][left+(i*4+x)*scale+b]=(32,27,25,255)
    def chunk(t,d):return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d)&0xffffffff)
    data=b"".join(b"\0"+bytes(v for pixel in row for v in pixel) for row in pixels)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(data))+chunk(b"IEND",b"")
def body(src, excluded):
    out=copy.deepcopy(src);out["elements"]=[e for i,e in enumerate(out["elements"]) if i not in excluded]
    # Original display transforms are irrelevant for ItemDisplay.NONE.
    return out
def reel(selected):
    # Octagonal drum, opposite faces repeat the same symbol so both sides of
    # the original double-sided cabinet show the same result at rest.
    tex={"dark":DARK,**{f"s{i}":"minecraft:item/"+s for i,s in enumerate(SYMBOLS)}}
    elements=[]; radius=1.88; half=radius*math.tan(math.pi/8)
    dirs=("north","up","south","down")
    def slab(direction, r, h, xhalf, texture, angle):
        lo=[8-xhalf,8-h,8-r];hi=[8+xhalf,8+h,8-r]
        if direction=="south":lo[2]=hi[2]=8+r
        elif direction=="up":lo[1]=hi[1]=8+r;lo[2]=8-h;hi[2]=8+h
        elif direction=="down":lo[1]=hi[1]=8-r;lo[2]=8-h;hi[2]=8+h
        e=box(lo,hi,{direction:face(texture,[0,0,16,16])})
        if angle:e["rotation"]={"origin":[8,8,8],"axis":"x","angle":angle}
        return e
    for i in range(8):
        d=dirs[i//2]; angle=45 if i%2 else 0
        # North rotated +45 points up/north, following north->up->south->down.
        elements.append(slab(d,radius,half,2.1,"dark",angle))
        elements.append(slab(d,radius+.015,half*.89,half*.89,f"s{(selected+i%4)%6}",angle))
    # Axle/end caps lie wholly behind visible facets.
    elements.append(box([5.84,7.15,7.15],[10.16,8.85,8.85],{d:face("dark",[0,0,16,16]) for d in ("east","west")}))
    return model(tex,elements)
def make(entries):
    source=lambda name:json.loads(entries[MODEL+name+".json"])
    sl=source("slotmachine");ro=source("roulette");di=source("snakeeyes");co=source("coinflip");bj=source("blackjack");hc=source("highcard")
    slot_ex={45,49,93,95,112,114}
    assert all(any(f["texture"]=="#1" for f in sl["elements"][i]["faces"].values()) for i in slot_ex)
    assert ro["elements"][11]["from"]==[18,14.5,3.5]
    assert di["elements"][19]["from"]==[4.7,17,8.7] and di["elements"][20]["from"]==[9,17,8.2]
    models={"slot_body":body(sl,slot_ex),"roulette_body":body(ro,{11}),"dice_body":body(di,{19,20}),
            "coin_body":body(co,set(range(19,24))),"blackjack_body":body(bj,{49}),"highcard_body":body(hc,{17,36,37,38}),
            "red_die":center_subset(di,[19],(5.6,17.75,9.45)),"black_die":center_subset(di,[20],(9.9,17.75,8.95)),
            "coin":center_subset(co,range(19,24),(8,18.5,8)),
            "chip":center_subset(ro,[30],(13.73983,14.55,1.0375))}
    # Retain the original wheel support block, but remove its printed wheel face.
    # A circular rotor with the exact original UVs is the sole visible wheel.
    support=copy.deepcopy(ro["elements"][11]);support["to"][1]=15.45;support["faces"].pop("up")
    models["roulette_body"]["elements"].append(support)
    models["wheel"]=json.loads(entries[MODEL+"animated/roulette_wheel.json"])
    # Previous rotor surface was at its pivot; persistent rig uses its original plate height.
    # Add frame strips across the gap left by the six original slot display panels.
    for cx in (-7.9,8,23.9):
        for y0,y1 in [(15.5,16.18),(20.32,21)]:
            models["slot_body"]["elements"].append(box([cx-7.5,y0,7.9],[cx+7.5,y1,12.1],
                {d:face("4",[0,0,16,16]) for d in ("north","south","up","down","east","west")}))
    for i in range(6):models[f"reel_{i}"]=reel(i)
    backtex=bj["textures"]["4"]
    backuv=[8.38,2.8,15.66,13.2]
    for i in range(1,14):
        path=f"assets/custom/textures/item/props/casino/rig/rank_{i}.png"
        entries[path]=rank_png(i)
        models[f"rank_{i}"]=model({"front":f"custom:item/props/casino/rig/rank_{i}","back":backtex},
            [box([7.35,7.98,7.05],[8.65,8.02,8.95],{"up":face("front",[0,0,16,16]),"down":face("back",backuv)})])
    models["card_back"]=model({"back":backtex},[box([7.35,7.98,7.05],[8.65,8.02,8.95],{"up":face("back",backuv),"down":face("back",backuv)})])
    assert set(models)==set(IDS.values())
    entries[DARK_PATH]=dark_png()
    for name,obj in models.items():
        key=PATH+name+".json"
        obj=normalize_model(key,obj)
        data=raw(obj)
        if key in entries and normalize_model(key,json.loads(entries[key]))!=obj:raise ValueError("model conflict "+key)
        for e in obj["elements"]:
            assert all(-16.001<=x<=32.001 for x in e["from"]+e["to"]),name
            for f in e["faces"].values():assert f["texture"][1:] in obj["textures"]
        for texture in obj["textures"].values():
            if texture.startswith(("minecraft:","#")):continue
            ns,loc=texture.split(":",1);assert f"assets/{ns}/textures/{loc}.png" in entries,texture
        entries[key]=data
    return models
def patch(src,dst):
    modern=src.name.startswith("GCF")
    dispatchpath="assets/minecraft/items/gold_ingot.json" if modern else "assets/minecraft/models/item/gold_ingot.json"
    with ZipFile(src) as z:
        assert z.testzip() is None
        infos=z.infolist(); before={i.filename:z.read(i) for i in infos}
    entries=dict(before);make(entries)
    dispatch=json.loads(entries[dispatchpath]);collection=dispatch["model"]["entries"] if modern else dispatch["overrides"]
    get=lambda e:e["threshold"] if modern else e["predicate"]["custom_model_data"]
    for cmd,name in {**IDS,1061:"RESET"}.items():
        ref="custom:item/props/casino/rps" if name=="RESET" else PREFIX+name
        item={"threshold":float(cmd),"model":{"type":"minecraft:model","model":ref}} if modern else {"predicate":{"custom_model_data":cmd},"model":ref}
        found=[e for e in collection if get(e)==cmd]
        assert not found or found==[item],(cmd,found)
        if not found:collection.append(item)
    collection.sort(key=get);entries[dispatchpath]=raw(dispatch)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(dst,"w",compression=ZIP_DEFLATED,compresslevel=7) as z:
        for i in infos:z.writestr(i,entries.pop(i.filename))
        for p,data in sorted(entries.items()):z.writestr(p,data)
    with ZipFile(dst) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        assert all(z.read(p)==b for p,b in before.items() if p!=dispatchpath and not p.startswith(PATH) and p!=DARK_PATH)
        assert all(PATH+n+".json" in z.namelist() for n in IDS.values())
    print(src.name,len(IDS),"rig assets",hashlib.sha1(dst.read_bytes()).hexdigest(),flush=True)
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--source",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);a=parser.parse_args()
    assert a.source.resolve()!=a.output.resolve()
    for f in FILES:patch(a.source/f,a.output/f)
if __name__=="__main__":main()
