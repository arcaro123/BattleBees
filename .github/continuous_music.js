/* Music runs on the browser audio clock, not the Python/SDL frame loop. */
(() => {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return;
  let ctx, wanted = "menu", volume = 0, current = null, failed = false;
  const buffers = new Map(), pending = new Map();
  const status = {track:"", starts:0, state:"waiting", error:""};
  function context() {
    if (!ctx) ctx = new Ctx({latencyHint:"playback"});
    return ctx;
  }
  function load(key) {
    if (buffers.has(key)) return Promise.resolve(buffers.get(key));
    if (!pending.has(key)) {
      const job = fetch(new URL("music/"+key+".wav",document.baseURI))
        .then(r => {if (!r.ok) throw Error("Music HTTP "+r.status); return r.arrayBuffer();})
        .then(raw => context().decodeAudioData(raw))
        .then(buffer => {buffers.set(key,buffer); return buffer;});
      pending.set(key,job);
    }
    return pending.get(key);
  }
  function fail(e) {failed=true;status.error=String(e);status.state="fallback";stopCurrent();}
  function stopCurrent() {
    if (!current) return;
    try {current.source.stop();} catch (_) {}
    current=null;
  }
  function gainTo(node, value, seconds) {
    const t=ctx.currentTime;
    node.gain.cancelScheduledValues(t);
    node.gain.setTargetAtTime(value,t,seconds);
  }
  function sync() {
    if (failed || !ctx || ctx.state!=="running") return;
    if (volume<=0) {
      if (current) gainTo(current.gain,0,.06);
      status.state="muted";return;
    }
    if (!buffers.has(wanted)) return;
    if (current && current.key===wanted) {
      gainTo(current.gain,volume,.06);status.state="playing";return;
    }
    const source=ctx.createBufferSource(), gain=ctx.createGain(), now=ctx.currentTime;
    source.buffer=buffers.get(wanted);source.loop=true;
    source.loopStart=0;source.loopEnd=source.buffer.duration;
    gain.gain.setValueAtTime(0,now);
    source.connect(gain);gain.connect(ctx.destination);
    gain.gain.linearRampToValueAtTime(volume,now+.22);
    source.start(now);
    if (current) {
      gainTo(current.gain,0,.06);
      try {current.source.stop(now+.35);} catch (_) {}
    }
    current={key:wanted,source,gain};
    status.track=wanted;status.starts++;status.state="playing";
  }
  function unlock() {
    if (failed) return;
    try {
      const c=context();
      c.resume().then(() => {
        if (c.state==="running") {status.state="loading";sync();}
      }).catch(fail);
      for (const key of ["menu","combat"]) load(key).then(sync).catch(fail);
    } catch (e) {fail(e);}
  }
  window.addEventListener("pointerdown",unlock,{capture:true,passive:true});
  window.addEventListener("keydown",unlock,{capture:true});
  document.addEventListener("visibilitychange",() => {
    if (!document.hidden && ctx && ctx.state!=="running") unlock();
  });
  window.battleMusic={
    select(key,level) {
      if (failed) return false;
      wanted=key==="combat"?"combat":"menu";
      const v=Math.min(1,Math.max(0,Number(level)||0));
      const changed=v!==volume || !current || current.key!==wanted;
      volume=v;
      if (changed) sync();
      return true;
    },
    status
  };
})();