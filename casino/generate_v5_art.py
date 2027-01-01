"""Generate original rank-only card faces and pixel-art slot icons.
The output is embedded as deterministic PNGs for dependency-free pack builds."""
from PIL import Image,ImageDraw,ImageFont
import json,base64,io
from pathlib import Path
art={}
def save(name,im):
    buf=io.BytesIO();im.save(buf,format="PNG",optimize=True);art[name]=base64.b64encode(buf.getvalue()).decode()
font="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
for n in range(1,14):
    rank={1:'A',11:'J',12:'Q',13:'K'}.get(n,str(n))
    im=Image.new("RGBA",(128,192),(249,246,236,255)); d=ImageDraw.Draw(im)
    d.rectangle((0,0,127,191),outline=(125,111,91,255),width=2)
    d.rounded_rectangle((7,7,120,184),radius=7,outline=(200,181,148,255),width=2)
    ink=(31,27,24,255); small=ImageFont.truetype(font,24);large=ImageFont.truetype(font,48 if len(rank)>1 else 65)
    d.text((12,10),rank,font=small,fill=ink)
    corner=im.crop((7,7,48,46)).rotate(180)
    im.paste(corner,(80,146))
    d=ImageDraw.Draw(im);d.text((64,96),rank,font=large,fill=ink,anchor="mm")
    save(f"rank_{n}",im)
# Original fruit and gems in a consistent low-resolution style. No external icon models.
def icon(n):
    im=Image.new("RGBA",(24,24),(0,0,0,0));d=ImageDraw.Draw(im)
    if n==0:
        d.ellipse((4,5,20,20),fill="#8d4e13");d.ellipse((4,4,19,18),fill="#ffc33a");d.polygon([(7,6),(15,5),(12,9),(6,12)],fill="#fff08c");d.polygon([(15,3),(20,2),(18,7),(14,7)],fill="#4b8d35")
    elif n==1:
        d.line([(8,11),(12,4),(17,11)],fill="#468b36",width=2);d.polygon([(12,5),(18,2),(21,4),(16,7)],fill="#73b747")
        d.ellipse((2,10,12,21),fill="#8b2028");d.ellipse((12,9,22,20),fill="#99232b");d.ellipse((3,10,11,18),fill="#ef4444");d.ellipse((13,9,21,17),fill="#f14c45");d.rectangle((5,11,6,13),fill="#ffb5a3")
    elif n==2:
        d.polygon([(12,2),(20,7),(20,17),(12,22),(4,17),(4,7)],fill="#124b34");d.polygon([(12,3),(19,8),(12,12),(5,8)],fill="#7fe78a");d.polygon([(5,9),(12,13),(12,21),(5,16)],fill="#35b85e");d.polygon([(13,13),(19,9),(19,16),(13,20)],fill="#18763d")
    elif n==3:
        d.polygon([(4,8),(17,5),(22,15),(9,20),(2,15)],fill="#764014");d.polygon([(4,8),(17,5),(19,11),(7,15)],fill="#ffe783");d.polygon([(7,15),(19,11),(22,15),(9,19)],fill="#d89323");d.line([(4,8),(16,6)],fill="#fff3b0",width=2)
    elif n==4:
        d.polygon([(6,4),(18,4),(23,11),(12,22),(1,11)],fill="#167c91");d.polygon([(6,4),(18,4),(22,10),(2,10)],fill="#b1f8f2");d.polygon([(2,11),(9,11),(12,21)],fill="#4bcbd6");d.polygon([(10,11),(15,11),(12,20)],fill="#e1fff9");d.polygon([(16,11),(22,11),(13,21)],fill="#299cae")
    else:
        d.polygon([(3,3),(21,3),(21,8),(13,21),(6,21),(14,9),(3,9)],fill="#852629");d.polygon([(3,2),(20,2),(20,7),(12,19),(7,19),(15,7),(3,7)],fill="#e34d43");d.line([(4,3),(19,3)],fill="#ffc093",width=2)
    return im
for n in range(6):save(f"symbol_{n}",icon(n))
# Two legible embossed faces for the existing physical coin, retaining its original rim.
for name,letter in [('coin_heads','H'),('coin_tails','T')]:
    im=Image.new("RGBA",(64,64),(211,155,28,255));d=ImageDraw.Draw(im)
    d.rectangle((0,0,63,63),fill="#ac7415")
    d.rectangle((3,3,60,60),fill="#f0c04a",outline="#ffe393",width=2)
    d.ellipse((6,6,57,57),fill="#dfaa30",outline="#97691c",width=2)
    d.ellipse((10,10,53,53),outline="#ffe086",width=2)
    f=ImageFont.truetype(font,35);d.text((33,33),letter,font=f,fill="#956019",anchor="mm");d.text((31,31),letter,font=f,fill="#ffdf73",anchor="mm")
    save(name,im)
Path(__file__).with_name("v5_art.json").write_text(json.dumps(art,separators=(",",":"))+"\n")
