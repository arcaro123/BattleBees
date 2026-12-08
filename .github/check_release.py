"""Validate final, versioned web package prior to any GitHub Pages deployment."""
from pathlib import Path
import hashlib,json,os,zipfile,tarfile,re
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
             "codex_ui.py","hive_evolution.py","render_cache.py","titan_art.py","natural_bee_art.py","relics.py","survival_bosses.py","guardian_art.py")
    for f in modules:
        assert any(n==f or n.endswith("/"+f) for n in names),f
    forms=[n for n in names if "/evolutions/" in n and n.endswith(".png")]
    assert len(forms)==244 and len(set(forms))==244,len(forms)
    assert any(n.endswith("/assets/titan_atlas.png") or n=="assets/titan_atlas.png" for n in names), "Titan atlas missing"
    for k in ("obsidian","void","forest","dragon"):
        assert any(n.endswith("/assets/guardian_"+k+".png") or n=="assets/guardian_"+k+".png" for n in names),k
with tarfile.open(archive,"r:gz") as t:
    assert t.getmembers(),"Empty web archive"
for name in ("meadow","bee","hive"):
    p=web/f"loading-{name}.png"
    assert p.is_file() and p.stat().st_size>0
report={"commit":os.environ["GITHUB_SHA"],"forms":len(forms),"frames":len(forms)*8,
        "modules":list(modules),"archive_bytes":apk.stat().st_size,
        "archive_sha256":hashlib.sha256(apk.read_bytes()).hexdigest(),
        "web_total_bytes":sum(p.stat().st_size for p in web.rglob("*") if p.is_file()),
        "responsive_canvas":True,"loading_bridge":True,
        "note":"Package verified; browser FPS and interactive behaviour require real browser testing."}
Path("/tmp/battlebees-release.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
