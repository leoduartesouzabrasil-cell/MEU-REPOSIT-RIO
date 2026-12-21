"""Carrossel no estilo "meme verde": fundo verde-limão, texto preto estreito,
justificado e meio borrado (imagem pequena ampliada).

Uso: python3 gerar.py textos.txt saida/   (um slide por bloco, separados por linha em branco)
Opções: --quadrado (1080x1080; padrão 1080x1350, 4:5 do Instagram)
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

VERDE, TINTA = (157, 204, 64), (12, 12, 10)
FONTE = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
ESCALA = 3          # desenha em 1/3 do tamanho e amplia: dá o borrão do meme
APERTO = 0.80       # estreita a letra (efeito "Arial Narrow")
MARGEM = 0.065      # margem lateral, fração da largura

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

def slide(texto, W, H):
    w, h = W // ESCALA, H // ESCALA
    m = int(w * MARGEM); larg = w - 2 * m
    palavras = texto.split()
    # tamanho fixo como no meme (linha ~12% da largura); só diminui se o texto for longo
    for tam in range(int(w * 0.112), 8, -1):
        f = ImageFont.truetype(FONTE, tam)
        ls = linhas(palavras, f, larg)
        alt_l = tam * 1.18
        if len(ls) * alt_l <= h * 0.62 and all(f.getlength(x) * APERTO <= larg for x in palavras):
            break
    img = Image.new("RGB", (w, h), VERDE)
    y0 = (h - len(ls) * alt_l) / 2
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
    return img

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    W, H = (1080, 1080) if "--quadrado" in sys.argv else (1080, 1350)
    textos = [b.strip() for b in open(args[0], encoding="utf-8").read().split("\n\n") if b.strip()]
    os.makedirs(args[1], exist_ok=True)
    for n, t in enumerate(textos, 1):
        caminho = os.path.join(args[1], f"slide-{n:02d}.jpg")
        slide(" ".join(t.split()), W, H).save(caminho, quality=92)
        print(caminho)
