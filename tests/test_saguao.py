"""Saguão do grupo (a mesa em lobby): sala sem convidado, convite por amigo e por código, assentos,
remover e passar anfitrião, só o anfitrião começa com 2+ prontos, chat com limites e sala parada fecha."""

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo import CHAT_GUARDAR, CODIGO_SEGUNDOS, SALA_INATIVA_SEGUNDOS

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
HISTORIA = "grupo-corvo-marinho"


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def sala(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True, moderation="basic",
                              moderation_terms=("palavrafeia",)), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in ("rizzo", "sasa", "teemo", "lia"):
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()
            p[name] = {"h": h, "c": ficha["id"]}
        yield client, p, clock, app
    app.state.store.close()


async def _abrir(client, p, convidados=()):
    r = await client.post("/api/grupos", headers=p["rizzo"]["h"],
                          json={"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": list(convidados)})
    assert r.status_code == 200, r.text
    return r.json()


async def _post(client, p, quem, caminho, corpo=None):
    return await client.post(caminho, headers=p[quem]["h"], json=corpo or {})


@pytest.mark.asyncio
async def test_sala_abre_sem_convidado_e_convida_amigo_com_um_clique(sala):
    client, p, _clock, _app = sala
    d = await _abrir(client, p)
    assert d["estado"] == "lobby" and d["maxJogadores"] == 8 and d["minimo"] == 2
    assert [j["usuario"] for j in d["jogadores"]] == ["rizzo"]
    # Amizade e convite pelo botão (a tela manda o nome do amigo para a mesma rota de convite).
    await _post(client, p, "rizzo", "/api/amigos/pedidos", {"usuario": "sasa"})
    pedido = (await client.get("/api/amigos", headers=p["sasa"]["h"])).json()["recebidos"][0]
    await _post(client, p, "sasa", f"/api/amigos/pedidos/{pedido['id']}/aceitar")
    r = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/convidar", {"usuario": "sasa"})
    assert r.status_code == 200
    sasa = next(j for j in r.json()["jogadores"] if j["usuario"] == "sasa")
    assert sasa["estado"] == "convidado" and sasa["relacao"] == "amigo"
    # O convidado vê a sala e aceita escolhendo o herói: vira "Pronto" com o herói no assento.
    aceito = await _post(client, p, "sasa", f"/api/grupos/{d['id']}/aceitar", {"personagemId": p["sasa"]["c"]})
    sasa = next(j for j in aceito.json()["jogadores"] if j["usuario"] == "sasa")
    assert sasa["estado"] == "aceito" and sasa["nome"] == "Sasa"
    # Convite por nome continua funcionando para quem não é amigo.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/convidar", {"usuario": "teemo"})).status_code == 200


@pytest.mark.asyncio
async def test_so_anfitriao_comeca_e_com_dois_prontos(sala):
    client, p, _clock, _app = sala
    d = await _abrir(client, p, ["sasa", "teemo"])
    gid = d["id"]
    # Só o anfitrião (sozinho pronto) não começa.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")).json()["codigo"] == "poucos"
    await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/iniciar")).status_code == 403
    ok = await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")
    assert ok.status_code == 200 and ok.json()["estado"] == "ativo"
    # teemo não aceitou a tempo: o convite expira quando a sala começa.
    assert all(j["usuario"] != "teemo" for j in ok.json()["jogadores"])


