#!/usr/bin/env bash
# Pull the latest code from GitHub and restart TripDay. Data and settings are kept.
set -euo pipefail
cd "$(dirname "$0")"
git -C .. pull -q
sudo docker compose up -d --build
sudo docker image prune -f >/dev/null
echo "Updated."
