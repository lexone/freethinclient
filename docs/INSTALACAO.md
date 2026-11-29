# FreeThinClient - instalação e primeiros passos

Guia da versão 0.2.7. As imagens são capturas reais do painel em um ambiente
de demonstração, com endereços e dispositivos ilustrativos. Não representam
seu servidor desligado. Autor: Everton S Oliveira.

## 1. Escolha a mídia certa

**ISO do servidor:** instala Ubuntu Server 24.04 amd64 e prepara o painel.
**ISO dos clientes:** inicia o FreeThinClient Blue e inclui o instalador Debian
para disco local; é gerada pelo seu servidor com o endereço e o certificado dele.

As mídias destinam-se a PCs/VMs **x86_64/amd64** compatíveis com Linux. Não são
dependentes de VMware: podem ser anexadas em VMware, Hyper-V, VirtualBox ou
gravadas em mídia USB apropriada para máquina física compatível.

Use uma máquina nova para instalar o servidor. Referência inicial: 4 vCPU,
8 GB RAM e 100 GB de disco. A rede precisa alcançar a internet, o DHCP e os PCs.
Reserve o IP do servidor ou configure IP fixo. O serviço não substitui o DHCP Windows.

Na ISO servidor, confirme a instalação e escolha **rede, disco e conta Linux**.
O disco selecionado será preparado pelo instalador; confira o destino. Depois
do primeiro boot, o FreeThinClient é preparado automaticamente. A conta Linux
escolhida no instalador é separada do `admin` do painel. A primeira imagem
cliente exige internet e pode levar dezenas de minutos.

Veja [os detalhes da mídia servidor](ISO-SERVIDOR.md) e a validação publicada
junto do download. Boot BIOS/UEFI e testes do painel não substituem a instalação
de homologação no equipamento de destino.

## 2. Instalação automatizada sem a ISO servidor

Em um Ubuntu Server 24.04 amd64 novo:

```bash
sudo apt update
sudo apt install -y git
git clone --branch v0.2.7 --depth 1 https://github.com/lexone/freethinclient.git
cd freethinclient
sudo bash scripts/setup-server.sh --server-name IP_DA_VM --with-client-image
```

Substitua `IP_DA_VM` pelo IPv4 real. Omita `--with-client-image` para preparar
somente o painel. `--server-name auto` usa o IPv4 da rota padrão; confira o
resultado em máquinas com mais de uma interface. Não execute a instalação
inicial para atualizar o piloto existente: use Atualizações no painel.

Na instalação pela ISO, acompanhe a preparação com:

```bash
systemctl status freethinclient-firstboot --no-pager
sudo journalctl -fu freethinclient-firstboot
cat /var/lib/freethinclient-setup/status.json
```

O painel pode abrir antes da imagem cliente terminar. Aguarde o estado `ready`
antes de testar PXE ou baixar a ISO dos clientes.

## 3. Primeiro acesso ao painel

Abra **https://IP_DO_SERVIDOR:8443**. Confira a impressão SHA-256 do certificado
local com o console do servidor antes de enviar a senha. Em produção, utilize
um certificado da CA da organização com IP/nome correto.

```bash
sudo cat /etc/freethinclient/initial-admin.txt
```

Use `admin` e a senha exclusiva gerada. Guarde-a no gerenciador de senhas.
A opção **Manter conectado por 30 dias** mantém uma credencial revogável; sair
ou alterar a conta/senha invalida o acesso. Em computador compartilhado, não marque.

![Tela de login e opção de manter conectado](images/01-login.png)

## 4. Entenda a visão geral

A barra lateral abre Máquinas, Grupos e perfis, Atalhos e ações, Rede e DNS,
Imagens e boot, Aparência, Atualizações, Usuários e Atividade. Usuários e
manutenção de imagem exigem administrador. A contagem de máquinas vem dos
agentes; a existência de arquivos de boot não comprova o boot de um PC.

![Visão geral do painel](images/02-visao-geral.png)

## 5. Crie um grupo

Em **Grupos e perfis**, informe nome e descrição. Escolha desktop, navegador,
quiosque, portal Citrix ou RDP. Configure as URLs/destinos reais e salve.
No quiosque, escolha qual aplicativo abrir; o desktop fica oculto. As opções
de modo de abertura e parâmetros são específicas por aplicativo.

