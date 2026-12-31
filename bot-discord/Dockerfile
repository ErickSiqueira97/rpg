# Bot do Discord (narrador da mesa) — imagem pro app próprio no EasyPanel, no VPS ao lado do jogo.
# A voz do Discord exige UDP: por isso o bot mora no VPS (saída direta), não na VM de orquestração.
FROM python:3.12-slim

# ffmpeg = quem toca os MP3 da narração (FFmpegPCMAudio); libopus0 = a voz do Discord (libopus.so.0).
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg libopus0 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py chamada.py jogo.py frases.py comandos.py narracao.py ./
RUN mkdir -p audio

# Sem .env dentro da imagem: as variáveis vêm do painel do EasyPanel
# (o bot lê o ambiente; o .env local é só pro desenvolvimento nesta VM).
ENV PYTHONUNBUFFERED=1
CMD ["python", "bot.py"]
