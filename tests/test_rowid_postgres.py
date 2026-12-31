"""Salvaguarda: `rowid` só existe no Postgres nas tabelas de `_ROWID_TABLES`.

No SQLite toda tabela tem `rowid`; no Postgres a camada `app/db_postgres.py` só cria a coluna sintética
nas tabelas listadas em `_ROWID_TABLES`. Uma consulta que use `rowid` em outra tabela passa em todos os
testes (SQLite) e quebra em produção com 500 — foi o caso do caderno do Treino (`treino_caderno`).

Este teste lê o código de `app/` com `ast`, junta por função as constantes de texto (inclusive os
pedaços constantes de f-strings) e confere cada uso de `rowid` em SQL:

- `apelido.rowid`: o apelido (ou o nome da tabela) precisa resolver, pelos FROM/JOIN da própria função,
  para uma tabela de `_ROWID_TABLES`;
- `rowid` solto: todas as tabelas dos FROM/JOIN do mesmo texto SQL precisam estar em `_ROWID_TABLES`;
  se o texto é um pedaço sem FROM (sql montado em partes), valem todas as tabelas da função. Tem que haver
  pelo menos um FROM/JOIN legível (tabela dinâmica ou ausente não passa calada).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from app.db_postgres import _ROWID_TABLES

APP = Path(__file__).resolve().parents[1] / "app"

# A própria camada de tradução fala de rowid para criá-lo; não é consulta de aplicação.
IGNORADOS = {"db_postgres.py"}

DINAMICA = "<tabela dinâmica>"
_PLACEHOLDER = "\x00"  # onde havia um {valor} de f-string

_SQL = re.compile(r"\b(?:SELECT|FROM|JOIN|WHERE|ORDER BY|GROUP BY|UPDATE|DELETE)\b")
_ROWID = re.compile(r"(?<![\w.])rowid\b|\b(\w+)\.rowid\b")
_FROM_JOIN = re.compile(r"\b(?:FROM|JOIN)\s+(\x00|\w+)(?:\s+(?:AS\s+)?(\w+))?", re.IGNORECASE)
_PALAVRAS_SQL = {
    "where", "on", "order", "group", "limit", "left", "right", "inner", "outer", "cross", "full",
    "join", "natural", "using", "having", "union", "except", "intersect", "offset", "set", "values",
    "returning", "as", "and", "or", "not", "select", "from", "window", "for", "lateral",
}


def _textos(no: ast.AST) -> list[str]:
    """Constantes de texto sob `no`; f-strings viram um texto só, com marcador no lugar dos valores."""
    dentro_de_fstring: set[int] = set()
    textos: list[str] = []
    for filho in ast.walk(no):
        if isinstance(filho, ast.JoinedStr):
            partes = []
            for valor in filho.values:
                dentro_de_fstring.add(id(valor))
                if isinstance(valor, ast.Constant) and isinstance(valor.value, str):
                    partes.append(valor.value)
                else:
                    partes.append(_PLACEHOLDER)
            textos.append("".join(partes))
        elif isinstance(filho, ast.Constant) and isinstance(filho.value, str) and id(filho) not in dentro_de_fstring:
            textos.append(filho.value)
    return textos


def _escopos(arvore: ast.Module):
    """(nome, nó, linha) de cada função do módulo, mais o nível de módulo fora das funções."""
    funcoes = [n for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for funcao in funcoes:
        yield funcao.name, funcao, funcao.lineno
    topo = ast.Module(
        body=[n for n in arvore.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))],
        type_ignores=[],
    )
    yield "<módulo>", topo, 1


def _tabelas(textos: list[str]) -> tuple[set[str], dict[str, str]]:
    tabelas: set[str] = set()
    apelidos: dict[str, str] = {}
    for texto in textos:
        for casamento in _FROM_JOIN.finditer(texto):
            tabela, apelido = casamento.group(1), casamento.group(2)
            if tabela == _PLACEHOLDER:
                tabela = DINAMICA
            elif tabela.lower() in _PALAVRAS_SQL:  # p.ex. "DELETE FROM" já tratado; "FROM (SELECT" não casa
                continue
            tabelas.add(tabela)
            apelidos[tabela] = tabela
            if apelido and apelido.lower() not in _PALAVRAS_SQL:
                apelidos[apelido] = tabela
    return tabelas, apelidos


def _problemas_no_codigo(codigo: str, relativo: str) -> list[str]:
    problemas: list[str] = []
    for nome, no, linha in _escopos(ast.parse(codigo, filename=relativo)):
        textos = _textos(no)
        com_rowid = [t for t in textos if _ROWID.search(t) and _SQL.search(t)]
        if not com_rowid:
            continue
        tabelas, apelidos = _tabelas(textos)
        onde = f"{relativo}::{nome} (linha {linha})"
        for texto in com_rowid:
            # rowid solto: vale o FROM/JOIN do próprio texto; pedaço sem FROM (p.ex. " ORDER BY ..., rowid"
            # anexado a um sql montado em partes) cai para todas as tabelas da função.
            tabelas_do_texto = _tabelas([texto])[0] or tabelas
            for casamento in _ROWID.finditer(texto):
                apelido = casamento.group(1)
                if apelido is not None:
                    tabela = apelidos.get(apelido)
                    if tabela is None:
                        problemas.append(f"{onde}: '{apelido}.rowid' com apelido que não resolve para tabela")
                    elif tabela not in _ROWID_TABLES:
                        problemas.append(f"{onde}: '{apelido}.rowid' na tabela '{tabela}', fora de _ROWID_TABLES")
                elif not tabelas_do_texto:
                    problemas.append(f"{onde}: 'rowid' solto sem FROM/JOIN legível na função")
                else:
                    for tabela in sorted(tabelas_do_texto - _ROWID_TABLES):
                        problemas.append(f"{onde}: 'rowid' solto com a tabela '{tabela}' fora de _ROWID_TABLES")
    return problemas


def _problemas() -> list[str]:
    problemas: list[str] = []
    for arquivo in sorted(APP.rglob("*.py")):
        if arquivo.name in IGNORADOS:
            continue
        relativo = str(arquivo.relative_to(APP.parent))
        problemas += _problemas_no_codigo(arquivo.read_text(encoding="utf-8"), relativo)
    return sorted(set(problemas))


def test_rowid_so_em_tabelas_com_rowid_no_postgres():
    problemas = _problemas()
    assert not problemas, (
        "rowid só existe no Postgres nas tabelas de app.db_postgres._ROWID_TABLES. "
        "Desempate por outra coluna (p.ex. a PK `id`) ou leve a decisão de incluir a tabela à mesa:\n  "
        + "\n  ".join(problemas)
    )


def test_salvaguarda_pega_o_caso_do_treino():
    """O defeito original (cartão 138) tem que ser pego por esta varredura."""
    codigo = '''
class TreinoService:
    def caderno(self, user):
        return self.db.execute(
            "SELECT * FROM treino_caderno WHERE user_id = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (user.id, 30)).fetchall()
'''
    assert "treino_caderno" not in _ROWID_TABLES
    problemas = _problemas_no_codigo(codigo, "app/treino_patio.py")
    assert problemas == [
        "app/treino_patio.py::caderno (linha 3): 'rowid' solto com a tabela 'treino_caderno' fora de _ROWID_TABLES"
    ]


def test_salvaguarda_pega_apelido_e_tabela_dinamica():
    codigo = '''
def com_apelido(db):
    return db.execute("SELECT t.* FROM treino_caderno t JOIN users u ON u.id = t.user_id ORDER BY t.rowid")

def sem_apelido_conhecido(db):
    return db.execute("SELECT * FROM users ORDER BY x.rowid")

def dinamica(db, tabela):
    return db.execute(f"SELECT * FROM {tabela} ORDER BY created_at, rowid")

def legitima(db):
    return db.execute("SELECT f.* FROM memory_facts f JOIN users u ON u.id = f.user_id ORDER BY f.rowid, u.rowid")
'''
    problemas = _problemas_no_codigo(codigo, "app/x.py")
    assert problemas == [
        "app/x.py::com_apelido (linha 2): 't.rowid' na tabela 'treino_caderno', fora de _ROWID_TABLES",
        "app/x.py::sem_apelido_conhecido (linha 5): 'x.rowid' com apelido que não resolve para tabela",
        f"app/x.py::dinamica (linha 8): 'rowid' solto com a tabela '{DINAMICA}' fora de _ROWID_TABLES",
    ]


def test_rowid_vale_pela_consulta_e_pedaco_sem_from_vale_pela_funcao():
    codigo = '''
def duas_consultas(db):
    db.execute("SELECT state FROM duels WHERE id = ?")
    return db.execute("SELECT * FROM duel_messages WHERE duel_id = ? ORDER BY created_at, rowid")

def em_partes(db):
    sql = "SELECT * FROM treino_caderno WHERE user_id = ?"
    sql += " ORDER BY created_at DESC, rowid DESC LIMIT ?"
    return db.execute(sql)
'''
    assert _problemas_no_codigo(codigo, "app/x.py") == [
        "app/x.py::em_partes (linha 6): 'rowid' solto com a tabela 'treino_caderno' fora de _ROWID_TABLES",
    ]


def test_salvaguarda_reprova_o_treino_patio_antes_do_hotfix():
    """O arquivo real, com o desempate antigo, tem que reprovar (prova de que a varredura alcança o caso)."""
    arquivo = APP / "treino_patio.py"
    antigo = arquivo.read_text(encoding="utf-8").replace(
        "ORDER BY created_at DESC, id DESC LIMIT ?", "ORDER BY created_at DESC, rowid DESC LIMIT ?")
    assert "rowid DESC" in antigo
    problemas = _problemas_no_codigo(antigo, "app/treino_patio.py")
    assert any("caderno" in p and "'treino_caderno' fora de _ROWID_TABLES" in p for p in problemas), problemas
