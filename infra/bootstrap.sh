#!/usr/bin/env bash
# bootstrap.sh — installe ou met à jour la couche globale du VPS (idempotent).
#
# Lancé par le workflow vps.yml du dépôt stack à chaque push touchant vps/, ou à la main :
#   sudo bash /srv/stack/vps/bootstrap.sh < secrets.env      (secrets facultatifs sur l'entrée standard)
#
# Installe : paquets système, Caddy, uv, restic ; /etc/stack (stack.env, secrets.env, ports) ;
# stack-deploy, stack-notify, stack-backup dans /usr/local/bin ; timer de sauvegarde ; Caddyfile à imports.
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "À lancer en root."; exit 1; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
say() { printf '\n\033[1;36m▶ %s\033[0m\n' "$*"; }
export DEBIAN_FRONTEND=noninteractive

say "Paquets système"
apt-get update -qq
apt-get install -y -qq curl rsync ca-certificates acl restic python3 sqlite3 gnupg \
  debian-keyring debian-archive-keyring apt-transport-https unattended-upgrades >/dev/null
systemctl enable --now unattended-upgrades >/dev/null 2>&1 || true

if ! command -v caddy >/dev/null; then
  say "Caddy"
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' \
    | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -qq && apt-get install -y -qq caddy >/dev/null
fi

say "uv (global, /usr/local/bin)"
if [[ -x /usr/local/bin/uv ]]; then
  /usr/local/bin/uv self update -q || true
else
  curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh >/dev/null
fi
/usr/local/bin/uv --version

say "Configuration /etc/stack"
install -d -m 700 /srv/stack /srv/stack/incoming /var/backups/stack
# /etc/stack lisible par tous (le projet monitoring lit le registre des ports) ; secrets.env reste en 600.
install -d -m 755 /etc/stack && chmod 755 /etc/stack
touch /etc/stack/ports && chmod 644 /etc/stack/ports
if [[ ! -f /etc/stack/stack.env ]]; then
  cat > /etc/stack/stack.env <<'ENV'
# Couche globale de la stack. Modifiable à la main ; bootstrap.sh ne l'écrase jamais.
STACK_DOMAIN=ebgn.fr
PORT_MIN=8000
PORT_MAX=8990
ENV
fi
# Secrets facultatifs reçus sur l'entrée standard (KEY=valeur par ligne) : seules les valeurs non vides
# remplacent les anciennes. Envoyés par vps.yml depuis les secrets de l'organisation GitHub.
touch /etc/stack/secrets.env && chmod 600 /etc/stack/secrets.env
if [[ ! -t 0 ]]; then
  python3 - /etc/stack/secrets.env <<'PY'
import re, sys
from pathlib import Path
path = Path(sys.argv[1])
current = dict(l.split("=", 1) for l in path.read_text().splitlines() if "=" in l and not l.startswith("#"))
for line in sys.stdin.read().splitlines():
    m = re.match(r"^([A-Z][A-Z0-9_]*)=(.*)$", line)
    if m and m.group(2):
        current[m.group(1)] = m.group(2)
path.write_text("".join(f"{k}={v}\n" for k, v in sorted(current.items())))
PY
fi

say "Outils de la stack"
install -m 755 "$HERE/stack-deploy" /usr/local/bin/stack-deploy
install -m 755 "$HERE/stack-notify" /usr/local/bin/stack-notify
install -m 755 "$HERE/stack-backup" /usr/local/bin/stack-backup

say "Caddy : un fichier par site"
install -d /etc/caddy/sites
install -d -o caddy -g caddy -m 750 /var/log/caddy
MAIN=/etc/caddy/Caddyfile
if ! grep -qs "import sites/\*" "$MAIN"; then
  if [[ ! -s $MAIN ]] || grep -qs "/usr/share/caddy" "$MAIN"; then
    [[ -s $MAIN ]] && cp "$MAIN" "$MAIN.bak-$(date +%Y%m%d%H%M%S)"
    echo "import sites/*.caddy" > "$MAIN"
  else
    printf '\nimport sites/*.caddy\n' >> "$MAIN"
  fi
fi
caddy validate --config "$MAIN" --adapter caddyfile >/dev/null
chown caddy:caddy /var/log/caddy/*.log 2>/dev/null || true  # validate (root) crée les journaux absents au nom de root
systemctl enable caddy >/dev/null 2>&1
systemctl reload caddy 2>/dev/null || systemctl restart caddy
for WEBPORT in 80 443; do
  OWNER="$(ss -Hltnp "sport = :$WEBPORT" 2>/dev/null | grep -o '(("[^"]*"' | head -1 | tr -d '("')"
  if [[ -n $OWNER && $OWNER != caddy ]]; then
    echo "✖ Le port $WEBPORT est pris par « $OWNER » : systemctl disable --now $OWNER"
    exit 1
  fi
done
if command -v ufw >/dev/null && ufw status | grep -q "Status: active"; then
  ufw allow 80/tcp >/dev/null && ufw allow 443/tcp >/dev/null
fi

say "Sauvegarde nocturne (stack-backup.timer, 03:30)"
cat > /etc/systemd/system/stack-backup.service <<'UNIT'
[Unit]
Description=Sauvegarde des données des projets (restic)
After=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/bin/stack-backup
UNIT
cat > /etc/systemd/system/stack-backup.timer <<'UNIT'
[Unit]
Description=Sauvegarde nocturne des projets

[Timer]
OnCalendar=*-*-* 03:30:00 Europe/Paris
Persistent=true
RandomizedDelaySec=10m

[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now stack-backup.timer >/dev/null

say "Couche globale à jour"
echo "  projets : $(wc -l < /etc/stack/ports) (registre /etc/stack/ports)"
grep -q '^NTFY_TOPIC=.' /etc/stack/secrets.env && echo "  alertes ntfy : configurées" || echo "  alertes ntfy : NTFY_TOPIC absent"
grep -q '^RESTIC_REPOSITORY=.' /etc/stack/secrets.env && echo "  sauvegarde distante : configurée" || echo "  sauvegarde distante : RESTIC_REPOSITORY absent"
