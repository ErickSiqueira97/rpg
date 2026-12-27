# Cartão 296 — bônus de ataque estável entre rodadas + reforço narrado sem virar alvo

Fonte da verdade da frente (regra 2 do protocolo). Quem continuar lê daqui e do último checkpoint.

## Entradas

Prova do lote do Caju (27/12, produção, contrato "Os coelhos-de-tinta do Horto Borrado"):

1. **Bônus de ataque mudou no mesmo combate:** rodada 1 com +5; rodadas 2 e 3 com +6. Mesma arma, mesmo alvo,
   sem buff narrado.
2. **"Ninhada de tinta surge" narrada sem virar alvo:** o narrador fez surgir uma ninhada no meio da luta; o
   motor não criou inimigo (sem PV, sem CA, não dava para atacar).

## Diagnóstico

### 2. Reforço narrado

- O narrador só **ativa** inimigos que já existem no mundo (`story.validate_narrator_patch` → `ativarInimigos`
  → `_ativar_inimigos`); ele não cria inimigo. O contrato do Horto tem um só: a Lebre Borrão.
- A guarda de "monstro inventado" (`memory.inimigo_fantasma`) só roda **sem inimigo de pé** e **sem luta no
  turno** (`memory.validar`, `luta_no_turno`). Com a Lebre em combate, "a ninhada surge" passava direto.
- Correção (servidor é o juiz; a narração se subordina ao estado): na luta, frase que faz surgir criatura/grupo
  novo (ninhada, enxame, bando, reforços...) que não é um inimigo do motor vira problema de validação → o
  narrador reescreve (ou cai na narrativa segura), como as outras guardas. Regra também no prompt.

### 1. Bônus de ataque

- Em investigação (ver Passos).

## Passos

1. [x] Ler o código do ataque e da validação da narração; abrir o PR com esta doc (rascunho).
2. [ ] Bônus: reproduzir +5 → +6 entre rodadas, achar a causa, corrigir e fixar com teste.
3. [ ] Reforço: guarda na validação da narração + regra no prompt + teste.
4. [ ] ruff + `scripts/catraca.py` + testes focados e vizinhança.
5. [ ] CI 16/16 → pronto para revisão.

## Checkpoint

- 27/12: PR aberto com esta doc. Causa do item 2 achada (acima). Item 1 em reprodução.
