import math
from PIL import Image, ImageDraw

S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
grad = Image.new("RGBA", (S, S))
gd = grad.load()
c1 = (124, 92, 255)
c2 = (34, 211, 238)
for y in range(S):
    for x in range(0, S, 4):
        t = (x / S * 0.65 + y / S * 0.35)
        col = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + (255,)
        for k in range(4):
            if x + k < S:
                gd[x + k, y] = col

mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([24, 24, S - 24, S - 24], radius=232, fill=255)
img.paste(grad, (0, 0), mask)

d = ImageDraw.Draw(img)
cx, cy, r = S / 2, S / 2, 300
pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
top, tr, br, bottom, bl, tl = pts
d.line(pts + [pts[0]], fill=(255, 255, 255, 235), width=34, joint="curve")
d.line([(cx, cy), top], fill=(255, 255, 255, 235), width=34)
d.line([(cx, cy), br], fill=(255, 255, 255, 235), width=34)
d.line([(cx, cy), bl], fill=(255, 255, 255, 235), width=34)
d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 255, 255, 255))

img.save(r"D:\GameCheats\hub\web\icon.png")
img.save(r"D:\GameCheats\hub\icon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
img.resize((256, 256), Image.LANCZOS).save(r"D:\GameCheats\hub\icon.png")
print("icon ok")
