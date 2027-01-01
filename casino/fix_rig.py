#!/usr/bin/env python3
"""Repair mixed texture atlases in the v4 casino rigs, preserving every dispatch ID."""
import argparse, hashlib, json, struct, zlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

MODEL = "assets/custom/models/item/props/casino/"
DARK = "custom:item/props/casino/rig/reel_dark"
DARK_PATH = "assets/custom/textures/item/props/casino/rig/reel_dark.png"
FILES = (
    "GCF 1.21.11 (Hypixel ball).zip", "GCF 1.21.11 (NextFB ball).zip",
    "GFC 1.21 (Hypixel ball)V3 (1).zip", "GFC 1.21 (NextFB ball)V3 (1).zip",
)

def dark_png():
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t+d)&0xffffffff)
    # Original opaque near-black backing; explicitly in the item atlas.
    raw = (b"\x00" + bytes((9, 11, 16, 255))*16)*16
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB",16,16,8,6,0,0,0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

def resolve(tex, ref):
    seen=set()
    while ref.startswith("#"):
        slot=ref[1:]
        assert slot not in seen and slot in tex, (slot, tex)
        seen.add(slot)
        ref=tex[slot]
    return ref

def atlas(ref):
    path=ref.split(":",1)[-1]
    result=path.split("/",1)[0]
    assert result in ("block","item"), ref
    return result

def normalize_model(name, obj):
    tex=obj["textures"]
    if name.startswith(MODEL+"rig/reel_"):
        assert tex["dark"] in ("minecraft:block/black_concrete",DARK)
        tex["dark"]=DARK
    face_refs=[f["texture"] for e in obj["elements"] for f in e["faces"].values()]
    if "particle" not in tex:
        # Alias a texture already used by the geometry; never introduce another atlas.
        tex["particle"]=face_refs[0]
    used={resolve(tex,t) for t in face_refs+[tex["particle"]]}
    assert len({atlas(t) for t in used})==1,(name,used)
    return obj

def generated(name):
    return name.endswith(".json") and name.startswith((MODEL+"rig/",MODEL+"animated/"))

def normalize(entries):
    assert DARK_PATH not in entries or entries[DARK_PATH]==dark_png()
    entries[DARK_PATH]=dark_png()
    for name in sorted(entries):
        if not generated(name): continue
        model=json.loads(entries[name])
        fixed=normalize_model(name,model)
        for t in fixed["textures"].values():
            ref=resolve(fixed["textures"],t)
            ns,loc=(ref.split(":",1) if ":" in ref else ("minecraft",ref))
            if ns!="minecraft": assert f"assets/{ns}/textures/{loc}.png" in entries,(name,ref)
        entries[name]=(json.dumps(fixed,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    assert sum(name.startswith(MODEL+"rig/reel_") and name.endswith(".json") for name in entries)==6

def patch(src,dst):
    with ZipFile(src) as z:
        assert z.testzip() is None
        infos=z.infolist(); before={i.filename:z.read(i) for i in infos}
        assert len(infos)==len(before)
    entries=dict(before);normalize(entries)
    dst.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(dst,"w",compression=ZIP_DEFLATED,compresslevel=7) as z:
        for i in infos:z.writestr(i,entries.pop(i.filename))
        for name,data in sorted(entries.items()):z.writestr(name,data)
    with ZipFile(dst) as z:
        assert z.testzip() is None
        assert set(z.namelist())==set(before)|{DARK_PATH}
        assert all(z.read(p)==b for p,b in before.items() if not generated(p))
        for name,b in before.items():
            if generated(name):
                old=json.loads(b);new=json.loads(z.read(name))
                assert old["elements"]==new["elements"], name
                assert {k:v for k,v in old.items() if k!="textures"}=={k:v for k,v in new.items() if k!="textures"}
                expected=dict(old["textures"])
                if name.startswith(MODEL+"rig/reel_"):expected["dark"]=DARK
                if "particle" not in expected:expected["particle"]=next(iter(old["elements"][0]["faces"].values()))["texture"]
                assert new["textures"]==expected,name
    print(src.name,hashlib.sha1(dst.read_bytes()).hexdigest(),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    assert a.source.resolve()!=a.output.resolve()
    for name in FILES:patch(a.source/name,a.output/name)
if __name__=="__main__":main()
