"""Cartão 147, parte 2: o link da sala de cada jogador pronto.

As 9 decisões: só quem está pronto (aceito) compartilha; bloqueio conferido contra todos os sentados, com a mensagem
neutra; um token por pessoa; o link vencido renasce quando um pronto abre a sala, e o anfitrião gera um link novo que
invalida os antigos; quem saiu não volta pelo link; sala cheia vira "Sala cheia" para todos; os textos pedem link
novo "a alguém da mesa", e a mesa encerrada tem o texto dela; qualquer pronto aponta o !narrar do Discord.
"""

from pathlib import Path

import httpx
import pytest

from app.config import Settings
from app.factory import create_app
from app.grupo import LINK_SEGUNDOS
from app.link_sala import LINK_ENCERROU, LINK_FECHOU, LINK_NEUTRO, LINK_VENCIDO

SHEET = {
    "nome": "", "origem": "Porto", "arquetipo": "Errante", "conceito": "",
    "atributos": {name: 6 for name in ("forca", "agilidade", "vigor", "percepcao", "intelecto", "essencia")},
}
HISTORIA = "grupo-corvo-marinho"
NOMES = ("rizzo", "sasa", "teemo", "lia", "vex")


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


@pytest.fixture
async def mesa(tmp_path):
    clock = Clock()
    app = create_app(Settings(database_path=str(tmp_path / "rpg.sqlite"), fake=True), now=clock)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        p = {}
        for name in NOMES:
            token = (await client.post("/api/cadastro", json={"usuario": name, "senha": "segredo"})).json()["token"]
            h = {"Authorization": f"Bearer {token}"}
            ficha = (await client.post("/api/personagens", headers=h, json={**SHEET, "nome": name.title()})).json()
            p[name] = {"h": h, "c": ficha["id"]}
        yield client, p, clock, app
    app.state.store.close()


async def _post(client, p, quem, caminho, corpo=None):
    return await client.post(caminho, headers=p[quem]["h"], json=corpo or {})


async def _ver(client, p, quem, gid):
    return (await client.get(f"/api/grupos/{gid}", headers=p[quem]["h"])).json()


async def _entrar(client, p, quem, token):
    return await _post(client, p, quem, "/api/salas/entrar", {"token": token})


async def _abrir(client, p, convidados=()):
    """A sala do rizzo, com ele já sentado pelo próprio convite (cartão 147, parte 1)."""
    r = await _post(client, p, "rizzo", "/api/grupos",
                    {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"], "convidados": list(convidados)})
    assert r.status_code == 200, r.text
    r = await _post(client, p, "rizzo", f"/api/grupos/{r.json()['id']}/aceitar", {"personagemId": p["rizzo"]["c"]})
    assert r.status_code == 200, r.text
    return r.json()


def _neutro(r) -> bool:
    return r.status_code == 404 and r.json()["codigo"] == "link" and r.json()["mensagem"] == LINK_NEUTRO


@pytest.mark.asyncio
async def test_cada_pronto_tem_o_proprio_link_e_o_pendente_nenhum(mesa):
    client, p, _clock, _app = mesa
    d = await _abrir(client, p, ["sasa", "teemo"])
    gid, do_anfitriao = d["id"], d["link"]
    assert do_anfitriao
    # Convidado pendente (ainda não escolheu o herói) não compartilha.
    assert (await _ver(client, p, "sasa", gid))["link"] == ""
    aceito = await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})
    link_sasa = aceito.json()["link"]
    # Pronto: tem o próprio token, diferente do anfitrião, e ele não muda de uma olhada para outra.
    assert link_sasa and link_sasa != do_anfitriao and aceito.json()["linkExpira"] > 0
    assert (await _ver(client, p, "sasa", gid))["link"] == link_sasa
    assert (await _ver(client, p, "rizzo", gid))["link"] == do_anfitriao
    assert (await _ver(client, p, "teemo", gid))["link"] == ""


