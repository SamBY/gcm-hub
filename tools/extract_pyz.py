import os, sys, zlib, marshal, tempfile
from PyInstaller.archive.readers import CArchiveReader, ZlibArchiveReader

exe = r"D:\GameCheats\portable\Game Cheats Manager.exe"
arch = CArchiveReader(exe)
names = list(arch.toc.keys())
print("CArchive entries:", len(names))
print("has PYZ:", [n for n in names if n.upper().startswith("PYZ")])
pyz_name = [n for n in names if n.upper().startswith("PYZ")][0]
data = arch.extract(pyz_name)
tmp = os.path.join(tempfile.gettempdir(), "gcm_pyz.pyz")
open(tmp, "wb").write(data)
z = ZlibArchiveReader(tmp)
mods = sorted(z.toc.keys())
print("modules:", len(mods))
print([m for m in mods if "secret" in m or "config" in m])
