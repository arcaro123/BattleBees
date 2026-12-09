"""Survival boss atlas playback; no image processing during battles."""
import math,pygame,hashlib
from render_cache import BoundedCache
_VEIL=BoundedCache(24)
from survival_bosses import SPECS,ORDER
W,H,N=260,210,16
ROWS=("idle","walk","attack","charge","death")
def load(asset_path):
    result={}
    _VEIL.clear()
    for k in ORDER[1:]:
        a=pygame.image.load(asset_path("guardian_"+k+".png")).convert_alpha()
        assert a.get_size()==(W*N,H*len(ROWS))
        unique={}
        for j,row in enumerate(ROWS):
            frames=[]
            for i in range(N):
                f=a.subsurface((i*W,j*H,W,H))
                digest=hashlib.sha256(pygame.image.tobytes(f,"RGBA")).digest()
                if digest not in unique:unique[digest]=f.copy()
                frames.append(unique[digest])
            result["guardian_"+k+"_"+row]=frames
        frames=result["guardian_"+k+"_idle"];eid=SPECS[k]["id"]
        result["enemy_"+eid]=frames
        result["esil_"+eid]=pygame.mask.from_surface(frames[0]).to_surface(setcolor=(18,14,12,255),unsetcolor=(0,0,0,0))
    return result

def draw(u,g,n):
    k=u.guardian_key;s=SPECS[k];im=n["IMG"];screen=n["screen"]
    wind=g.surv_guardian_windup if g.surv_guardian is u else 0
    if wind>0:
        row="charge";i=int(N*(1-wind/s["windup"]))
    elif u.lunge>0:
        row="attack";i=int(N*(1-u.lunge/max(.01,u.lunge_len)))
    elif u.moving or u.guardian_charge:
        row="walk";i=int(g.anim*16)%N
    else:
        row="idle";i=int(g.anim*10)%N
    i=max(0,min(N-1,i))
    frame=im["guardian_"+k+"_"+row][i]
    if u.guardian_veil>0:
        if frame not in _VEIL:
            faded=frame.copy();faded.set_alpha(66);_VEIL[frame]=faded
        frame=_VEIL[frame]
    sh=n["shadow_img"](130);screen.blit(sh,sh.get_rect(center=(u.x,u.y)))
    rect=frame.get_rect(midbottom=(u.x,u.y-u.d["hover"]+3))
    screen.blit(frame,rect);u.last_img,u.last_c=frame,rect.center
    if u.guardian_exposed>0:
        n["txt"]("VULNERABLE",u.x,rect.top-17,n["FONT_S"],(183,239,144),center=True)
    n["bar"](u.x,rect.top-6,124,7,max(0.,u.hp/u.max),n["C_RED"])

def draw_death(dd,g,n):
    frame=n["IMG"]["guardian_"+dd["guardian"]+"_death"][min(N-1,int(dd["t"]/2.0*N))]
    n["screen"].blit(frame,frame.get_rect(midbottom=(dd["x"],dd["y"])))
