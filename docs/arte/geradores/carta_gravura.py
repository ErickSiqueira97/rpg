"""Cartas gravadas no espírito da Carta Marina (xilogravura colorida à mão, séc. XVI) — desenho original.

Técnica de gravura em vez de ícones chapados:
- costa recortada (deslocamento fractal) com as linhas d'água concêntricas;
- morros em perspectiva com hachura na encosta da sombra, cordilheiras de trás para a frente;
- árvores com sombra hachurada; rios em traço duplo; rosa dos ventos em meias-pontas claras/escuras;
- cartela com volutas e escala de léguas (os textos vêm do mapa, na fonte da página);
- grão de papel (ladrilho PNG embutido), manchas e vinheta.

static/art/mapa.svg        carta do mundo (1000 × 700); lugares nas posições de data/mapas/saga-1.json
static/art/mapa-local.svg  fundo dos mapas de missão
"""
import base64
import math
import random
import struct
import zlib
from pathlib import Path

T = "#2e2014"
PAPEL = "#efe2c0"
TERRA = "#ecdcb4"
MAR = "#c3cbbd"          # mar chapado (a textura vem das ondinhas e do grão)
ONDA = "#3f5b60"
VERMELHO = "#b3302a"
OCRE = "#c79a45"
OCRE_CLARO = "#e2c98f"
VERDE = "#7b9455"
VERDE_ESC = "#56693a"
CREME = "#f3e7c9"
MADEIRA = "#7a5534"


# ------------------------------------------------------------------ utilidades
def png_grao(semente=5, lado=128):
    """Ladrilho de grão de papel: alfa em 4 níveis (comprime bem), tinta sépia."""
    r = random.Random(semente)
    linhas = []
    for y in range(lado):
        linha = bytearray([0])
        for x in range(lado):
            v = r.random()
            a = 0 if v < 0.62 else 14 if v < 0.86 else 30 if v < 0.97 else 60
            linha += bytes((92, 66, 38, a))
        linhas.append(bytes(linha))
    # fibras: riscos curtos mais escuros
    dados = [bytearray(l) for l in linhas]
    for _ in range(26):
        x, y, ang, comp = r.randrange(lado), r.randrange(lado), r.uniform(0, math.pi), r.randint(5, 14)
        for t in range(comp):
            px, py = int(x + t * math.cos(ang)) % lado, int(y + t * math.sin(ang)) % lado
            dados[py][1 + px * 4 + 3] = 46
    cru = b"".join(bytes(l) for l in dados)

    def bloco(tipo, conteudo):
        return struct.pack(">I", len(conteudo)) + tipo + conteudo + struct.pack(">I", zlib.crc32(tipo + conteudo) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 6, 0, 0, 0)) + bloco(b"IDAT", zlib.compress(cru, 9)) + bloco(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode()


def cubica(p0, p1, p2, p3, n):
    out = []
    for i in range(n):
        t = i / n
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t * t
        d = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def amostrar(pontos_ctrl, passo=3.0):
    """pontos_ctrl: [p0, c1, c2, p1, c1, c2, p2, ...] → polilinha densa."""
    out = []
    for i in range(0, len(pontos_ctrl) - 1, 3):
        p0, p1, p2, p3 = pontos_ctrl[i:i + 4]
        comp = math.dist(p0, p1) + math.dist(p1, p2) + math.dist(p2, p3)
        out += cubica(p0, p1, p2, p3, max(4, int(comp / passo)))
    out.append(pontos_ctrl[-1])
    return out


def ruido1d(r, n_oitavas):
    fases = [(r.uniform(0, 6.28), r.uniform(0, 6.28)) for _ in range(n_oitavas)]
    return fases


def recortar(pontos, r, amplitude=6.0, ancoras=(), fechado=False):
    """Desloca cada ponto na normal por uma soma de senoides (recorte de costa)."""
    fases = [(r.uniform(0, 6.28), r.uniform(0.7, 1.3)) for _ in range(4)]
    escalas = [(1 / 55, 1.0), (1 / 19, 0.55), (1 / 7.5, 0.28), (1 / 3.2, 0.12)]
    s = 0.0
    out = []
    n = len(pontos)
    for i, p in enumerate(pontos):
        a = pontos[(i - 1) % n] if fechado or i > 0 else p
        b = pontos[(i + 1) % n] if fechado or i < n - 1 else p
        if i > 0:
            s += math.dist(pontos[i - 1], p)
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        d = sum(amp * k * math.sin(s * f * k2 + fa) for (f, amp), (fa, k2), k in zip(escalas, fases, (1, 1, 1, 1)))
        m = 1.0
        for ax, ay, raio in ancoras:
            m = min(m, max(0.0, (math.dist(p, (ax, ay)) - raio * 0.4) / raio))
        out.append((p[0] + nx * d * amplitude * m, p[1] + ny * d * amplitude * m))
    return out


def d_poli(pontos, fechado=False):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pontos)
    return d + (" Z" if fechado else "")


def blob(r, cx, cy, rx, ry, n=22, var=0.18):
    return [(cx + rx * (1 + r.uniform(-var, var)) * math.cos(2 * math.pi * i / n),
             cy + ry * (1 + r.uniform(-var, var)) * math.sin(2 * math.pi * i / n)) for i in range(n)]


