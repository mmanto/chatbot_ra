#!/usr/bin/env bash
set -euo pipefail

# Publica chatbot_ra en el VPS de l-uploader.
#
# Requisitos:
#   - tar y ssh en la máquina local
#   - acceso sudo sin contraseña en el VPS (para crear /opt/chatbot_ra)
#   - el stack de l-uploader levantado, con la red `luploader_internal`
#   - las entradas de `chra.elatech.io` / `apichra.elatech.io` en
#     `l-uploader/caddy_templates/proxy_hosts.json`
#
# Uso:
#   VPS=mmanto@89.116.111.245 ./deploy/l-uploader/deploy.sh
#   PUBLIC_URL=https://chra.elatech.io VPS=... ./deploy/l-uploader/deploy.sh

VPS="${VPS:-mmanto@89.116.111.245}"
APP_DIR="${APP_DIR:-/opt/chatbot_ra}"
PUBLIC_URL="${PUBLIC_URL:-https://chra.elatech.io}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

echo "==> Preparando $VPS:$APP_DIR"
ssh "$VPS" "sudo mkdir -p '$APP_DIR' && sudo chown \$(id -u):\$(id -g) '$APP_DIR'"

echo "==> Copiando chatbot_ra"
# Se limpia el destino salvo .env/.operator-password para que no queden restos
# de versiones anteriores. El volumen de PostgreSQL vive en Docker, no acá.
ssh "$VPS" "cd '$APP_DIR' && find . -mindepth 1 -maxdepth 1 \
  ! -name '.env' ! -name '.operator-password' -exec rm -rf {} +"
tar -C "$ROOT" \
  --exclude='.git' \
  --exclude='node_modules' \
  --exclude='.next' \
  --exclude='__pycache__' \
  --exclude='.pytest_cache' \
  --exclude='.env' \
  --exclude='.operator-password' \
  -czf - . | ssh "$VPS" "tar -xzf - -C '$APP_DIR'"

echo "==> Asegurando .env"
ssh "$VPS" "APP_DIR='$APP_DIR' PUBLIC_URL='$PUBLIC_URL' bash -s" <<'REMOTE'
set -euo pipefail
cd "$APP_DIR"
if [ ! -f .env ]; then
  POSTGRES_PASSWORD="$(openssl rand -hex 16)"
  JWT_SECRET="$(openssl rand -hex 32)"
  OPERATOR_PASSWORD="$(openssl rand -base64 24 | tr -d '/+=' | cut -c1-24)"
  cat > .env <<EOF
POSTGRES_USER=postgres
POSTGRES_PASSWORD=$POSTGRES_PASSWORD
POSTGRES_DB=chatbot_ra
API_PORT=8001
APP_PUBLIC_URL=$PUBLIC_URL
WEB_PORT=3001
JWT_SECRET=$JWT_SECRET
JWT_EXPIRES_MIN=480
OPERATOR_EMAIL=operador@elatech.io
OPERATOR_PASSWORD=$OPERATOR_PASSWORD
DB_HOST_PORT=5433
EOF
  printf '%s\n' "$OPERATOR_PASSWORD" > .operator-password
  chmod 600 .env .operator-password
fi
REMOTE

echo "==> Construyendo y levantando"
ssh "$VPS" "cd '$APP_DIR' && docker compose -f docker-compose.yaml -f docker-compose.luploader.yml up -d --build"

echo "==> Estado"
ssh "$VPS" "cd '$APP_DIR' && docker compose -f docker-compose.yaml -f docker-compose.luploader.yml ps"

echo "==> Listo. Credenciales del operador en $VPS:$APP_DIR/.operator-password"
