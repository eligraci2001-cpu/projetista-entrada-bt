"""Gera os ícones PNG do app instalável (PWA) a partir do símbolo do Projetista.

    python tools/icons.py

Desenha o mesmo raio do cabeçalho (SVG 34x34: M19 5 10 19h6l-2 10 9-14h-6z)
sobre um quadrado arredondado azul-marinho.
"""
import pathlib
from PIL import Image, ImageDraw

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "assets" / "icons"
TINTA = (19, 35, 59, 255)       # --ink   #13233B
FUNDO = (238, 242, 245, 255)    # --bg    #EEF2F5
RAIO = [(19, 5), (10, 19), (16, 19), (14, 29), (23, 15), (17, 15)]


def icone(tam, maskable=False, cantos=True):
    escala = 4  # desenha maior e reduz, para bordas suaves
    t = tam * escala
    img = Image.new("RGBA", (t, t), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if maskable or not cantos:
        d.rectangle([0, 0, t, t], fill=TINTA)
    else:
        d.rounded_rectangle([0, 0, t - 1, t - 1], radius=int(t * 6 / 34), fill=TINTA)
    # zona segura do ícone maskable: o raio ocupa ~60% do centro
    area = 0.62 if maskable else 1.0
    lado = t * area
    off = (t - lado) / 2
    pts = [(off + x / 34 * lado, off + y / 34 * lado) for x, y in RAIO]
    d.polygon(pts, fill=FUNDO)
    return img.resize((tam, tam), Image.LANCZOS)


DESTINO.mkdir(parents=True, exist_ok=True)
icone(192).save(DESTINO / "icon-192.png")
icone(512).save(DESTINO / "icon-512.png")
icone(512, maskable=True).save(DESTINO / "icon-maskable-512.png")
icone(180, cantos=False).save(DESTINO / "apple-touch-icon.png")
icone(32).save(DESTINO / "favicon-32.png")
print("OK:", ", ".join(p.name for p in sorted(DESTINO.glob("*.png"))))