# ------------------------------------------------------------------ a carta
class Carta:
    def __init__(self, semente, w=1000, h=700):
        self.o = []
        self.r = random.Random(semente)
        self.w, self.h = w, h
        self.defs = []

    def p(self, d, w=1.0, op=1.0, fill="none", stroke=T, extra=""):
        self.o.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-opacity="{op}" stroke-linecap="round" stroke-linejoin="round"{extra}/>')

    def raw(self, s):
        self.o.append(s)

    # papel ---------------------------------------------------------------
    def papel_defs(self):
        self.defs.append(
            '<radialGradient id="vinheta" cx="0.5" cy="0.5" r="0.75"><stop offset="0.55" stop-color="#6b4a22" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#6b4a22" stop-opacity="0.34"/></radialGradient>'
            '<radialGradient id="mancha"><stop offset="0" stop-color="#9a6a2c" stop-opacity="0.05"/><stop offset="0.7" stop-color="#9a6a2c" stop-opacity="0.025"/>'
            '<stop offset="0.86" stop-color="#7a4f1e" stop-opacity="0.05"/><stop offset="1" stop-color="#9a6a2c" stop-opacity="0"/></radialGradient>'
            f'<pattern id="grao" width="128" height="128" patternUnits="userSpaceOnUse"><image href="{png_grao()}" width="128" height="128"/></pattern>')

    def papel_por_cima(self, manchas):
        for x, y, rr in manchas:
            self.raw(f'<ellipse cx="{x}" cy="{y}" rx="{rr}" ry="{rr * 0.8:.0f}" fill="url(#mancha)"/>')
        self.raw(f'<rect width="{self.w}" height="{self.h}" fill="url(#grao)"/>')
        self.raw(f'<rect width="{self.w}" height="{self.h}" fill="url(#vinheta)"/>')

    # mar -----------------------------------------------------------------
    def ondas(self, clip, y0, y1, x0=0, x1=1000, passo_y=9, passo_x=12):
        linhas = []
        y, fila = y0, 0
        while y < y1:
            off = (fila % 2) * passo_x / 2
            x = x0 - passo_x + off
            seg = []
            while x < x1 + passo_x:
                if self.r.random() < 0.9:
                    a = self.r.uniform(1.8, 2.9)
                    seg.append(f"M{x:.1f} {y + self.r.uniform(-0.5, 0.5):.1f} q{passo_x / 4:.1f} {-a:.1f} {passo_x / 2:.1f} 0")
                x += passo_x
            linhas.append(" ".join(seg))
            y += passo_y
            fila += 1
        self.raw(f'<g clip-path="url(#{clip})"><path d="{" ".join(linhas)}" fill="none" stroke="{ONDA}" stroke-width="0.7" stroke-opacity="0.5"/></g>')

    def linhas_dagua(self, clip, d, n=6, passo=7.5):
        """As linhas concêntricas em volta da costa: traço escuro e mar por cima, do mais largo ao mais estreito."""
        self.defs.append(f'<path id="costa-{clip}" d="{d}"/>')
        g = [f'<g clip-path="url(#{clip})" fill="none" stroke-linejoin="round" stroke-linecap="round">']
        for k in range(n, 0, -1):
            largura = 2 * k * passo
            op = 0.75 - (k - 1) * 0.1
            g.append(f'<use href="#costa-{clip}" stroke="{ONDA}" stroke-opacity="{op:.2f}" stroke-width="{largura + 1.1:.1f}"/>')
            g.append(f'<use href="#costa-{clip}" stroke="{MAR}" stroke-width="{largura - 0.1:.1f}"/>')
        g.append("</g>")
        self.raw("".join(g))

    def sorvedouro(self, cx, cy, raio=46):
        for braco in range(3):
            pts = []
            for i in range(120):
                t = i / 119
                a = braco * 2 * math.pi / 3 + t * 3.4 * math.pi
                rr = raio * (1 - t) + 3
                pts.append((cx + rr * math.cos(a) * 1.35, cy + rr * math.sin(a)))
            self.p(d_poli(pts), 1.3 - 0.2 * braco, 0.85, stroke=ONDA)
        self.raw(f'<ellipse cx="{cx}" cy="{cy}" rx="5" ry="3.5" fill="{T}"/>')

    def rosa(self, cx, cy, r=60, rumos=True):
        if rumos:
            for i in range(32):
                a = math.radians(i * 11.25)
                self.raw(f'<line x1="{cx}" y1="{cy}" x2="{cx + 1400 * math.cos(a):.0f}" y2="{cy + 1400 * math.sin(a):.0f}" stroke="{T}" '
                         f'stroke-width="{0.55 if i % 4 == 0 else 0.3}" stroke-opacity="{0.4 if i % 4 == 0 else 0.25}"/>')
        # anel de graus
        self.raw(f'<circle cx="{cx}" cy="{cy}" r="{r * 0.78:.1f}" fill="{CREME}" fill-opacity="0.85" stroke="{T}" stroke-width="0.9"/>'
                 f'<circle cx="{cx}" cy="{cy}" r="{r * 0.68:.1f}" fill="none" stroke="{T}" stroke-width="0.6"/>')
        ticks = " ".join(f"M{cx + r * 0.68 * math.cos(math.radians(i * 5)):.1f} {cy + r * 0.68 * math.sin(math.radians(i * 5)):.1f} "
                         f"L{cx + r * (0.78 if i % 6 == 0 else 0.73) * math.cos(math.radians(i * 5)):.1f} {cy + r * (0.78 if i % 6 == 0 else 0.73) * math.sin(math.radians(i * 5)):.1f}"
                         for i in range(72))
        self.p(ticks, 0.5, 0.9)
        # pontas em duas metades (clara / escura), maiores por cima
        for nivel in (2, 1, 0):
            for i in range(16):
                if (nivel == 0 and i % 4) or (nivel == 1 and i % 4 != 2) or (nivel == 2 and i % 2 == 0):
                    continue
                comp = r if nivel == 0 else r * 0.74 if nivel == 1 else r * 0.5
                base = r * 0.13 if nivel == 0 else r * 0.1
                a = math.radians(i * 22.5 - 90)
                ponta = (cx + comp * math.cos(a), cy + comp * math.sin(a))
                esq = (cx + base * math.cos(a - math.pi / 2), cy + base * math.sin(a - math.pi / 2))
                dir_ = (cx + base * math.cos(a + math.pi / 2), cy + base * math.sin(a + math.pi / 2))
                clara, escura = {0: (CREME, VERMELHO), 1: (CREME, OCRE), 2: (CREME, "#6b5a3e")}[nivel]
                self.p(f"M{cx} {cy} L{ponta[0]:.1f} {ponta[1]:.1f} L{esq[0]:.1f} {esq[1]:.1f} Z", 0.8, 1, clara)
                self.p(f"M{cx} {cy} L{ponta[0]:.1f} {ponta[1]:.1f} L{dir_[0]:.1f} {dir_[1]:.1f} Z", 0.8, 1, escura)
        self.raw(f'<circle cx="{cx}" cy="{cy}" r="{r * 0.09:.1f}" fill="{CREME}" stroke="{T}" stroke-width="0.9"/>')
        # flor-de-lis no norte
        y = cy - r - 4
        self.p(f"M{cx} {y - 16} C{cx + 4} {y - 10} {cx + 4} {y - 4} {cx} {y} C{cx - 4} {y - 4} {cx - 4} {y - 10} {cx} {y - 16} Z", 0.9, 1, VERMELHO)
        self.p(f"M{cx - 2} {y - 4} C{cx - 8} {y - 4} {cx - 12} {y - 10} {cx - 9} {y - 14} C{cx - 8} {y - 9} {cx - 5} {y - 7} {cx - 1} {y - 7}", 0.9, 1, VERMELHO)
        self.p(f"M{cx + 2} {y - 4} C{cx + 8} {y - 4} {cx + 12} {y - 10} {cx + 9} {y - 14} C{cx + 8} {y - 9} {cx + 5} {y - 7} {cx + 1} {y - 7}", 0.9, 1, VERMELHO)
        self.p(f"M{cx - 6} {y} L{cx + 6} {y}", 1.4)

    def navio(self, x, y, s=1.0, vira=1):
        k = lambda dx, dy: f"{x + dx * s * vira:.1f} {y + dy * s:.1f}"
        self.p(f"M{k(-38, -8)} L{k(-30, -2)} C{k(-26, 12)} {k(26, 12)} {k(34, -2)} L{k(42, -12)} L{k(30, -8)} L{k(-30, -6)} Z", 1.1, 1, MADEIRA)
        self.p(" ".join(f"M{k(-28 + i * 7, 0)} l{2 * s * vira:.1f} {7 * s:.1f}" for i in range(9)), 0.5, 0.8)  # hachura do casco
        self.p(f"M{k(-29, -1)} L{k(33, -1)} M{k(-27, 4)} L{k(30, 4)}", 0.6, 0.8)
        for mx, alto in ((-14, 46), (6, 58), (24, 36)):
            self.p(f"M{k(mx, -6)} L{k(mx, -alto - 4)}", 1.1)
        for mx, alto, larg in ((-14, 44, 13), (6, 56, 16), (24, 34, 9)):
            topo, base = -alto + 6, -alto + 28
            self.p(f"M{k(mx - larg, topo)} Q{k(mx + larg * 0.3, topo - 3)} {k(mx + larg, topo)} Q{k(mx + larg + 5, (topo + base) / 2)} {k(mx + larg, base)} "
                   f"Q{k(mx, base + 5)} {k(mx - larg, base)} Q{k(mx - larg + 4, (topo + base) / 2)} {k(mx - larg, topo)} Z", 0.9, 1, CREME)
            self.p(" ".join(f"M{k(mx + larg * 0.35 + i * 2.5, topo + 3)} L{k(mx + larg * 0.35 + i * 2.5, base - 1)}" for i in range(3)), 0.45, 0.7)
        self.p(f"M{k(6, -44)} L{k(6, -34)} M{k(1, -39)} L{k(11, -39)}", 1.2, 1, stroke=VERMELHO)
        self.p(f"M{k(6, -62)} L{k(20, -59)} L{k(6, -55)}", 0.8, 1, VERMELHO)
        self.p(f"M{k(-38, -8)} L{k(-58, -20)} M{k(-14, -50)} L{k(-52, -18)} M{k(6, -62)} L{k(-30, -10)}", 0.5, 0.7)  # cordame
        # esteira
        self.p(f"M{k(-40, 8)} q{6 * s * vira:.1f} {-3 * s:.1f} {12 * s * vira:.1f} 0 M{k(-52, 12)} q{6 * s * vira:.1f} {-3 * s:.1f} {12 * s * vira:.1f} 0", 0.7, 0.8, stroke=ONDA)

    def serpente(self, pontos, w=15):
        d = f"M{pontos[0][0]} {pontos[0][1]} " + " ".join(
            f"C{a[0]} {a[1]} {b[0]} {b[1]} {c[0]} {c[1]}" for a, b, c in zip(pontos[1::3], pontos[2::3], pontos[3::3]))
        self.raw(f'<path d="{d}" fill="none" stroke="{T}" stroke-width="{w + 3}" stroke-linecap="round"/>')
        self.raw(f'<path d="{d}" fill="none" stroke="{VERMELHO}" stroke-width="{w}" stroke-linecap="round"/>')
        self.raw(f'<path d="{d}" fill="none" stroke="#7d1d18" stroke-width="{w * 0.35:.1f}" stroke-opacity="0.6" transform="translate(1.5 2.5)"/>')
        self.raw(f'<path d="{d}" fill="none" stroke="{CREME}" stroke-width="{w * 0.3:.1f}" stroke-dasharray="2.6 2.2" transform="translate(-1.5 -2)"/>')
        self.raw(f'<path d="{d}" fill="none" stroke="{T}" stroke-width="0.7" stroke-dasharray="0.8 4.5" stroke-linecap="round" transform="translate(2 3)"/>')

    # terra ---------------------------------------------------------------
    def morro(self, x, y, s=1.0, cor=OCRE_CLARO):
        r = self.r
        w = 20 * s * r.uniform(0.85, 1.15)
        h = 24 * s * r.uniform(0.8, 1.2)
        px = x + r.uniform(-0.18, 0.18) * w
        d = (f"M{x - w:.1f} {y:.1f} C{x - w * 0.62:.1f} {y - h * 0.3:.1f} {px - w * 0.42:.1f} {y - h:.1f} {px:.1f} {y - h:.1f} "
             f"C{px + w * 0.32:.1f} {y - h:.1f} {x + w * 0.58:.1f} {y - h * 0.36:.1f} {x + w:.1f} {y:.1f}")
        self.p(d + " Z", 0, 1, cor, stroke="none")
        # hachura na encosta da sombra (direita): traços que descem paralelos ao declive
        hach = []
        for i in range(1, 9):
            t = i / 9
            tx = px + (x + w - px) * t
            ty = (y - h) + h * (t ** 1.6) + 1.2
            comp = h * (0.25 + 0.55 * (1 - t))
            hach.append(f"M{tx:.1f} {ty:.1f} l{-comp * 0.18:.1f} {comp:.1f}")
        self.p(" ".join(hach), 0.55 * min(1.2, s), 0.85)
        # luz à esquerda: dois traços curtos só junto à crista
        self.p(f"M{px - w * 0.22:.1f} {y - h * 0.86:.1f} l{-w * 0.12:.1f} {h * 0.22:.1f}", 0.45, 0.6)
        self.p(d, 1.0 * min(1.25, s + 0.15), 1)
        self.p(f"M{x - w * 0.2:.1f} {y + 1.5:.1f} L{x + w * 1.25:.1f} {y + 1.5:.1f} M{x + w * 0.4:.1f} {y + 4:.1f} L{x + w * 1.1:.1f} {y + 4:.1f}", 0.5, 0.55)

    def cordilheira(self, cx, cy, larg, alt, n, s=1.0, cor=OCRE_CLARO):
        pts = [(cx + self.r.uniform(-larg, larg), cy + self.r.uniform(-alt, alt)) for _ in range(n)]
        for x, y in sorted(pts, key=lambda q: q[1]):
            self.morro(x, y, s * self.r.uniform(0.75, 1.1), cor)

    def arvore(self, x, y, s=1.0):
        r = self.r
        rr = 5.2 * s
        cy = y - 6 * s - rr
        pts = []
        for i in range(14):
            a = 2 * math.pi * i / 14
            k = 1 + (0.16 if i % 2 else -0.04) + r.uniform(-0.05, 0.05)
            pts.append((x + rr * k * math.cos(a) * 0.9, cy + rr * k * math.sin(a)))
        self.p(f"M{x:.1f} {y:.1f} L{x:.1f} {y - 6 * s:.1f}", 0.9)
        self.p(f"M{x + 1:.1f} {y + 0.8:.1f} l{6 * s:.1f} 0", 0.5, 0.55)
        self.p(d_poli(pts, True), 0.8, 1, VERDE)
        self.p(" ".join(f"M{x + rr * 0.15 + i * 1.6 * s:.1f} {cy - rr * 0.35 + i * 0.6:.1f} l{-0.6 * s:.1f} {rr * 1.05:.1f}" for i in range(3)), 0.5, 0.75, stroke=VERDE_ESC)

    def floresta(self, cx, cy, rx, ry, n, s=1.0):
        pts = []
        tentativas = 0
        while len(pts) < n and tentativas < n * 30:
            tentativas += 1
            a, d = self.r.uniform(0, 2 * math.pi), math.sqrt(self.r.random())
            p = (cx + rx * d * math.cos(a), cy + ry * d * math.sin(a))
            if all(math.dist(p, q) > 8.5 * s for q in pts):
                pts.append(p)
        for x, y in sorted(pts, key=lambda q: q[1]):
            self.arvore(x, y, s * self.r.uniform(0.85, 1.1))

    def rio(self, d, largura=3.2):
        self.raw(f'<path d="{d}" fill="none" stroke="{T}" stroke-width="{largura + 1.6}" stroke-linecap="round" stroke-opacity="0.85"/>'
                 f'<path d="{d}" fill="none" stroke="{MAR}" stroke-width="{largura}" stroke-linecap="round"/>')

    def casa(self, x, y, w=12, h=9, torre=False):
        if torre:
            self.p(f"M{x} {y} L{x} {y - h - 12} L{x + w} {y - h - 12} L{x + w} {y} Z", 0.9, 1, CREME)
            self.p(f"M{x + w * 0.62} {y - h - 11} L{x + w * 0.62} {y - 1}", 0.4, 0.7)
            self.p(f"M{x - 1} {y - h - 12} L{x + w / 2} {y - h - 25} L{x + w + 1} {y - h - 12} Z", 0.9, 1, VERMELHO)
            self.p(f"M{x + w / 2} {y - h - 25} L{x + w + 1} {y - h - 12}", 0.5, 0.6)
            self.p(f"M{x + w / 2 - 1.2} {y - h - 6} h2.4 v3.5 h-2.4 Z", 0.5, 1, T)
            return
        self.p(f"M{x} {y} L{x} {y - h} L{x + w} {y - h} L{x + w} {y} Z", 0.9, 1, CREME)
        self.p(" ".join(f"M{x + w * 0.7 + i * 1.6:.1f} {y - h + 1} L{x + w * 0.7 + i * 1.6:.1f} {y - 0.5}" for i in range(2)), 0.4, 0.7)
        self.p(f"M{x - 2} {y - h} L{x + w / 2} {y - h - 8} L{x + w + 2} {y - h} Z", 0.9, 1, VERMELHO)
        self.p(f"M{x + w * 0.38} {y} L{x + w * 0.38} {y - 4} L{x + w * 0.58} {y - 4} L{x + w * 0.58} {y}", 0.6)

    def aldeia(self, x, y):
        self.casa(x, y, 9, 7)
        self.casa(x + 11, y + 3, 9, 7)
        self.casa(x + 4, y - 7, 6, 6, torre=True)

    # moldura, cartela e escala -------------------------------------------
    def moldura(self):
        w, h = self.w, self.h
        self.raw(f'<path d="M0 0 H{w} V{h} H0 Z M16 16 V{h - 16} H{w - 16} V16 Z" fill="{PAPEL}" fill-rule="evenodd"/>')
        self.raw(f'<rect x="4" y="4" width="{w - 8}" height="{h - 8}" fill="none" stroke="{T}" stroke-width="2.4"/>')
        self.raw(f'<rect x="7" y="7" width="{w - 14}" height="{h - 14}" fill="none" stroke="{T}" stroke-width="0.7"/>')
        self.raw(f'<rect x="16" y="16" width="{w - 32}" height="{h - 32}" fill="none" stroke="{T}" stroke-width="1.3"/>')
        self.raw(f'<rect x="19" y="19" width="{w - 38}" height="{h - 38}" fill="none" stroke="{T}" stroke-width="0.5"/>')
        blocos = []
        for i, x in enumerate(range(16, w - 16, 24)):
            if i % 2 == 0:
                blocos.append(f"M{x} 8 h{min(24, w - 16 - x)} v7 h-{min(24, w - 16 - x)} Z M{x} {h - 15} h{min(24, w - 16 - x)} v7 h-{min(24, w - 16 - x)} Z")
        for i, y in enumerate(range(16, h - 16, 24)):
            if i % 2 == 0:
                blocos.append(f"M8 {y} v{min(24, h - 16 - y)} h7 v-{min(24, h - 16 - y)} Z M{w - 15} {y} v{min(24, h - 16 - y)} h7 v-{min(24, h - 16 - y)} Z")
        self.raw(f'<path d="{" ".join(blocos)}" fill="{T}" fill-opacity="0.88"/>')
        for cx, cy in ((11.5, 11.5), (w - 11.5, 11.5), (11.5, h - 11.5), (w - 11.5, h - 11.5)):
            self.raw(f'<rect x="{cx - 4.5}" y="{cy - 4.5}" width="9" height="9" fill="{VERMELHO}" stroke="{T}" stroke-width="0.8"/>')

    def voluta(self, x, y, s, vira):
        pts = []
        for i in range(60):
            t = i / 59
            a = t * 2.6 * math.pi
            rr = s * (1 - t * 0.85)
            pts.append((x + vira * rr * math.cos(a), y + rr * math.sin(a)))
        self.p(d_poli(pts), 1.0)

    def cartela(self, x, y, w, h):
        """Cartela de título com volutas; o texto vem dos letreiros do mapa."""
        self.raw(f'<rect x="{x + 3}" y="{y + 4}" width="{w}" height="{h}" fill="{T}" fill-opacity="0.18"/>')
        # orelhas enroladas
        for lado, vira in ((x, -1), (x + w, 1)):
            self.p(f"M{lado} {y + 6} C{lado + vira * 16} {y - 2} {lado + vira * 24} {y + h * 0.3} {lado + vira * 14} {y + h * 0.5} "
                   f"C{lado + vira * 24} {y + h * 0.7} {lado + vira * 16} {y + h + 2} {lado} {y + h - 6} Z", 1.1, 1, OCRE_CLARO)
            self.voluta(lado + vira * 13, y + h * 0.28, 6, vira)
            self.voluta(lado + vira * 13, y + h * 0.72, 6, vira)
        self.raw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{CREME}" stroke="{T}" stroke-width="1.5"/>'
                 f'<rect x="{x + 4}" y="{y + 4}" width="{w - 8}" height="{h - 8}" fill="none" stroke="{T}" stroke-width="0.6"/>')
        for cx in (x + 4, x + w - 4):
            for cy in (y + 4, y + h - 4):
                self.raw(f'<circle cx="{cx}" cy="{cy}" r="2.2" fill="{VERMELHO}" stroke="{T}" stroke-width="0.5"/>')
        # florão em cima
        mx = x + w / 2
        self.p(f"M{mx - 18} {y} C{mx - 12} {y - 10} {mx - 4} {y - 12} {mx} {y - 4} C{mx + 4} {y - 12} {mx + 12} {y - 10} {mx + 18} {y}", 1, 1, OCRE_CLARO)
        self.raw(f'<circle cx="{mx}" cy="{y - 6}" r="2.6" fill="{VERMELHO}" stroke="{T}" stroke-width="0.6"/>')

    def escala(self, x, y, segmentos=4, passo=28):
        self.raw(f'<rect x="{x - 8}" y="{y - 20}" width="{segmentos * passo + 16}" height="34" fill="{CREME}" fill-opacity="0.8" stroke="{T}" stroke-width="0.7"/>')
        for i in range(segmentos):
            self.raw(f'<rect x="{x + i * passo}" y="{y}" width="{passo}" height="5" fill="{T if i % 2 == 0 else CREME}" stroke="{T}" stroke-width="0.8"/>')
        self.p(" ".join(f"M{x + i * passo} {y} l0 -4" for i in range(segmentos + 1)), 0.8)
        # compasso de pontas (divisor) por cima
        self.p(f"M{x + passo * segmentos / 2:.0f} {y - 17} L{x + passo:.0f} {y - 5} M{x + passo * segmentos / 2:.0f} {y - 17} L{x + passo * 3:.0f} {y - 5}", 0.9)
        self.raw(f'<circle cx="{x + passo * segmentos / 2:.0f}" cy="{y - 17}" r="1.8" fill="{OCRE}" stroke="{T}" stroke-width="0.6"/>')

    # rasgos dos outros mundos ------------------------------------------------
    def rasgo(self, cx, cy, rx, ry, semente, dentro):
        rr = random.Random(semente)
        pts = []
        n = 46
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + rr.uniform(-0.12, 0.1) + (rr.uniform(0.08, 0.22) if i % 5 == 0 else 0) * (1 if i % 2 else -1)
            pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
        d = d_poli(pts, True)
        self.raw(f'<clipPath id="r{semente}"><path d="{d}"/></clipPath>')
        self.raw(f'<path d="{d}" fill="none" stroke="#7a4a1c" stroke-width="12" stroke-opacity="0.18" stroke-linejoin="round"/>')
        self.raw(f'<path d="{d}" fill="none" stroke="#5a3414" stroke-width="5" stroke-opacity="0.45" stroke-linejoin="round"/>')
        self.raw(f'<g clip-path="url(#r{semente})">{dentro}</g>')
        self.raw(f'<path d="{d}" fill="none" stroke="#2a180a" stroke-width="2.2" stroke-opacity="0.55" stroke-linejoin="round" transform="translate(2 2)" clip-path="url(#r{semente})"/>')
        self.p(d, 1.4)
        self.raw(f'<path d="{d}" fill="none" stroke="#fff6e0" stroke-width="1.4" stroke-opacity="0.75" transform="translate(-1.6 -1.6)"/>')


