from app.config import load_dotenv
from app.factory import create_app

load_dotenv()
app = create_app()


def main() -> None:
    import uvicorn

    settings = app.state.settings
    # timeout_keep_alive acima do tempo ocioso do proxy: ver Settings.keep_alive_seconds.
    # proxy_headers: o IP do jogador vem do X-Forwarded-For, mas só quando o pedido chega de um IP
    # de RPG_PROXY_IPS (o proxy reverso). Sem isso, todo jogador teria o IP do proxy no limite de login.
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=False,
                timeout_keep_alive=settings.keep_alive_seconds,
                proxy_headers=True, forwarded_allow_ips=settings.proxy_ips)


if __name__ == "__main__":
    main()
