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


def texto_custo(tecnica: dict, sheet: dict | None = None) -> str:
    """"2 PE por uso" ou, para quem paga outro valor, "2 PE por uso; você paga 1 PE (reserva marcial)"."""
    c = custos(tecnica, sheet)
    if not c["custoBase"]:
        return "Grátis (truque)"
    return f"{c['custoBase']} PE por uso" + (f"; {c['custoTexto']}" if c["custoTexto"] else "")


def aviso_de_via(tecnica: dict, sheet: dict) -> str:
    """Pergaminho de outra Via (ou herói sem técnicas): estudar gasta o pergaminho e a técnica não se aprende."""
    from app.techniques import requisito_para_aprender, via_da_ficha

    motivo = requisito_para_aprender(tecnica, sheet)
    if via_da_ficha(sheet) is None:
        return "O seu herói não usa técnicas: estudar gasta o pergaminho, mas a técnica não pode ser aprendida."
    if motivo == "Técnica de outra Via.":
        from app.techniques import publica

        return (f"Esta técnica é da Via {publica(tecnica)['viaNome']}, e a Via do seu herói é outra: "
                "estudar gasta o pergaminho, mas a técnica não pode ser aprendida.")
    return ""


def com_o_heroi(ficha: dict, sheet: dict | None) -> dict:
    """Ficha de item (items.detalhar) de um pergaminho, vista por um herói: o custo que ele paga e o aviso de Via."""
    from app.items import item_por_id
    from app.techniques import TECNICAS

    definicao = item_por_id(ficha.get("id") or "") if ficha.get("id") else None
    ensina = ((definicao or {}).get("mecanica") or {}).get("ensina")
    if not sheet or ensina not in TECNICAS:
        return ficha
    tecnica = TECNICAS[ensina]
    atributos = [{**a, "valor": texto_custo(tecnica, sheet)} if a.get("rotulo") == "Custo" else a for a in ficha.get("atributos") or []]
    return {**ficha, "atributos": atributos, "avisoTecnica": aviso_de_via(tecnica, sheet)}
