# TODO arte: ícones das técnicas

Gerado por `scripts/arte/manifesto_tecnicas.py` a partir de `static/img/tecnicas/manifesto.json`. Não edite à mão.

Padrão do ícone: ART-BIBLE §14 (gravura em tinta sobre alfa, sem fundo, WebP 64/128/256 em
`static/img/tecnicas/<id-com-hifens>-{64,128,256}.webp`, até ~100 KB). Ao salvar o arquivo, rode o script de novo.

## O que já existe

- **Gravura própria (3):** Centelha, Raio de Gelo, Vida Falsa.
- **Pergaminho do site (24):** cada uma usa a gravura do seu pergaminho, com um selo de cera diferente. Servem, mas o ideal é um ícone do efeito.
- **Sem arte (26):** usam um glifo provisório próprio (traço SVG em `static/tecnicas.js`, `GLIFOS`), um por técnica. Não é arte final.

## Precisam de ícone gravado

| Técnica | id | Via | Tipo (naipe) | Glifo provisório | Assunto sugerido |
| --- | --- | --- | --- | --- | --- |
| Lâmina de Vento | `folego_lamina_vento` | Fôlego Interior | Ataque (espadas) | `vento` | lufada cortante |
| Selo do Fogo | `folego_selo_fogo` | Fôlego Interior | Ataque (espadas) | `selo_fogo` | selo com chama |
| Respiração Calma | `folego_respiracao_calma` | Fôlego Interior | Suporte (copas) | `respiro` | pulmões |
| Punho de Aura | `aura_punho` | Aura | Ataque (espadas) | `punho` | punho fechado |
| Impacto Concentrado | `aura_impacto` | Aura | Ataque (espadas) | `impacto` | estrela de impacto |
| Pele de Ferro | `aura_pele_ferro` | Aura | Suporte (copas) | `bigorna` | bigorna (pele de ferro) |
| Respingo Ácido | `trans_respingo_acido` | Transmutação | Ataque (espadas) | `gotas` | gotas de ácido |
| Lança de Pedra | `trans_lanca_pedra` | Transmutação | Ataque (espadas) | `estaca` | lança de pedra |
| Remendo de Carne | `trans_remendo` | Transmutação | Suporte (copas) | `agulha` | agulha e linha |
| Toque do Rancor | `rancor_toque` | Rancor | Ataque (espadas) | `mao_rancor` | mão espalmada com olho |
| Grito de Mágoa | `rancor_grito` | Rancor | Ataque (espadas) | `grito` | boca e ondas de som |
| Casca de Ressentimento | `rancor_casca` | Rancor | Suporte (copas) | `casca` | casca rachada |
| Chama Sagrada | `fe_chama_sagrada` | Fé | Ataque (espadas) | `chama` | chama |
| Lança de Luz | `fe_lanca_luz` | Fé | Ataque (espadas) | `sol` | sol de raios |
| Mãos que Curam | `fe_maos_curam` | Fé | Suporte (copas) | `cruz` | cruz de cura |
| Disparo de Engenho | `engenho_disparo` | Engenho | Ataque (espadas) | `bala` | projétil |
| Granada de Pólvora | `engenho_granada` | Engenho | Ataque (espadas) | `bomba` | granada com pavio |
| Placa de Reforço | `engenho_placa` | Engenho | Suporte (copas) | `placa` | placa rebitada |
| Garra Rubra | `sangue_garra` | Sangue | Ataque (espadas) | `garras` | três garras |
| Dreno Vital | `sangue_dreno` | Sangue | Ataque (espadas) | `dreno` | gota com seta |
| Regeneração | `sangue_regeneracao` | Sangue | Suporte (copas) | `coracao` | coração com pulso |
| Tempero Ardente | `culinaria_tempero` | Culinária de Batalha | Ataque (espadas) | `pimenta` | pimenta |
| Caldo Restaurador | `culinaria_caldo` | Culinária de Batalha | Suporte (copas) | `tigela` | tigela fumegante |
| Prato Reforçado | `culinaria_prato_forte` | Culinária de Batalha | Suporte (copas) | `prato` | prato e garfo |
| Golpe de Energia | `energia_golpe` | Qualquer Via | Ataque (espadas) | `raio` | raio |
| Explosão de Energia | `energia_explosao` | Qualquer Via | Ataque (espadas) | `explosao` | esfera explodindo |

## Pergaminhos que ganhariam um ícone do efeito

- Estrondo de Aura (`aura_onda`)
- Chama do Wok (`culinaria_wok`)
- Bobina Elétrica (`engenho_bobina`)
- Juízo Trovejante (`fe_juizo`)
- Dragão do Trovão (`folego_dragao_trovao`)
- Relâmpago Acorrentado (`grimorio_relampago`)
- Folhear o Amanhã (`magia_adivinhacao`)
- Chuva de Brasa (`magia_area_fogo`)
- Escudo de Tinta (`magia_barreira`)
- Ponto Firme (`magia_cura_basica`)
- Pergunta ao Eco (`magia_eco_dos_mortos`)
- Peso do Poço (`magia_gravidade`)
- Aquarela Falsa (`magia_ilusao`)
- Manto da Penumbra (`magia_invisibilidade`)
- Pele Emprestada (`magia_metamorfose`)
- Voz de Bronze (`magia_ordem_mental`)
- Ponteiro Parado (`magia_parar_tempo`)
- Grilhão de Geada (`magia_prender`)
- Faísca de Limiar (`magia_raio_linha`)
- Lacre do Avesso (`magia_selamento`)
- Passo do Rasgo (`magia_teleporte_curto`)
- Maldição Antiga (`rancor_maldicao`)
- Frenesi Escarlate (`sangue_frenesi`)
- Corrosão Profunda (`trans_corrosao`)
