#!/usr/bin/env bash
set -Eeuo pipefail
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
options=()
if python3 - "$SOURCE/appliance.json" <<'PY'
import json,sys
raise SystemExit(0 if json.load(open(sys.argv[1])).get('build_client',True) else 1)
PY
then options+=(--with-client-image); fi
bash "$SOURCE/scripts/setup-server.sh" --server-name auto "${options[@]}"
install -d -m 0755 /var/lib/freethinclient-setup
touch /var/lib/freethinclient-setup/complete
echo 'FreeThinClient pronto. Consulte o IP da VM e acesse https://IP:8443.'
echo 'Senha inicial: sudo cat /etc/freethinclient/initial-admin.txt'
