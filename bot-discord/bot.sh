#!/bin/sh
# Liga, desliga e confere o bot do Discord (processo supervisionado simples, com pid e log na pasta).
# Uso: ./bot.sh start|stop|status|log
cd "$(dirname "$0")" || exit 1
PID=bot.pid
LOG=bot.log
PY=.venv/bin/python

case "${1:-status}" in
  start)
    [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null && { echo "já está rodando (pid $(cat "$PID"))"; exit 0; }
    [ -x "$PY" ] || { echo "sem .venv — rode: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"; exit 1; }
    nohup "$PY" bot.py >>"$LOG" 2>&1 &
    echo $! >"$PID"
    echo "bot iniciado (pid $(cat "$PID")); log em $LOG"
    ;;
  stop)
    [ -f "$PID" ] && kill "$(cat "$PID")" 2>/dev/null && echo "bot parado" || echo "não estava rodando"
    rm -f "$PID"
    ;;
  status)
    if [ -f "$PID" ] && kill -0 "$(cat "$PID")" 2>/dev/null; then echo "rodando (pid $(cat "$PID"))"; else echo "parado"; fi
    ;;
  log)
    tail -n 40 "$LOG"
    ;;
  *)
    echo "uso: $0 start|stop|status|log"; exit 1
    ;;
esac