@pytest.mark.asyncio
async def test_anfitriao_compartilha_antes_de_sentar(mesa):
    """Cartão 332: o print do Erick era o anfitrião com o próprio convite aberto e sem "Copiar link"."""
    client, p, _clock, _app = mesa
    r = await _post(client, p, "rizzo", "/api/grupos", {"historiaId": HISTORIA, "personagemId": p["rizzo"]["c"]})
    d = r.json()
    assert d["meuEstado"] == "convidado" and d["link"] and d["linkExpira"] > 0
    entrou = await _entrar(client, p, "sasa", d["link"])
    assert entrou.status_code == 200 and entrou.json()["id"] == d["id"] and entrou.json()["meuEstado"] == "aceito"
    # O mesmo token segue depois que ele senta: quem já recebeu o link não perde nada.
    aceito = await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/aceitar", {"personagemId": p["rizzo"]["c"]})
    assert aceito.json()["link"] == d["link"]
    # Convidado que não é o anfitrião segue sem link até sentar (decisão 1 do cartão 147).
    await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/convidar", {"usuario": "teemo"})
    assert (await _ver(client, p, "teemo", d["id"]))["link"] == ""


@pytest.mark.asyncio
async def test_link_do_convidado_senta_uma_terceira_pessoa(mesa):
    client, p, _clock, _app = mesa
    gid = (await _abrir(client, p))["id"]
    link_sasa = (await _entrar(client, p, "sasa", (await _ver(client, p, "rizzo", gid))["link"])).json()["link"]
    r = await _entrar(client, p, "teemo", link_sasa)
    assert r.status_code == 200 and r.json()["id"] == gid and r.json()["meuEstado"] == "aceito"
    assert [j["usuario"] for j in r.json()["jogadores"]] == ["rizzo", "sasa", "teemo"]
    # E o link de quem entrou por ele já é outro, dele.
    assert r.json()["link"] not in {"", link_sasa}


@pytest.mark.asyncio
async def test_bloqueio_contra_um_convidado_sentado_barra_com_a_mensagem_neutra(mesa):
    client, p, _clock, _app = mesa
    d = await _abrir(client, p)
    gid = d["id"]
    await _entrar(client, p, "sasa", d["link"])
    # Teemo bloqueou a Sasa (não o anfitrião): nem o link da Sasa nem o do anfitrião o sentam.
    assert (await _post(client, p, "teemo", "/api/amigos/bloquear", {"usuario": "sasa"})).status_code == 200
    link_sasa = (await _ver(client, p, "sasa", gid))["link"]
    for token in (link_sasa, d["link"]):
        assert _neutro(await _entrar(client, p, "teemo", token))
    assert [j["usuario"] for j in (await _ver(client, p, "rizzo", gid))["jogadores"]] == ["rizzo", "sasa"]
    # Ao contrário também: quem foi bloqueado por alguém sentado não entra.
    assert (await _post(client, p, "sasa", "/api/amigos/bloquear", {"usuario": "lia"})).status_code == 200
    assert _neutro(await _entrar(client, p, "lia", d["link"]))
    # Quem não tem bloqueio com ninguém da mesa entra pelo mesmo link.
    assert (await _entrar(client, p, "vex", d["link"])).status_code == 200


@pytest.mark.asyncio
async def test_quem_saiu_nao_volta_e_o_link_dele_morre(mesa):
    client, p, _clock, _app = mesa
    d = await _abrir(client, p)
    gid = d["id"]
    await _entrar(client, p, "sasa", d["link"])
    link_sasa = (await _ver(client, p, "sasa", gid))["link"]
    assert (await _post(client, p, "sasa", f"/api/grupos/{gid}/sair")).status_code == 200
    # Saiu: não volta por link nenhum, nem pelo do anfitrião.
    assert _neutro(await _entrar(client, p, "sasa", d["link"]))
    # O link dela morreu junto: não senta mais ninguém.
    assert _neutro(await _entrar(client, p, "teemo", link_sasa))
    # O assento dela é reusado (outra pessoa entra) e ela continua sem voltar pelo link.
    assert (await _entrar(client, p, "teemo", d["link"])).status_code == 200
    assert _neutro(await _entrar(client, p, "sasa", d["link"]))
    # Recusar o convite conta como sair.
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "lia"})
    await _post(client, p, "lia", f"/api/grupos/{gid}/sair")
    assert _neutro(await _entrar(client, p, "lia", d["link"]))
    # O anfitrião pode chamar de novo pelo nome; aí ela senta como qualquer convidado.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})).status_code == 200
    r = await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})
    assert r.status_code == 200 and r.json()["meuEstado"] == "aceito"


