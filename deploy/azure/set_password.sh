#!/usr/bin/env bash
# Sets BASIC_AUTH_USER and BASIC_AUTH_HASH in .env (bcrypt hash made by Caddy; the password itself is not stored).
set -euo pipefail
cd "$(dirname "$0")"
[ -f .env ] || cp server.env.example .env
read -rp "Username: " U
read -rsp "Password: " P; echo
[ -n "$U" ] && [ ${#P} -ge 10 ] || { echo "Username required; password at least 10 characters."; exit 1; }
H=$(docker run --rm caddy:2 caddy hash-password --plaintext "$P")
H_ESC=${H//\$/\$\$}            # docker compose reads "$" in .env as a variable: write it as "$$"
grep -v -E '^(BASIC_AUTH_USER|BASIC_AUTH_HASH)=' .env > .env.tmp || true
printf 'BASIC_AUTH_USER=%s\nBASIC_AUTH_HASH=%s\n' "$U" "$H_ESC" >> .env.tmp
mv .env.tmp .env && chmod 600 .env
echo "Saved. Apply with: docker compose up -d caddy"