@pytest.mark.asyncio
async def test_remover_e_passar_anfitriao(sala):
    client, p, _clock, _app = sala
    d = await _abrir(client, p, ["sasa", "teemo"])
    gid = d["id"]
    await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/remover", {"usuario": "teemo"})).status_code == 403
    r = await _post(client, p, "rizzo", f"/api/grupos/{gid}/remover", {"usuario": "teemo"})
    assert r.status_code == 200 and [j["usuario"] for j in r.json()["jogadores"]] == ["rizzo", "sasa"]
    assert (await client.get(f"/api/grupos/{gid}", headers=p["teemo"]["h"])).status_code == 404
    assert any("removido" in m["texto"] for m in r.json()["chat"])
    # Passar o anfitrião só para quem já está pronto na sala.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/anfitriao", {"usuario": "teemo"})).status_code == 404
    r = await _post(client, p, "rizzo", f"/api/grupos/{gid}/anfitriao", {"usuario": "sasa"})
    assert r.status_code == 200 and not r.json()["anfitriao"]
    assert (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()["anfitriao"]
    # O antigo anfitrião agora sai sem fechar a sala; o novo começa.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")).status_code == 403
    await _post(client, p, "lia", "/api/amigos/pedidos", {"usuario": "sasa"})  # nada a ver: só para garantir isolamento
    await _post(client, p, "sasa", f"/api/grupos/{gid}/convidar", {"usuario": "lia"})
    await _post(client, p, "lia", f"/api/grupos/{gid}/aceitar", {"personagemId": p["lia"]["c"]})
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/sair")).status_code == 200
    ver = (await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])).json()
    assert ver["estado"] == "lobby"
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/iniciar")).json()["estado"] == "ativo"


@pytest.mark.asyncio
async def test_trocar_heroi_na_sala(sala):
    client, p, clock, app = sala
    store = app.state.store
    store._db.execute("UPDATE users SET pro_ate = ? WHERE username = 'rizzo'", (clock() + 30 * 86400,))
    store._db.commit()
    segunda = (await client.post("/api/personagens", headers=p["rizzo"]["h"], json={**SHEET, "nome": "Outro"})).json()
    d = await _abrir(client, p)
    r = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/heroi", {"personagemId": segunda["id"]})
    assert r.status_code == 200 and r.json()["jogadores"][0]["nome"] == "Outro"
    alheio = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/heroi", {"personagemId": p["sasa"]["c"]})
    assert alheio.status_code == 404


