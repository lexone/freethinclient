# FreeThinClient 0.2.7

Instalação automatizada e documentação ilustrada para novos servidores e thin clients.

- Ubuntu Server 24.04 amd64: preparação por comando único ou ISO com escolha de rede, disco e conta Linux.
- Senha do painel gerada por instalação, guardada em arquivo legível somente por root.
- A primeira preparação pode gerar a imagem Debian e os arquivos PXE sem alterar o DHCP da rede.
- A ISO cliente inclui o instalador Debian Live e é baixada pelo HTTPS autenticado do painel em **Imagens e boot → Baixar ISO dos clientes**. A imagem contém o endereço e o certificado do seu servidor.
- Guia de instalação com 12 capturas da ferramenta, disponível em Markdown e PDF.

Atualizar o painel preserva os dados e as senhas existentes. A ISO cliente precisa ser gerada novamente para incluir o instalador. Clientes instalados em disco não recebem automaticamente uma nova imagem PXE.

A mídia do servidor é publicada separadamente como pré-release `appliance-v0.2.7`, sem ser oferecida pelo atualizador do painel. Os testes de boot BIOS/UEFI não substituem a homologação da instalação completa no equipamento de destino.
