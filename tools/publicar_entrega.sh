#!/usr/bin/env bash
# Actualiza la copia pública del repositorio para el profesor (Mundo-Interactivo-entrega).
# Copia la rama main y las etiquetas fase-N, cambiando el correo de autor, committer y etiquetas
# por el correo anónimo de GitHub. El repositorio original no se modifica.
# Uso (Git Bash, desde la carpeta del proyecto): bash tools/publicar_entrega.sh
set -euo pipefail

DESTINO="Dilly18/Mundo-Interactivo-entrega"
USUARIO="$(gh api user --jq .login)"
ANONIMO="$(gh api user --jq .id)+${USUARIO}@users.noreply.github.com"
ORIGEN="$(git rev-parse --show-toplevel)"
TRABAJO="$(mktemp -d)"
trap 'rm -rf "$TRABAJO"' EXIT

git clone -q --no-local --branch main "$ORIGEN" "$TRABAJO/copia"
cd "$TRABAJO/copia"
git fetch -q origin 'refs/tags/fase-*:refs/tags/fase-*'

# Mismo historial y fechas, solo cambia el correo: el resultado es idéntico en cada corrida,
# así que las actualizaciones posteriores se suben sin forzar.
export ANONIMO
FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f --env-filter '
  case "$GIT_AUTHOR_EMAIL" in *@users.noreply.github.com) ;; *) export GIT_AUTHOR_EMAIL="$ANONIMO" ;; esac
  case "$GIT_COMMITTER_EMAIL" in *@users.noreply.github.com) ;; *) export GIT_COMMITTER_EMAIL="$ANONIMO" ;; esac
' --tag-name-filter cat -- main --tags >/dev/null

if ! gh repo view "$DESTINO" >/dev/null 2>&1; then
  gh repo create "$DESTINO" --public \
    --description "Mundo Interactivo: simulación de la propagación de rumores con agentes de IA (copia de entrega)" >/dev/null
fi
URL="https://github.com/${DESTINO}.git"
git push -q "$URL" main:main

# Etiquetas: filter-branch ya las movió al commit reescrito; se recrean firmadas con el correo
# anónimo. Una etiqueta que ya existe en la copia no se toca (son respaldos fijos).
REMOTAS="$(git ls-remote --tags "$URL" | awk '{print $2}')"
for etiqueta in $(git tag -l 'fase-*'); do
  if grep -qx "refs/tags/${etiqueta}" <<<"$REMOTAS"; then continue; fi
  commit="$(git rev-list -n 1 "$etiqueta")"
  mensaje="$(git tag -l --format='%(contents)' "$etiqueta")"
  GIT_COMMITTER_EMAIL="$ANONIMO" git -c user.email="$ANONIMO" tag -f -a "$etiqueta" -m "$mensaje" "$commit" >/dev/null
  git push -q "$URL" "refs/tags/${etiqueta}"
done

echo "Copia pública actualizada: https://github.com/${DESTINO}"
