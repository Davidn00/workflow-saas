#!/usr/bin/env bash
# Actualiza WorkFlow SaaS en la EC2.  Uso: deploy.sh <sha> <carpeta_con_archivos_nuevos>
set -Eeuo pipefail
umask 077

NEW_TAG="${1:?Falta el SHA}"
SRC="${2:?Falta la carpeta de origen}"
FILES=(docker-compose.production.yml Caddyfile)

die() { echo "ERROR: $*"; exit 1; }

# 1. Localizar la instalación real a partir del contenedor Caddy en marcha.
CADDY=$(docker ps -q --filter label=com.docker.compose.service=caddy)
[ "$(wc -w <<<"$CADDY")" -eq 1 ] || die "Se esperaba exactamente un contenedor Caddy en marcha."
label() { docker inspect -f "{{index .Config.Labels \"$1\"}}" "$CADDY"; }
PROJECT=$(label com.docker.compose.project) # Mantiene los mismos volúmenes (datos)
APP_DIR=$(label com.docker.compose.project.working_dir)
cd "$APP_DIR"
[ -r .env.production ] && [ -w .env.production ] && [ -w . ] && [ -w Caddyfile ] &&
  [ -w docker-compose.production.yml ] ||
  die "Sin permisos en $APP_DIR. Ejecuta: sudo chown -R ubuntu:ubuntu $APP_DIR"

# Evita dos despliegues simultáneos.
exec 9>.deploy.lock
flock -n 9 || die "Ya hay un despliegue en curso."

dc() { docker compose -p "$PROJECT" --env-file .env.production -f docker-compose.production.yml "$@"; }
container() {
  docker ps -aq --filter "label=com.docker.compose.project=$PROJECT" \
    --filter "label=com.docker.compose.service=$1" --filter label=com.docker.compose.oneoff=False
}
DOMAIN=$(sed -n 's/^[[:space:]]*APP_DOMAIN=//p' .env.production | tr -d "\r\"' " | tail -n1)
[ -n "$DOMAIN" ] || die "APP_DOMAIN no está en .env.production."

# 2. Recordar la versión actual para poder volver a ella.
API=$(container api)
[ -n "$API" ] || die "No existe el contenedor api; no habría versión a la que volver."
OLD_IMAGE=$(docker inspect -f '{{.Config.Image}}' "$API")
OLD_TAG=${OLD_IMAGE##*:}
OLD_SERVICES=$(IMAGE_TAG=$OLD_TAG dc config --services)
mkdir -p backups/previous
cp "${FILES[@]}" backups/previous/
echo "Proyecto=$PROJECT carpeta=$APP_DIR versión actual=$OLD_TAG nueva=$NEW_TAG"

# cp sobrescribe el mismo archivo, así Caddy sigue viendo su volumen montado.
restore_files() { for f in "${FILES[@]}"; do cp "backups/previous/$f" "$f"; done; }

# 3. Preparación: hasta aquí la aplicación en marcha no se toca.
export IMAGE_TAG="$NEW_TAG"
trap 'restore_files; echo "Falló la preparación; la aplicación sigue en la versión anterior."' ERR
for f in "${FILES[@]}"; do cp "$SRC/$f" "$f"; done
dc config -q
dc pull -q db-init api worker ai-worker beat frontend # No actualiza postgres ni redis
DUMP="backups/db-$(date +%Y%m%d-%H%M%S).dump"
dc exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' >"$DUMP"
echo "Respaldo creado: $DUMP"
dc run --rm --no-deps -T db-init # Migraciones y permisos
trap - ERR

# 4. Activar la versión nueva y comprobarla.
healthy() {
  local i s c
  for i in $(seq 1 36); do
    [ "$(docker inspect -f '{{.State.Health.Status}}' "$(container api)")" = healthy ] && break
    [ "$i" -lt 36 ] || return 1
    sleep 5
  done
  sleep 20 # Margen para detectar procesos que arrancan y se caen
  for s in worker ai-worker beat frontend caddy; do
    c=$(container "$s")
    [ -n "$c" ] &&
      [ "$(docker inspect -f '{{.State.Running}} {{.RestartCount}}' "$c")" = "true 0" ] ||
      { echo "El servicio $s no está estable."; return 1; }
  done
  # Prueba a través de Caddy y HTTPS, como la vería un usuario.
  for s in /api/v1/health/ready /; do
    curl -fsS -o /dev/null --retry 5 --retry-all-errors --retry-delay 3 --max-time 10 \
      --resolve "$DOMAIN:443:127.0.0.1" "https://$DOMAIN$s" || return 1
  done
}

activate() {
  dc up -d || return 1
  # Si cambió el Caddyfile hay que recrear Caddy para que lo lea.
  cmp -s Caddyfile backups/previous/Caddyfile || dc up -d --no-deps --force-recreate caddy || return 1
  healthy
}

rollback() {
  echo "La versión nueva falló. Volviendo a $OLD_TAG..."
  dc logs --tail 40 api worker || true
  # Eliminar servicios que no existían antes.
  local s
  for s in $(dc config --services); do
    grep -qx "$s" <<<"$OLD_SERVICES" || dc rm -sf "$s" || true
  done
  restore_files
  export IMAGE_TAG="$OLD_TAG"
  # --no-deps y sin db-init: la imagen antigua no conoce las migraciones nuevas.
  # shellcheck disable=SC2046
  dc up -d --no-deps --force-recreate $(dc config --services | grep -vxE 'db-init|postgres|redis')
}

if ! activate; then
  rollback || echo "ATENCIÓN: la vuelta atrás también falló; revisa el servidor."
  exit 1
fi

# 5. Guardar la versión para que un "docker compose up" manual no retroceda.
if grep -qE '^[[:space:]]*IMAGE_TAG=' .env.production; then
  sed -i "s/^[[:space:]]*IMAGE_TAG=.*/IMAGE_TAG=$NEW_TAG/" .env.production
else
  printf '\nIMAGE_TAG=%s\n' "$NEW_TAG" >>.env.production
fi

# 6. Limpieza: 7 respaldos y solo las imágenes actual y anterior.
ls -1t backups/*.dump | tail -n +8 | xargs -r rm --
docker images --filter 'reference=ghcr.io/davidn00/workflow-saas-*' --format '{{.Repository}}:{{.Tag}}' |
  grep -vE ":($NEW_TAG|$OLD_TAG)\$" | xargs -r docker rmi >/dev/null 2>&1 || true
echo "Despliegue correcto: $NEW_TAG"