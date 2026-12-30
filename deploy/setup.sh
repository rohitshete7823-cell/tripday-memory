#!/usr/bin/env bash
# One-time setup of TripDay on a fresh Ubuntu server (tested target: Oracle Cloud Always Free, Ubuntu 24.04).
# Usage: bash setup.sh <site-host>      e.g. bash setup.sh 140-238-12-34.sslip.io   or   bash setup.sh tripday.in
# Safe to run again: it keeps the existing .env and data.
set -euo pipefail
HOST="${1:?give the site host name, e.g. 140-238-12-34.sslip.io}"
REPO="https://github.com/rohitshete7823-cell/tripday-memory.git"
DIR="$HOME/tripday"

echo "== Packages"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker.io docker-compose-v2 git sqlite3 iptables-persistent >/dev/null
sudo usermod -aG docker "$USER" || true

echo "== Swap (small servers need it to build the app)"
if [ "$(free -m | awk '/Mem:/{print $2}')" -lt 3000 ] && ! swapon --show | grep -q swapfile; then
  sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile >/dev/null && sudo swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

echo "== Firewall: allow web traffic (Oracle's Ubuntu image blocks it by default)"
if ! sudo iptables -C INPUT -p tcp -m multiport --dports 80,443 -m conntrack --ctstate NEW -j ACCEPT 2>/dev/null; then
  sudo iptables -I INPUT -p tcp -m multiport --dports 80,443 -m conntrack --ctstate NEW -j ACCEPT
  sudo iptables -I INPUT -p udp --dport 443 -m conntrack --ctstate NEW -j ACCEPT
fi
sudo netfilter-persistent save >/dev/null

echo "== Code"
if [ -d "$DIR/.git" ]; then git -C "$DIR" pull -q; else git clone -q "$REPO" "$DIR"; fi
cd "$DIR/deploy"
mkdir -p data backups

echo "== Settings"
if [ ! -f .env ]; then
  cat > .env <<ENV
SITE_HOST=$HOST
BASE_URL=https://$HOST
SECRET_KEY=$(openssl rand -base64 48 | tr -d '/+=\n')
DATABASE_URL=sqlite:////data/tripday.db
MEDIA_DIR=/data/media
ENABLE_SCHEDULER=true
CORS_ORIGINS=
GA_MEASUREMENT_ID=G-J4WSQCEHKT
GOOGLE_VERIFY_FILE=google0a23e409f0427128.html
ENV
  chmod 600 .env
else
  sed -i "s|^SITE_HOST=.*|SITE_HOST=$HOST|; s|^BASE_URL=.*|BASE_URL=https://$HOST|" .env
fi

echo "== Start"
sudo docker compose up -d --build

echo "== Daily backup of the database (keeps 14 days)"
cat > backup.sh <<'BK'
#!/usr/bin/env bash
cd "$(dirname "$0")"
f="backups/tripday-$(date +%F).db"
sqlite3 data/tripday.db ".backup '$f'" && gzip -f "$f"
find backups -name 'tripday-*.db.gz' -mtime +14 -delete
BK
chmod +x backup.sh
( crontab -l 2>/dev/null | grep -v 'tripday/deploy/backup.sh'; echo "30 3 * * * $DIR/deploy/backup.sh" ) | crontab -

echo "== Done. Open https://$HOST/app/ (the first HTTPS certificate can take a minute)."
