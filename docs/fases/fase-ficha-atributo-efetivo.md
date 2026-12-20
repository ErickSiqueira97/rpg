# Fase: atributo efetivo com equipamento na ficha e no duelo por perfil

Origem: feedback de jogador de 20/12/2026. Branch `caju/ficha-atributo-efetivo`. Base: `e4c343d`.

## Achado

Itens com `atributo_minimo` ou `atributo_bonus` (Manoplas do Ogro, Cinturão da Pedra Funda) valem nas rolagens do
turno (`resolve.py`), mas a ficha (`_character_detail`) e o duelo por perfil (`duel.py`) usam o atributo cru.

## Plano

1. Testes novos em `tests/test_ficha_atributo_efetivo.py`.
2. `effects.py`: a mesma conta de `atributos_com_itens` passa a dizer também qual item mudou o quê.
3. Ficha: total, modificador, perícias, iniciativa, Vigor na conta do PV e Agilidade na CA usam o atributo efetivo.
   O campo `equipamento` só aparece no atributo que um item mudou; sem item, a ficha é idêntica à de antes.
4. Duelo: o perfil usa os atributos efetivos dos equipados.
5. Fora: `resolve.py` e o PV máximo.

## Checkpoint

- [x] Documento da fase
- [ ] Testes
- [ ] Ficha
- [ ] Duelo
- [ ] Verificações