def engrenagem(cx, cy, r, dentes, cor, w=1.4):
    pts = []
    for i in range(dentes * 4):
        a = 2 * math.pi * i / (dentes * 4)
        rr = r if (i % 4) in (1, 2) else r * 0.82
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return (f'<path d="{d_poli(pts, True)}" fill="none" stroke="{cor}" stroke-width="{w}" stroke-linejoin="round"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.42:.1f}" fill="none" stroke="{cor}" stroke-width="{w * 0.8:.1f}"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r * 0.12:.1f}" fill="{cor}"/>')


# ------------------------------------------------------------------ carta do mundo
COSTA_CTRL = [(0, 330), (60, 318), (120, 300), (170, 300), (205, 300), (220, 270), (240, 262), (262, 254), (280, 270), (278, 292),
              (276, 316), (300, 330), (336, 336), (380, 344), (410, 352), (432, 372), (452, 392), (470, 404), (500, 404),
              (530, 404), (548, 380), (590, 376), (640, 372), (670, 404), (700, 430), (730, 456), (770, 470), (820, 472),
              (880, 474), (930, 450), (1000, 446)]


def carta_mundo():
    c = Carta(1539)
    c.papel_defs()
    costa = recortar(amostrar([(-20, 334)] + [(-10, 332), (-4, 331)] + COSTA_CTRL[0:1] + COSTA_CTRL[1:] + [(1010, 444), (1016, 443), (1022, 442)], 2.5),
                     c.r, 6.5, ancoras=((253, 280, 40), (520, 400, 46), (560, 384, 40)))
    d_costa = d_poli(costa)
    terra = d_costa + " L1030 720 L-30 720 Z"
    ilhas = [blob(random.Random(s), x, y, rx, ry, 26, 0.2) for s, x, y, rx, ry in [(1, 556, 150, 26, 12), (2, 596, 168, 9, 6), (3, 330, 238, 12, 7), (4, 972, 255, 22, 14)]]
    ilhas = [recortar(i, random.Random(9), 2.2, fechado=True) for i in ilhas]
    d_ilhas = " ".join(d_poli(i, True) for i in ilhas)
    c.defs.append(f'<clipPath id="mar"><path clip-rule="evenodd" d="M-40 -40 L1040 -40 L1040 740 L-40 740 Z {terra} {d_ilhas}"/></clipPath>'
                  f'<clipPath id="terra"><path d="{terra} {d_ilhas}"/></clipPath>'
                  f'<clipPath id="quadro"><rect x="16" y="16" width="968" height="668"/></clipPath>')

    c.raw(f'<rect width="1000" height="700" fill="{PAPEL}"/>')
    c.raw('<g clip-path="url(#quadro)">')
    c.raw(f'<rect width="1000" height="700" fill="{MAR}" clip-path="url(#mar)"/>')
    c.ondas("mar", 20, 480)
    c.rosa(735, 170, 58)
    c.rosa(118, 420, 0, rumos=False) if False else None
    # rumos de uma segunda rosa (sem desenho), como nos portulanos
    for i in range(16):
        a = math.radians(i * 22.5)
        c.raw(f'<line x1="300" y1="80" x2="{300 + 1400 * math.cos(a):.0f}" y2="{80 + 1400 * math.sin(a):.0f}" stroke="{T}" stroke-width="0.3" stroke-opacity="0.2" clip-path="url(#mar)"/>')
    c.linhas_dagua("mar", d_costa + " " + d_ilhas, 5, 6.5)
    # terra
    c.raw(f'<path d="{terra}" fill="{TERRA}"/>')
    c.raw(f'<path d="{d_ilhas}" fill="{TERRA}"/>')
    c.raw(f'<g clip-path="url(#terra)" fill="none"><path d="{d_costa} {d_ilhas}" stroke="{OCRE}" stroke-width="16" stroke-opacity="0.32"/>'
          f'<path d="{d_costa} {d_ilhas}" stroke="{OCRE}" stroke-width="6" stroke-opacity="0.3"/></g>')
    # regiões em aguada, como a cor posta à mão
    for x, y, rx, ry, cor, s in [(120, 480, 100, 60, VERDE, 1), (300, 610, 120, 60, OCRE, 2), (610, 610, 130, 60, VERDE, 3), (930, 590, 90, 70, OCRE, 4),
                                (540, 500, 70, 34, VERDE, 5), (210, 380, 70, 34, OCRE, 6), (900, 500, 70, 30, VERDE, 7)]:
        pts = blob(random.Random(s), x, y, rx, ry, 24, 0.22)
        c.raw(f'<path d="{d_poli(pts, True)}" fill="{cor}" fill-opacity="0.2" clip-path="url(#terra)"/>')
        c.raw(f'<path d="{d_poli(pts, True)}" fill="none" stroke="{cor}" stroke-width="1.2" stroke-opacity="0.35" stroke-dasharray="2 3" clip-path="url(#terra)"/>')
    c.p(d_costa, 1.6)
    c.p(d_ilhas, 1.3)
    # sorvedouro (caríbdis) junto ao cais dobrado
    c.sorvedouro(615, 280, 40)
    # navios, serpente e peixe-monstro
    c.navio(430, 232, 0.9)
    c.navio(905, 350, 0.85, -1)
    c.serpente([(700, 425), (720, 400), (770, 432), (790, 404), (805, 382), (760, 364), (780, 344), (800, 326), (850, 352), (860, 332),
                (872, 308), (840, 302), (855, 282), (866, 268), (900, 292), (888, 314)])
    c.p("M884 320 C872 308 876 290 892 286 C908 282 918 294 913 308 C906 304 898 304 892 310 Z", 1.2, 1, VERMELHO)
    c.p("M887 298 l-5 -11 l9 7 M900 291 l2 -12 l6 10", 1, 1, OCRE)
    c.raw(f'<circle cx="899" cy="297" r="2.4" fill="{CREME}" stroke="{T}" stroke-width="0.8"/><circle cx="899.6" cy="297" r="0.9" fill="{T}"/>')
    c.p("M884 320 L873 331 L888 324 L879 337", 1, 1, CREME)
    # peixe-monstro com escamas
    fx, fy = 318, 112
    c.p(f"M{fx} {fy} C{fx + 12} {fy - 20} {fx + 44} {fy - 24} {fx + 62} {fy - 10} C{fx + 72} {fy - 2} {fx + 70} {fy + 10} {fx + 58} {fy + 14} "
        f"C{fx + 40} {fy + 22} {fx + 12} {fy + 18} {fx} {fy} Z M{fx} {fy} L{fx - 18} {fy - 14} L{fx - 12} {fy} L{fx - 18} {fy + 14} Z", 1.1, 1, "#d9877d")
    c.p(" ".join(f"M{fx + 14 + i * 8} {fy - 8 + (i % 2) * 6} a4 4 0 0 0 0 8" for i in range(5)), 0.6, 0.8)
    c.p(f"M{fx + 24} {fy - 16} l6 -12 l7 10 l5 -8 l4 9", 0.9, 1, OCRE)
    c.raw(f'<circle cx="{fx + 56}" cy="{fy - 3}" r="3" fill="{CREME}" stroke="{T}" stroke-width="0.8"/><circle cx="{fx + 56.8}" cy="{fy - 3}" r="1.2" fill="{T}"/>')
    c.p(f"M{fx + 62} {fy + 6} l6 2 l-5 3 l6 2", 0.8)
    c.raw(f'<path d="M{fx + 58} {fy - 16} C{fx + 60} {fy - 34} {fx + 74} {fy - 42} {fx + 84} {fy - 34} M{fx + 60} {fy - 18} C{fx + 68} {fy - 32} {fx + 82} {fy - 30} {fx + 88} {fy - 22}" fill="none" stroke="{ONDA}" stroke-width="1.1"/>')

    # florestas, morros e rio (de trás para a frente)
    c.rio("M300 700 C326 650 356 604 378 562 C396 528 420 500 438 474 C450 456 458 436 468 414", 3)
    c.rio("M380 562 C350 548 316 548 286 530 C262 516 246 500 228 498", 2)
    c.cordilheira(110, 448, 55, 26, 8, 1.0)
    c.cordilheira(80, 528, 40, 18, 4, 1.15)
    c.cordilheira(560, 648, 70, 18, 7, 1.0)
    c.cordilheira(940, 600, 40, 40, 6, 1.0)
    c.cordilheira(300, 628, 40, 14, 4, 0.9)
    c.morro(522, 522, 0.8)
    c.morro(218, 472, 0.85)
    c.floresta(150, 540, 55, 26, 22)
    c.floresta(620, 590, 60, 24, 24)
    c.floresta(928, 520, 40, 20, 12)
    c.floresta(330, 515, 30, 16, 9)
    c.floresta(240, 650, 34, 16, 10)
    c.floresta(560, 470, 16, 10, 4)
    for x, y in [(160, 604), (690, 624), (942, 474), (88, 386), (590, 470)]:
        c.aldeia(x, y)
    # estradas pontilhadas
    c.raw(f'<path d="M470 470 C450 500 420 520 405 540 M500 470 C560 490 620 510 680 520 M430 450 C380 420 320 360 268 296 M405 556 C300 590 220 600 175 604" '
          f'fill="none" stroke="{T}" stroke-width="1.1" stroke-dasharray="0.1 4.2" stroke-linecap="round"/>')
    # farol num promontório
    c.p("M241 285 L246 236 L260 236 L265 285 Z", 1.1, 1, CREME)
    c.p("M246 248 L260 248 L260.6 256 L245.4 256 Z M244.6 266 L261.4 266 L262.2 274 L243.8 274 Z", 0.6, 1, VERMELHO)
    c.p("M257 238 L259 283", 0.4, 0.7)
    c.p("M244 236 L262 236 L262 230 L244 230 Z", 0.9, 1, "#f6d57a")
    c.p("M243 230 L253 218 L263 230 Z", 1, 1, VERMELHO)
    for a in (-70, -50, -30, -10, 190, 210, 230, 250):
        rr = math.radians(a)
        c.raw(f'<line x1="{253 + 12 * math.cos(rr):.0f}" y1="{232 + 12 * math.sin(rr):.0f}" x2="{253 + 34 * math.cos(rr):.0f}" y2="{232 + 34 * math.sin(rr):.0f}" stroke="{OCRE}" stroke-width="1.3" stroke-linecap="round"/>')
    # Véspera: muralha, casario de telhados vermelhos, torres
    c.p("M408 470 C420 480 470 482 508 468 L512 446", 2.2, 1, stroke="#8b6a44")
    c.p("M408 470 C420 480 470 482 508 468", 0.6, 1)
    for (x, y, w, h) in [(428, 440, 12, 9), (444, 434, 11, 10), (460, 442, 13, 9), (476, 436, 12, 10), (436, 456, 12, 9),
                         (452, 460, 13, 9), (470, 456, 11, 9), (488, 452, 11, 9), (418, 460, 11, 8), (494, 438, 9, 8)]:
        c.casa(x, y, w, h)
    c.casa(456, 424, 10, 10, torre=True)
    c.casa(502, 446, 8, 8, torre=True)
    c.casa(414, 446, 8, 7, torre=True)
    # cais e cais dobrado
    c.p("M500 406 L540 390 L560 386", 3.4, 1, stroke=MADEIRA)
    c.p("M500 406 L540 390 L560 386", 0.6, 1)
    c.p("M560 386 C576 382 586 372 578 364 C570 358 556 364 552 374", 2.6, 1, stroke=MADEIRA)
    c.p(" ".join(f"M{506 + i * 8} {404 - i * 3.2:.0f} l0 6" for i in range(7)), 0.8)
    # mercado: tendas listradas
    for x, y in [(392, 548), (410, 556), (428, 546), (402, 532)]:
        c.p(f"M{x - 8} {y + 6} L{x} {y - 6} L{x + 8} {y + 6} Z", 0.9, 1, CREME)
        c.p(f"M{x - 4} {y + 6} L{x} {y - 6} M{x + 4} {y + 6} L{x} {y - 6}", 1.2, 1, stroke=VERMELHO)
        c.p(f"M{x} {y - 6} l0 -4 l4 1.5 l-4 1.5", 0.6, 1, VERMELHO)
    # salinas: tanques e montes de sal
    for row in range(4):
        for col in range(6):
            x, y = 660 + col * 26 + row * 6, 508 + row * 20
            c.p(f"M{x} {y} L{x + 22} {y} L{x + 26} {y + 16} L{x + 4} {y + 16} Z", 0.7, 1, "#e3ebe8")
            c.p(f"M{x + 4} {y + 5} L{x + 22} {y + 5} M{x + 6} {y + 10} L{x + 24} {y + 10}", 0.35, 0.45, stroke=ONDA)
            if (row + col) % 3 == 0:
                c.p(f"M{x + 8} {y + 13} L{x + 13} {y + 5} L{x + 18} {y + 13} Z", 0.6, 1, "#ffffff")
                c.p(f"M{x + 14} {y + 7} l2.5 5", 0.4, 0.7)
    # Poço do Avesso: boca escura em espiral, terra rachada em volta
    c.p(" ".join(f"M{820 + 34 * math.cos(a):.0f} {600 + 20 * math.sin(a):.0f} l{10 * math.cos(a):.1f} {6 * math.sin(a):.1f}" for a in [i * 0.7 for i in range(9)]), 0.8)
    c.raw(f'<ellipse cx="820" cy="600" rx="30" ry="18" fill="#2f241b" stroke="{T}" stroke-width="1.3"/>')
    esp = [(820 + (25 - i * 0.12) * math.cos(i * 0.17), 600 + (25 - i * 0.12) * math.sin(i * 0.17) * 0.6) for i in range(190)]
    c.p(d_poli(esp), 0.9, 1, stroke="#c9b48a")

    # rasgos dos outros mundos (o papel se abre)
    gear = (engrenagem(140, 120, 26, 12, "#d8b65e") + engrenagem(102, 146, 15, 8, "#b08c3c", 1.1) + engrenagem(176, 92, 13, 7, "#b08c3c", 1.1)
            + "".join(f'<line x1="40" y1="{y}" x2="240" y2="{y - 30}" stroke="#4d3f2f" stroke-width="0.8"/>' for y in range(50, 230, 7)))
    c.rasgo(140, 120, 80, 60, 11, f'<rect x="40" y="40" width="200" height="160" fill="#33291f"/>{gear}<line x1="140" y1="120" x2="140" y2="98" stroke="#f1dc94" stroke-width="2"/>')
    rr = random.Random(23)
    aq = "".join(f'<path d="{d_poli(blob(rr, 870 + dx, 120 + dy, r0, r0 * 0.85, 18, 0.25), True)}" fill="{cor}" fill-opacity="0.42"/>'
                 for dx, dy, r0, cor in [(-26, -14, 32, "#5e2d8c"), (20, 6, 36, VERMELHO), (-6, 26, 28, OCRE), (34, -24, 20, "#3f6f8a"), (-40, 22, 18, VERDE)])
    c.rasgo(870, 120, 84, 62, 23, f'<rect x="770" y="40" width="200" height="160" fill="#f6ecd5"/>{aq}')
    cinza = "".join(f'<circle cx="{120 + c.r.uniform(-75, 75):.0f}" cy="{612 + c.r.uniform(-55, 55):.0f}" r="{c.r.uniform(0.6, 2.0):.1f}" fill="#ddd6c8" fill-opacity="0.75"/>' for _ in range(140))
    cinza += "".join(f'<line x1="{x}" y1="560" x2="{x - 40}" y2="680" stroke="#3a362f" stroke-width="0.8"/>' for x in range(40, 260, 6))
    c.rasgo(120, 612, 82, 56, 37, f'<rect x="20" y="530" width="210" height="170" fill="#59534a"/>{cinza}')

    # cartela de título e escala de léguas (texto nos letreiros do mapa)
    c.cartela(478, 34, 196, 50)
    c.escala(420, 670, 4, 28)
    c.papel_por_cima([(860, 520, 70), (600, 640, 60), (330, 560, 60)])
    c.raw("</g>")
    c.moldura()
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 700" role="img" aria-labelledby="mt md">'
            '<title id="mt">Carta de Véspera e do Relento</title>'
            '<desc id="md">Carta gravada e colorida à mão: costa recortada com linhas d’água, mar de ondinhas com sorvedouro, serpente vermelha enroscada num navio, '
            'peixe-monstro e rosa dos ventos; Véspera com casario de telhados vermelhos, o farol, o cais dobrado, o mercado, as salinas e o Poço do Avesso; '
            'morros e florestas hachurados; três rasgos para outros mundos; cartela e escala de léguas.</desc>'
            f'<defs>{"".join(c.defs)}</defs>' + "".join(c.o) + "</svg>\n")


