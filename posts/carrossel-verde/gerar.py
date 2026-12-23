"""Carrossel no estilo "meme verde": fundo verde-limão, texto preto estreito,
justificado e meio borrado (imagem pequena ampliada).

Uso: python3 gerar.py textos.txt saida/   (um slide por bloco, separados por linha em branco)
Para pôr uma arte no slide, comece o bloco com a linha:  @img caminho/da/arte.png
(o fundo branco da arte é retirado e ela se funde no verde).
Para o logo embaixo (numa cor só, fundida no verde):  @logo caminho/do/logo.png
Opções: --vermelho (fundo vermelho #C8201E), --quadrado (1080x1080; padrão 1080x1350, 4:5 do Instagram)
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

VERDE, TINTA = (157, 204, 64), (12, 12, 10)
FONTE = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
ESCALA = 3          # desenha em 1/3 do tamanho e amplia: dá o borrão do meme
APERTO = 0.80       # estreita a letra (efeito "Arial Narrow")
MARGEM = 0.065
LOGO_COR = None   # None = vermelho "impresso" no fundo; no fundo vermelho usa um vermelho mais fundo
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

def altura(ls):
    return sum(0.5 if l is None else 1 for l in ls)

def slide(texto, W, H, imagem=None, logo=None):
    w, h = W // ESCALA, H // ESCALA
    m = int(w * MARGEM); larg = w - 2 * m
    paragrafos = [p.split() for p in texto.split("\n") if p.strip()]  # cada linha do bloco = um parágrafo
    palavras = [w for p in paragrafos for w in p]
    # tamanho fixo como no meme (linha ~12% da largura); só diminui se o texto for longo
    for tam in range(int(w * 0.112), 8, -1):
        f = ImageFont.truetype(FONTE, tam)
        ls = []
        for k, p in enumerate(paragrafos):
            if k: ls.append(None)  # meia linha de respiro entre parágrafos
            ls += linhas(p, f, larg)
        alt_l = tam * 1.18
        if altura(ls) * alt_l <= h * (0.40 if imagem else 0.52 if logo else 0.62) and all(f.getlength(x) * APERTO <= larg for x in palavras):
            break
    img = Image.new("RGB", (w, h), VERDE)
    y0 = (h - altura(ls) * alt_l) / 2
    if logo:  # logo embaixo: o texto sobe um pouco
        y0 -= h * 0.11
    if imagem:  # arte em cima, texto logo abaixo
        lado_arte = int(H * 0.48)
        y_arte = int((H - lado_arte - altura(ls) * alt_l * ESCALA - H * 0.03) / 2)
        y0 = (y_arte + lado_arte + H * 0.03) / ESCALA
    yl = y0
    for i, ln in enumerate(ls):
        if ln is None:
            yl += alt_l * 0.5; continue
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
        ultima_curta = (i == len(ls) - 1 or ls[i + 1] is None) and total < larg * 0.6
        gap = f.getlength(" ") * APERTO if (len(pecas) == 1 or ultima_curta) else (larg - total) / (len(pecas) - 1)
        x = m
        for p in pecas:
            img.paste(TINTA, (int(x), int(yl)), p)
            x += p.width + gap
        yl += alt_l
    img = img.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.2))
    if imagem:
        arte = recortar(imagem, lado_arte)
        # mesma textura do meme: amplia de uma versão menor e borra de leve
        a2 = arte.resize((arte.width // 2, arte.height // 2), Image.LANCZOS).resize(arte.size, Image.BICUBIC)
        a2 = a2.filter(ImageFilter.GaussianBlur(1.0))
        img.paste(a2, ((W - arte.width) // 2, y_arte), a2)
    if logo:
        lg = Image.open(logo).convert("RGBA")
        lg = lg.crop(lg.getbbox())
        lw = int(W * 0.30); lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
        # uma cor só, o mesmo vermelho "impresso" no verde da estrela da arte
        cor = LOGO_COR or tuple(255 * c // 255 if i == 0 else 0 for i, c in enumerate(VERDE))
        tinta = Image.new("RGB", lg.size, cor)
        a = lg.getchannel("A")
        a = a.resize((lw // 2, a.height // 2), Image.LANCZOS).resize(lg.size, Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.0))
        img.paste(tinta, ((W - lw) // 2, int(H * 0.95) - lg.height), a)
    return img

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    W, H = (1080, 1080) if "--quadrado" in sys.argv else (1080, 1350)
    if "--vermelho" in sys.argv:  # mesmo estilo, fundo vermelho da identidade
        VERDE = (200, 32, 30)
        LOGO_COR = (140, 18, 16)  # o mesmo vermelho escuro das estrelas
    textos = [b.strip() for b in open(args[0], encoding="utf-8").read().split("\n\n") if b.strip()]
    os.makedirs(args[1], exist_ok=True)
    for n, t in enumerate(textos, 1):
        imagem = logo = None
        base = os.path.dirname(os.path.abspath(args[0]))
        while t.startswith("@"):
            linha, _, t = t.partition("\n")
            cmd, _, cam = linha.partition(" ")
            if cmd == "@img": imagem = os.path.join(base, cam.strip())
            if cmd == "@logo": logo = os.path.join(base, cam.strip())
        caminho = os.path.join(args[1], f"slide-{n:02d}.jpg")
        slide("\n".join(" ".join(l.split()) for l in t.split("\n")), W, H, imagem, logo).save(caminho, quality=92)
        print(caminho)
