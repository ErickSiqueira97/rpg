FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    DATABASE_PATH=/app/persist/rpg.sqlite

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Usuário sem root: o código fica com o root (só leitura para o app); o app só escreve no volume do banco.
RUN useradd --system --uid 10001 --home-dir /app --shell /usr/sbin/nologin rpg

COPY app ./app
COPY static ./static
COPY data ./data
COPY deploy/entrada.sh /usr/local/bin/entrada.sh

RUN chmod 755 /usr/local/bin/entrada.sh && mkdir -p /app/persist && chown rpg:rpg /app/persist

EXPOSE 8000

# Saúde pela própria rota do app, com o Python que já está na imagem (nada a mais instalado).
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/api/saude', timeout=4)"]

# A entrada começa como root só para passar o banco do volume para o rpg (bancos antigos eram do root)
# e troca para o rpg antes de subir o app: o jogo continua rodando sem root.
ENTRYPOINT ["/usr/local/bin/entrada.sh"]
CMD ["python", "-m", "app.main"]
