"""Export the exact approved PCM loops to browser-owned Web Audio assets."""
import pickle,zlib,wave,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
web=root/"build/web"
music=web/"music";music.mkdir(exist_ok=True)
data=pickle.loads((root/"assets/sounds.bin").read_bytes())
for name,count in (("menu",445067),("combat",323265)):
    pcm=zlib.decompress(data["music"]["approved_"+name])
    assert len(pcm)==count*2,(name,len(pcm))
    with wave.open(str(music/(name+".wav")),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(pcm)
    with wave.open(str(music/(name+".wav")),"rb") as w:
        assert w.getnframes()==count and w.readframes(count)==pcm
p=web/"index.html";s=p.read_text(encoding="utf-8")
script=Path(__file__).with_name("continuous_music.js").read_text()
# Version the fetch URLs along with the actual game archive.
import os
version=os.environ.get("GITHUB_SHA","local")[:12]
script=script.replace('key+".wav"', 'key+".wav?v='+version+'"')
assert "</head>" in s and 'id="battle-continuous-music"' not in s
p.write_text(s.replace("</head>",'<script id="battle-continuous-music">\n'+script+'\n</script>\n</head>',1),encoding="utf-8")
print("Browser audio-clock loops installed, exact approved PCM verified.")
