"""Slide animado do carrossel vermelho: frase no estilo meme (fundo vermelho)
+ foto em estêncil preto granulado, com o grão "fervendo".
Uso: python3 animar.py  -> saida/slide-01.mp4, saida/slide-01.gif, saida/slide-01.jpg"""
import os, sys, subprocess
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "carrossel-verde"))
import gerar

VERMELHO = (200, 32, 30)          # #C8201E, o vermelho da identidade
TINTA = np.array([18, 12, 10])
TEXTO = "ou radicalizamos ou morreremos a cada dia mais."
FOTO = "leo-che-recorte.png"
W, H, FPS, DUR, BOIL = 1080, 1350, 24, 4.0, 8   # BOIL = trocas de grão por segundo
AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, "saida"); os.makedirs(OUT, exist_ok=True)

# texto: mesmo gerador do carrossel verde, só trocando o fundo
gerar.VERDE = VERMELHO
TOPO_H = 500
topo = gerar.slide(TEXTO, W, TOPO_H)

# foto: tons de cinza + alfa, no tamanho final
foto = Image.open(os.path.join(AQUI, FOTO))
alt = H - TOPO_H + 20
foto = foto.resize((int(foto.width * alt / foto.height), alt), Image.LANCZOS)
fx, fy = (W - foto.width) // 2, H - alt
import cv2
cinza = np.asarray(foto.convert("L"))
# contraste local: mostra orelha, barba e nuca mesmo na pele escura
cinza = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(cinza)
lum = cinza.astype(float) / 255
alfa = np.asarray(foto.getchannel("A"), float) / 255
# contraste de cartaz: sombras viram tinta, a camisa vira pontilhado leve
lum = np.clip((lum - 0.12) / 0.70, 0, 1) ** 0.9

# contorno fino da silhueta (como o traço da arte com a estrela)
dentro = (alfa > 0.5).astype(np.uint8)
CONTORNO = (dentro - cv2.erode(dentro, np.ones((5, 5), np.uint8))).astype(bool)

def quadro(k):
    rng = np.random.default_rng(1000 + k)
    g = 3  # tamanho do grão em px
    ruido = rng.random((lum.shape[0] // g + 1, lum.shape[1] // g + 1))
    ruido = np.kron(ruido, np.ones((g, g)))[:lum.shape[0], :lum.shape[1]]
    tinta = (lum < 0.18 + 0.64 * ruido) & (lum < 0.9)
    m = (tinta * (alfa > 0.5)) | CONTORNO
    m = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(0.8))
    img = Image.new("RGB", (W, H), VERMELHO)
    img.paste(topo, (0, 0))
    img.paste(tuple(int(v) for v in TINTA), (fx, fy), m)
    # mesmo acabamento do meme: um leve borrão geral
    return img.filter(ImageFilter.GaussianBlur(0.6))

nboil = int(DUR * BOIL)
quadros = [quadro(k) for k in range(nboil)]
quadros[0].save(os.path.join(OUT, "slide-01.jpg"), quality=92)
tmp = os.path.join(OUT, "_q"); os.makedirs(tmp, exist_ok=True)
for i in range(int(DUR * FPS)):
    quadros[int(i * BOIL / FPS) % nboil].save(os.path.join(tmp, f"{i:04d}.png"))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%04d.png",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart",
                os.path.join(OUT, "slide-01.mp4")], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%04d.png",
                "-vf", "fps=8,scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=32[p];[b][p]paletteuse=dither=none",
                "-loop", "0", os.path.join(OUT, "slide-01.gif")], check=True)
for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
os.rmdir(tmp)
print("ok")
