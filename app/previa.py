"""A prévia mostra apenas etapas que o herói já alcançou."""


def etapa_publica(titulo: str, resumo: str, *, visivel: bool, reserva: str = "Por descobrir.") -> dict:
    if visivel:
        return {"titulo": titulo, "resumo": resumo}
    return {"titulo": reserva, "resumo": "Por descobrir."}
