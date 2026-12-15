#!/usr/bin/env bash
# Sets HIMDAL_AUTH_USER and HIMDAL_AUTH_HASH in .env (bcrypt hash made by Caddy; the password itself is not stored).
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] || cp server.env.example .env
read -rp "Username: " U
read -rsp "Password: " P; echo
[ -n "$U" ] && [ ${#P} -ge 10 ] || { echo "Username required; password at least 10 characters."; exit 1; }
H=$(docker run --rm caddy:2 caddy hash-password --plaintext "$P")
grep -v -E '^(HIMDAL_AUTH_USER|HIMDAL_AUTH_HASH)=' .env > .env.tmp || true
printf "HIMDAL_AUTH_USER=%s\nHIMDAL_AUTH_HASH='%s'\n" "$U" "$H" >> .env.tmp   # single quotes: docker compose keeps every \$ as is
mv .env.tmp .env && chmod 600 .env
echo "Saved. Apply with: docker compose up -d backend"
