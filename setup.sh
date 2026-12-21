#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
command -v gh >/dev/null || { echo "Installe GitHub CLI (gh), puis relance."; exit 1; }
gh auth status --hostname github.com >/dev/null 2>&1 || gh auth login --hostname github.com
owner="$(gh api user --jq .login)"
publish=false
if [[ "${1:-}" == "--pages" ]]; then publish=true; shift; fi
repo="${1:-$owner/nihongo-progress}"
[[ "$repo" =~ ^[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+$ ]] || { echo "Dépôt invalide."; exit 1; }
[[ "$repo" == "$owner/"* ]] || { echo "Utilise un dépôt de ton propre compte."; exit 1; }
if ! visibility="$(gh api "repos/$repo" --jq .private 2>/dev/null)"; then
  echo "Création du dépôt de progression privé $repo"
  gh repo create "$repo" --private --add-readme
  visibility="$(gh api "repos/$repo" --jq .private)"
fi
[[ "$visibility" == true ]] || { echo "Refus : dépôt non privé."; exit 1; }
bash installer.sh
echo "Dépôt privé : $repo"
echo "Crée un jeton GitHub fine-grained limité à ce dépôt (Contents: Read and write, Metadata: Read)."
echo "https://github.com/settings/personal-access-tokens/new?name=Nihongo&target_name=$owner&expires_in=30&contents=write"
echo "Choisis Only select repositories > ${repo#*/} ; vérifie Contents: Read and write."
echo "Dans l'application, Relier GitHub : $repo:TON_JETON"
echo "Dans ta PWA, Progression > Synchronisation privée GitHub : même dépôt, jeton de cet appareil."
if $publish; then
  code_repo="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
  [[ "$code_repo" != "$repo" ]] || { echo "Refus : le site ne peut pas utiliser le dépôt de progression."; exit 1; }
  [[ "$(gh api "repos/$code_repo" --jq .private)" == false ]] || { echo "Refus : le dépôt de code doit déjà être public."; exit 1; }
  [[ "$(gh api "repos/$code_repo" --jq .owner.login)" == "$owner" ]] || { echo "Utilise ton propre fork."; exit 1; }
  if ! gh api "repos/$code_repo/pages" >/dev/null 2>&1; then
    gh api -X POST "repos/$code_repo/pages" -f 'source[branch]=main' -f 'source[path]=/docs' >/dev/null
  fi
  gh api "repos/$code_repo/pages" --jq .html_url
else
  echo "PWA : lance setup.sh --pages dans ton fork public, ou configure Pages manuellement."
fi
