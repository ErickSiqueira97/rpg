"""A prévia mostra apenas etapas que o herói já alcançou."""


def etapa_publica(titulo: str, resumo: str, *, visivel: bool, reserva: str = "Por descobrir.") -> dict:
    if visivel:
        return {"titulo": titulo, "resumo": resumo}
    return {"titulo": reserva, "resumo": "Por descobrir."}


# Texto do catálogo separado do roteiro que orienta o mestre.
OBJETIVOS: dict[str, str] = {}


def objetivos_publicos(script) -> list[dict]:
    from app.mapas import objetivo_do_marco

    return [{"id": chave, "objetivo": (OBJETIVOS[script.id] if i == 0 else "Por descobrir.")
             if script.id in OBJETIVOS else objetivo_do_marco(script.id, chave, rotulo)}
            for i, (chave, rotulo, _) in enumerate(script.markers)]
