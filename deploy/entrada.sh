#!/bin/sh
# Entrada do container. Desde 11/12 o app roda sem root (usuário rpg), mas o banco SQLite que já estava no
# volume foi criado pelo root e ficava "readonly database" para o rpg: o app não subia. Aqui, ainda como
# root, a pasta do banco e os arquivos dele (banco, -wal, -shm) passam a ser do rpg; só eles, sem mexer no
# código. Depois o processo troca para o rpg e segue sem root.
set -e
if [ "$(id -u)" = "0" ]; then
  banco="${DATABASE_PATH:-/app/persist/rpg.sqlite}"
  case "$banco" in /*) ;; *) banco="/app/$banco" ;; esac
  pasta="$(dirname "$banco")"
  mkdir -p "$pasta"
  chown rpg:rpg "$pasta"
  for arquivo in "$banco" "$banco-wal" "$banco-shm" "$banco-journal"; do
    if [ -e "$arquivo" ]; then chown rpg:rpg "$arquivo"; fi
  done
  exec setpriv --reuid=rpg --regid=rpg --init-groups "$@"
fi
exec "$@"
