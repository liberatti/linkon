# Guia do Usuário

Este guia apresenta todas as telas e diálogos do console web do **LinkOn**.

---

## 1. Login

Acesse o console do LinkOn em `http://<host>:5000` (ou no domínio HTTPS configurado).

![Tela de Login](/assets/screenshots/01-login.png)

- Em uma instalação limpa sem `/data/config.json`, faça login com a conta administradora inicial (`admin` / `admin`, configurável via `ADMIN_USERNAME` e `ADMIN_PASSWORD`).
- Utilize o seletor no rodapé para alternar o idioma entre **Português** e **English** a qualquer momento.

---

## 2. Painel de Controle (Dashboard)

Após autenticar, o **Dashboard** exibe uma visão geral em tempo real do Space ativo e dos serviços do servidor.

![Dashboard](/assets/screenshots/02-dashboard.png)

- **Status de Serviços**: Mostra o estado em tempo real do **WireGuard**, **wstunnel** e **Userspace**, além do `WG_MODE` ativo (`native` ou `virtual`).
- **Atualizar**: Recarrega sob demanda os indicadores e o status dos serviços.
- **Menu Lateral**: Alterne entre Spaces, navegue pelos módulos ou recolha a barra lateral para ganhar espaço.

---

## 3. Gerenciamento de Spaces

Os **Spaces** isolam peers em sub-redes `/24` dedicadas, com política padrão `DROP` entre Spaces diferentes.

### Alternar e Gerenciar Spaces

Clique no seletor de Space no topo da barra lateral para trocar o Space ativo ou abrir o diálogo de gerenciamento:

![Diálogo de Spaces](/assets/screenshots/03-spaces-dialog.png)

### Criar ou Editar um Space

Clique em **Novo Space** (ou edite um existente) para definir nome, descrição e sub-rede `/24`:

![Formulário de Space](/assets/screenshots/04-space-form-dialog.png)

---

## 4. Gerenciamento de Peers

Acesse **Peers** no menu lateral para listar, filtrar e gerenciar todos os dispositivos WireGuard do Space ativo.

![Lista de Peers](/assets/screenshots/05-peers.png)

### Cadastrar Novo Peer

Clique em **Novo Peer** para provisionar um dispositivo. O LinkOn gera automaticamente o par de chaves WireGuard, a PresharedKey e o próximo IP overlay disponível na sub-rede do Space, permitindo escolher o modo de transporte padrão (**UDP Direto** ou **WebSocket / wstunnel**):

![Formulário de Novo Peer](/assets/screenshots/06-peer-form-dialog.png)

### Configuração do Peer — LinkOn Client (JSON)

Clique no ícone de configuração de um peer para abrir o diálogo **Configuração do Peer**. Com **LinkOn Client** selecionado, copie ou baixe o bundle `.json` contendo `mode`, `config_content`, `direct_endpoint` e os parâmetros do `wstunnel`:

![Configuração do Peer - LinkOn Client](/assets/screenshots/07-peer-config-linkon.png)

### Configuração do Peer — WireGuard Nativo (`.conf`)

Altere o seletor **Cliente** para **WireGuard Nativo** e escolha o sistema operacional (**Linux**, **macOS** ou **Windows**) para copiar ou baixar o arquivo `.conf` padrão (no Linux, o comando `wg-quick up` pronto para execução também é exibido):

![Configuração do Peer - WireGuard Nativo](/assets/screenshots/08-peer-config-wireguard.png)

### Sessões do Peer

Clique na ação de sessões/histórico do peer para consultar a conexão ativa (endpoint remoto, último handshake e contadores de tráfego RX/TX) e o histórico de sessões:

![Diálogo de Sessões do Peer](/assets/screenshots/09-peer-sessions-dialog.png)

---

## 5. Regras de Acesso

Como o encaminhamento intra-Space adota `DROP` por padrão, os peers só se comunicam nas portas explicitamente liberadas. Acesse **Regras de Acesso** para gerenciar as permissões do Space ativo.

![Lista de Regras de Acesso](/assets/screenshots/10-rules.png)

### Criar Regra de Acesso

Clique em **Nova Regra** e escolha um dos tipos de regra disponíveis:

- **Routing (`routing`)**: Autoriza tráfego interno entre peers (`peer origem -> peer destino:porta`) em uma porta TCP ou UDP específica dentro do mesmo Space (`nftables` no modo `native`, ACL em userspace no modo `virtual`).
- **Service (`service`)**: Expõe externamente uma porta TCP/UDP de um peer pelo host WireGuard (`internet -> porta no WireGuard -> peer destino:porta`) via DNAT no `nftables` (`WG_MODE=native`).
- **Host / Docker (`host`)**: Permite que um peer específico — ou **Todos os peers do Space** — acesse um serviço no host ou na rede Docker através do IP do Hub (`peer -> 10.100.0.1:porta_hub -> target_host:porta`), aceitando nomes de serviço Docker, `host.docker.internal` ou endereços IPv4 acessíveis pelo container LinkOn (`WG_MODE=native`).

![Formulário de Nova Regra](/assets/screenshots/11-rule-form-dialog.png)

---

## 6. Usuários e Controle de Acesso (RBAC)

Administradores podem gerenciar contas do console e perfis de permissão (`superuser`, `admin`, `viewer`) em **Usuários**.

![Lista de Usuários](/assets/screenshots/12-users.png)

### Criar ou Editar Usuário

Clique em **Novo Usuário** para criar uma conta, definir papel/permissões e informar a senha inicial:

![Formulário de Novo Usuário](/assets/screenshots/13-user-form-dialog.png)

---

## 7. Configurações Globais

Acesse **Configurações** para ajustar os parâmetros do hub WireGuard e do túnel WebSocket (`wstunnel`).

![Configurações Globais](/assets/screenshots/14-settings.png)

- **Hub WireGuard**: Endpoint Público (DNS ou IP), Porta Pública UDP, ListenPort, Endereço Overlay do Servidor, DNS, PersistentKeepalive e MTU.
- **Túnel WebSocket (`wstunnel`)**: Habilite o servidor `wstunnel` embutido, defina a porta TCP (`8080`), a URL pública `ws://` ou `wss://` e o prefixo de path opcional.
- **Exportar / Importar `config.json`**: Faça backup ou restaure a configuração completa (Spaces, Peers e Regras).
- **Aplicar Configuração**: Renderiza `wg0.conf`, `nftables.conf` e `linkon_ports.nft` (ou sincroniza o hub userspace em `WG_MODE=virtual`) aplicando as alterações sem derrubar túneis ativos.
