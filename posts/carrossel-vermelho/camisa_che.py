"""Troca o nome "ELTON" da camisa por "CHE" na foto original.
Uso: python3 camisa_che.py foto.jpg saida.jpg"""
import sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

FONTE = "/home/user/MEU-REPOSIT-RIO/identidade/fontes/Oswald[wght].ttf"
CAIXA = (630, 1920, 975, 2050)   # onde está o "ELTON" (x0, y0, x1, y1)
CENTRO_X, BASE_Y, ALT = 806, 2038, 92

foto = np.array(Image.open(sys.argv[1]).convert("RGB"))
x0, y0, x1, y1 = CAIXA
r, g, b = [foto[y0:y1, x0:x1, i].astype(int) for i in range(3)]
azul = (((r + g + b) / 3 < 115) & (b > r)).astype(np.uint8) * 255
mask = np.zeros(foto.shape[:2], np.uint8)
mask[y0:y1, x0:x1] = cv2.dilate(azul, np.ones((9, 9), np.uint8))
limpa = cv2.inpaint(foto, mask, 9, cv2.INPAINT_TELEA)
img = Image.fromarray(limpa)

# letras "CHE" no mesmo azul, com o leve arco do nome original
cor = tuple(int(v) for v in np.median(foto[y0:y1, x0:x1][azul > 0], axis=0))
f = ImageFont.truetype(FONTE, 140); f.set_variation_by_name("SemiBold")
letras, esp = "CHE", 16
larg = [f.getbbox(c)[2] - f.getbbox(c)[0] for c in letras]
total = sum(larg) + esp * (len(letras) - 1)
x = CENTRO_X - total / 2
for i, c in enumerate(letras):
    bb = f.getbbox(c)
    camada = Image.new("L", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), 0)
    ImageDraw.Draw(camada).text((10 - bb[0], 10 - bb[1]), c, font=f, fill=255)
    camada = camada.resize((camada.width, int(camada.height * ALT / (bb[3] - bb[1]))), Image.LANCZOS)
    pos = (i - 1)  # -1, 0, 1
    camada = camada.rotate(-pos * 4, resample=Image.BICUBIC, expand=True)
    yy = BASE_Y - camada.height + 10 + abs(pos) * 6 - 8
    img.paste(Image.new("RGB", camada.size, cor), (int(x + larg[i] / 2 - camada.width / 2), int(yy)), camada)
    x += larg[i] + esp
img.save(sys.argv[2], quality=95)
