#!/usr/bin/env bash
# Run the real trust policies with mock providers, without the remote backend or DNS.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for env in dev prod; do
  src=terraform/$env
  dest=$tmp/$env
  mkdir -p "$dest/tests"
  cp tests/oidc.tftest.hcl "$dest/tests/"
  cp "$src"/{variables.tf,oidc_provider.tf,.terraform.lock.hcl} "$dest/"
  sed '/backend "s3"/,/^  }/d' "$src/backend.tf" > "$dest/providers.tf"
  for file in github_actions_role github_actions_terraform_role; do
    sed -n '/^resource "aws_iam_role" /,/^}/p' "$src/$file.tf" > "$dest/$file.tf"
  done
  terraform -chdir="$dest" init -backend=false -lockfile=readonly -plugin-dir="$PWD/$src/.terraform/providers" >/dev/null
  terraform -chdir="$dest" test -no-color
done
