const assert=require("node:assert/strict");
const fs=require("node:fs"),vm=require("node:vm");
const handlers={},sources=[],gains=[],requests=[];
class Context {
  constructor(){this.state="suspended";this.currentTime=1;this.destination={};}
  resume(){this.state="running";return Promise.resolve();}
  decodeAudioData(raw){return Promise.resolve({duration:raw.duration});}
  createBufferSource(){const s={connect(){},start(){this.started=true},stop(t){this.stopped=t}};sources.push(s);return s;}
  createGain(){const g={connect(){},gain:{cancelScheduledValues(){},setTargetAtTime(v){this.value=v},setValueAtTime(v){this.value=v},linearRampToValueAtTime(v){this.value=v}}};gains.push(g);return g;}
}
const window={AudioContext:Context,addEventListener:(k,fn)=>handlers[k]=fn};
const document={baseURI:"https://example.test/game/",addEventListener:(k,fn)=>handlers[k]=fn};
vm.runInNewContext(fs.readFileSync(".github/continuous_music.js","utf8"),{window,document,URL,Map,fetch:async url=>{
  requests.push(String(url));return {ok:true,arrayBuffer:async()=>({duration:String(url).includes("menu")?27.8166875:20.2040625})};
}});
(async()=>{
  const api=window.battleMusic;
  assert.equal(api.select("menu",.33),true);
  handlers.pointerdown();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(api.status.track,"menu");
  assert.equal(sources.length,1);
  assert.equal(sources[0].loop,true);
  assert.equal(sources[0].loopEnd,sources[0].buffer.duration);
  for(let i=0;i<1000;i++)api.select("menu",.33);
  assert.equal(sources.length,1,"menu must not restart");
  api.select("combat",.33);
  assert.equal(sources.length,2);
  assert.equal(sources[1].loop,true);
  assert.ok(sources[0].stopped>1);
  for(let i=0;i<1000;i++)api.select("combat",.33);
  assert.equal(sources.length,2,"combat must not restart");
  api.select("combat",0);assert.equal(api.status.state,"muted");assert.equal(gains[1].gain.value,0);
  api.select("combat",.15);assert.equal(api.status.state,"playing");assert.equal(sources.length,2);assert.equal(gains[1].gain.value,.15);
  api.select("menu",.15);assert.equal(sources.length,3);assert.equal(api.status.track,"menu");
  assert.equal(requests.length,2,"audio files fetched only once");
  console.log("Continuous music: looping, no restarts, transitions, volume and mute verified");
})().catch(err=>{console.error(err);process.exitCode=1;});
