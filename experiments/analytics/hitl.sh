#!/usr/bin/env bash
# Arranca el etiquetado HITL en Streamlit con la misma identidad del portal.
#
# El hash del revisor sale de la sal del despliegue (Pulumi, stack dev), la
# misma que usa la API; nunca de la sal del .env local, que es otra. El
# correo se lee de experiments/analytics/.env.hitl (fuera de git):
#
#   HITL_REVIEWER_EMAIL=tu-correo@dominio
#
# Uso, desde experiments/analytics:  ./hitl.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here"

if [[ -z "${HITL_REVIEWER_EMAIL:-}" && -f .env.hitl ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env.hitl
  set +a
fi
if [[ -z "${HITL_REVIEWER_EMAIL:-}" ]]; then
  echo "Falta HITL_REVIEWER_EMAIL (en el entorno o en .env.hitl)." >&2
  exit 1
fi

USER_HASH_SALT="$(cd ../../infra && pulumi config get user_hash_salt --stack dev 2>/dev/null)"
if [[ -z "$USER_HASH_SALT" ]]; then
  echo "No se pudo leer user_hash_salt de Pulumi (stack dev)." >&2
  exit 1
fi
export HITL_REVIEWER_EMAIL USER_HASH_SALT

exec uv run streamlit run src/voc_analytics/annotation/app.py -- --hitl