@pytest.mark.asyncio
async def test_link_vencido_de_um_pronto_renasce_ao_abrir_o_saguao(mesa):
    client, p, clock, _app = mesa
    d = await _abrir(client, p)
    gid = d["id"]
    await _entrar(client, p, "sasa", d["link"])
    velho = (await _ver(client, p, "sasa", gid))["link"]
    # 24 h depois (a sala segue aberta porque o anfitrião está nela), o link da Sasa venceu.
    for _ in range(int(LINK_SEGUNDOS // (20 * 60)) + 1):
        clock.t += 20 * 60
        await client.get(f"/api/grupos/{gid}", headers=p["rizzo"]["h"])
    vencido = await _entrar(client, p, "teemo", velho)
    assert vencido.status_code == 410 and vencido.json()["mensagem"] == LINK_VENCIDO
    # Ela abre a sala: o link renasce, novo e valendo, sem clique.
    vista = await _ver(client, p, "sasa", gid)
    assert vista["link"] and vista["link"] != velho and vista["linkExpira"] > clock.t
    r = await _entrar(client, p, "teemo", vista["link"])
    assert r.status_code == 200 and r.json()["meuEstado"] == "aceito"


@pytest.mark.asyncio
async def test_gerar_novo_link_invalida_todos_os_antigos(mesa):
    client, p, _clock, _app = mesa
    d = await _abrir(client, p)
    gid, velho = d["id"], d["link"]
    await _entrar(client, p, "sasa", velho)
    link_sasa = (await _ver(client, p, "sasa", gid))["link"]
    # Só o anfitrião gera.
    negado = await _post(client, p, "sasa", f"/api/grupos/{gid}/novo-link")
    assert negado.status_code == 403 and negado.json()["codigo"] == "anfitriao"
    r = await _post(client, p, "rizzo", f"/api/grupos/{gid}/novo-link")
    assert r.status_code == 200
    novo = r.json()["link"]
    assert novo and novo not in {velho, link_sasa}
    assert any(m["sistema"] and m["texto"] == "O anfitrião gerou um link novo para a sala. O link antigo não vale mais."
               for m in r.json()["chat"])
    # O antigo do anfitrião e o da Sasa param de valer na hora; quem já está na sala não sai.
    assert _neutro(await _entrar(client, p, "teemo", velho))
    assert _neutro(await _entrar(client, p, "teemo", link_sasa))
    assert [j["usuario"] for j in (await _ver(client, p, "rizzo", gid))["jogadores"]] == ["rizzo", "sasa"]
    # A Sasa ganha um link novo dela ao abrir a sala; o novo do anfitrião senta gente.
    assert (await _ver(client, p, "sasa", gid))["link"] not in {"", link_sasa, novo}
    assert (await _entrar(client, p, "teemo", novo)).status_code == 200
    # Depois de começar, não se gera mais.
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/novo-link")).status_code == 409


@pytest.mark.asyncio
async def test_bot_do_discord_aceita_o_link_de_qualquer_pronto(mesa):
    client, p, clock, app = mesa
    d = await _abrir(client, p)
    gid = d["id"]
    await _entrar(client, p, "sasa", d["link"])
    link_sasa = (await _ver(client, p, "sasa", gid))["link"]
    grupos = app.state.grupos
    assert grupos.resolver_mesa(link_sasa) == gid and grupos.resolver_mesa(d["link"]) == gid
    # Em jogo também vale (a narração é pedida com a partida rolando).
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")
    assert grupos.resolver_mesa(link_sasa) == gid
    # Vencido ou que não existe: não é mesa nenhuma.
    assert grupos.resolver_mesa("x" * 24) is None
    clock.t += LINK_SEGUNDOS + 1
    assert grupos.resolver_mesa(link_sasa) is None


@pytest.mark.asyncio
async def test_bot_do_discord_recusa_o_link_de_quem_saiu(mesa):
    """Veredito do Bambu (CB19, caso 8.2): o link morre com o dono também no !narrar, no saguão e em jogo."""
    client, p, _clock, app = mesa
    grupos = app.state.grupos
    d = await _abrir(client, p)
    gid = d["id"]
    await _entrar(client, p, "sasa", d["link"])
    link_sasa = (await _ver(client, p, "sasa", gid))["link"]
    await _post(client, p, "sasa", f"/api/grupos/{gid}/sair")
    assert grupos.resolver_mesa(link_sasa) is None
    # Em jogo: quem saiu da partida também perde o link; o de quem segue na mesa continua valendo.
    await _entrar(client, p, "teemo", d["link"])
    link_teemo = (await _ver(client, p, "teemo", gid))["link"]
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")).status_code == 200
    assert grupos.resolver_mesa(link_teemo) == gid
    await _post(client, p, "teemo", f"/api/grupos/{gid}/sair")
    assert grupos.resolver_mesa(link_teemo) is None and grupos.resolver_mesa(d["link"]) == gid


@pytest.mark.asyncio
async def test_textos_do_link_pedem_a_alguem_da_mesa_e_a_mesa_encerrada_tem_o_dela(mesa):
    client, p, clock, app = mesa
    inexistente = await _entrar(client, p, "teemo", "y" * 24)
    assert _neutro(inexistente) and "a alguém da mesa" in inexistente.json()["mensagem"]
    d = await _abrir(client, p)
    gid = d["id"]
    await _entrar(client, p, "sasa", d["link"])
    # A Sasa mantém a sala aberta; o anfitrião não abre a sala nesse tempo, então o link dele ainda não renasceu.
    for _ in range(int(LINK_SEGUNDOS // (20 * 60)) + 1):
        clock.t += 20 * 60
        await client.get(f"/api/grupos/{gid}", headers=p["sasa"]["h"])
    vencido = await _entrar(client, p, "teemo", d["link"])
    assert vencido.status_code == 410 and vencido.json()["codigo"] == "link_vencido"
    assert "a alguém da mesa" in vencido.json()["mensagem"]
    # Mesa encerrada: o texto próprio dela, não o de "já começou".
    novo = (await _ver(client, p, "rizzo", gid))["link"]
    assert novo != d["link"]
    await _post(client, p, "rizzo", f"/api/grupos/{gid}/iniciar")
    with app.state.store._lock, app.state.store._db:
        app.state.store._db.execute("UPDATE grupos SET state = 'encerrado' WHERE id = ?", (gid,))
    encerrada = await _entrar(client, p, "teemo", novo)
    assert encerrada.status_code == 410 and encerrada.json()["codigo"] == "link_fechou"
    assert encerrada.json()["mensagem"] == LINK_ENCERROU and "encerrou" in LINK_ENCERROU and "a alguém da mesa" in LINK_ENCERROU


@pytest.mark.asyncio
async def test_sala_fechada_antes_de_comecar_tem_o_texto_do_roteiro(mesa):
    """Veredito do Bambu (CB10): a sala que fechou no saguão diz "Essa sala fechou...", não o texto da mesa encerrada."""
    client, p, _clock, _app = mesa
    d = await _abrir(client, p)
    await _entrar(client, p, "sasa", d["link"])
    link_sasa = (await _ver(client, p, "sasa", d["id"]))["link"]
    await _post(client, p, "rizzo", f"/api/grupos/{d['id']}/sair")  # o anfitrião sai do saguão: a sala fecha
    for token in (d["link"], link_sasa):
        r = await _entrar(client, p, "teemo", token)
        assert r.status_code == 410 and r.json()["codigo"] == "link_fechou"
        assert r.json()["mensagem"] == LINK_FECHOU == "Essa sala fechou. Peça um link novo para quem abriu a sala."


@pytest.mark.asyncio
async def test_link_de_quem_saiu_e_foi_chamado_de_novo_so_vale_depois_que_ele_aceita(mesa):
    """Veredito do Bambu (caso 3.2): o link de quem não está pronto na mesa não senta ninguém nem deixa recado."""
    client, p, _clock, _app = mesa
    d = await _abrir(client, p)
    gid = d["id"]
    await _entrar(client, p, "sasa", d["link"])
    link_sasa = (await _ver(client, p, "sasa", gid))["link"]
    await _post(client, p, "sasa", f"/api/grupos/{gid}/sair")
    # Chamada de novo pelo nome, a Sasa volta como convidada (sem link): o token velho dela segue morto.
    assert (await _post(client, p, "rizzo", f"/api/grupos/{gid}/convidar", {"usuario": "sasa"})).status_code == 200
    assert (await _ver(client, p, "sasa", gid))["link"] == ""
    assert _neutro(await _entrar(client, p, "teemo", link_sasa))
    vista = await _ver(client, p, "rizzo", gid)
    assert [j["usuario"] for j in vista["jogadores"]] == ["rizzo", "sasa"]
    assert not any(m["sistema"] and "entrou pelo link" in m["texto"] and "Teemo" in m["texto"] for m in vista["chat"])
    # Depois que ela aceita, o link dela volta a valer.
    await _post(client, p, "sasa", f"/api/grupos/{gid}/aceitar", {"personagemId": p["sasa"]["c"]})
    r = await _entrar(client, p, "teemo", (await _ver(client, p, "sasa", gid))["link"])
    assert r.status_code == 200 and r.json()["meuEstado"] == "aceito"


def test_tela_link_de_qualquer_pronto_sala_cheia_e_gerar_novo_link():
    html = Path("static/index.html").read_text(encoding="utf-8")
    grupo = Path("static/grupo.js").read_text(encoding="utf-8")
    linha = html[html.index('<p id="saguao-convites"'):]
    linha = linha[:linha.index("</p>")]
    # "Gerar novo link" na mesma linha do link, em contorno, escondido até a tela decidir.
    assert '<button type="button" id="saguao-novo-link" class="botao-contorno saguao-novo-link" hidden>Gerar novo link</button>' in linha
    # O link vem do servidor para quem pode ver; a tela não exige mais ser o anfitrião.
    assert 'const link = d.link ? location.origin + "/?sala=" + encodeURIComponent(d.link) : "";' in grupo
    assert "d.anfitriao && d.link ?" not in grupo
    # Sala cheia: "Sala cheia", desligado, sem WhatsApp; o "Gerar novo link" é só do anfitrião.
    assert 'copiar.textContent' not in grupo and 'cheia ? "Sala cheia" : "Copiar link"' in grupo
    assert "copiar.disabled = cheia;" in grupo and '$("#saguao-whatsapp").hidden = !link || cheia;' in grupo
    assert '$("#saguao-novo-link").hidden = !d.anfitriao;' in grupo
    assert 'titulo: "Gerar um link novo?"' in grupo and 'post("/novo-link")' in grupo
    assert 'say("Link novo gerado. O antigo não vale mais.")' in grupo


@pytest.mark.asyncio
async def test_453_link_revogado_nao_impede_reconvite_pelo_nome(mesa):
    client, p, clock, _ = mesa
    d = await _abrir(client, p, ["sasa"])
    url = "/api/grupos/" + d["id"]
    assert (await _post(client, p, "rizzo", url + "/novo-link")).status_code == 200
    assert _neutro(await _entrar(client, p, "sasa", d["link"]))
    clock.t += 61
    assert (await _post(client, p, "rizzo", url + "/convidar", {"usuario": "sasa"})).status_code == 200
    r = await _post(client, p, "sasa", url + "/aceitar", {"personagemId": p["sasa"]["c"]})
    assert r.status_code == 200 and r.json()["meuEstado"] == "aceito"
