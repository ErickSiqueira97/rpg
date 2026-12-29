# Cartão 274: latência da voz do narrador no Discord (refação, Conta 3)

Especificação: o desenho original (`cartao274-resultado.md`, 26/12). A branch original
(`caju/cartao274-voz-latencia`) nunca foi empurrada e se perdeu; esta é a refação, 29/12.

## Causa (do desenho original)

1. A pré-síntese do #579 quase não adianta o 1º pedaço: o bot pede ~0,1–0,45 s depois e cai na síntese em andamento.
2. Os 2 pedaços sintetizavam juntos e disputavam a CPU (1º pedaço +12% a +95% mais tarde, 8 de 8 pares).
3. O modelo Kokoro fica frio a cada deploy (o bot com AUTO_LIGAR não reinicia junto).

## Passos

- [x] 1. PR em draft com este documento.
- [ ] 2. `Vozes.presintetizar` em sequência; cada pedaço já entra em `_em_andamento` no agendamento.
- [ ] 3. `Vozes.aquecer` + chamada no boot em função à parte (não engordar o `create_app`).
- [ ] 4. Trava de carga do modelo Kokoro + log de tempo.
- [ ] 5. `tests/test_voz_latencia_274.py` + vizinhança, ruff, catraca.
- [ ] 6. Push do código, corpo do PR atualizado.

## Checkpoint

Passo 1 feito. Próximo: passo 2.