@pytest.mark.asyncio
async def test_criar_ja_devolve_codigo_de_6_letras(sala):
    """Sala aberta sozinho (sem convite) já nasce com o código: o anfitrião não precisa clicar para gerar."""
    client, p, _clock, _app = sala
    d = await _abrir(client, p)
    codigo = d["codigo"]
    assert len(codigo) == 6 and codigo.isalpha() and codigo.isupper()
    assert d["codigoExpira"] > 0
    # É o mesmo que o saguão mostra e o mesmo que /codigo devolve (reusa gerar_codigo).
    assert (await client.get(f"/api/grupos/{d['id']}", headers=p["rizzo"]["h"])).json()["codigo"] == codigo
    assert (await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/codigo")).json()["codigo"] == codigo
    # O código já funciona para entrar.
    r = await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": codigo})
    assert r.status_code == 200 and r.json()["id"] == d["id"] and r.json()["codigo"] == ""
    # Com convidados também nasce com código (mesa única: fecha a primeira sala antes de abrir outra).
    await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/sair")
    d2 = await _abrir(client, p, ["sasa"])
    assert len(d2["codigo"]) == 6 and d2["codigo"] != codigo


def test_saguao_mostra_codigo_no_topo_e_motivo_do_comecar_desativado():
    from pathlib import Path

    html = Path("static/index.html").read_text(encoding="utf-8")
    grupo = Path("static/grupo.js").read_text(encoding="utf-8")
    # Código logo abaixo de "Sala de espera", antes dos assentos e do "Começar campanha".
    i_titulo = html.index('class="saguao-titulo">Sala de espera')
    i_codigo = html.index('id="saguao-codigo"')
    assert i_titulo < i_codigo < html.index('id="saguao-assentos"') < html.index('id="grupo-iniciar"')
    assert html.index('id="saguao-whatsapp"') < html.index('id="saguao-assentos"')
    # O motivo do botão desativado aparece na tela (o title não aparece no toque).
    assert 'id="grupo-iniciar-aviso"' in html and "Precisa de pelo menos" in grupo
    # Fase 4.2+4.4: o cartão da campanha, o ato e a missão abrem a mesa pela mesma função.
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    assert aventuras.count("() => abrirMesa(") == 1 and "() => abrirMesa(item.mesa, item.tituloMesa || item.titulo)" in aventuras
    assert "mesa: m.lugares >= 2 ? m.id : null" in aventuras and "mesa: proximo && proximo.roteiroId" in aventuras and "mesa: c.id" in aventuras


@pytest.mark.asyncio
async def test_codigo_da_sala_entra_e_expira(sala):
    client, p, clock, _app = sala
    d = await _abrir(client, p)
    gid = d["id"]
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/codigo")).status_code == 403  # só o anfitrião
    codigo = (await _post(client, p, "rizzo", f"/api/grupos/{gid}/codigo")).json()["codigo"]
    assert len(codigo) == 6 and codigo.isalpha() and codigo.isupper()
    # Gerar de novo enquanto vale devolve o mesmo código.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/codigo")).json()["codigo"] == codigo
    # Precisa estar logado.
    client.cookies.clear()  # sem login: o cookie HttpOnly da sessão também sai
    assert (await client.post("/api/grupos/entrar-codigo", json={"codigo": codigo})).status_code == 401
    # Entra (minúsculas e espaço valem) e já senta com o herói que serve (Fase 1d: antes ficava como convite pendente).
    r = await _post(client, p, "sasa", "/api/grupos/entrar-codigo", {"codigo": " " + codigo.lower()})
    assert r.status_code == 200 and r.json()["id"] == gid and r.json()["codigo"] == ""  # só o anfitrião vê o código
    assert r.json()["meuEstado"] == "aceito"
    assert next(j for j in r.json()["jogadores"] if j["usuario"] == "sasa")["estado"] == "aceito"
    # Entrar de novo não duplica.
    again = await _post(client, p, "sasa", "/api/grupos/entrar-codigo", {"codigo": codigo})
    assert [j["usuario"] for j in again.json()["jogadores"]] == ["rizzo", "sasa"]
    # Código errado: mensagem neutra.
    errado = await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": "ZZZZZZ"})
    assert errado.status_code == 404 and errado.json()["codigo"] == "codigo"
    # Vence em 24 h (a sala continua aberta porque alguém está nela).
    for _ in range(int(CODIGO_SEGUNDOS // (20 * 60)) + 1):
        clock.t += 20 * 60
        await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])
    vencido = await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": codigo})
    assert vencido.status_code == 404


@pytest.mark.asyncio
async def test_codigo_vence_quando_a_sala_comeca_enche_ou_fecha(sala):
    client, p, _clock, app = sala
    d = await _abrir(client, p, ["sasa"])
    gid = d["id"]
    codigo = (await _post(client, p, "rizzo", f"/api/grupos/{gid}/codigo")).json()["codigo"]
    await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")
    assert (await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": codigo})).status_code == 404
    # Fechar (anfitrião sai da sala) também vence o código.
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/sair")  # mesa única: sai da campanha antes de abrir outra sala
    d2 = await _abrir(client, p)
    codigo2 = (await _post(client, p, "rizzo", f"/api/grupos/{d2['id']}/codigo")).json()["codigo"]
    await _post(client, p, "rizzo", f"/api/grupos/{d2['id']}/sair")
    assert (await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": codigo2})).status_code == 404
    # Cheia: 8 assentos ocupados.
    store = app.state.store
    nomes = []
    for i in range(7):
        nome = f"extra{i}"
        await client.post("/api/cadastro", json={"usuario": nome, "senha": "segredo"})
        nomes.append(nome)
    d3 = await _abrir(client, p, nomes)
    codigo3 = (await _post(client, p, "rizzo", f"/api/grupos/{d3['id']}/codigo")).json()["codigo"]
    cheia = await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": codigo3})
    assert cheia.status_code == 409 and store is not None


@pytest.mark.asyncio
async def test_removido_nao_volta_pelo_mesmo_codigo(sala):
    client, p, _clock, _app = sala
    d = await _abrir(client, p)
    codigo = (await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/codigo")).json()["codigo"]
    await _post(client, p, "sasa", "/api/grupos/entrar-codigo", {"codigo": codigo})
    await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/remover", {"usuario": "sasa"})
    assert (await _post(client, p, "sasa", "/api/grupos/entrar-codigo", {"codigo": codigo})).status_code == 404
    # O anfitrião pode chamar de volta pelo nome.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/convidar", {"usuario": "sasa"})).status_code == 200


@pytest.mark.asyncio
async def test_muitas_tentativas_de_codigo_param(sala):
    client, p, _clock, _app = sala
    for _ in range(10):
        assert (await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": "QWERTY"})).status_code == 404
    assert (await _post(client, p, "teemo", "/api/grupos/entrar-codigo", {"codigo": "QWERTY"})).status_code == 429


@pytest.mark.asyncio
async def test_chat_da_sala_com_limites(sala):
    client, p, clock, _app = sala
    d = await _abrir(client, p, ["sasa"])
    gid = d["id"]
    assert (await _post(client, p, "lia", f"/api/grupos/{gid}/chat", {"texto": "oi"})).status_code == 404  # fora da sala
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/chat", {"texto": "   "})).status_code == 400
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/chat", {"texto": "x" * 301})).json()["codigo"] == "chat_longo"
    ok = await _post(client, p, "sasa", f"/api/grupos/{gid}/chat", {"texto": "bora? https://exemplo.com"})
    assert ok.status_code == 200
    msg = ok.json()["chat"][-1]
    assert msg["usuario"] == "sasa" and msg["voce"] and msg["texto"] == "bora? https://exemplo.com"  # texto puro
    for i in range(4):
        assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/chat", {"texto": f"msg {i}"})).status_code == 200
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/chat", {"texto": "mais uma"})).status_code == 200
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/chat", {"texto": "spam"})).json()["codigo"] == "chat_rapido"
    # Moderação do jogo (a mesma das ações).
    bloqueada = await _post(client, p, "sasa", f"/api/grupos/{gid}/chat", {"texto": "isso é palavrafeia"})
    assert bloqueada.status_code == 400 and bloqueada.json()["codigo"] == "moderacao"
    # Guarda só as últimas 50.
    for i in range(60):
        clock.t += 13  # fica abaixo de 5 por minuto
        await _post(client, p, "sasa" if i % 2 else "rizzo", f"/api/grupos/{gid}/chat", {"texto": f"linha {i}"})
    ver = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert len(ver["chat"]) == CHAT_GUARDAR and ver["chat"][-1]["texto"] == "linha 59"
    total = _app.state.store._db.execute("SELECT COUNT(*) FROM grupo_chat WHERE grupo_id = ?", (gid,)).fetchone()[0]
    assert total == CHAT_GUARDAR


@pytest.mark.asyncio
async def test_sala_parada_fecha_em_30_min(sala):
    client, p, clock, _app = sala
    d = await _abrir(client, p, ["sasa"])
    gid = d["id"]
    clock.t += SALA_INATIVA_SEGUNDOS - 10
    assert (await client.get("/api/amigos/avisos", headers=p["sasa"]["h"])).json()["convites"] == 1
    clock.t += 20
    assert (await client.get("/api/amigos/avisos", headers=p["sasa"]["h"])).json()["convites"] == 0
    ver = (await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])).json()
    assert ver["estado"] == "cancelado"
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})).status_code == 409


