"""Install a lightweight browser loading screen using BattleBees' own sprites."""
from pathlib import Path
import pickle,zlib,re,sys
from PIL import Image,ImageOps,ImageEnhance
root=Path(sys.argv[1] if len(sys.argv)>1 else ".")
web=root/"build/web"
p=web/"index.html"
# Read the repository's existing baked artwork; never download external art.
with (root/"assets/sprites.bin").open("rb") as f:
    data=pickle.load(f)["imgs"]
def unpack(v):
    mode,size,raw=v
    return Image.frombytes(mode,size,zlib.decompress(raw)).convert("RGBA")
size=(1000,440)
bg=Image.new("RGBA",size,(86,123,136,255))
for layer in ("sky","mid","ground","fg"):
    im=unpack(data["bg_meadow_"+layer])
    bg.alpha_composite(im.resize(size,Image.Resampling.NEAREST))
bg=ImageEnhance.Brightness(bg.convert("RGB")).enhance(.81)
bg.quantize(colors=128).save(web/"loading-meadow.png",optimize=True)
for key,name in (("ally_honey","bee"),("base_hive","hive")):
    v=data[key]
    im=unpack(v[0] if isinstance(v,list) else v)
    # The splash must show the exact new base sprite, not the legacy design.
    atlas=root/"assets/evolutions/honey__base.png"
    if key=="ally_honey" and atlas.is_file():
        with Image.open(atlas) as src:
            assert src.width%8==0
            im=src.crop((0,0,src.width//8,src.height)).convert("RGBA")
    assert im.getbbox()
    im=im.crop(im.getbbox())
    im.save(web/f"loading-{name}.png",optimize=True)
head=r"""<link rel="preload" href="loading-meadow.png" as="image">
<style id="bee-loader-style">
#bee-loader{position:fixed;inset:0;z-index:2147483647;display:grid;place-items:center;overflow:hidden;isolation:isolate;color:#fff4d0;background:#292c20 url('loading-meadow.png') center/cover no-repeat;font-family:system-ui,sans-serif;pointer-events:none;transition:opacity .25s ease;text-align:center}
#bee-loader::before{content:'';position:absolute;inset:0;background:linear-gradient(0deg,#241a11bb,#17271a44 70%);z-index:-1}
#bee-loader .bb-panel{width:min(85vw,540px);padding:22px 24px;box-sizing:border-box;background:#372718ef;border:3px solid #c89948;box-shadow:0 0 0 3px #20160f,0 5px 0 3px #24170e,0 12px 30px #23160866}
#bee-loader .bb-art{height:clamp(64px,18vh,116px);display:flex;align-items:center;justify-content:center;gap:12px}
#bee-loader .bb-hive{height:100%;width:auto;image-rendering:pixelated}
#bee-loader .bb-bee{width:clamp(48px,12vw,90px);height:auto;image-rendering:pixelated;animation:bb-hover 1.15s ease-in-out infinite alternate}
#bee-loader .bb-kicker{font-size:11px;font-weight:800;letter-spacing:.21em;color:#e3ba62;margin:12px 0 5px;text-transform:uppercase}
#bee-loader h1{font-size:clamp(21px,4vw,36px);line-height:1.15;margin:0 0 20px;font-weight:800;color:#ffe4a0;text-shadow:0 3px #1a110c}
#bee-loader .bb-track{position:relative;height:18px;border:2px solid #ce9c42;outline:2px solid #20150e;background:#211910;overflow:hidden}
#bee-loader .bb-fill{height:100%;width:0;background:repeating-linear-gradient(90deg,#d99a2e 0 18px,#f6cb65 18px 20px);border-top:3px solid #ffe49a;box-sizing:border-box;transition:width .18s linear}
#bee-loader .bb-track[data-busy] .bb-fill{width:25%;animation:bb-slide 1.6s ease-in-out infinite alternate}
#bee-loader .bb-status{margin:12px 0 0;font-size:13px;color:#e7d4a9;min-height:1.3em}
#bee-loader .bb-tip{margin:18px 0 0;font-size:12px;line-height:1.4;color:#ddc8a4;min-height:2em}
#bee-loader .bb-help{font-size:12px;line-height:1.4;color:#ffe6ad;margin:8px 0 0}
#bee-loader[data-ready]{opacity:0}
@keyframes bb-hover{from{transform:translateY(-5px)}to{transform:translateY(5px)}}
@keyframes bb-slide{from{transform:translateX(-20%)}to{transform:translateX(310%)}}
@media(max-height:360px){#bee-loader .bb-panel{padding:9px 16px}#bee-loader .bb-art{height:58px}#bee-loader h1{margin-bottom:10px}#bee-loader .bb-tip{margin-top:8px}#bee-loader .bb-kicker{margin-top:4px}}
@media(prefers-reduced-motion:reduce){#bee-loader,#bee-loader .bb-fill{transition:none}#bee-loader .bb-bee,#bee-loader .bb-track[data-busy] .bb-fill{animation:none}}
</style>
<script id="bee-loader-bridge">
(function(){
  var el=null,done=false,pct=0,started=false,msg='Carregant el motor i els recursos…';
  var tips=[
    'Combina abelles ràpides i resistents per protegir el rusc.',
    'Millora la producció de mel per desplegar més abelles.',
    'Equipa un equip equilibrat abans de començar una partida.',
    'Al mode supervivència, prepara’t per resistir onades cada vegada més difícils.'
  ];
  var tip=0;
  function paint(){
    if(!el)return;
    var track=el.querySelector('.bb-track');
    if(started){track.removeAttribute('data-busy');track.setAttribute('aria-valuenow',String(pct));el.querySelector('.bb-fill').style.width=pct+'%';}
    el.querySelector('.bb-status').textContent=msg;
    if(done){el.setAttribute('data-ready','');setTimeout(function(){if(el)el.remove();el=null;},280);}
  }
  window.beeLoading={
    stage:function(n,label){if(done)return;started=true;pct=Math.max(pct,Math.min(99,Number(n)||0));msg=String(label||'Preparant la colònia…');paint();},
    ready:function(){if(done)return;done=true;started=true;pct=100;msg='Rusc preparat!';paint();},
    mount:function(){
      if(done||el)return;el=document.getElementById('bee-loader');if(!el)return;
      tip=Math.floor(Math.random()*tips.length);
      el.querySelector('.bb-tip').textContent='CONSELL · '+tips[tip];paint();
      var timer=setInterval(function(){if(!el||done){clearInterval(timer);return;}tip=(tip+1)%tips.length;el.querySelector('.bb-tip').textContent='CONSELL · '+tips[tip];},6500);
      setTimeout(function(){if(!done&&el)el.querySelector('.bb-help').textContent='Si el navegador ho demana, fes clic per iniciar.';},12000);
      setTimeout(function(){if(!done&&el)el.querySelector('.bb-help').textContent='La càrrega està tardant. Si no avança, recarrega la pàgina.';},75000);
    }
  };
})();
</script>"""
markup="""<div id="bee-loader" role="status" aria-label="Carregant The BattleBees">
  <div class="bb-panel">
    <div class="bb-art"><img class="bb-bee" src="loading-bee.png" alt=""><img class="bb-hive" src="loading-hive.png" alt=""></div>
    <p class="bb-kicker">The BattleBees</p>
    <h1>Preparant el rusc…</h1>
    <div class="bb-track" data-busy role="progressbar" aria-label="Carregant el joc" aria-valuemin="0" aria-valuemax="100"><div class="bb-fill"></div></div>
    <p class="bb-status">Carregant el motor i els recursos…</p>
    <p class="bb-tip"></p><p class="bb-help"></p>
  </div>
</div><script>window.beeLoading.mount();</script>"""
s=p.read_text(encoding="utf-8")
assert "</head>" in s and 'id="bee-loader-style"' not in s
s=s.replace("</head>",head+"\n</head>",1)
body=re.search(r"<body\b[^>]*>",s,re.IGNORECASE)
assert body,"Pygbag body missing"
s=s[:body.end()]+markup+s[body.end():]
p.write_text(s,encoding="utf-8")
# Verify assets and actual bridge syntax before publishing.
import subprocess
js=re.search(r'<script id="bee-loader-bridge">([\s\S]*?)</script>',s).group(1)
subprocess.run(["node","--check"],input=js,text=True,check=True)
for name in ("meadow","bee","hive"):
    path=web/f"loading-{name}.png"
    assert 0<path.stat().st_size<350000
assert "Preparant el rusc" in s and "window.beeLoading.mount();" in s
print("BattleBees loading screen: original meadow, bee and hive, progress from actual game initialization.")
