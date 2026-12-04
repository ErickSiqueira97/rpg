from app.config import load_dotenv
from app.factory import create_app

load_dotenv()
app = create_app()


def main() -> None:
    import uvicorn

    settings = app.state.settings
    # timeout_keep_alive acima do tempo ocioso do proxy: ver Settings.keep_alive_seconds.
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=False,
                timeout_keep_alive=settings.keep_alive_seconds)


if __name__ == "__main__":
    main()