@pytest.mark.asyncio
async def test_quem_esta_na_sala_mantem_ela_aberta(sala):
    client, p, clock, _app = sala
    d = await _abrir(client, p)
    for _ in range(4):
        clock.t += 20 * 60
        assert (await client.get(f"/api/grupos/{d['id']}", headers=p["rizzo"]["h"])).json()["estado"] == "lobby"


def test_tela_tem_aba_amigos_saguao_e_aviso_de_campanha():
    from pathlib import Path

    html = Path("static/index.html").read_text(encoding="utf-8")
    amigos = Path("static/amigos.js").read_text(encoding="utf-8")
    grupo = Path("static/grupo.js").read_text(encoding="utf-8")
    css = Path("static/gravura.css").read_text(encoding="utf-8")
    assert 'data-tela="amigos"' in html and 'data-contador="amigos"' in html and 'src="/static/amigos.js' in html
    assert "Você ainda não tem amigos. Convide alguém pelo nome ou pelo código." in html
    assert 'id="campanha-rolando"' in html and "Sua mesa em grupo está rolando" in html
    assert 'id="saguao-assentos"' in html and 'id="saguao-chat-texto" maxlength="300"' in html
    assert '"Começar " + que(d)' in grupo and 'id="grupo-fim-amigos"' in html
    # Só texto: nada de innerHTML (link no chat não vira clicável) e nenhuma notificação push.
    for js in (amigos, grupo):
        assert "innerHTML" not in js and "Notification" not in js and "serviceWorker" not in js
    assert "/api/amigos/avisos" in amigos and "/api/grupos/entrar-codigo" in amigos and "?sala=" in grupo
    assert "/iniciar" in grupo  # começa pela rota que já existia
    # Barra de baixo do celular com uma coluna por aba.
    abas = html.split('class="lobby-abas"')[1].split("</div>")[0].count('role="tab"')
    assert abas == 5 and f"#lobby .lobby-abas {{ display: grid; grid-template-columns: repeat({abas}, minmax(0, 1fr))" in css


