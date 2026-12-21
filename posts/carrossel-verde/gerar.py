"""Carrossel no estilo "meme verde": fundo verde-limão, texto preto estreito,
justificado e meio borrado (imagem pequena ampliada).

Uso: python3 gerar.py textos.txt saida/   (um slide por bloco, separados por linha em branco)
Para pôr uma arte no slide, comece o bloco com a linha:  @img caminho/da/arte.png
(o fundo branco da arte é retirado e ela se funde no verde).
Opções: --quadrado (1080x1080; padrão 1080x1350, 4:5 do Instagram)
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

VERDE, TINTA = (157, 204, 64), (12, 12, 10)
FONTE = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
ESCALA = 3          # desenha em 1/3 do tamanho e amplia: dá o borrão do meme
APERTO = 0.80       # estreita a letra (efeito "Arial Narrow")
MARGEM = 0.065
MESCLA = 1.0      # 0 = arte com as cores originais, 1 = arte toda "impressa" no verde      # margem lateral, fração da largura

def linhas(palavras, fonte, largura):
    out, atual = [], []
    for p in palavras:
        teste = atual + [p]
        if atual and sum(fonte.getlength(w) * APERTO for w in teste) + fonte.getlength(" ") * APERTO * (len(teste) - 1) > largura:
            out.append(atual); atual = [p]
        else:
            atual = teste
    if atual: out.append(atual)
    return out

def recortar(caminho, lado):
    """Tira o fundo branco ligado às bordas (o branco de dentro, como o rosto, fica)."""
    arte = Image.open(caminho).convert("RGB")
    arte.thumbnail((lado, lado), Image.LANCZOS)
    bw = arte.convert("L").point(lambda v: 255 if v > 232 else 0)
    for c in [(0, 0), (bw.width - 1, 0), (0, bw.height - 1), (bw.width - 1, bw.height - 1)]:
        ImageDraw.floodfill(bw, c, 128)
    fundo = bw.point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MaxFilter(5))
    alfa = fundo.point(lambda v: 255 - v).filter(ImageFilter.GaussianBlur(1.5))
    # funde as cores no verde: multiplica (como tinta impressa em papel verde)
    mult = Image.merge("RGB", [b.point(lambda v, c=c: v * c // 255) for b, c in zip(arte.split(), VERDE)])
    arte = Image.blend(arte, mult, MESCLA)
    arte.putalpha(alfa)
    return arte

def slide(texto, W, H, imagem=None):
    w, h = W // ESCALA, H // ESCALA
    m = int(w * MARGEM); larg = w - 2 * m
    palavras = texto.split()
    # tamanho fixo como no meme (linha ~12% da largura); só diminui se o texto for longo
    for tam in range(int(w * 0.112), 8, -1):
        f = ImageFont.truetype(FONTE, tam)
        ls = linhas(palavras, f, larg)
        alt_l = tam * 1.18
        if len(ls) * alt_l <= h * (0.40 if imagem else 0.62) and all(f.getlength(x) * APERTO <= larg for x in palavras):
            break
    img = Image.new("RGB", (w, h), VERDE)
    y0 = (h - len(ls) * alt_l) / 2
    if imagem:  # arte em cima, texto logo abaixo
        lado_arte = int(H * 0.48)
        y_arte = int((H - lado_arte - len(ls) * alt_l * ESCALA - H * 0.03) / 2)
        y0 = (y_arte + lado_arte + H * 0.03) / ESCALA
    for i, ln in enumerate(ls):
        # cada palavra vira uma imagem estreitada
        pecas = []
        for p in ln:
            # desenha em 4x, engrossa um pouco o traço e reduz já estreitado
            f4 = ImageFont.truetype(FONTE, tam * 4)
            bw = int(f.getlength(p)) + 4
            im = Image.new("L", (bw * 4, int(tam * 1.4) * 4), 0)
            ImageDraw.Draw(im).text((8, 0), p, font=f4, fill=255)
            im = im.filter(ImageFilter.MaxFilter(7))
            im = im.resize((max(1, int(bw * APERTO)), int(tam * 1.4)), Image.LANCZOS)
            pecas.append(im)
        total = sum(p.width for p in pecas)
        ultima_curta = i == len(ls) - 1 and total < larg * 0.6
        gap = f.getlength(" ") * APERTO if (len(pecas) == 1 or ultima_curta) else (larg - total) / (len(pecas) - 1)
        x = m
        for p in pecas:
            img.paste(TINTA, (int(x), int(y0 + i * alt_l)), p)
            x += p.width + gap
    img = img.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.2))
    if imagem:
        arte = recortar(imagem, lado_arte)
        # mesma textura do meme: amplia de uma versão menor e borra de leve
        a2 = arte.resize((arte.width // 2, arte.height // 2), Image.LANCZOS).resize(arte.size, Image.BICUBIC)
        a2 = a2.filter(ImageFilter.GaussianBlur(1.0))
        img.paste(a2, ((W - arte.width) // 2, y_arte), a2)
    return img

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    W, H = (1080, 1080) if "--quadrado" in sys.argv else (1080, 1350)
    textos = [b.strip() for b in open(args[0], encoding="utf-8").read().split("\n\n") if b.strip()]
    os.makedirs(args[1], exist_ok=True)
    for n, t in enumerate(textos, 1):
        imagem = None
        if t.startswith("@img "):
            linha, _, t = t.partition("\n")
            imagem = os.path.join(os.path.dirname(os.path.abspath(args[0])), linha[5:].strip())
        caminho = os.path.join(args[1], f"slide-{n:02d}.jpg")
        slide(" ".join(t.split()), W, H, imagem).save(caminho, quality=92)
        print(caminho)