def carta_local():
    """Fundo dos mapas de missão: o mesmo papel, mar com linhas d'água na margem, relevo nas bordas e rosa pequena."""
    c = Carta(7)
    c.papel_defs()
    costa = recortar(amostrar([(-20, 118), (60, 110), (120, 100), (240, 140), (300, 125), (360, 110), (420, 95), (480, 80), (600, 120),
                               (660, 108), (720, 96), (780, 84), (840, 72), (920, 100), (980, 90), (1030, 84)], 2.5), c.r, 5)
    d_costa = d_poli(costa)
    c.defs.append(f'<clipPath id="mar"><path d="{d_costa} L1030 -30 L-30 -30 Z"/></clipPath>'
                  f'<clipPath id="terra"><path d="{d_costa} L1030 730 L-30 730 Z"/></clipPath>'
                  f'<clipPath id="quadro"><rect x="16" y="16" width="968" height="668"/></clipPath>')
    c.raw(f'<rect width="1000" height="700" fill="{TERRA}"/>')
    c.raw('<g clip-path="url(#quadro)">')
    c.raw(f'<rect width="1000" height="700" fill="{MAR}" clip-path="url(#mar)"/>')
    c.ondas("mar", 18, 160)
    c.linhas_dagua("mar", d_costa, 4, 6)
    c.raw(f'<path d="{d_costa}" fill="none" stroke="{OCRE}" stroke-width="14" stroke-opacity="0.3" clip-path="url(#terra)"/>')
    c.p(d_costa, 1.5)
    for x, y, rx, ry, cor, s in [(130, 600, 140, 70, VERDE, 1), (880, 600, 140, 70, OCRE, 2), (80, 330, 60, 120, OCRE, 3), (940, 330, 60, 120, VERDE, 4)]:
        c.raw(f'<path d="{d_poli(blob(random.Random(s), x, y, rx, ry, 24, 0.2), True)}" fill="{cor}" fill-opacity="0.16"/>')
    c.cordilheira(90, 650, 60, 16, 7, 0.95)
    c.cordilheira(910, 640, 60, 16, 6, 0.95)
    c.cordilheira(50, 300, 20, 40, 4, 0.8)
    c.floresta(240, 650, 50, 20, 14)
    c.floresta(780, 655, 50, 18, 12)
    c.floresta(955, 360, 18, 50, 8)
    c.floresta(48, 420, 18, 40, 6)
    c.rosa(920, 210, 34, rumos=False)
    c.papel_por_cima([])
    c.raw("</g>")
    c.moldura()
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 700" role="img" aria-label="Papel da carta da missão">'
            f'<defs>{"".join(c.defs)}</defs>' + "".join(c.o) + "</svg>\n")


if __name__ == "__main__":
    Path("static/art/mapa.svg").write_text(carta_mundo(), encoding="utf-8")
    Path("static/art/mapa-local.svg").write_text(carta_local(), encoding="utf-8")
    print("ok", Path("static/art/mapa.svg").stat().st_size, Path("static/art/mapa-local.svg").stat().st_size)