Role o formulário para ver todos os campos e o botão **Salvar grupo**.
O botão **Somente navegador** ajusta os atalhos do desktop. O pacote Citrix
ICA nativo precisa ser instalado separadamente de fonte oficial; informar
a URL do portal não instala o pacote.

![Edição de grupo](images/04-grupos.png)

## 6. Configure o boot no DHCP Windows

Se o servidor já tem DHCP, mantenha-o. Configure as opções PXE no escopo,
reserva ou política apropriada ao laboratório. Não aplique configurações
globais à rede inteira sem validar seu alcance.

| Condição | Opção | Valor |
|---|---|---|
| Servidor de boot | 066 | IPv4 do servidor FreeThinClient |
| Firmware BIOS | 067 | `freethinclient/undionly.kpxe` |
| Firmware UEFI amd64 | 067 | `freethinclient/ipxe.efi` |
| Classe de usuário iPXE | 067 | `http://IP_DO_SERVIDOR:8081/boot.ipxe` |

No Windows DHCP, crie a classe de usuário com ID ASCII **iPXE** e configure
a opção 067 dessa classe. O cliente primeiro baixa o binário iPXE; depois deve
receber a URL do script. Se continuar recebendo `ipxe.efi`, entra em loop.
Se BIOS e UEFI coexistirem, diferencie-os por política/arquitetura. Use gateway,
DNS e máscara corretos do seu ambiente; não use a palavra `dhcp` como nameserver.

Valide o script em `http://IP_DO_SERVIDOR:8081/boot.ipxe`. Entre VLANs, confira
relay/ACL e o acesso dos PCs ao DHCP, TFTP UDP 69, HTTP 8081 e HTTPS 8443.

## 7. Inicie e aprove o primeiro cliente

Inicie por PXE ou pela ISO cliente desse servidor. Aguarde o Linux e o agente:
um download TFTP sozinho não registra a máquina. Em **Máquinas**, selecione
o grupo, ajuste o nome e clique em **Aprovar**.

O perfil chega na próxima comunicação do agente, normalmente em até 15 segundos.
**Verificar agora** consulta a lista; não é uma varredura IP que cadastra PCs
sem agente. Um PC sem disco pode exigir reconhecimento por MAC após reiniciar,
conforme a opção do grupo; em disco local, preserve a identidade do agente.

![Máquinas online e aguardando aprovação](images/03-maquinas.png)

## 8. Baixe e instale a ISO cliente em disco

Após o primeiro build, entre em **Imagens e boot → Baixar ISO dos clientes**.
O download passa pelo HTTPS do painel. Essa ISO já contém o endereço e a CA
do seu servidor; use-a nos PCs/VMs desse ambiente.

Monte a ISO como CD/DVD virtual ou grave em pendrive com ferramenta apropriada.
No menu de boot, escolha o sistema live para testar ou a entrada **Install**
do instalador Debian para gravar em disco. Confira rede e disco, defina a conta
de administração Linux e siga o instalador. Não use o nome `thinclient` para
a nova conta administrativa: ele é reservado ao desktop gerenciado.

Depois de instalar, remova a mídia e inicie pelo disco. O agente deve aparecer
no painel para aprovação. Essa instalação em disco é um fluxo novo e precisa
de homologação no seu hardware. Nos clientes, valide com Secure Boot desativado;
o suporte geral a Secure Boot cliente ainda não foi homologado.

![Arquivos de boot e acesso à mídia cliente](images/07-imagens-boot.png)

## 9. Personalize atalhos e energia

Abra **Atalhos e ações**, selecione o grupo e marque o navegador/RDP/Citrix
que deseja mostrar. RDP/Citrix dependem da configuração correspondente.
Habilite Desligar e Reiniciar e escolha a confirmação. Adicione sites HTTPS,
nomes, ícones, modo de abertura e inicialização automática. Salve o grupo.

Mudar só o perfil não exige recompilar a imagem: o agente precisa estar online
e já conter a versão que implementa essas opções.

![Atalhos e ações do computador](images/05-atalhos.png)

## 10. Ajuste DNS e acesso à rede

