#!/bin/bash
# Runs only in the new Ubuntu guest; no hypervisor or application configuration.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
test "${1:-}" = '--expected-hostname'
test "$(hostname -s)" = "${2:?expected guest hostname is required}"
. /etc/os-release
test "$ID" = ubuntu
test "$VERSION_ID" = 24.04
test "$(dpkg --print-architecture)" = amd64
case "$(systemd-detect-virt)" in kvm|qemu) ;; *) exit 1 ;; esac
install -d -m 0700 /var/lib/fincopilot-bootstrap
state=/var/lib/fincopilot-bootstrap/runtime-status.json
status() {
  printf '{"status":"%s","utc":"%s"}\n' "$1" "$(date -u +%FT%TZ)" > "$state"
  chmod 0600 "$state"
}
trap 'status failed' ERR
status installing_runtime
install -d -m 0755 /etc/apt/keyrings
curl --fail --silent --show-error --location --proto '=https' \
  https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod 0644 /etc/apt/keyrings/docker.asc
cat > /etc/apt/sources.list.d/fincopilot-docker.sources <<'EOF'
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: noble
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
EOF
apt-get update
pins=(
  'docker-ce=5:29.10.1-1~ubuntu.24.04~noble'
  'docker-ce-cli=5:29.10.1-1~ubuntu.24.04~noble'
  'containerd.io=2.4.2-4~ubuntu.24.04~noble'
  'docker-buildx-plugin=0.39.1-1~ubuntu.24.04~noble'
  'docker-compose-plugin=5.8.1-1~ubuntu.24.04~noble'
)
for pin in "${pins[@]}"; do
  package=${pin%%=*}
  version=${pin#*=}
  installed=$(dpkg-query -W -f='${Version}' "$package" 2>/dev/null || true)
  if test -n "$installed" && test "$installed" != "$version"; then
    printf 'Installed %s differs from the reviewed runtime pin; review required.\n' "$package" >&2
    exit 1
  fi
done
printf '%s\n' "${pins[@]}" > /var/lib/fincopilot-bootstrap/runtime-package-pins.txt
chmod 0600 /var/lib/fincopilot-bootstrap/runtime-package-pins.txt
apt-get install -y --no-install-recommends "${pins[@]}"
install -d -m 0755 /etc/docker
if ! test -f /etc/docker/daemon.json; then
  cat > /etc/docker/daemon.json <<'EOF'
{"log-driver":"local","log-opts":{"max-size":"10m","max-file":"3"},"live-restore":true}
EOF
fi
systemctl enable --now containerd docker
docker info --format '{{.ServerVersion}}'
docker compose version
dpkg-query -W -f='${Package}\t${Version}\n' \
  docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin \
  > /var/lib/fincopilot-bootstrap/runtime-versions.tsv
chmod 0600 /var/lib/fincopilot-bootstrap/runtime-versions.tsv
status ready_for_validation
