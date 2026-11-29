# ISO de instalação do servidor

Instala **Ubuntu Server 24.04 LTS amd64 + FreeThinClient** em máquina nova.
É diferente da ISO Debian executada pelos thin clients.

## Fluxo automatizado

1. A mídia Ubuntu solicita rede, disco de destino e sua conta Linux.
2. O código FreeThinClient é copiado para o sistema instalado.
3. No primeiro boot, `freethinclient-firstboot` instala o painel, serviços,
   certificado TLS e senha administrativa exclusiva.
4. No perfil completo, gera o Debian 12 cliente e publica PXE/HTTP/TFTP.
5. O DHCP Windows permanece sob administração da rede; não há DHCP concorrente.

É **instalação assistida**, não um sistema live persistente. A confirmação do
Ubuntu e as escolhas de rede/disco/conta são mantidas. Pacotes e imagem cliente
requerem internet/DNS. O painel pode ficar disponível antes da imagem cliente.

## Máquina virtual ou física

Use PC amd64 compatível com Linux ou uma VM nova em VMware, Hyper-V, VirtualBox ou outro virtualizador x86_64. Referência: 4 vCPU, 8 GB RAM e 100 GB de disco.
Conecte a placa à rede que alcança clientes e DHCP. Monte a ISO, inicie por ela
e confira o disco escolhido para a instalação. Defina uma conta Linux e senha próprias; essa conta
é separada do `admin` do painel. Use IP estável ou reserva DHCP, pois o endereço
e a CA são vinculados à imagem cliente durante o build.

Após instalar o Ubuntu, desmonte a ISO para não iniciar o instalador novamente.
Acompanhe a preparação no primeiro boot pelo console ou SSH com sua conta Linux:

```bash
systemctl status freethinclient-firstboot --no-pager
sudo journalctl -fu freethinclient-firstboot
cat /var/lib/freethinclient-setup/status.json
```

Abra `https://IP_DA_VM:8443`. Consulte a senha inicial:

```bash
sudo cat /etc/freethinclient/initial-admin.txt
```

Esse arquivo é root 0600. Guarde a senha e altere-a em Usuários. A mídia não tem
senha pública padrão nem chave privada de assinatura.

## Download

As releases de mídia usam o nome `appliance-v0.2.7`, separadas das releases do
painel e ignoradas pelo atualizador web. Como a mídia Ubuntu excede o tamanho
de um asset GitHub, o build pode distribuir a ISO em partes, com `SHA256SUMS`
e `join-iso.ps1`.

Baixe os arquivos da mesma release para uma pasta. No Windows:

```powershell
powershell -ExecutionPolicy Bypass -File .\join-iso.ps1
```

O script verifica as partes e o hash final antes de disponibilizar a ISO. Não
misture versões. Confira a descrição da release e os resultados do workflow:
construção/checksum/boot não equivalem à instalação completa homologada no equipamento de destino.

## Gerar sua mídia

Em um builder Linux com espaço para a ISO original e a nova:

```bash
sudo apt update
sudo apt install -y xorriso
python3 scripts/build-server-iso.py \
  --ubuntu-iso ubuntu-24.04.5-live-server-amd64.iso \
  --output output/freethinclient-server-0.2.7-amd64.iso
```

O builder verifica SHA-256 e a identificação Ubuntu Server 24.04 amd64.
`--panel-only` evita o build cliente no primeiro boot. `--ubuntu-sha256` permite
outra revisão da mídia, desde que o administrador obtenha o hash de fonte oficial.

O payload inclui código e a chave pública de updates, excluindo chaves privadas,
identidades de agentes e segredos. O build preserva as estruturas de boot
BIOS/UEFI do Ubuntu. Secure Boot da ISO cliente é um assunto separado.

Fontes: [Ubuntu Server](https://releases.ubuntu.com/24.04/),
[Autoinstall na mídia](https://canonical-subiquity.readthedocs-hosted.com/en/latest/tutorial/providing-autoinstall.html),
[Referência](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html).
