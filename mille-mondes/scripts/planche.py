"""planche.py sortie.jpg colonnes largeur image1 image2 ... : assemble une planche annotée."""
import sys, os
from PIL import Image, ImageDraw
o, c, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); im = [(p, Image.open(p).convert('RGB')) for p in sys.argv[4:]]; h = max(int(i.height * w / i.width) for _, i in im); n = len(im); S = Image.new('RGB', (c * (w + 4), -(-n // c) * (h + 4)), (40, 40, 40)); d = ImageDraw.Draw(S)
for k, (p, i) in enumerate(im): x, y = k % c * (w + 4), k // c * (h + 4); S.paste(i.resize((w, int(i.height * w / i.width)), Image.LANCZOS), (x, y)); d.text((x + 5, y + 4), os.path.splitext(os.path.basename(p))[0], fill=(255, 220, 90))
S.save(o, quality=90)
