#!/usr/bin/env bash
# One command for a fresh Ubuntu server. Keeps enterprise DHCP untouched.
set -Eeuo pipefail
umask 027
[[ $EUID -eq 0 ]] || { echo 'Execute com sudo.' >&2; exit 1; }
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
SERVER_NAME=auto
BUILD_CLIENT=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --server-name) SERVER_NAME=${2:?Informe IP ou DNS, ou auto}; shift 2 ;;
    --with-client-image) BUILD_CLIENT=true; shift ;;
    *) echo "Argumento desconhecido: $1" >&2; exit 1 ;;
  esac
done
source /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 24.04 && $(dpkg --print-architecture) == amd64 ]] || { echo 'Requer Ubuntu Server 24.04 amd64.' >&2; exit 1; }
if [[ $SERVER_NAME == auto ]]; then
  SERVER_NAME=$(python3 - <<'PY'
import ipaddress,json,subprocess
routes=json.loads(subprocess.check_output(['ip','-j','-4','route','show','default']))
if not routes:raise SystemExit('Nenhuma rota padrão. Configure a rede antes de continuar.')
route=sorted(routes,key=lambda row:row.get('metric',0))[0]
addresses=json.loads(subprocess.check_output(['ip','-j','-4','addr','show','dev',route['dev']]))
ips=[a['local'] for item in addresses for a in item.get('addr_info',[]) if a.get('family')=='inet' and a.get('scope')=='global']
if len(ips)!=1:raise SystemExit('Interface com IP ambíguo. Use --server-name IP_DA_VM.')
ipaddress.IPv4Address(ips[0]);print(ips[0])
PY
)
fi
install -d -m 0755 /var/lib/freethinclient-setup
exec 8>/var/lib/freethinclient-setup/setup.lock
flock -n 8 || { echo 'Outra preparação já está em execução.' >&2; exit 1; }
write_status() {
  python3 - "$1" "$2" <<'PY'
import json,os,sys,time
from pathlib import Path
path=Path('/var/lib/freethinclient-setup/status.json');temp=path.with_suffix('.new')
temp.write_text(json.dumps(dict(state=sys.argv[1],message=sys.argv[2],timestamp=int(time.time())),ensure_ascii=False));temp.chmod(0o644);os.replace(temp,path)
PY
}
trap 'write_status error "Preparação interrompida. Consulte journalctl -u freethinclient-firstboot ou a saída do instalador."' ERR
write_status installing 'Instalando o painel e os serviços.'
install -d -m 0750 /etc/freethinclient
if [[ ! -f /etc/freethinclient/panel.json ]]; then
  bash "$SOURCE/install.sh" --server-name "$SERVER_NAME" --credentials-file /etc/freethinclient/initial-admin.txt
else
  echo 'Painel existente preservado. A versão e as senhas não serão substituídas.'
fi
python3 - <<'PY'
import json,urllib.request
with urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=10) as response:
    assert json.load(response)['status']=='ok','O painel não está saudável.'
PY
echo "Painel: https://$SERVER_NAME:8443"
echo 'Senha inicial, se criada nesta instalação: sudo cat /etc/freethinclient/initial-admin.txt'
if [[ $BUILD_CLIENT == true ]]; then
  python3 - "$SERVER_NAME" <<'PY'
import ipaddress,sys
try:ipaddress.IPv4Address(sys.argv[1])
except ValueError:raise SystemExit('Para publicar PXE, use --server-name com o IPv4 da VM.')
PY
  if [[ -f /srv/freethinclient/boot/filesystem.squashfs ]]; then
    echo 'Imagem PXE existente preservada. Use Imagens e boot para atualizá-la.'
  else
    exec 9>/opt/freethinclient/update.lock
    flock 9
    write_status building 'Gerando a primeira imagem Debian 12; o painel já está disponível.'
    build_root=$(mktemp -d /var/lib/freethinclient-setup/client-XXXXXXXX)
    # build-client requires a new directory. Keep the parent for logs/artifacts.
    bash "$SOURCE/scripts/build-client.sh" "https://$SERVER_NAME:8443" /etc/freethinclient/tls.crt "$build_root/build"
    write_status publishing 'Publicando os arquivos PXE e a ISO cliente.'
    bash "$SOURCE/scripts/setup-boot.sh" "$build_root/build/output" "$SERVER_NAME"
  fi
fi
write_status ready 'Preparação concluída. Configure as opções PXE no DHCP e aprove o primeiro cliente no painel.'
echo 'Preparação concluída. O DHCP da rede não foi alterado.'
