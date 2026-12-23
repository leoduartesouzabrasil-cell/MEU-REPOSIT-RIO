"""Slide animado do carrossel vermelho: frase no estilo meme (fundo vermelho)
+ a arte "Léo de costas com a estrela", toda fundida no vermelho, com o grão "fervendo".
Uso: python3 animar.py [--com-estrela]  -> saida/slide-01-sem-estrela.(mp4|gif|jpg) ou slide-01-com-estrela.*"""
import os, sys, subprocess
import numpy as np, cv2
from PIL import Image, ImageFilter
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "carrossel-verde"))
import gerar

VERMELHO = np.array([200, 32, 30.])   # #C8201E, o vermelho da identidade
TINTA = np.array([18, 12, 10.])
ESTRELA = np.array([140, 18, 16.])    # vermelho da arte vira um vermelho mais fundo
TEXTO = "ou radicalizamos ou morreremos a cada dia mais."
ARTE = "leo-estrela-costas.png"
W, H, FPS, DUR, BOIL = 1080, 1350, 24, 4.0, 8   # BOIL = trocas de grão por segundo
OUT = os.path.join(AQUI, "saida"); os.makedirs(OUT, exist_ok=True)

# --- arte: tira o branco de fora (fecha as frestas da figura antes de inundar a partir das bordas)
arte = Image.open(os.path.join(AQUI, ARTE)).convert("RGB")
a = np.asarray(arte)
escuras = np.where((a.min(2) < 120).sum(1) > 30)[0]
arte = arte.crop((0, 170, a.shape[1], escuras.max() + 2))   # do bico da estrela até o fim da camisa
a = np.asarray(arte)
tinta = (a.min(2) < 215).astype(np.uint8)
fech = cv2.morphologyEx(tinta, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
inv = (1 - fech).astype(np.uint8) * 255
h, w = inv.shape; m = np.zeros((h + 2, w + 2), np.uint8)
for c in [(0, 0), (w - 1, 0), (0, h // 2), (w - 1, h // 2), (0, h - 1), (w - 1, h - 1)]:
    if inv[c[1], c[0]]: cv2.floodFill(inv, m, c, 128)
fora = (inv == 128) & (cv2.dilate(tinta, np.ones((3, 3), np.uint8)) == 0)
# a estrela grande da arte sai: é o maior pedaço vermelho; leva junto a borda rosada dela
vermelho_arte = ((a[..., 0] > 150) & (a[..., 1] < 140) & (a[..., 2] < 140)).astype(np.uint8)
n, rot, st, _ = cv2.connectedComponentsWithStats(vermelho_arte)
# fica só a estrela da camisa (a que contém o centro dela); todo o resto do vermelho sai
camisa = rot[770, 555]
grande = (rot > 0) & (rot != camisa)
borda = cv2.dilate(grande.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (a.min(2) > 90)
fora = fora | grande | borda

LARG = 860
esc = LARG / w
ALT = int(h * esc)
a = np.asarray(arte.resize((LARG, ALT), Image.LANCZOS)).astype(float)
fora = cv2.resize(fora.astype(np.uint8), (LARG, ALT), interpolation=cv2.INTER_NEAREST).astype(bool)
verm = (a[..., 0] > 170) & (a[..., 1] < 100) & (a[..., 2] < 100)
lum0 = a.mean(2) / 255
AX, AY = (W - LARG) // 2, H - ALT

# --- texto: mesmo gerador do carrossel verde, com fundo vermelho
gerar.VERDE = tuple(int(v) for v in VERMELHO)
topo = gerar.slide(TEXTO, W, AY + 40)

def estrela(cx, cy, r):
    """Estrela de 5 pontas certinha (raio interno = 0,382 do externo), ponta para cima."""
    pts = []
    for i in range(10):
        ang = -np.pi / 2 + i * np.pi / 5
        rr = r if i % 2 == 0 else r * 0.382
        pts.append((cx + rr * np.cos(ang), cy + rr * np.sin(ang)))
    return np.array(pts, np.int32)

COM_ESTRELA = "--com-estrela" in sys.argv
NOME = "slide-01-com-estrela" if COM_ESTRELA else "slide-01-sem-estrela"
fundo_estrela = np.zeros((H, W), np.uint8)
if COM_ESTRELA:
    # atrás dos ombros, centrada na figura
    cv2.fillPoly(fundo_estrela, [estrela(W // 2, AY + int(ALT * 0.50), int(LARG * 0.56))], 1)
fundo_estrela = fundo_estrela.astype(bool)

def quadro(k):
    rng = np.random.default_rng(1000 + k)
    g = 2
    ruido = rng.normal(0, 0.09, (ALT // g + 1, LARG // g + 1))
    ruido = np.kron(ruido, np.ones((g, g)))[:ALT, :LARG]
    lum = np.clip(lum0 + ruido * (lum0 > 0.08) * (lum0 < 0.95), 0, 1)[..., None]
    # tudo vira tinta sobre o vermelho: o branco da camisa é o próprio fundo
    rgb = TINTA * (1 - lum) + VERMELHO * lum
    rgb[verm] = TINTA  # estrela da camisa em preto
    img = Image.new("RGB", (W, H), tuple(int(v) for v in VERMELHO))
    img.paste(topo.crop((0, 0, W, AY + 20)), (0, 0))
    fundo = np.asarray(img).astype(float).copy()
    fundo[fundo_estrela] = ESTRELA
    # tremidinha de carimbo, 1 px (só a figura)
    dx, dy = rng.integers(-1, 2, 2)
    x0, y0 = AX + int(dx), AY - abs(int(dy))
    reg = fundo[y0:y0 + ALT, x0:x0 + LARG]
    reg[~fora] = rgb[~fora][:, :]
    img = Image.fromarray(fundo.clip(0, 255).astype(np.uint8))
    return img.filter(ImageFilter.GaussianBlur(0.6))

nboil = int(DUR * BOIL)
quadros = [quadro(k) for k in range(nboil)]
quadros[0].save(os.path.join(OUT, NOME + ".jpg"), quality=92)
tmp = os.path.join(OUT, "_q"); os.makedirs(tmp, exist_ok=True)
for i in range(int(DUR * FPS)):
    quadros[int(i * BOIL / FPS) % nboil].save(os.path.join(tmp, f"{i:04d}.png"))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%04d.png",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart",
                os.path.join(OUT, NOME + ".mp4")], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{tmp}/%04d.png",
                "-vf", "fps=8,scale=540:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=48[p];[b][p]paletteuse=dither=bayer",
                "-loop", "0", os.path.join(OUT, NOME + ".gif")], check=True)
for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
os.rmdir(tmp)
print("ok")
