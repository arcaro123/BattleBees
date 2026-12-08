"""Install the background scheduler before the Pygbag loader executes."""
from pathlib import Path
import sys
p=Path(sys.argv[1] if len(sys.argv)>1 else "build/web/index.html")
s=p.read_text(encoding="utf-8")
script=Path(__file__).with_name("background_clock.js").read_text(encoding="utf-8")
assert "<head" in s and "</head>" in s
assert 'id="battlebees-background-clock"' not in s
i=s.index(">",s.index("<head"))+1
s=s[:i]+'\n<script id="battlebees-background-clock">\n'+script+'\n</script>\n'+s[i:]
p.write_text(s,encoding="utf-8")
print("Background scheduler installed before the runtime loader")
