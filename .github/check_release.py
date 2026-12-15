"""Validate final, versioned web package prior to any GitHub Pages deployment."""
from pathlib import Path
import hashlib,json,os,zipfile,tarfile,re,pickle,zlib
web=Path("build/web")
html=(web/"index.html").read_text(encoding="utf-8")
version=os.environ["GITHUB_SHA"][:12]
apk=web/f"battlebees-{version}.apk"
archive=web/f"battlebees-{version}.tar.gz"
for p in (apk,archive):
    assert p.is_file() and p.stat().st_size>0,p
    assert p.name in html,p
assert not (web/"battlebees.apk").exists()
assert 'id="battlebees-responsive"' in html
assert 'id="bee-loader-bridge"' in html
assert 'id="battlebees-background-clock"' in html
assert 'window.beeLoading.mount();' in html
assert html.count('name="viewport"')==1
assert "touch-action: none" in html
with zipfile.ZipFile(apk) as z:
    names=z.namelist()
    assert z.testzip() is None
    modules=("main.py","bee_catalog.py","battle_clock.py","evolution.py",
             "evolution_catalog.py","evolution_art.py","evolution_ui.py",
             "codex_ui.py","hive_evolution.py","render_cache.py","titan_art.py","natural_bee_art.py","relics.py","survival_bosses.py","guardian_art.py","hive_expansion.py","localization.py","legend_art.py","hive_ui.py","empire_expansion.py","empire_story.py","empire_bees.py","empire_world.py","great_hive.py","ant_battle.py","ant_enemy_art.py","ant_enemy_approved.py","ant_menu_art.py","empire_finale.py","empire_fx.py","ant_roster.py","ant_ui.py","ant_progression.py","ant_environment.py","campaign_bridge.py","campaign_balance.py")
    assert not any(n=="admin_lab.py" or n.endswith("/admin_lab.py") for n in names),"Admin module must not ship"
    for f in modules:
        assert any(n==f or n.endswith("/"+f) for n in names),f
    audio_paths=[n for n in names if n=="assets/sounds.bin" or n.endswith("/assets/sounds.bin")]
    assert len(audio_paths)==1,audio_paths
    audio_bytes=z.read(audio_paths[0])
    assert audio_bytes==Path("assets/sounds.bin").read_bytes(),"Stale or changed audio pack"
    audio=pickle.loads(audio_bytes)
    for key,frames in (("approved_menu",445067),("approved_combat",323265)):
        raw=zlib.decompress(audio["music"][key])
        assert abs(len(raw)//2-frames)<1024,key
    for k in ("amber","obsidian","void","forest","dragon"):
        for suffix in ("","_final"):
            assert len(zlib.decompress(audio["music"]["guardian_"+k+suffix]))>32000,k
        for prefix in ("enter_","impact_"):
            assert len(zlib.decompress(audio["sfx"][prefix+k]))>100,k
    for k in ("common","rare","epic","legend","mythic"):
        assert len(zlib.decompress(audio["sfx"]["relic_"+k]))>100,k
    for k in ("hive","victory","defeat","empire_rebellion","empire_alliance","empire_queen","empire_queen_final","empire_origin","empire_origin_final"):
        assert k in audio["music"],k
    import ast
    source=ast.parse(Path(".github/install_approved_bosses.py").read_text())
    expected=ast.literal_eval(next(n.value for n in source.body if isinstance(n,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="EXPECTED" for k in n.targets)))
    for name,(digest,*_) in expected.items():
        paths=[n for n in names if n=="assets/"+name or n.endswith("/assets/"+name)]
        assert len(paths)==1,name
        assert hashlib.sha256(z.read(paths[0])).hexdigest()==digest,("Wrong approved boss asset",name)
    forms=[n for n in names if "/evolutions/" in n and n.endswith(".png")]
    assert len(forms)==364 and len(set(forms))==364,len(forms)
    world=[n for n in names if "/empire_visuals/" in n and n.endswith(".png")]
    hive=[n for n in names if "/great_hive/" in n and n.endswith(".png")]
    assert len(hive)==6 and len(set(hive))==6,len(hive)
    for n in hive:assert z.read(n)==(Path("assets/great_hive")/Path(n).name).read_bytes(),n
    assert len(world)==28 and len(set(world))==28,len(world)
    for n in world:
        assert z.read(n)==(Path("assets/empire_visuals")/Path(n).name).read_bytes(),n
    ant_forms=[n for n in names if "/ant_visuals/" in n and n.endswith(".png")]
    ant_env=[n for n in names if "/ant_environment/" in n and n.endswith(".png")]
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import ant_roster
    keys=set(ant_roster.NEW)|{"worker","guard","scout","fire","acid","shield","medic","royal"}
    expected_ant={f"{k}__{mode}.png" for k in keys for mode in ("base","evo","armor","force","agility")}
    assert len(ant_forms)==len(expected_ant) and {Path(n).name for n in ant_forms}==expected_ant,len(ant_forms)
    assert len(ant_env)==48 and len(set(ant_env))==48,len(ant_env)
    for n in ant_forms:assert z.read(n)==(Path("assets/ant_visuals")/Path(n).name).read_bytes(),n
    for n in ant_env:assert z.read(n)==(Path("assets/ant_environment")/Path(n).name).read_bytes(),n
    for folder,count in (("ant_enemies",14),("ant_portraits",56),("ant_menu",len(expected_ant))):
        entries=[n for n in names if "/"+folder+"/" in n and n.endswith(".png")]
        expected={p.name for p in (Path("assets")/folder).glob("*.png")}
        assert len(entries)==count and {Path(n).name for n in entries}==expected,(folder,len(entries))
        for n in entries:assert z.read(n)==(Path("assets")/folder/Path(n).name).read_bytes(),n
    assert any(n.endswith("/assets/titan_atlas.png") or n=="assets/titan_atlas.png" for n in names), "Titan atlas missing"
    for k in ("obsidian","void","forest","dragon"):
        assert any(n.endswith("/assets/guardian_"+k+".png") or n=="assets/guardian_"+k+".png" for n in names),k
with tarfile.open(archive,"r:gz") as t:
    assert t.getmembers(),"Empty web archive"
for name in ("meadow","bee","hive"):
    p=web/f"loading-{name}.png"
    assert p.is_file() and p.stat().st_size>0
report={"commit":os.environ["GITHUB_SHA"],"forms":len(forms),"frames":len(forms)*8,
        "ant_forms":len(ant_forms),"ant_frames":len(ant_forms)*8,"ant_environment_assets":len(ant_env),
        "modules":list(modules),"archive_bytes":apk.stat().st_size,
        "archive_sha256":hashlib.sha256(apk.read_bytes()).hexdigest(),
        "web_total_bytes":sum(p.stat().st_size for p in web.rglob("*") if p.is_file()),
        "responsive_canvas":True,"loading_bridge":True,
        "audio_tracks":len(audio["music"]),"audio_effects":len(audio["sfx"]),
        "audio_bytes":len(audio_bytes),"audio_sha256":hashlib.sha256(audio_bytes).hexdigest(),
        "note":"Package verified; browser FPS and interactive behaviour require real browser testing."}
Path("/tmp/battlebees-release.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
