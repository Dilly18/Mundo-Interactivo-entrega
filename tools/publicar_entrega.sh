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

# Además se quitan del historial la bitácora, su generador y el guion, y las conversaciones quedan
# siempre en su versión recortada.
# Mismo historial y fechas: el resultado es idéntico en cada corrida,
# así que las actualizaciones posteriores se suben sin forzar.
export ANONIMO
FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f --env-filter '
  case "$GIT_AUTHOR_EMAIL" in *@users.noreply.github.com) ;; *) export GIT_AUTHOR_EMAIL="$ANONIMO" ;; esac
  case "$GIT_COMMITTER_EMAIL" in *@users.noreply.github.com) ;; *) export GIT_COMMITTER_EMAIL="$ANONIMO" ;; esac
' --index-filter '
  git rm -r -q --cached --ignore-unmatch docs/guion.md "docs/Bitacora_*.docx" tools/bitacora
  for par in "75aab848dbc5b5a878974efad289ddfb3baf834b docs/conversaciones/2026-11-30_plan_fase1_personajes.md"              "2c134a0c2273ed057adafbf34ee733f76b880521 docs/conversaciones/2026-12-01_fases2a5.md"; do
    set -- $par
    if [ -n "$(git ls-files "$2")" ]; then git update-index --cacheinfo "100644,$1,$2"; fi
  done
' --prune-empty --tag-name-filter cat -- main --tags >/dev/null

if ! gh repo view "$DESTINO" >/dev/null 2>&1; then
  gh repo create "$DESTINO" --public \
    --description "Mundo Interactivo: simulación de la propagación de rumores con agentes de IA (copia de entrega)" >/dev/null
fi
URL="https://github.com/${DESTINO}.git"
if [ -z "$(git ls-remote "$URL" refs/heads/main)" ]; then
  git push -q "$URL" main:main
else
  git fetch -q "$URL" main
  # Una edición hecha en la página de GitHub que aún no esté aquí no se pisa. Para marcarla como traída,
  # poner en el commit que la incorpora la línea: Integra-copia: <hash completo>
  read -r punta correo <<<"$(git log -1 --format='%H %ce' FETCH_HEAD)"
  if [ "$correo" = "noreply@github.com" ] && [ -z "$(git log main --grep="Integra-copia: $punta" --format=%h)" ]; then
    echo "La copia pública tiene una edición hecha en GitHub que no está aquí: $punta" >&2
    exit 1
  fi
  if git merge-base --is-ancestor FETCH_HEAD main; then
    git push -q "$URL" main:main
  elif [ "$(git rev-parse 'main^{tree}')" != "$(git rev-parse 'FETCH_HEAD^{tree}')" ]; then
    # La copia tiene historial propio: se agrega encima el contenido actual, sin forzar.
    nuevo="$(GIT_AUTHOR_EMAIL="$ANONIMO" GIT_COMMITTER_EMAIL="$ANONIMO" \
      git commit-tree 'main^{tree}' -p FETCH_HEAD -m "$(git log -1 --format=%B main)")"
    git push -q "$URL" "$nuevo:refs/heads/main"
  fi
fi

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
