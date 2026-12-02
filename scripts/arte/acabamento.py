"""Acabamento das artes de IA aprovadas (retratos de raça e ícones de item).

Não desenha nem muda o traço: só enquadra, acerta o tom do papel e gera os tamanhos que o site
serve. Os originais em alta ficam fora do repositório.

    python scripts/arte/acabamento.py --itens ~/arte-ia/itens-v2 --retratos ~/arte-ia/retratos

Precisa do Pillow (`pip install pillow`); o servidor do jogo não precisa.

Saída:
- static/img/itens/<categoria>/<slug>-<lado>.webp (lados 64, 128 e 256, quadrados);
- static/img/itens/manifest.json (o manifest original + id do catálogo + arquivos);
- static/img/retratos/racas/<raca>-<largura>.webp (larguras 96, 192 e 384, em 3:4);
- static/arte-ia.js (mapa id → arquivo que o front-end lê, sem pedir nada ao servidor), com a
  "versao" (hash dos derivados) que vai no ?v= e deixa o navegador guardar as imagens por um ano;
- a chave "boneco" de static/arte-ia.js: o poses.json de cada corpo em static/img/boneco/<corpo>/
  (gerado por scripts/arte/boneco.py); sem a pasta, a chave fica vazia e o inventário usa o
  boneco vitruviano em SVG;
- com --banners: static/art/banners/<nome>-768.webp, a versão leve que os cartões usam.
Slugs sem correspondência no catálogo são listados no fim e não entram no mapa.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from app import catalog, items  # noqa: E402

PAPEL = (0xEA, 0xDF, 0xC4)
LADOS_ICONE = (64, 128, 256)
LARGURAS_RETRATO = (96, 192, 384)
QUALIDADE = 80
QUALIDADE_RETRATO = 74  # retratos são os maiores arquivos; 74 não muda o traço e tira ~25%
LARGURA_BANNER = 768
# Categorias que não são itens do catálogo, e o tipo de id que cada uma usa.
CATEGORIAS_ESPECIAIS = {"slots": "espacos", "classes": "classes", "vias": "vias"}


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"^(um|uma|uns|umas|o|a|os|as)\s+", "", t)
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def ids_do_catalogo() -> dict[str, dict[str, str]]:
    por_nome: dict[str, str] = {}
    for iid, item in items.ITEMS.items():
        for chave in {normalizar(iid), normalizar(item.get("nome", ""))}:
            por_nome.setdefault(chave, iid)
    def lista(x):
        return list(x.keys()) if isinstance(x, dict) else [i.get("id") if isinstance(i, dict) else i for i in x]
    return {
        "itens": por_nome,
        "classes": {normalizar(c): c for c in lista(catalog.CLASS_STATS)},
        "vias": {normalizar(v): v for v in lista(catalog.VIAS)},
        "racas": {normalizar(r): r for r in lista(catalog.RACES)},
        "espacos": {s: s for s in ("arma", "distancia", "escudo", "armadura", "cabeca", "maos", "pes", "manto", "acessorio")},
    }


def id_de(entrada: dict, ids: dict) -> tuple[str, str] | None:
    tipo = CATEGORIAS_ESPECIAIS.get(entrada["categoria"], "itens")
    slug = entrada["slug"]
    if tipo == "espacos":
        chave = slug.removeprefix("slot-")
    elif tipo == "classes":
        chave = normalizar(slug.removeprefix("classe-"))
    elif tipo == "vias":
        chave = normalizar(slug.removeprefix("via-"))
        # "via-culinaria-batalha" → id "culinaria"
        if chave not in ids["vias"]:
            chave = next((k for k in ids["vias"] if chave.startswith(k)), chave)
    else:
        chave = normalizar(slug)
    tabela = ids[tipo]
    achado = tabela.get(chave) or (tabela.get(normalizar(entrada.get("nome", ""))) if tipo == "itens" else None)
    return (tipo, achado) if achado else None


def cor_do_papel(img: Image.Image) -> tuple[int, int, int]:
    """Mediana da borda de 4 px: é o papel em volta do desenho."""
    w, h = img.size
    px = img.load()
    borda = [px[x, y] for x in range(w) for y in (0, 1, 2, 3, h - 4, h - 3, h - 2, h - 1)]
    borda += [px[x, y] for y in range(h) for x in (0, 1, 2, 3, w - 4, w - 3, w - 2, w - 1)]
    return tuple(sorted(c[i] for c in borda)[len(borda) // 2] for i in range(3))


def acertar_papel(img: Image.Image) -> Image.Image:
    """Leva o papel de cada imagem para o mesmo tom (#EADFC4) com um ganho linear por canal.

    O ganho é pequeno (as imagens já são sépia) e preserva a tinta escura, então o traço não muda.
    """
    papel = cor_do_papel(img)
    canais = []
    for i, banda in enumerate(img.split()):
        ganho = PAPEL[i] / max(1, papel[i])
        canais.append(banda.point(lambda v, g=ganho: max(0, min(255, round(v * g)))))
    return Image.merge("RGB", canais)


def enquadrar(img: Image.Image, margem: float = 0.10) -> Image.Image:
    """Recorta no desenho e centraliza num quadrado com a mesma margem para todos os ícones.

    Sem isso, uma espada fina ficava minúscula e um machado ocupava o medalhão inteiro.
    """
    cinza = ImageOps.grayscale(img)
    limite = max(0, sum(PAPEL) // 3 - 28)
    mascara = cinza.point(lambda v: 255 if v < limite else 0)
    caixa = mascara.getbbox()
    if not caixa:
        return img
    x0, y0, x1, y1 = caixa
    lado = max(x1 - x0, y1 - y0)
    lado = int(lado * (1 + 2 * margem))
    tela = Image.new("RGB", (lado, lado), PAPEL)
    tela.paste(img.crop((x0, y0, x1, y1)), ((lado - (x1 - x0)) // 2, (lado - (y1 - y0)) // 2))
    return tela


def salvar(img: Image.Image, destino: Path, qualidade: int = QUALIDADE) -> int:
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino, "WEBP", quality=qualidade, method=6)
    return destino.stat().st_size


def processar_icones(origem: Path, saida: Path, ids: dict) -> tuple[dict, list]:
    manifest = json.loads((origem / "manifest.json").read_text(encoding="utf-8"))
    mapa: dict[str, dict[str, str]] = {"itens": {}, "espacos": {}, "classes": {}, "vias": {}}
    sem_par, novo = [], []
    for entrada in manifest:
        arquivo = origem / entrada["arquivo"]
        if not arquivo.exists():
            sem_par.append((entrada["slug"], "arquivo não encontrado"))
            continue
        alvo = id_de(entrada, ids)
        if not alvo:
            sem_par.append((entrada["slug"], "sem id no catálogo"))
            continue
        tipo, iid = alvo
        img = enquadrar(acertar_papel(Image.open(arquivo).convert("RGB")))
        base = f"{entrada['categoria']}/{entrada['slug']}"
        arquivos = {}
        for lado in LADOS_ICONE:
            caminho = saida / "itens" / f"{base}-{lado}.webp"
            salvar(img.resize((lado, lado), Image.LANCZOS), caminho)
            arquivos[str(lado)] = f"/static/img/itens/{base}-{lado}.webp"
        mapa[tipo][iid] = base
        novo.append({**entrada, "id": iid, "tipo": tipo, "arquivos": arquivos})
    (saida / "itens").mkdir(parents=True, exist_ok=True)
    (saida / "itens" / "manifest.json").write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding="utf-8")
    return mapa, sem_par


def processar_retratos(origem: Path, saida: Path, ids: dict) -> tuple[dict, list]:
    mapa, sem_par = {}, []
    for arquivo in sorted(origem.glob("*.jpg")) + sorted(origem.glob("*.png")) + sorted(origem.glob("*.webp")):
        rid = ids["racas"].get(normalizar(arquivo.stem))
        if not rid:
            sem_par.append((arquivo.stem, "sem raça no catálogo"))
            continue
        img = ImageOps.fit(Image.open(arquivo).convert("RGB"), (864, 1152), Image.LANCZOS, centering=(0.5, 0.35))
        for largura in LARGURAS_RETRATO:
            salvar(img.resize((largura, largura * 4 // 3), Image.LANCZOS),
                   saida / "retratos" / "racas" / f"{rid}-{largura}.webp", QUALIDADE_RETRATO)
        mapa[rid] = rid
    return mapa, sem_par


def processar_banners(pasta: Path) -> int:
    """Versão de 768 px de cada banner pintado (o original de 1536 px fica para tela larga)."""
    feitos = 0
    for arquivo in sorted(pasta.glob("*.webp")):
        if arquivo.stem.endswith(f"-{LARGURA_BANNER}"):
            continue
        img = Image.open(arquivo).convert("RGB")
        if img.width <= LARGURA_BANNER:
            continue
        altura = round(img.height * LARGURA_BANNER / img.width)
        salvar(img.resize((LARGURA_BANNER, altura), Image.LANCZOS), arquivo.with_name(f"{arquivo.stem}-{LARGURA_BANNER}.webp"), 78)
        feitos += 1
    return feitos


def versao_dos_derivados(saida: Path) -> str:
    h = hashlib.sha1()
    for arquivo in sorted(saida.rglob("*.webp")):
        h.update(arquivo.relative_to(saida).as_posix().encode())
        h.update(arquivo.read_bytes())
    return h.hexdigest()[:10]


def poses_do_boneco(saida: Path) -> dict:
    """Poses de cada corpo do boneco de pé (static/img/boneco/<corpo>/poses.json)."""
    poses = {}
    for arquivo in sorted((saida / "boneco").glob("*/poses.json")):
        poses[arquivo.parent.name] = json.loads(arquivo.read_text(encoding="utf-8"))
    return poses


def escrever_mapa_js(destino: Path, itens_mapa: dict, racas: dict, versao: str = "", boneco: dict | None = None) -> None:
    dados = {
        "boneco": boneco or {},
        "versao": versao,
        "itens": itens_mapa.get("itens", {}),
        "espacos": itens_mapa.get("espacos", {}),
        "classes": itens_mapa.get("classes", {}),
        "vias": itens_mapa.get("vias", {}),
        "racas": racas,
        "lados": list(LADOS_ICONE),
        "larguras": list(LARGURAS_RETRATO),
    }
    corpo = json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True)
    destino.write_text(
        "// Gerado por scripts/arte/acabamento.py. Não editar à mão.\n"
        "// Mapa id do catálogo → arte de IA aprovada (static/img/). Sem entrada, o jogo usa o SVG.\n"
        f"window.rpgArteIA = {corpo};\n",
        encoding="utf-8",
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--itens", type=Path, help="pasta com manifest.json e as categorias de ícones")
    ap.add_argument("--retratos", type=Path, help="pasta com os retratos <raça>.jpg")
    ap.add_argument("--saida", type=Path, default=RAIZ / "static" / "img")
    ap.add_argument("--banners", action="store_true", help="gera as versões de 768 px dos banners pintados")
    args = ap.parse_args()
    ids = ids_do_catalogo()
    mapa_js = RAIZ / "static" / "arte-ia.js"
    anterior = {}
    if mapa_js.exists():
        texto = mapa_js.read_text(encoding="utf-8")
        anterior = json.loads(texto.split("window.rpgArteIA = ", 1)[1].rsplit(";", 1)[0])
    itens_mapa = {k: anterior.get(k, {}) for k in ("itens", "espacos", "classes", "vias")}
    racas = anterior.get("racas", {})
    sem_par = []
    if args.itens:
        itens_mapa, faltas = processar_icones(args.itens, args.saida, ids)
        sem_par += faltas
    if args.retratos:
        racas, faltas = processar_retratos(args.retratos, args.saida, ids)
        sem_par += faltas
    if args.banners:
        print("banners leves:", processar_banners(RAIZ / "static" / "art" / "banners"))
    escrever_mapa_js(mapa_js, itens_mapa, racas, versao_dos_derivados(args.saida), poses_do_boneco(args.saida))
    print("itens:", len(itens_mapa["itens"]), "espaços:", len(itens_mapa["espacos"]),
          "classes:", len(itens_mapa["classes"]), "vias:", len(itens_mapa["vias"]), "raças:", len(racas), "corpos do boneco:", len(poses_do_boneco(args.saida)))
    if sem_par:
        print("Sem correspondência (não entraram):")
        for slug, motivo in sem_par:
            print("  -", slug, "·", motivo)


if __name__ == "__main__":
    main()
