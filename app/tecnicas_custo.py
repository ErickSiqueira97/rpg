"""Custo de PE de uma técnica como a tela mostra (Fase 1d, decisão do Erick): o custo base do catálogo
(círculo 1 = 2 PE, círculo 2 = 3 PE, app/catalog.py PE_COST) e, quando o herói paga outro valor, a frase
"você paga 1 PE (reserva marcial)".

Isolado de propósito: o custo que vale no motor é `techniques.custo_pe`. Quando o servidor tiver a função única
de custo (campos custoBase, custoPe e custoTexto), troque o corpo de `custos` por ela; quem chama não muda."""


def custos(tecnica: dict, sheet: dict | None = None) -> dict:
    from app.catalog import PE_COST
    from app.techniques import custo_pe

    circulo = int(tecnica.get("circulo") or 0)
    base = 0 if circulo == 0 else PE_COST.get(circulo, 2)
    if sheet is None:
        return {"custoBase": base, "custoPe": base, "custoTexto": ""}
    reserva = str(sheet.get("reserva") or "")
    pago = custo_pe(circulo, reserva)
    texto = ""
    if pago != base:
        texto = f"você paga {pago} PE" + (" (reserva marcial)" if reserva == "marcial" else "")
    return {"custoBase": base, "custoPe": pago, "custoTexto": texto}
