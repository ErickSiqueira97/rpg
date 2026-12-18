"""Fase D4: cada missão da Guilda (Prova, contratos e rotinas) tem a sua pintura, sem repetir arquivo, e cada raça
tem gravura para os dois corpos (docs/arte/banners.md)."""

import hashlib
from pathlib import Path

from app.banners import _PREVISTAS, IMAGENS, PASTA_IMAGENS, banner, chave_da_imagem
from app.engine.prova import PROVA
from app.missions import CATALOG
from app.rotina import ROTINAS

RAIZ = Path(__file__).resolve().parent.parent
BANNERS = RAIZ / "static" / "art" / "banners"
RACAS = RAIZ / "static" / "img" / "retratos" / "racas"
RETRATO_JS = (RAIZ / "static" / "retrato.js").read_text(encoding="utf-8")
CONTRATOS = [k for k in CATALOG if k.startswith("contrato-")]
# Contrato com a pintura ainda por fazer (o gerador de imagens não roda daqui): usa a gravura gerada até ela subir.
PINTURAS_PENDENTES: set[str] = set()  # Fase 1d+1e: o Pedágio da Vila Seca foi pintado
PINTADOS = [c for c in CONTRATOS if c not in PINTURAS_PENDENTES]


def _imagem(script) -> str | None:
    return banner(script.id, script.title, script.place, script.objective).get("imagem")


def test_prova_contratos_e_rotinas_tem_pintura():
    assert len(CONTRATOS) == 15 and len(PINTADOS) == 15
    for script in [PROVA, *(CATALOG[c] for c in PINTADOS), *ROTINAS.values()]:
        imagem = _imagem(script)
        assert imagem and imagem.startswith(PASTA_IMAGENS), script.id
        assert (BANNERS / imagem.rsplit("/", 1)[1]).is_file(), script.id
        assert (BANNERS / imagem.rsplit("/", 1)[1].replace(".webp", "-768.webp")).is_file(), script.id


def test_rotina_usa_a_pintura_do_tipo_e_do_mundo():
    assert chave_da_imagem("rotina-praga-vespera-e") == "rotina-praga-vespera"
    assert chave_da_imagem("rotina-praga-vespera-s") == "rotina-praga-vespera"
    assert chave_da_imagem("contrato-ninho-raso") == "contrato-ninho-raso"
    por_chave = {}
    for rid, script in ROTINAS.items():
        por_chave.setdefault(chave_da_imagem(rid), set()).add(_imagem(script))
    assert len(por_chave) == 20 and all(len(v) == 1 for v in por_chave.values())


def test_nenhuma_pintura_se_repete_entre_missoes():
    chaves = ["farol-de-vespera", "livro-do-sal", "prova-da-guilda", *PINTADOS,
              *sorted({chave_da_imagem(r) for r in ROTINAS})]
    arquivos = [IMAGENS[c] for c in chaves]
    assert len(set(arquivos)) == len(arquivos) == 38
    conteudos = [hashlib.sha1((BANNERS / a).read_bytes()).hexdigest() for a in arquivos]
    assert len(set(conteudos)) == len(conteudos)  # nem o mesmo arquivo com outro nome


def test_contrato_sem_pintura_tem_prompt_e_cai_na_gravura():
    from scripts.arte.banners_d4 import PROMPTS

    for cid in PINTURAS_PENDENTES:
        assert cid in CONTRATOS and cid in _PREVISTAS and cid in PROMPTS, cid
        assert cid not in IMAGENS, f"{cid} já está pintado: tire de PINTURAS_PENDENTES"
        script = CATALOG[cid]
        gravura = banner(script.id, script.title, script.place, script.objective)
        assert "imagem" not in gravura and gravura["cena"] and gravura["motivos"], cid


def test_gravuras_do_outro_corpo_vem_nos_tres_tamanhos():
    # Só sobe a gravura que manteve os traços da raça; as que faltam caem no retrato atual (racaComArte devolve "").
    femininas = {"noturno", "longevo", "estelar", "feral", "marcado_abissal", "espirito_amaldicoado", "pequenino"}
    outros = sorted({p.name.rsplit("-", 1)[0] for p in RACAS.glob("*-*-*.webp")
                     if p.name.rsplit("-", 2)[1] in ("masculino", "feminino")})
    assert len(outros) >= 6
    for nome in outros:
        raca, corpo = nome.rsplit("-", 1)
        assert (RACAS / f"{raca}-384.webp").is_file(), nome
        assert corpo == ("masculino" if raca in femininas else "feminino"), nome
        for largura in (96, 192, 384):
            assert (RACAS / f"{nome}-{largura}.webp").is_file(), (nome, largura)


def test_carta_escolhe_a_gravura_do_corpo():
    assert 'var OUTRO_CORPO = { masculino: "feminino", feminino: "masculino" };' in RETRATO_JS
    assert 'return OUTRO_CORPO_PRONTO[base] && OUTRO_CORPO[arte] === corpo ? base + "-" + corpo : "";' in RETRATO_JS
    import re
    prontas = set(re.findall(r"(\w+): 1", re.search(r"var OUTRO_CORPO_PRONTO = \{([^}]*)\}", RETRATO_JS).group(1)))
    no_disco = {p.name.rsplit("-", 2)[0] for p in RACAS.glob("*-*-384.webp") if p.name.rsplit("-", 2)[1] in ("masculino", "feminino")}
    assert prontas == no_disco
