"""Versão automática dos arquivos estáticos (?v=).

Antes, cada `?v=` do index.html, do admin.html e dos módulos JS era um número mudado à mão; um deploy
que esquecesse de subir o número (o app.js ficou em v=99) deixava o navegador servindo o JS antigo do
cache de um ano. Agora o número escrito no arquivo é só uma marca: na hora de servir, cada referência
`arquivo?v=...` é trocada pelo hash do conteúdo daquele arquivo. Mudou o arquivo, muda a URL; não mudou,
a URL continua a mesma e o cache vale.

- O hash de um JS ou CSS inclui as versões que ele mesmo referencia (app.js importa mesa-jogo.js?v=):
  se só o módulo importado mudar, a URL do app.js também muda.
- Referência absoluta (`/static/x.js?v=1`) ou relativa (`./x.js?v=1`, `mesa/x.css?v=2`) ao arquivo.
- Arquivo que não existe fica como está. Nada é gravado em disco: o cálculo fica em memória e é refeito
  quando o arquivo muda (data de modificação e tamanho), então cada deploy gera as versões sozinho.
- Com ``minificar`` (``RPG_MINIFICAR=1``, padrão em produção), JS e CSS saem minificados (rjsmin e rcssmin,
  sem build e sem npm). A versão vem do arquivo já minificado. ``static/vendor/`` e ``*.min.*`` saem como estão.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

import rcssmin
import rjsmin
from starlette.datastructures import Headers

TEXTO = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}

_REF = re.compile(
    r"""(?P<antes>["'(])(?P<caminho>[^"'()\s?]+?\.[A-Za-z0-9]{1,5})\?v=[A-Za-z0-9._-]*(?=[^A-Za-z0-9._-])"""
)


def minificado(arquivo: Path, texto: str) -> str:
    """JS ou CSS sem comentários e espaços sobrando. O resto (e o que já vem minificado) sai igual."""
    if "vendor" in arquivo.parts or ".min." in arquivo.name:
        return texto
    sufixo = arquivo.suffix.lower()
    if sufixo in {".js", ".mjs"}:
        return rjsmin.jsmin(texto)
    if sufixo == ".css":
        return rcssmin.cssmin(texto)
    return texto


class Versoes:
    def __init__(self, raiz: str | os.PathLike = "static", minificar: bool = False) -> None:
        self.raiz = Path(raiz).resolve()
        self.minificar = minificar
        self._cache: dict[str, tuple[dict, bytes, str]] = {}

    def _arquivo(self, caminho: str, base: Path) -> Path | None:
        if caminho.startswith(("http:", "https:", "//", "data:")):
            return None
        if caminho.startswith("/static/"):
            alvo = self.raiz / caminho[len("/static/"):]
        elif caminho.startswith("/"):
            return None
        else:
            alvo = base / caminho
        try:
            alvo = alvo.resolve()
        except OSError:
            return None
        if self.raiz not in alvo.parents or not alvo.is_file():
            return None
        return alvo

    @staticmethod
    def _marca(arquivo: Path) -> tuple:
        try:
            st = arquivo.stat()
        except OSError:
            return ()
        return (st.st_mtime_ns, st.st_size)

    def conteudo(self, arquivo: Path) -> tuple[bytes, str]:
        """(bytes já com as versões trocadas, versão do arquivo)."""
        saida, versao, _deps = self._calcular(arquivo.resolve(), frozenset())
        return saida, versao

    def _calcular(self, arquivo: Path, pilha: frozenset) -> tuple[bytes, str, dict]:
        chave = str(arquivo)
        guardado = self._cache.get(chave)
        # Vale enquanto o arquivo e tudo o que ele referencia (direta ou indiretamente) não mudarem.
        if guardado and all(self._marca(Path(p)) == m for p, m in guardado[0].items()):
            return guardado[1], guardado[2], guardado[0]
        deps = {chave: self._marca(arquivo)}
        bruto = arquivo.read_bytes()
        saida = bruto
        if arquivo.suffix.lower() in TEXTO:
            dentro = pilha | {chave}
            texto = bruto.decode("utf-8")

            def trocar(m: re.Match) -> str:
                alvo = self._arquivo(m.group("caminho"), arquivo.parent)
                if alvo is None or str(alvo) in dentro:
                    return m.group(0)
                _, versao, sub = self._calcular(alvo, dentro)
                deps.update(sub)
                return f"{m.group('antes')}{m.group('caminho')}?v={versao}"

            texto = _REF.sub(trocar, texto)
            if self.minificar:
                texto = minificado(arquivo, texto)
            saida = texto.encode("utf-8")
        versao = hashlib.sha256(saida).hexdigest()[:10]
        self._cache[chave] = (deps, saida, versao)
        return saida, versao, deps

    def versao(self, relativo: str) -> str:
        return self.conteudo(self.raiz / relativo)[1]

    def url(self, endereco: str) -> str:
        """Uma URL avulsa de /static com o ?v= trocado pela versão do conteúdo do arquivo.

        Para as URLs que não passam por HTML, JS ou CSS servidos, como o fundo dos mapas, que mora em
        data/mapas/*.json e sai pela API: sem isto, o ?v= escrito à mão nunca muda, e trocar o arquivo deixa o
        navegador com a cópia antiga do cache de um ano (o fundo da Cripta, 21/12/2026). Arquivo que não existe
        (ou fora de /static) devolve a URL como veio."""
        caminho = endereco.split("?", 1)[0].split("#", 1)[0]
        alvo = self._arquivo(caminho, self.raiz) if caminho.startswith("/static/") else None
        if alvo is None:
            return endereco
        return f"{caminho}?v={self.conteudo(alvo)[1]}"

    def html(self, relativo: str) -> bytes:
        return self.conteudo(self.raiz / relativo)[0]


class EstaticosVersionados:
    """Serve HTML, JS e CSS de /static com as referências ?v= trocadas pelo hash (ASGI puro).

    Só intercepta arquivos de texto que de fato têm alguma referência versionada; o resto segue para o
    StaticFiles de sempre. ETag = versão do arquivo (304 quando o navegador já tem)."""

    def __init__(self, app, raiz: str = "static", minificar: bool = False) -> None:
        self.app = app
        self.versoes = Versoes(raiz, minificar)

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "") if scope["type"] == "http" else ""
        sufixo = os.path.splitext(path)[1].lower()
        if not path.startswith("/static/") or sufixo not in TEXTO or scope.get("method") not in {"GET", "HEAD"}:
            await self.app(scope, receive, send)
            return
        alvo = self.versoes._arquivo(path, self.versoes.raiz)
        if alvo is None:
            await self.app(scope, receive, send)
            return
        corpo, versao = self.versoes.conteudo(alvo)
        if corpo == alvo.read_bytes():
            await self.app(scope, receive, send)
            return
        etag = f'"{versao}"'
        if Headers(scope=scope).get("if-none-match") == etag:
            await send({"type": "http.response.start", "status": 304, "headers": [(b"etag", etag.encode())]})
            await send({"type": "http.response.body", "body": b""})
            return
        headers = [(b"content-type", TEXTO[sufixo].encode()), (b"content-length", str(len(corpo)).encode()),
                   (b"etag", etag.encode())]
        await send({"type": "http.response.start", "status": 200, "headers": headers})
        await send({"type": "http.response.body", "body": b"" if scope.get("method") == "HEAD" else corpo})
