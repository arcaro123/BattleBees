import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright
OUT=Path("browser-diagnostics");OUT.mkdir(exist_ok=True)
keys="corrupt_worker corrupt_guard corrupt_shooter corrupt_runner corrupt_mystic root_worker root_sentinel root_wisp corrupt_queen origin amber_sentry cave_mender seal_guardian eternal_core".split()
save=dict(ver=999,progress=40,intro_done=True,tut_done=True,tutorial_done=True,opts=dict(language="ca",sfx=False,music=False),empire=dict(faction="ants",handoff_done=True,credits_seen=True,ants_revealed=True,ants=dict(progress=11,food=3558,crystals=78,owned=dict(worker=2,guard=2,scout=1,fire=1,acid=1,royal=15,harvester=3,carpenter=3,fungus=1),deck=["worker","guard","scout","royal","acid"],seen_enemies=keys)))
async def run():
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--autoplay-policy=no-user-gesture-required"])
        context=await browser.new_context(viewport={"width":1080,"height":540},device_scale_factor=1)
        await context.add_init_script("localStorage.setItem('battlebees_save',"+json.dumps(json.dumps(save))+");")
        page=await context.new_page();logs=[]
        def log(kind,v):
            msg=kind+" "+str(v);logs.append(msg);print(msg,flush=True)
        page.on("console",lambda msg:log("console "+msg.type,msg.text))
        page.on("pageerror",lambda e:log("pageerror",e))
        page.on("crash",lambda:log("CRASH","page"))
        page.on("requestfailed",lambda req:log("requestfailed",req.url+" "+str(req.failure)))
        try:
            url=os.environ.get("TEST_URL","https://arcaro123.github.io/BattleBees/?browsercheck=254")
            await page.goto(url,wait_until="domcontentloaded",timeout=60000)
            await page.wait_for_timeout(3000)
            await page.mouse.click(540,270)
            for i in range(90):
                if any("sprites carregats" in s for s in logs) and any("so carregat" in s for s in logs):break
                await page.wait_for_timeout(1000)
            await page.wait_for_timeout(5000)
            marked=bool(os.environ.get("TEST_URL"))
            async def expect(state,pg=None):
                if not marked:return
                await page.wait_for_function("""([state,pg]) => {
                    const d=document.documentElement;
                    return d.getAttribute('data-ant-screen')===state &&
                        (pg===null || d.getAttribute('data-ant-page')===String(pg));
                }""",arg=[state,pg],timeout=15000)
                error=await page.locator("html").get_attribute("data-ant-error")
                assert not error,(state,error)
                print("Verified rendered screen",state,pg,flush=True)
            if marked:await expect("ant_title")
            canvas=page.locator("#canvas");box=await canvas.bounding_box()
            assert box, "canvas missing"
            async def click(x,y):
                await page.mouse.click(box["x"]+x*box["width"]/1080,box["y"]+y*box["height"]/540)
                await page.wait_for_timeout(1600)
            await page.screenshot(path=str(OUT/"01-title.png"))
            await click(540,295)
            await expect("ant_base")
            await page.screenshot(path=str(OUT/"02-base.png"))
            await click(180,79)
            await expect("ant_campaign",1)
            await page.screenshot(path=str(OUT/"03-campaign.png"))
            await click(128,516)
            await expect("ant_campaign",0)
            await click(234,516)
            await expect("ant_campaign",1)
            await click(234,516)
            await expect("ant_campaign",2)
            await page.screenshot(path=str(OUT/"03-campaign-page3.png"))
            await click(48,516)
            await expect("ant_base")
            await page.screenshot(path=str(OUT/"04-base-return.png"))
            await click(138,516)
            await expect("ant_codex:ants")
            await page.screenshot(path=str(OUT/"05-codex.png"))
            await click(260,73)
            await expect("ant_codex:enemies",0)
            await page.screenshot(path=str(OUT/"06-enemies.png"))
            await click(234,516)
            await expect("ant_codex:enemies",1)
            await page.screenshot(path=str(OUT/"07-enemies-page2.png"))
            await click(48,516)
            await expect("ant_base")
            print("BROWSER_SEQUENCE_COMPLETE",flush=True)
        finally:
            (OUT/"browser.log").write_text("\n".join(logs))
            await browser.close()
asyncio.run(run())
