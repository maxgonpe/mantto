#!/usr/bin/env bash

set -euo pipefail

# Imagen a desplegar (debe existir localmente)
# Si usas docker-compose, la imagen se llama: mantto-mantto:latest
IMAGE_NAME="${IMAGE_NAME:-mantto-mantto:latest}"

# Nombre del contenedor
CONTAINER_NAME="mantto"

# Requiere jq para procesar inspect JSON
if ! command -v jq >/dev/null 2>&1; then
  echo "❌ Se requiere 'jq' para ejecutar este script. Instálalo y vuelve a intentar."
  echo "   En Ubuntu/Debian: sudo apt-get install jq"
  exit 1
fi

echo "🔍 Buscando contenedor: $CONTAINER_NAME"

# Verifica que el contenedor exista
if ! docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
  echo "⚠️  El contenedor '$CONTAINER_NAME' no existe."
  echo "   Primero debes crearlo con: docker compose -f docker-compose.prod.yml up -d"
  exit 1
fi

# Verifica que la imagen exista
if ! docker image inspect "$IMAGE_NAME" >/dev/null 2>&1; then
  echo "❌ La imagen '$IMAGE_NAME' no existe localmente."
  echo "   Construye la imagen primero con: docker compose -f docker-compose.prod.yml build"
  exit 1
fi

echo "📦 Imagen encontrada: $IMAGE_NAME"
echo "🔄 Actualizando contenedor: $CONTAINER_NAME"

# Obtiene configuración actual
inspect_json="$(docker inspect "$CONTAINER_NAME")"

# Env vars a archivo (preserva DB_*, SECRET_KEY, ALLOWED_HOSTS, etc.)
env_file="/tmp/${CONTAINER_NAME}_env_$$.env"
echo "$inspect_json" | jq -r '.[0].Config.Env // [] | .[]' > "$env_file"

# Labels a archivo (evita problemas con backticks en reglas Traefik)
labels_file="/tmp/${CONTAINER_NAME}_labels_$$.txt"
echo "$inspect_json" | jq -r '.[0].Config.Labels // {} | to_entries | .[] | "\(.key)=\(.value)"' > "$labels_file"

# Volúmenes bind
BIND_FLAGS="$(echo "$inspect_json" | jq -r '.[0].HostConfig.Binds // [] | map("-v " + .) | join(" ")')"

# Puertos publicados
PORT_FLAGS="$(echo "$inspect_json" | jq -r '
  .[0].HostConfig.PortBindings // {} 
  | to_entries 
  | map(. as $p | ($p.value[] | "-p "
      + (if (.HostIp!=null and .HostIp!="") then .HostIp+":" else "" end)
      + (.HostPort // "") + ":" + $p.key))
  | join(" ")')"

# Política de restart
RESTART_NAME="$(echo "$inspect_json" | jq -r '.[0].HostConfig.RestartPolicy.Name // ""')"
if [[ -n "$RESTART_NAME" && "$RESTART_NAME" != "no" ]]; then
  RESTART_FLAG="--restart $RESTART_NAME"
else
  RESTART_FLAG=""
fi

# Redes: primaria = primera encontrada; conectar al resto luego
PRIMARY_NET="$(echo "$inspect_json" | jq -r '.[0].NetworkSettings.Networks | keys[0] // ""')"
if [[ -z "$PRIMARY_NET" ]]; then
  PRIMARY_NET="traefik_default"
fi

mapfile -t EXTRA_NETS < <(echo "$inspect_json" | jq -r --arg p "$PRIMARY_NET" '.[0].NetworkSettings.Networks | keys | map(select(. != $p)) | .[]?')

echo "🛑 Deteniendo $CONTAINER_NAME..."
docker stop "$CONTAINER_NAME" >/dev/null 2>&1 || true

echo "🧹 Eliminando $CONTAINER_NAME..."
docker rm "$CONTAINER_NAME" >/dev/null 2>&1 || true

echo "🚀 Recreando $CONTAINER_NAME con imagen: $IMAGE_NAME"

# shellcheck disable=SC2086
docker run -d \
  --name "$CONTAINER_NAME" \
  --network "$PRIMARY_NET" \
  $RESTART_FLAG \
  --env-file "$env_file" \
  --label-file "$labels_file" \
  $BIND_FLAGS \
  $PORT_FLAGS \
  "$IMAGE_NAME" >/dev/null

# Conectar redes adicionales (si existían)
if [[ ${#EXTRA_NETS[@]} -gt 0 ]]; then
  for net in "${EXTRA_NETS[@]}"; do
    echo "🔗 Conectando red extra: $net"
    docker network connect "$net" "$CONTAINER_NAME" >/dev/null 2>&1 || true
  done
fi

# Limpieza de archivos temporales
rm -f "$env_file" "$labels_file" || true

echo ""
echo "✅ $CONTAINER_NAME recreado y apuntando a la nueva imagen."
echo "   Las migraciones y collectstatic se ejecutarán vía ENTRYPOINT al iniciar."
echo ""
echo "📋 Verifica los logs con: docker logs -f $CONTAINER_NAME"
echo ""