Em **Rede e DNS**, selecione o grupo. Marque a substituição de DNS somente
quando quiser impor os servidores informados aos clientes. Use os DNS da
organização se precisar resolver domínios internos. Desmarcado, usa a conexão/DHCP.
Não copie o endereço ilustrativo da imagem.

**Permitir alterações de rede e acesso ao Wi-Fi** habilita o atalho e as
permissões locais. Salve e confira o resultado informado por cada agente.
Isso não muda IP/gateway/DHCP Windows nem garante que um adaptador Wi-Fi tenha
driver/firmware suportado. Use o diagnóstico do cliente para testar.

![Configuração de rede e DNS por grupo](images/06-rede-dns.png)

## 11. Atualize Linux e aplicativos

Entre em **Imagens e boot → Atualizar Linux e aplicativos**. Use **Atualizar
componentes do cliente** para agente/desktop/atalhos, **Atualizar Linux** para
pacotes Debian 12, ou os botões de Chromium/Chrome. Citrix requer link oficial
direto `.deb` e SHA-256. Troca de distribuição/versão principal exige nova imagem.

Confira etapa, porcentagem por fases e **Log da tarefa**. Só reinicie os PCs
após a publicação concluir. A imagem nova entra em uso no próximo boot PXE.
Uma máquina instalada em disco não passa a usar outro SquashFS apenas porque
você publicou PXE: planeje sua atualização/reinstalação local separadamente.

![Manutenção da imagem e aplicativos](images/12-manutencao-imagem.png)

## 12. Atualize o painel pelo GitHub

Em **Atualizações**, clique em **Consultar GitHub**. Confira versão e assinatura
e escolha **Instalar versão verificada**. O fluxo faz backup, troca a versão,
reinicia o serviço, testa a saúde e restaura a anterior se necessário. Aguarde
o resultado; pode ser preciso entrar novamente. Use Ctrl+F5 se necessário.

O log mostra etapas; a porcentagem não é uma estimativa de tempo restante.
Atualizar o painel não atualiza automaticamente a imagem Linux. A mídia de
instalação do servidor é distribuída separadamente das releases de aplicação.

![Atualização assinada do painel](images/08-atualizacoes.png)

## 13. Abra o console remoto

Em **Máquinas**, como administrador, escolha **Console remoto** em um PC
aprovado e online. Clique em **Conectar**. Começa em visualização; marque
teclado/mouse antes de conectar se precisar controlar. **Tela inteira** amplia.

O cliente precisa conter x11vnc e os componentes atuais. O tráfego usa o HTTPS
do agente; não é necessário abrir VNC na LAN. As sessões são auditadas,
limitadas a dez minutos e uma por PC. Feche quando terminar. Se ficar vazio,
confira a etapa/bytes recebidos e o erro mostrado; JPEG é suportado a partir da 0.2.6.

![Janela de abertura do console remoto](images/11-console-remoto.png)

## 14. Cadastre usuários e consulte a auditoria

Em **Usuários**, crie contas individuais. Administradores gerenciam contas,
updates, imagens e console. Operadores trabalham com máquinas, grupos e
aparência. Use **Atividade** para conferir usuário, ação, horário e IP.
São contas do painel, não contas Linux nem usuários do domínio Windows.

![Cadastro de usuários do painel](images/09-usuarios.png)

## 15. Personalize a aparência e valide

Em **Aparência**, envie o wallpaper. A prévia mostra o visual Blue Workspace;
os agentes aprovados recebem a configuração. Teste um grupo/PC antes de ampliar.

Validação mínima: boot sem loop, máquina aprovada, DNS/navegação, aplicativo
inicial, atalhos e energia, reinício, novo acesso e console remoto. Teste ainda
o comportamento sem servidor/rede e sua recuperação. Guarde backup do banco,
configuração e certificados conforme o guia de Operação.

![Prévia de aparência e wallpaper](images/10-aparencia.png)

Para diagnóstico: [Operação](OPERACAO.md), [Clientes](CLIENTES.md) e
[ISO servidor](ISO-SERVIDOR.md). O ambiente de produção e a instalação em disco
dos clientes ainda precisam de homologação quando você religar o laboratório.
