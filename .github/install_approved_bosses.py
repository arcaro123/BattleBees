"""Install the exact user-approved guardian atlases, or fail before deployment."""
from pathlib import Path
from PIL import Image
import io, hashlib, zipfile
ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/".github/BattleBees_patch_bossos.zip"
assert PACK.is_file(), "Missing approved artwork ZIP: upload .github/BattleBees_patch_bossos.zip"
EXPECTED={
    "titan_atlas.png":("02abd3e56ec6e80d22d184190bb5cbbcf7b6861c249c3831247ec6d258fcbc9b",(7200,1100),300,220,24,(7,16,8,4,8)),
    "guardian_obsidian.png":("a96008b4edd89ba0e8ed38083dd85b18847680160380f568be1655004918d9fc",(4160,1050),260,210,16,(6,4,8,4,16)),
    "guardian_void.png":("666226e79e8d94858f0ff5a64ff098c43b9cef4a2580bdd0bb662895294365c7",(4160,1050),260,210,16,(7,7,8,4,16)),
    "guardian_forest.png":("f13299333d7ff07965a91f7ebdf6cf3959e69671236e70b76a5dfbffc3a813e5",(4160,1050),260,210,16,(7,4,8,4,16)),
    "guardian_dragon.png":("28f0b2af1d383810c346df78d53358234752162187c3d7388e25bcb3cefbb263",(4160,1050),260,210,16,(7,4,8,4,16)),
}
rows=("idle","walk","attack","charge","death")
preview=Path("/tmp/battlebees-approved-bosses")
preview.mkdir(exist_ok=True)
with zipfile.ZipFile(PACK) as z:
    assert z.testzip() is None
    for name,(digest,size,w,h,n,poses) in EXPECTED.items():
        data=z.read("approved_bosses/"+name)
        assert hashlib.sha256(data).hexdigest()==digest,name
        im=Image.open(io.BytesIO(data)).convert("RGBA")
        assert im.size==size,name
        for j,row in enumerate(rows):
            frames=[im.crop((i*w,j*h,(i+1)*w,(j+1)*h)) for i in range(n)]
            assert len({f.tobytes() for f in frames})==poses[j],(name,row)
            assert all(f.getchannel("A").getbbox() for f in frames[:-1]),(name,row)
            frames[0].save(preview/(name[:-4]+"-"+row+".gif"),save_all=True,append_images=frames[1:],duration=85,loop=0,disposal=2)
        (ROOT/"assets"/name).write_bytes(data)
        print("Approved atlas installed:",name,digest)
print("All five approved boss atlases verified")
