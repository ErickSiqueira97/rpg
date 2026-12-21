# TODO arte: ícones das técnicas

Gerado por `scripts/arte/manifesto_tecnicas.py` a partir de `static/img/tecnicas/manifesto.json`. Não edite à mão.

Padrão do ícone: ART-BIBLE §14 (gravura em tinta sobre alfa, sem fundo, WebP 64/128/256 em
`static/img/tecnicas/<id-com-hifens>-{64,128,256}.webp`, até ~100 KB). Ao salvar o arquivo, rode o script de novo.

## O que já existe

- **Gravura própria (3):** Centelha, Raio de Gelo, Vida Falsa.
- **Pergaminho do site (30):** cada uma usa a gravura do seu pergaminho, com um selo de cera diferente. Servem, mas o ideal é um ícone do efeito.
- **Sem arte (176):** usam um glifo provisório próprio (traço SVG em `static/tecnicas.js`, `GLIFOS`), um por técnica. Não é arte final.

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
| Selo da Tempestade | `folego_selo_tempestade` | Fôlego Interior | Ataque (espadas) | `tempestade` | nuvem com raio |
| Lâmina do Vendaval | `folego_lamina_vendaval` | Fôlego Interior | Ataque (espadas) | `vendaval` | lâmina e redemoinho |
| Selo do Sol Nascente | `folego_selo_sol` | Fôlego Interior | Ataque (espadas) | `sol_nascente` | sol nascendo no horizonte |
| Punho Partemuros | `aura_punho_partemuros` | Aura | Ataque (espadas) | `partemuros` | punho quebrando tijolos |
| Couraça de Aura | `aura_couraca` | Aura | Suporte (copas) | `couraca` | peitoral de armadura |
| Onda Sísmica | `aura_onda_sismica` | Aura | Ataque (espadas) | `sismo` | chão rachado com ondas |
| Bola de Brasa | `grimorio_bola_brasa` | Grimório | Ataque (espadas) | `bola_brasa` | esfera em chamas |
| Muralha de Gelo | `grimorio_muralha_gelo` | Grimório | Magia (ouros) | `muralha` | muro de cristais de gelo |
| Cadeia de Relâmpagos | `grimorio_cadeia_relampagos` | Grimório | Ataque (espadas) | `cadeia` | três elos com raio |
| Pele de Pedra | `trans_pele_pedra` | Transmutação | Suporte (copas) | `pedra` | escudo de pedra rachada |
| Chão que Engole | `trans_chao_engole` | Transmutação | Magia (ouros) | `fenda` | boca no chão |
| Dissolução | `trans_dissolucao` | Transmutação | Ataque (espadas) | `dissolucao` | frasco derretendo |
| Peso da Culpa | `rancor_peso_culpa` | Rancor | Magia (ouros) | `culpa` | corrente com peso |
| Coro de Lamentos | `rancor_coro_lamentos` | Rancor | Ataque (espadas) | `coro` | três máscaras chorando |
| Sentença do Rancor | `rancor_sentenca` | Rancor | Ataque (espadas) | `sentenca` | martelo de juiz com caveira |
| Bênção Restauradora | `fe_bencao_restauradora` | Fé | Suporte (copas) | `bencao` | mãos em concha com brilho |
| Coluna de Luz | `fe_coluna_luz` | Fé | Ataque (espadas) | `coluna` | feixe de luz vindo do alto |
| Milagre da Soleira | `fe_milagre` | Fé | Suporte (copas) | `milagre` | porta aberta com luz |
| Torreta Portátil | `engenho_torreta` | Engenho | Ataque (espadas) | `torreta` | canhão em tripé |
| Escudo de Bobinas | `engenho_escudo_bobinas` | Engenho | Suporte (copas) | `bobinas` | bobina com faíscas |
| Bombarda | `engenho_bombarda` | Engenho | Ataque (espadas) | `bombarda` | morteiro inclinado |
| Sede Rubra | `sangue_sede_rubra` | Sangue | Ataque (espadas) | `sede` | presas pingando |
| Coração Incansável | `sangue_coracao_incansavel` | Sangue | Suporte (copas) | `incansavel` | coração com laço |
| Fúria Escarlate | `sangue_furia_escarlate` | Sangue | Ataque (espadas) | `furia` | olho em fúria com garras |
| Banquete Restaurador | `culinaria_banquete` | Culinária de Batalha | Suporte (copas) | `banquete` | mesa posta |
| Pimenta-Dragão | `culinaria_pimenta_dragao` | Culinária de Batalha | Ataque (espadas) | `pimenta_dragao` | pimenta soltando fogo |
| Prato do Mestre | `culinaria_prato_mestre` | Culinária de Batalha | Suporte (copas) | `prato_mestre` | cloche de prato |
| Rajada de Energia | `energia_rajada` | Qualquer Via | Ataque (espadas) | `rajada` | três setas de energia |
| Barreira de Energia | `energia_barreira` | Qualquer Via | Suporte (copas) | `barreira` | domo hexagonal |
| Torrente de Energia | `energia_torrente` | Qualquer Via | Ataque (espadas) | `torrente` | jato largo de energia |
| Estilhaço de Cristal | `trans_estilhaco_cristal` | Transmutação | Ataque (espadas) | `cristal` | estilhaço de cristal |
| Mão do Ressentimento | `rancor_mao_ressentimento` | Rancor | Ataque (espadas) | `mao_sombra` | mão de sombra apertando |
| Lança da Aurora | `fe_lanca_aurora` | Fé | Ataque (espadas) | `aurora` | sol nascendo no horizonte |
| Sol Julgador | `fe_sol_julgador` | Fé | Ataque (espadas) | `sol_julgador` | sol com a cruz do juízo |
| Selo da Brasa | `folego_selo_brasa` | Fôlego Interior | Ataque (espadas) | `brasa` | chama pousada na palma da mão |
| Estalo de Aura | `aura_estalo` | Aura | Ataque (espadas) | `estalo` | estalo de energia saindo de um ponto |
| Sopro de Geada | `grimorio_sopro_geada` | Grimório | Ataque (espadas) | `geada` | floco de neve |
| Escárnio | `rancor_escarnio` | Rancor | Ataque (espadas) | `escarnio` | máscara com sorriso torto |
| Palavra de Rumo | `fe_palavra_rumo` | Fé | Magia (ouros) | `rumo` | bússola |
| Toque de Bobina | `engenho_toque_bobina` | Engenho | Ataque (espadas) | `toque_bobina` | mão com faísca |
| Cuspe de Peçonha | `sangue_cuspe_peconha` | Sangue | Ataque (espadas) | `peconha` | presa pingando gotas |
| Madeira Firme | `trans_madeira_firme` | Transmutação | Magia (ouros) | `madeira` | porrete de madeira |
| Fagulha da Vigília | `magia_fagulha_vigilia` | Fé | Ataque (espadas) | `fagulha` | estrela de quatro pontas e uma faísca |
| Golpe Certo | `magia_golpe_certo` | Qualquer Via | Magia (ouros) | `alvo` | alvo com seta |
| Amparo | `magia_amparo` | Fé | Magia (ouros) | `amparo` | escudo com cruz |
| Gole de Caldo | `magia_gole_caldo` | Culinária de Batalha | Magia (ouros) | `gole` | caneca fumegante |
| Luzes e Sinais | `magia_luzes_sinais` | Qualquer Via | Magia (ouros) | `lanterna` | lanterna acesa |
| Mãos de Ofício | `magia_maos_oficio` | Qualquer Via | Magia (ouros) | `maos_oficio` | chave inglesa e mão |
| Sopro do Mato | `magia_sopro_mato` | Qualquer Via | Magia (ouros) | `folha` | folha com nervuras |
| Onda de Aura | `aura_onda_choque` | Aura | Ataque (espadas) | `onda_choque` | ondas de choque saindo de um punho |
| Bagas da Partilha | `culinaria_bagas_partilha` | Culinária de Batalha | Magia (ouros) | `bagas` | três bagas com uma folha |
| Graxa de Oficina | `engenho_graxa` | Engenho | Ataque (espadas) | `graxa` | almotolia pingando graxa |
| Bênção do Lume | `fe_bencao_lume` | Fé | Magia (ouros) | `lume` | chama de vela sobre duas mãos |
| Selo no Golpe | `folego_selo_golpe` | Fôlego Interior | Magia (ouros) | `selo_golpe` | espada com um selo de fogo na lâmina |
| Dardos de Tinta | `grimorio_dardos_tinta` | Grimório | Ataque (espadas) | `dardos` | três dardos voando juntos |
| Mau-Olhado | `rancor_mau_olhado` | Rancor | Magia (ouros) | `olho_torto` | olho torto com sobrancelha franzida |
| Raio de Náusea | `sangue_raio_nausea` | Sangue | Ataque (espadas) | `nausea` | raio em espiral verde |
| Raízes Presas | `trans_raizes_presas` | Transmutação | Ataque (espadas) | `raizes` | raízes se fechando em volta de um pé |
| Esfera Furta-Cor | `magia_esfera_furta_cor` | Grimório | Ataque (espadas) | `esfera` | esfera com faixas de cores |
| Casaca de Tinta | `magia_casaca_tinta` | Grimório | Magia (ouros) | `casaca` | casaca de botões pintada |
| Bicho Companheiro | `magia_bicho_companheiro` | Grimório | Magia (ouros) | `bicho` | bichinho de orelhas pontudas |
| Sussurro Torto | `magia_sussurro_torto` | Rancor | Ataque (espadas) | `sussurro` | boca com ondas tortas |
| Peso no Ombro | `magia_peso_ombro` | Rancor | Ataque (espadas) | `peso` | peso de ferro com alça |
| Revide do Rancor | `magia_revide_rancor` | Rancor | Defesa (paus) | `revide` | seta que volta envolta em chama |
| Palavra que Ergue | `magia_palavra_ergue` | Fé | Magia (ouros) | `ergue` | balão de fala com seta para cima |
| Halo de Guarda | `magia_halo_guarda` | Fé | Magia (ouros) | `halo` | anel de luz sobre um escudo |
| Trégua | `magia_tregua` | Fé | Magia (ouros) | `tregua` | bandeira branca num mastro |
| Golpe Consagrado | `magia_golpe_consagrado` | Fé | Magia (ouros) | `consagrado` | espada erguida com raios de luz |
| Coragem Acesa | `magia_coragem_acesa` | Aura | Magia (ouros) | `coragem` | coração com uma chama dentro |
| Gás do Riso | `magia_gas_riso` | Engenho | Magia (ouros) | `riso` | rosto rindo com bolhas de gás |
| Golpe de Espinho | `magia_golpe_espinho` | Transmutação | Magia (ouros) | `espinho` | ramo com espinhos enrolado |
| Pó de Vaga-lume | `magia_po_vaga_lume` | Transmutação | Ataque (espadas) | `vaga_lume` | nuvem de pontos de luz |
| Leque de Fogo | `magia_leque_fogo` | Fôlego Interior | Ataque (espadas) | `leque` | leque aberto de chamas |
| Fôlego de Névoa | `magia_folego_nevoa` | Fôlego Interior | Magia (ouros) | `nevoa` | névoa em faixas saindo da boca |
| Ler o Oculto | `magia_ler_oculto` | Qualquer Via | Magia (ouros) | `oculto` | lupa sobre um olho |
| Véu de Tinta | `magia_veu_tinta` | Qualquer Via | Magia (ouros) | `veu` | véu de pano sobre um rosto |
| Criado de Ninguém | `magia_criado_ninguem` | Qualquer Via | Magia (ouros) | `criado` | luva vazia carregando uma bandeja |
| Despensa Limpa | `magia_despensa_limpa` | Qualquer Via | Magia (ouros) | `despensa` | jarra com uma gota limpa |
| Pernas de Lebre | `magia_pernas_lebre` | Qualquer Via | Magia (ouros) | `lebre` | bota com asinha |
| Conversa de Bicho | `magia_conversa_bicho` | Qualquer Via | Magia (ouros) | `conversa` | balão de fala com uma pata |
| Brado que Racha | `aura_brado_racha` | Aura | Ataque (espadas) | `brado` | boca aberta com rachaduras saindo |
| Caldo de Ânimo | `culinaria_caldo_animo` | Culinária de Batalha | Magia (ouros) | `caldo` | tigela de caldo fumegando |
| Rede de Arame | `engenho_rede_arame` | Engenho | Ataque (espadas) | `rede` | rede de arame com nós |
| Arma do Lume | `fe_arma_lume` | Fé | Magia (ouros) | `arma_lume` | espada de luz flutuando |
| Corpo Turvo | `folego_corpo_turvo` | Fôlego Interior | Magia (ouros) | `turvo` | silhueta repetida e borrada |
| Riscos de Brasa | `grimorio_riscos_brasa` | Grimório | Ataque (espadas) | `riscos` | três riscos de fogo em leque |
| Nó na Garganta | `rancor_no_garganta` | Rancor | Magia (ouros) | `no_garganta` | pescoço com um nó apertado |
| Sangria Lenta | `sangue_sangria_lenta` | Sangue | Magia (ouros) | `sangria` | gota que pinga devagar de um braço |
| Casca de Cerne | `trans_casca_cerne` | Transmutação | Magia (ouros) | `casca_cerne` | escudo com textura de casca de árvore |
| Talento Aceso | `magia_talento_aceso` | Aura | Magia (ouros) | `talento` | estrela acesa sobre um punho |
| Sopro que Empurra | `magia_sopro_empurra` | Aura | Ataque (espadas) | `empurra` | rajada de vento empurrando |
| Laço de Guarda | `magia_laco_guarda` | Aura | Magia (ouros) | `laco` | dois anéis ligados por um fio |
| Chá de Alívio | `magia_cha_alivio` | Culinária de Batalha | Magia (ouros) | `cha` | xícara de chá com uma folha |
| Chapa em Brasa | `magia_chapa_brasa` | Engenho | Ataque (espadas) | `chapa` | placa de metal em brasa |
| Gume Desperto | `magia_gume_desperto` | Engenho | Magia (ouros) | `gume` | lâmina com um olho aberto |
| Ânimo Sereno | `magia_animo_sereno` | Fé | Magia (ouros) | `sereno` | rosto calmo de olhos fechados |
| Facho Pálido | `magia_facho_palido` | Fé | Ataque (espadas) | `facho` | feixe de luz caindo do céu |
| Roda de Cura | `magia_roda_cura` | Fé | Magia (ouros) | `roda_cura` | mãos em roda em volta de uma cruz |
| Golpe Aceso | `magia_golpe_aceso` | Fé | Magia (ouros) | `golpe_aceso` | martelo com brilho na cabeça |
| Hálito de Fera | `magia_halito_fera` | Fôlego Interior | Ataque (espadas) | `halito` | cabeça de fera soprando |
| Lâmina de Brasa | `magia_lamina_brasa` | Fôlego Interior | Ataque (espadas) | `lamina_brasa` | lâmina feita de chama |
| Passo sem Rastro | `magia_passo_sem_rastro` | Fôlego Interior | Magia (ouros) | `sem_rastro` | pegadas que somem |
| Pé no Ar | `magia_pe_no_ar` | Fôlego Interior | Magia (ouros) | `pe_no_ar` | pé flutuando sobre o chão |
| Brasa Rolante | `magia_brasa_rolante` | Grimório | Ataque (espadas) | `brasa_rolante` | bola de fogo rolando |
| Agulha na Mente | `magia_agulha_mente` | Grimório | Ataque (espadas) | `agulha_mente` | agulha entrando numa cabeça |
| Cópias de Tinta | `magia_copias_tinta` | Grimório | Magia (ouros) | `copias` | três silhuetas iguais lado a lado |
| Véu nos Olhos | `magia_veu_olhos` | Rancor | Magia (ouros) | `veu_olhos` | olho coberto por uma faixa |
| Zona Muda | `magia_zona_muda` | Rancor | Ataque (espadas) | `zona_muda` | sino com um risco por cima |
| Palavra Mansa | `magia_palavra_mansa` | Rancor | Magia (ouros) | `palavra_mansa` | balão de fala com uma pena |
| Breu | `magia_breu` | Sangue | Ataque (espadas) | `breu` | lua apagada num círculo escuro |
| Olhos Abertos | `magia_olhos_abertos` | Sangue | Magia (ouros) | `olhos_abertos` | olho bem aberto com raios |
| Sumir de Vista | `magia_sumir_vista` | Sangue | Magia (ouros) | `sumir` | contorno pontilhado de uma pessoa |
| Tamanho Trocado | `magia_tamanho_trocado` | Transmutação | Magia (ouros) | `tamanho` | figura pequena e figura grande |
| Chão de Espinhos | `magia_chao_espinhos` | Transmutação | Ataque (espadas) | `chao_espinhos` | chão coberto de espinhos |
| Rastro Achado | `magia_rastro_achado` | Qualquer Via | Magia (ouros) | `rastro` | bússola apontando para um objeto |
| Verdade à Mostra | `magia_verdade_mostra` | Qualquer Via | Magia (ouros) | `verdade` | balança com um olho no meio |
| Feição Trocada | `magia_feicao_trocada` | Qualquer Via | Magia (ouros) | `feicao` | máscara meio sorrindo meio séria |
| Recado Alado | `magia_recado_alado` | Qualquer Via | Magia (ouros) | `recado` | carta com asas |
| Tranca e Chave | `magia_tranca_chave` | Qualquer Via | Magia (ouros) | `tranca` | cadeado com uma chave |
| Abrigo Dobrado | `magia_abrigo_dobrado` | Qualquer Via | Magia (ouros) | `abrigo` | fresta no ar com uma tenda dentro |
| Lume Perene | `magia_lume_perene` | Qualquer Via | Magia (ouros) | `lume_perene` | chama fria num castiçal |
| Voz que Prende | `magia_voz_prende` | Qualquer Via | Magia (ouros) | `voz_prende` | boca falando com ouvidos em volta |
| Pulso Acelerado | `aura_pulso_acelerado` | Aura | Magia (ouros) | `pulso` | coração com linhas de velocidade |
| Fumaça de Panela | `culinaria_fumaca_panela` | Culinária de Batalha | Ataque (espadas) | `fumaca_panela` | panela soltando fumaça grossa |
| Descarga em Linha | `engenho_descarga_linha` | Engenho | Ataque (espadas) | `descarga` | raio reto saindo de uma bobina |
| Guardas do Lume | `fe_guardas_lume` | Fé | Ataque (espadas) | `guardas_lume` | três chamas em roda de uma figura |
| Passo Piscante | `folego_passo_piscante` | Fôlego Interior | Magia (ouros) | `piscante` | figura pela metade, pontilhada |
| Areia no Relógio | `grimorio_areia_relogio` | Grimório | Ataque (espadas) | `areia_relogio` | ampulheta com areia caindo devagar |
| Praga Rogada | `rancor_praga_rogada` | Rancor | Magia (ouros) | `praga` | dedo apontando com uma gota escura |
| Servo de Osso | `sangue_servo_osso` | Sangue | Magia (ouros) | `servo_osso` | osso de pé com uma mão erguida |
| Mato Cerrado | `trans_mato_cerrado` | Transmutação | Ataque (espadas) | `mato` | capim alto e embolado |
| Parede de Vento | `magia_parede_vento` | Aura | Ataque (espadas) | `parede_vento` | parede de linhas de vento subindo |
| Colherada da Roda | `magia_colherada_roda` | Culinária de Batalha | Magia (ouros) | `colherada` | colher com uma cruz em cima |
| Marca Armada | `magia_marca_armada` | Engenho | Magia (ouros) | `marca_armada` | símbolo riscado no chão com faíscas |
| Forro Isolante | `magia_forro_isolante` | Engenho | Magia (ouros) | `forro` | manto dobrado com uma chama barrada |
| Fio de Esperança | `magia_fio_esperanca` | Fé | Magia (ouros) | `esperanca` | fio de luz subindo de uma mão |
| Círculo de Cinza | `magia_circulo_cinza` | Fé | Magia (ouros) | `circulo_cinza` | círculo pontilhado de cinza no chão |
| Sopro de Volta | `magia_sopro_volta` | Fé | Magia (ouros) | `sopro_volta` | boca soprando sobre uma figura deitada |
| Nuvem de Raios | `magia_nuvem_raios` | Fôlego Interior | Ataque (espadas) | `nuvem_raios` | nuvem com dois raios caindo |
| Corpo de Névoa | `magia_corpo_nevoa` | Fôlego Interior | Magia (ouros) | `corpo_nevoa` | silhueta se desfazendo em névoa |
| Nevasca Curta | `magia_nevasca_curta` | Grimório | Ataque (espadas) | `nevasca` | flocos de neve em vento forte |
| Desfazer o Nó | `magia_desfazer_no` | Grimório | Magia (ouros) | `desfazer_no` | nó se soltando em dois fios |
| Palavra Engolida | `magia_palavra_engolida` | Rancor | Defesa (paus) | `engolida` | boca fechada com um risco por cima |
| Espiral que Prende | `magia_espiral_prende` | Rancor | Ataque (espadas) | `espiral` | espiral de cores com um olho |
| Pavor no Sangue | `magia_pavor_sangue` | Sangue | Ataque (espadas) | `pavor` | rosto assustado com uma gota |
| Matilha Chamada | `magia_matilha_chamada` | Transmutação | Magia (ouros) | `matilha` | três cabeças de lobo em fila |
| Olho Distante | `magia_olho_distante` | Qualquer Via | Magia (ouros) | `olho_distante` | olho dentro de uma luneta |
| Pés na Água | `magia_pes_agua` | Qualquer Via | Magia (ouros) | `pes_agua` | pés sobre linhas de água |
| Pedra que Esconde | `magia_pedra_esconde` | Qualquer Via | Magia (ouros) | `pedra_esconde` | rosto saindo de uma parede de pedra |
| Sol de Bolso | `magia_sol_bolso` | Qualquer Via | Magia (ouros) | `sol_bolso` | sol pequeno saindo de um bolso |

## Pergaminhos que ganhariam um ícone do efeito

- Estrondo de Aura (`aura_onda`)
- Chama do Wok (`culinaria_wok`)
- Bobina Elétrica (`engenho_bobina`)
- Juízo Trovejante (`fe_juizo`)
- Dragão do Trovão (`folego_dragao_trovao`)
- Relâmpago Acorrentado (`grimorio_relampago`)
- Folhear o Amanhã (`magia_adivinhacao`)
- Chuva de Brasa (`magia_area_fogo`)
- Badalada (`magia_badalada`)
- Escudo de Tinta (`magia_barreira`)
- Canção de Ninar (`magia_cancao_ninar`)
- Clarão do Lume (`magia_clarao`)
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
- Sede do Avesso (`magia_sede_avesso`)
- Lacre do Avesso (`magia_selamento`)
- Sopro de Peste (`magia_sopro_peste`)
- Passo do Rasgo (`magia_teleporte_curto`)
- Voz Doce (`magia_voz_doce`)
- Maldição Antiga (`rancor_maldicao`)
- Frenesi Escarlate (`sangue_frenesi`)
- Corrosão Profunda (`trans_corrosao`)
