"""Verify the actual approved master files decode and keep their alpha."""
import hashlib, base64, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import illustrated_bees as I
from evolution import BRANCHES
EXPECTED={
'arcane':'d5c0485f5fdd9a79269025a8e19e10ab2638a7fd911ca768f7c3caa1e27d9fef',
'artisan':'d3a0214d1c72c251b7a96690ba0d87c19dc7421c52e8044b41c1404c185d1c36',
'bone':'7772e13818307ca65939909fd4a3aa7026f1b840e5180effb13ad3a5b0426af1',
'bumble':'19aadac8840ee81bce0d350f49379ac493db90b921ac2c90597fcb6ef8c80e3f',
'fire':'450dc42a6a558993130e5c6b5a64553a74012b2f73c3ec556010fbaa6020016c',
'guard':'42e36d8299464abd15cbc1ccf6196b690afdcd27f5fb905ad52d4a32392f7164',
'honey':'556af988d2250a7ea1f530815b89c15ba17e5f07c958ae9a20785457d607326a',
'ice':'111ad920114281995b97f8db4bd5a5b33fc0e126d98cab0f4b213c6113fc5545',
'leaf':'892de42b5b1ace3b675de805a0aed3e826afbc5182ead6da3befbd51f52900bd',
'nature':'caef5243ad546962d9b84ac02ba5ef9d0d7aa76e6118b1e7c540e7af95cf2eb5',
'nurse':'4abf4ff8ae4e367559b72ec2896accdba6ba03ce7a5628b59e13da807582d0ad',
'queen':'c40310c295a6705707612341097a6602feef21fe2c3978771d1b452e22d13e89',
'sentinel':'ff7d4a5ebd579f52cde1fa0a108bd77e2eedf08eda5329708f0cdc363dffd289',
'shadow':'56a6955c9608a491017173799a235a4f2db74076c7a20f93172383744490c224',
'stingless':'8080df8e75649c4100c2251e1567f7aa1a9d569826c475cc5c61f92e482166fe',
'storm':'b141c9b115f33aeb72533779a6dc46d6f10bc85dac69623ea09ea9e4a86b9b4b',
'venom':'fec97a06989b284b759768ae2d56ac7563661c626a7f6832a28f24a18c8e91b4',
'wild':'5c1c9d5df9aa5336f92353909f2b7e088b96210254105aacf6f775a2cb168f3b'}
assert set(I.ART_DATA)==set(EXPECTED)
assert set(I.BASE)==set(BRANCHES)
assert set(I.ALTERNATES)=={(k,b) for k,branches in BRANCHES.items() for b in branches}
for name,expected in EXPECTED.items():
    raw=base64.b64decode(I.ART_DATA[name],validate=True)
    assert hashlib.sha256(raw).hexdigest()==expected,name
    im=I.master(name)
    assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),name
for key in BRANCHES:
    frames,_=I.render({},key,None,(85,75))
    assert len(frames)==8
    assert all(f.size==(85,75) and f.getbbox() for f in frames)
    assert len({f.tobytes() for f in frames})>=4,key
print("18 exact master hashes, 20 species, 41 mapped branches and wing motion verified.")
