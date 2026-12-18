#!/usr/bin/env bash
# Publica ficheros en la rama «media» (la web de donde Buffer coge los vídeos) sin pisar lo que otro flujo esté subiendo a la vez.
# Antes cada flujo bajaba la rama, la cambiaba y la subía a la fuerza: si coincidían dos, el último borraba los vídeos del otro.
# Uso: .github/media.sh "Mensaje" "orden que se ejecuta dentro de la carpeta de la rama"
set -u
mensaje="$1"; orden="$2"
REMOTO="${MEDIA_REMOTO:-https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git}"
for i in 1 2 3 4 5 6 7 8; do
  rm -rf /tmp/media
  if git clone -q --depth 1 -b media "$REMOTO" /tmp/media; then
    cd /tmp/media || exit 1
    base=$(git rev-parse HEAD)
    # Rama de un solo commit (los vídeos viejos no se acumulan). El «lease» hace que falle si alguien ha subido algo mientras tanto.
    if ( set -e; eval "$orden" ) && git checkout -q --orphan nueva && git add -A \
       && git -c user.name=nutria-bot -c user.email=bot@users.noreply.github.com commit -qm "$mensaje" \
       && git push -q --force-with-lease="media:$base" origin nueva:media; then
      echo "Rama media actualizada"; exit 0
    fi
    cd / || exit 1
  fi
  echo "media: intento $i sin éxito (otro flujo subía a la vez); reintento"; sleep "${MEDIA_PAUSA:-$((RANDOM % 15 + 5))}"
done
echo "::error::No se ha podido subir a la rama media"; exit 1