def test_abrir_sala_mostra_erro_junto_do_botao_e_leva_para_a_sala_aberta():
    """Erro ao abrir a sala (limite de mesas, herói adormecido) aparecia só na linha de status do topo,
    fora da tela: parecia que "nada acontecia". Agora aparece junto do botão, com atalho para a sala aberta."""
    from pathlib import Path

    html = Path("static/index.html").read_text(encoding="utf-8")
    aventuras = Path("static/aventuras.js").read_text(encoding="utf-8")
    # Fase 4.2+4.4: a mesa abre em Aventuras, e o erro aparece ali.
    painel = html.split('id="aventuras-painel"')[1].split("<!-- fim de Aventuras -->")[0]
    assert 'id="mesa-erro" class="mesa-erro" role="alert"' in painel and "Criar sala" not in html
    erro = aventuras.split("function erroDaMesa")[1].split("\n}\n")[0]
    assert 'scrollIntoView({ block: "center" })' in erro
    assert '"mesas_abertas"' in aventuras and "Ir para minha sala aberta" in aventuras
    # Herói adormecido fica fora da escolha: no "Jogando com" e no convite.
    assert "!f.adormecido" in aventuras.split("function heroi()")[1].split("\n}\n")[0]
    grupo = Path("static/grupo.js").read_text(encoding="utf-8")
    assert "!f.adormecido" in grupo.split("function cartao(m)")[1].split("\n  }\n")[0]


@pytest.mark.asyncio
async def test_limite_de_salas_devolve_codigo_mesas_abertas(sala):
    client, p, _clock, _app = sala
    await _abrir(client, p)  # mesa única: uma já é o limite (eram 3 salas)
    r = await client.post("/api/grupos", headers=p["rizzo"]["h"],
                          json={"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": []})
    assert r.status_code == 409 and r.json()["codigo"] == "mesas_abertas"
    # A lista traz as salas que ele abriu, para a tela oferecer "Ir para minha sala aberta".
    mesas = (await client.get("/api/grupos", headers=p["rizzo"]["h"])).json()["mesas"]
    assert any(m["estado"] == "lobby" and m["anfitriao"] for m in mesas)
