#!/usr/bin/env bash
# One-time setup on a fresh Ubuntu 24.04 Azure VM. Run from the cloned repo: bash deploy/azure/setup_vm.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

if ! command -v docker >/dev/null; then
  echo "== installing Docker"
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER"
  echo "Docker installed. Log out and back in once (for the docker group), then run this script again."
  exit 0
fi

echo "== components (git submodules at the tested commits)"
git submodule update --init --recursive

echo "== weights (public Kaggle dataset, sha256-checked) and the YOLOX source"
sudo apt-get install -y python3 git >/dev/null
python3 scripts/fetch_assets.py

echo "== settings"
cd deploy/azure
[ -f .env ] || { cp server.env.example .env; chmod 600 .env; }
mkdir -p data && sudo chown 10001:10001 data   # the backend runs as uid 10001
echo
echo "Next:"
echo "  1. nano deploy/azure/.env        -> HIMDAL_DOMAIN and GROQ_API_KEY"
echo "  2. bash deploy/azure/set_password.sh"
echo "  3. cd deploy/azure && docker compose up -d --build"
