"""Expansion art using the exact original BattleBees anatomical renderer.
Only used by the desktop/CI asset baker; the browser reads native PNG atlases.
"""
from PIL import Image,ImageOps

def specs(n):
    base=n["BEES"];pp=n["pp"];ep=n["ep"]
    def resin(c,f):
        ep(c,47,51,5,4,(208,127,30),seed=22)
        pp(c,[(43,48),(51,48),(53,53),(48,57),(43,53)],(196,116,29))
    def scout(c,f):
        pp(c,[(44,47),(54,48),(50,56),(27,58),(35,52)],(140,46,34))
        ep(c,70,42,5,4,(167,125,54),seed=3)
        ep(c,71,41,3,2.6,(78,133,156),seed=4)
        c.put(70,40,(200,232,242,255))
    def emerald(c,f):
        pp(c,[(58,37),(65,31),(70,37),(64,44)],(156,127,51))
        pp(c,[(62,36),(65,32),(68,36),(65,40)],(63,169,96))
    def shadow(c,f):
        pp(c,[(53,40),(60,31),(70,32),(78,40),(70,38),(61,41),(57,49)],(70,47,94))
        c.line([(57,38),(62,34),(68,34)],(132,92,151),1)
    def alchemist(c,f):
        for x,col in ((48,(93,142,71)),(57,(140,87,153))):
            pp(c,[(x-3,49),(x+3,49),(x+4,58),(x-4,58)],(145,133,111))
            ep(c,x,57,3.8,4,col,seed=x)
            c.put(x-1,54,(222,215,183,255))
            c.line([(x-2,49),(x+2,49)],(103,71,35),2)
    def magnetic(c,f):
        pp(c,[(73,47),(84,47),(84,50),(77,50),(77,55),(84,55),(84,58),(73,58),(70,53)],(145,58,47))
        pp(c,[(80,47),(86,47),(86,50),(80,50)],(147,170,182))
        pp(c,[(80,55),(86,55),(86,58),(80,58)],(147,170,182))
    def bastion(c,f):
        for x,y in ((23,43),(35,40),(46,40)):
            pp(c,[(x-7,y),(x,y-6),(x+6,y-2),(x+5,y+7),(x-3,y+8)],(112,108,98))
            c.line([(x-4,y),(x,y-3),(x+4,y-1)],(184,163,116),1)
        pp(c,[(62,39),(75,43),(75,55),(67,62),(59,55),(59,43)],(94,91,84))
        pp(c,[(63,42),(72,45),(72,54),(67,58),(62,53),(62,45)],(166,127,58))
        c.line([(67,45),(70,49),(67,54),(64,49),(67,45)],(237,188,77),1)
    def empress(c,f):
        pp(c,[(49,43),(57,47),(49,63),(26,60),(34,48)],(132,45,34))
        c.line([(28,58),(49,61),(55,48)],(207,150,55),2)
        n["_crown"](c,f)
    def obsidian(c,f):
        for x,y in ((34,40),(46,38),(57,36)):
            pp(c,[(x-5,y+6),(x-2,y-9),(x+7,y-2),(x+4,y+8)],(82,60,106))
            c.line([(x-2,y-7),(x+1,y),(x+4,y+3)],(176,117,185),1)
    def celestial(c,f):
        for x,y in ((25,49),(40,47),(59,42)):
            c.line([(x-3,y),(x+3,y)],(225,183,79),1)
            c.line([(x,y-3),(x,y+3)],(225,183,79),1)
            c.put(x,y,(255,231,143,255))
    def make(key,**kw):
        d=dict(base[key]);d.update(kw);return d
    return {
        "resin":make("guard",abd_col=(176,111,34),bands=[(23,5,(79,51,25)),(35,5,(79,51,25)),(46,5,(79,51,25))],thx_col=(182,122,45),pollen=(210,140,41),extra=resin),
        "scout":make("honey",abd=(10,52,48,9),scale=1.,pollen=None,extra=scout,wing_len=36,wing_w=9),
        "emerald":make("orchid",abd_col=(55,137,86),bands=[(22,4,(177,143,51)),(34,4,(177,143,51)),(45,4,(177,143,51))],thx_col=(157,123,54),head_col=(56,68,46),extra=emerald),
        "shadow":make("killer",abd_col=(71,48,91),bands=[(20,5,(120,86,139)),(32,5,(120,86,139)),(44,5,(120,86,139))],thx_col=(73,53,92),head_col=(40,33,45),extra=shadow,wing_fill=(169,163,194,100)),
        "alchemist":make("honey",abd_col=(124,88,57),bands=[(24,5,(211,198,158)),(34,5,(211,198,158)),(44,5,(211,198,158))],thx_col=(208,191,148),pollen=None,extra=alchemist),
        "magnetic":make("honey",abd_col=(167,113,43),thx_col=(146,110,66),pollen=None,extra=magnetic),
        "bastion":make("guard",abd_col=(149,107,48),thx_col=(112,109,99),extra=bastion,pollen=None),
        "empress":make("queen",abd_col=(215,168,64),thx_col=(212,188,122),fuzz_thx=1,extra=empress),
        "obsidian":make("giant",abd_col=(52,42,65),bands=[(20,3,(126,83,147)),(33,3,(126,83,147)),(46,3,(126,83,147))],thx_col=(74,55,90),head_col=(44,36,53),extra=obsidian,wing_fill=(163,161,188,105)),
        "celestial":make("light",abd_col=(68,81,139),bands=[(25,4,(205,167,63)),(37,4,(205,167,63)),(47,4,(205,167,63))],thx_col=(218,187,94),head_col=(71,62,54),extra=celestial,wing_fill=(212,226,238,106),wing_edge=(96,112,134,215)),
    }

def render_bases(n,key):
    spec=specs(n)[key]
    size=(124,92) if n["empire_bees"].DATA[key][3]=="legend" else (100,76)
    frames=[]
    previous={k:n[k] for k in ("F","PIX","DITH","RAMP_N")}
    try:
        n.update(F=1.,PIX=1,DITH=.2,RAMP_N=9)
        originals=n["crop_union"]([n["pad"](n["hard"](n["bee"](spec,i))) for i in range(8)])
    finally:n.update(previous)
    for im in originals:
        im=im.convert("RGBA")
        # Keep the entire anatomical animation, including wing tips and attack pose.
        scale=min(size[0]/im.width,size[1]/im.height)
        im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.NEAREST)
        fr=Image.new("RGBA",size)
        fr.paste(im,((size[0]-im.width)//2,(size[1]-im.height)//2))
        frames.append(fr)
    return frames

def variant(frames,bid,mutation):
    colors={"empire_power":(224,167,68),"empire_ward":(112,195,186)}
    muts={"fer":(229,105,66),"cui":(143,159,179),"vel":(110,206,221)}
    result=[]
    for src in frames:
        rgb=src.convert("RGB");alpha=src.getchannel("A")
        for color,weight in ((colors.get(bid),.26),(muts.get(mutation),.22)):
            if color:
                gray=ImageOps.grayscale(rgb)
                rgb=Image.blend(rgb,ImageOps.colorize(gray,(12,10,9),color),weight)
        im=rgb.convert("RGBA");im.putalpha(alpha);result.append(im)
    return result
