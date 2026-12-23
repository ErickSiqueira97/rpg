"""Excluir conta e dados: a página pública das exclusões pedidas no formulário da Play Store.

O formulário de Segurança dos dados do Google exige duas URLs públicas — excluir a conta e excluir os
dados — e esta página cobre os dois pedidos: as etapas (e-mail com o nome de usuário), o que é excluído e
o que pode ser mantido. A rota mora aqui pelo mesmo motivo da Política de Privacidade: a catraca mede o
tamanho de ``create_app``. O texto mora em ``static/excluir-conta.html``.
"""

from __future__ import annotations


def instalar(app, pagina, minificar: bool = False) -> None:
    @app.get("/excluir-conta")
    async def ver_excluir_conta():
        # Página pública, sem login: é a URL de exclusão que vai colada no formulário da Play Store.
        return pagina("excluir-conta.html", {"Cache-Control": "no-cache"}, minificar)
