# FreeThinClient

Painel web em português para thin clients Linux: grupos, quiosque, navegador,
RDP/Citrix, atualização de imagem, auditoria e console remoto no navegador.

**Versão 0.2.7.** Servidor Ubuntu Server 24.04 LTS amd64 e clientes Debian 12.
O fluxo é testado em servidores descartáveis e navegador real. Homologue a ISO,
a instalação e o hardware no seu ambiente antes de ampliar a implantação.

## Tutorial ilustrado

- [Instalação e operação com imagens](docs/INSTALACAO.md)
- [Tutorial em PDF](docs/FreeThinClient-Instalacao.pdf)
- [ISO do servidor](docs/ISO-SERVIDOR.md)

![Painel de máquinas](docs/images/03-maquinas.png)

As capturas são do próprio painel, com dados de demonstração.

## Instalação automatizada em Ubuntu novo

Referência: **4 vCPU, 8 GB RAM, 100 GB de disco**, internet e IPv4 estável/reservado.
Use máquina física amd64 ou VM em VMware, Hyper-V, VirtualBox ou outro virtualizador. Conecte-a à rede que alcança os PCs.
O instalador não ativa DHCP concorrente na rede.

```bash
sudo apt update
sudo apt install -y git
git clone --branch v0.2.7 --depth 1 https://github.com/lexone/freethinclient.git
cd freethinclient
sudo bash scripts/setup-server.sh --server-name IP_DA_VM --with-client-image
```

Troque `IP_DA_VM` pelo IPv4 real. O comando instala o painel, gera o Debian 12
cliente e publica HTTP/TFTP. A geração pode levar dezenas de minutos. Omita
`--with-client-image` para instalar só o painel. `--server-name auto` detecta o
IPv4 da interface da rota padrão; confira e reserve o endereço antes de usá-lo.

```bash
sudo cat /etc/freethinclient/initial-admin.txt
```

Acesse `https://IP_DA_VM:8443` com `admin` e a senha exclusiva gerada. Compare a
impressão digital do certificado com a mostrada no console; use uma CA da
organização em produção. A preparação preserva painel e imagem já existentes.

## ISO do servidor

A mídia combina Ubuntu Server oficial com o instalador FreeThinClient. Você
escolhe rede, disco e conta Linux; no primeiro boot, o painel e, no perfil
completo, a imagem cliente são preparados automaticamente. **Requer internet**
para pacotes e build inicial. Não inclui senha universal, chave privada de
assinatura nem certificado cliente compartilhado.

Veja [ISO-SERVIDOR.md](docs/ISO-SERVIDOR.md) para download, montagem das partes,
máquinas físicas/virtuais e validação. Use a mídia em **equipamento ou VM novos**, preservando o piloto já instalado.

## Atualizar o ambiente existente

No painel: **Atualizações → Consultar GitHub → Instalar versão verificada**.
Assinatura, SHA-256, backup, saúde e rollback são verificados. Usuários, senhas,
grupos e dispositivos são preservados. Não reinstale o piloto para atualizá-lo.

Após mudanças no agente/desktop: **Imagens e boot → Atualizar componentes do
cliente**, aguarde concluir e reinicie os PCs pelo PXE. Mudanças só no painel,
como a correção de imagens JPEG do VNC na 0.2.6, dispensam recompilar o Linux.

## Funcionalidades

- Cadastro/aprovação, grupos, status e credenciais individuais dos agentes.
- Blue Workspace, atalhos, energia e exibição de IP/nome no desktop.
- Navegador/RDP/Citrix: inicialização automática, tela inteira, quiosque e parâmetros validados.
- Rede/Wi-Fi e DNS por grupo, com resultado informado pelo agente.
- Manutenção da imagem Debian 12, Chromium/Chrome, pacote Citrix e rollback.
- noVNC para administradores, visualização e controle opcional de teclado/mouse.
- Usuários, permissões, auditoria e login lembrado por 30 dias.
- Atualizações assinadas e log por etapas.

O Citrix ICA nativo depende do pacote oficial. Secure Boot dos clientes, hardware
Wi-Fi, impressão gerenciada e instalação permanente em disco não têm homologação
geral. O dimensionamento para 50+ PCs depende da imagem e da carga de boot.

## Documentação

| Documento | Conteúdo |
|---|---|
| [Tutorial ilustrado](docs/INSTALACAO.md) | Instalar e operar |
| [ISO do servidor](docs/ISO-SERVIDOR.md) | Mídia e primeiro boot |
| [Clientes](docs/CLIENTES.md) | ISO cliente, PXE, certificados e identidade |
| [Arquitetura](docs/ARQUITETURA.md) | Componentes e diretórios |
| [Atualizações](docs/ATUALIZACOES.md) | Assinaturas, publicação e rollback |
| [Operação](docs/OPERACAO.md) | Senha, endereço, backup e recuperação |
| [PXE](docs/PXE.md) | DHCP Windows existente |
| [Segurança](SECURITY.md) | Credenciais e confiança |

## Validação

```bash
python3 -m unittest discover -s tests -v
for script in install.sh scripts/*.sh; do bash -n "$script"; done
node tests/ui-navigation.cjs
node tests/ui-remote.cjs
```

O CI exercita API/UI, XFCE, imagem, systemd, update/rollback, DNS e pixels no
Chrome com x11vnc e Tight JPEG. O build da ISO verifica o checksum Ubuntu e as
estruturas de boot. Essas verificações não substituem homologação no equipamento de destino.
