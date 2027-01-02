"""Auditoria local sem banco. Execute python -m scripts.checar_catalogo_375."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from app import caminho_de_avanco, desfecho, escolhas, guilda, pontos
from app.catalog import ensure_level_one_marks
from app.engine import viagem
from app.engine.npcs import marco_bloqueado
from app.engine.math import SKILLS
from app.engine.prova import PROVA
from app.engine.sheet import blank_sheet
from app.grupo_historias import HISTORIAS
from app.missions import CATALOG
from app.rotina import ROTINAS
from app.sagas import ATOS
from app.story import Character, initial_world, mission_markers
from app.validar_historias import validar_roteiro

ARQUIVO = Path(__file__).resolve().parents[1] / "docs/fases/cartao375-contrato-catalogo.md"


def catalogo():
    yield "Prova", PROVA.id, PROVA
    for origem, registro in (("Missão", CATALOG), ("Rotina", ROTINAS), ("Saga", ATOS)):
        for chave, roteiro in registro.items():
            yield origem, chave, roteiro
    for campanha in HISTORIAS.values():
        for ato in campanha.atos:
            yield "Grupo", ato.script.id, ato.script


def referencias(s, marcos):
    atores = [a["id"] for a in s.atores]
    pistas = [p["id"] for a in s.atores for p in a.get("pistas", ())]
    locais = s.pontos or pontos.derivar(list(s.atores))
    ids = [p["id"] for p in locais]
    for nome, chaves in (("ator", atores), ("pista", pistas), ("ponto", ids)):
        for chave, n in Counter(chaves).items():
            if not chave.strip() or n > 1:
                yield "Identificação", f"{nome} {chave!r} vazio ou repetido ({n} ocorrências)"
    for ator in s.atores:
        alvo = ator.get("marcoAoIdentificar")
        if alvo and alvo not in marcos:
            yield "Atores", f"{ator['id']} aponta para marco ausente {alvo}"
    for p in locais:
        for campo, validos in (("ator", atores), ("alimenta", marcos)):
            if p.get(campo) and p[campo] not in validos:
                yield "Pontos", f"{p['id']}.{campo} aponta para {p[campo]} ausente"
        for campo, validos in (("pistas", pistas), ("equivalentes", pistas + ids)):
            for chave in p.get(campo, ()):
                if chave not in validos:
                    yield "Pontos", f"{p['id']}.{campo} aponta para {chave} ausente"


def conclusao(s):
    tipos = {k: tipo for k, _, tipo in s.markers}
    for k, rotulo, tipo in s.markers:
        if not k.strip() or not rotulo.strip() or tipo not in {"narrativo", "inimigo", "final", "fuga"}:
            yield "Marcos", f"marco inválido {(k, rotulo, tipo)!r}"
        if tipo == "inimigo" and not s.final_enemy and s.id != PROVA.id:
            yield "Combate", f"{k} sem inimigo final"
    for k, n in Counter(k for k, _ in s.marcos_extras).items():
        if n > 1:
            yield "Marcos", f"{k} tem {n} entradas em marcos_extras e o motor lê apenas a primeira"
    for k, extra in s.marcos_extras:
        if k not in tipos:
            yield "Marcos", f"marcos_extras aponta para {k} ausente"
        if "pericia" in extra and extra["pericia"] not in SKILLS:
            yield "Perícias", f"{k} indica perícia desconhecida {extra['pericia']!r}"
        if "opcoes" in extra:
            ops = extra["opcoes"]
            if (tipos.get(k) != "final" or not isinstance(ops, (list, tuple)) or not 3 <= len(ops) <= 4
                    or any(not isinstance(o, str) or not o.strip() for o in ops)
                    or len({o.strip().casefold() for o in ops}) != len(ops)):
                yield "Desfecho", f"{k} exige marco final e 3 a 4 opções distintas e preenchidas"
    yield from referencias(s, tipos)


ATOS_DE_GRUPO = {ato.script.id: ato for campanha in HISTORIAS.values() for ato in campanha.atos}


def frentes(s):
    """Cartão 442: o chefe do marco inimigo nasce em final_frente, e é por ela que os heróis começam."""
    ato = ATOS_DE_GRUPO.get(s.id)
    if ato and ato.frentes and any(t == "inimigo" for _, _, t in s.markers) and ato.final_frente not in dict(ato.frentes):
        yield "Frentes", f"final_frente {ato.final_frente!r} fora das frentes do ato: ninguém nasce onde está o chefe"


def nascimento(s):
    atributos = dict(forca=14, agilidade=16, vigor=14, percepcao=12, intelecto=10, essencia=10)
    ficha = ensure_level_one_marks(blank_sheet("cacador", atributos))
    mundo = initial_world(Character("c", "u", "Teste", "Porto", "cacador", "", atributos, ficha), s)
    marcos = mission_markers(mundo)
    if [(m["id"], m["rotulo"], m["tipo"]) for m in marcos] != list(s.markers):
        yield "Estado inicial", "marcosConclusao diverge do roteiro"
    progresso = mundo.get("progressoConclusao", {})
    for m in marcos:
        chave = m["id"]
        final = m["tipo"] == "final"
        valor = progresso.get(chave)
        if (final and valor != "") or (not final and valor is not False):
            yield "Estado inicial", f"progressoConclusao[{chave}] inválido ({valor!r})"
        if s.id == PROVA.id:  # O Boneco e a decisão têm resolução própria em engine.prova.
            continue
        if final:
            opcoes = desfecho.opcoes(mundo, m)
            if not 3 <= len(opcoes) <= 4:
                yield "Revisão · Opções geradas", f"{chave} · opções disponíveis ({len(opcoes)}) · {' / '.join(opcoes)}"
        if (m["tipo"] == "narrativo" and not marco_bloqueado(mundo, chave)
                and not viagem.marco_bloqueado(mundo, chave)
                and (escolhas.da_missao(mundo) or {}).get("marco") != chave
                and not desfecho.pericia_do_marco(mundo, m)):
            yield "Revisão · Sem perícia de reserva", f"{chave} · {m['rotulo']}"


def recompensas(s):
    """409: a entrega do molde e os itens que o fim de campanha procura pelo id."""
    from app.dados_missoes import missoes
    from app.items import ITEMS, id_por_nome
    from scripts.gerador.portao import recompensas_itemizadas

    for dados in missoes():
        if dados["id"] != s.id:
            continue
        for falha in recompensas_itemizadas(dados):
            yield "Recompensas", str(falha)
        item = dados.get("item")
        entrega = (dados.get("entrega") or {}).get("itens") or []
        for nome in entrega:
            if not id_por_nome(nome):
                yield "Recompensas", f"item sem id na mochila: {nome!r}"
        if item and not any(id_por_nome(nome) == item["id"] for nome in entrega):
            yield "Recompensas", f"entrega não resolve o equipamento {item['id']}"
    for campanha in HISTORIAS.values():
        if campanha.atos and campanha.atos[-1].script.id == s.id:
            for chave in (campanha.recompensa_item, *campanha.recompensa_extra):
                if chave and chave not in ITEMS:
                    yield "Recompensas", f"{campanha.id}: item ausente do catálogo {chave}"


def verificar(s):
    for campo in ("rank", "rank_minimo"):
        valor = getattr(s, campo)
        if valor is not None and valor not in guilda.RANKS:
            yield "Rank", f"{campo} inválido {valor!r}"
    for erro in validar_roteiro(s):
        detalhe = erro.removeprefix(f"{s.id}: ")
        familia = "Balanceamento" if "fora da faixa" in detalhe else "Validação editorial e de roteiro"
        yield familia, detalhe
    yield from recompensas(s)
    yield from conclusao(s)
    yield from frentes(s)
    yield from nascimento(s)
    for erro in caminho_de_avanco.conferir(s):  # cartão 395: a partida nunca trava sem saída
        yield "Caminho de avanço", erro


def auditar(registros):
    achados = defaultdict(list)
    repetidos = Counter(s.id for _, _, s in registros)
    for origem, chave, s in registros:
        linha = origem, chave, s.title
        if chave != s.id or repetidos[s.id] > 1:
            achados["Identificação"].append((*linha, f"id {s.id!r} divergente ou repetido"))
        try:
            for familia, mensagem in verificar(s):
                achados[familia].append((*linha, mensagem))
        except (KeyError, ValueError, TypeError, AttributeError, IndexError) as erro:
            achados["Leitura interrompida"].append((*linha, f"{type(erro).__name__} · {erro}"))
    return achados


def relatorio(registros, achados):
    fontes = Counter(origem for origem, _, _ in registros)
    erros = {chave for f, linhas in achados.items() if not f.startswith("Revisão") for _, chave, _, _ in linhas}
    revisar = {chave for f, linhas in achados.items() if f.startswith("Revisão") for _, chave, _, _ in linhas}
    linhas = [
        "# Cartão 375 · Contrato dos dados de missão",
        "",
        f"**{len(registros)} roteiros** · " + " · ".join(f"{k} {n}" for k, n in fontes.items()),
        "",
        f"**Roteiros com violações · {len(erros)}**  |  **Para revisão · {len(revisar)}**. "
        "Um roteiro pode aparecer em mais de uma família.",
        "",
        "O verificador aplica `app.validar_historias.validar_roteiro` também às rotinas, à Prova e aos atos de grupo. "
        "Confere IDs, ranks, marcos, extras, referências de atores e pontos, além do progresso de `initial_world`. "
        "A faixa de vida é a editorial antes da escala de grupo. Um desvio não prova bloqueio em jogo.",
        "",
        "As seções de revisão mostram o retorno de `app.desfecho` para decisões sem 3 a 4 opções ou marcos "
        "narrativos sem perícia de reserva. Outros caminhos podem resolver a ação. A Prova tem motor próprio. "
        "Marcos de escolha, viagem ou NPC bloqueados no início não exigem perícia inferida.",
        "",
        "A família Caminho de avanço (cartão 395) joga cada roteiro só pelo motor, no pior caso: a rede do turno "
        "parado move cada passo narrativo, as pistas fecham a identidade, e com o chefe vencido o desfecho abre e "
        "cada chip fecha a missão (`app.caminho_de_avanco`). Sem a seção, a varredura zerou nesta classe.",
        "",
        "A família Frentes (cartão 442) confere que o ato de grupo com marco inimigo põe o chefe numa das frentes "
        "do ato: os heróis começam por ela. Sem a seção, a varredura zerou nesta classe.",
        "",
        "Para atualizar, execute `python -m scripts.checar_catalogo_375 --gravar`. "
        "Use `--check` para comparar com o arquivo versionado e `--estrito` para falhar por violações.",
    ]
    for familia, itens in sorted(achados.items()):
        total = len({linha[1] for linha in itens})
        linhas.extend(["", f"## {familia} · Roteiros {total} · Ocorrências {len(itens)}", "",
                       "| Origem | ID | Título | Evidência |", "|---|---|---|---|"])
        for origem, chave, titulo, detalhe in sorted(itens):
            valores = [origem, f"`{chave}`", titulo, detalhe]
            linhas.append("| " + " | ".join(str(v).replace("|", "&#124;").replace("\n", " ") for v in valores) + " |")
    return "\n".join(linhas) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument("--gravar", action="store_true")
    modo.add_argument("--check", action="store_true")
    parser.add_argument("--estrito", action="store_true")
    args = parser.parse_args()
    registros = list(catalogo())
    achados = auditar(registros)
    texto = relatorio(registros, achados)
    if args.gravar:
        ARQUIVO.write_text(texto, encoding="utf-8")
    elif args.check:
        if not ARQUIVO.exists() or texto != ARQUIVO.read_text(encoding="utf-8"):
            raise SystemExit("Relatório desatualizado. Rode com --gravar.")
    else:
        print(texto, end="")
    if args.estrito and any(not f.startswith("Revisão") for f in achados):
        raise SystemExit("Há violações do contrato no catálogo.")


if __name__ == "__main__":
    main()
