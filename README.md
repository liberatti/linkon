# Linkon 🌐

<p align="center">
  <strong>Fast, secure public ingress and automated routing for WireGuard® endpoints.</strong>
</p>

<p align="center">
  <a href="https://github.com/liberatti/linkon/releases"><img src="https://img.shields.io/badge/release-v0.1.0-blue.svg?style=flat-square" alt="Release"></a>
  <a href="https://www.wireguard.com/"><img src="https://img.shields.io/badge/WireGuard-compatible-88171a.svg?style=flat-square" alt="WireGuard"></a>
  <a href="https://duckdb.org/"><img src="https://img.shields.io/badge/DuckDB-embedded-FFF000.svg?style=flat-square&logo=duckdb&logoColor=black" alt="DuckDB"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-green.svg?style=flat-square" alt="License"></a>
  <a href="https://github.com/liberatti/linkon/pulls"><img src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg?style=flat-square" alt="PRs Welcome"></a>
</p>

---

## 📖 Overview

**Linkon** is an open-source overlay routing and public ingress platform. It connects distributed endpoints and private services across secure **WireGuard®** tunnels and publishes them to public web URLs with automated SSL/TLS termination, zero-trust controls, and DNS management.

Whether you need to expose local development servers, private home-lab resources, or edge workloads without opening firewall ports, Linkon provisions secure tunnels and delivers public URLs in seconds.

---

## ✨ Key Features

- 🔒 **WireGuard® Tunnels & Public Ingress**: Provision secure peer-to-peer tunnels and publish private endpoints to custom, public HTTPS domains.
- 📜 **Automated SSL/TLS (ACME / Let's Encrypt)**: Automatic zero-touch certificate issuance, verification, and renewals.
- ⚡ **Lightweight & High-Performance Core**: Python/Flask REST backend backed by high-speed embedded **DuckDB** persistence.
- 🎨 **Modern Futuristic UI**: Angular Material (M3) dark-themed dashboard for real-time monitoring and tunnel orchestration.
- 🧭 **DNS & Traffic Orchestration**: Dynamic DNS record creation and routing for published endpoints.
- 📊 **Audit & Observability**: Integrated log rotation, connection metrics, and compatibility with OpenSearch / ElasticSearch.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Private["🔒 Private Network / Edge"]
        Endpoint["Private Endpoint\n(Local Service)"]
        WGAgent["WireGuard Client"]
        Endpoint <--> WGAgent
    end

    subgraph Linkon["⚡ Linkon Platform"]
        Gateway["WireGuard Ingress Gateway"]
        API["Linkon API & Controller\n(Flask + DuckDB)"]
        ACME["ACME / SSL Engine"]
        Proxy["Reverse Proxy & Router"]
        
        Gateway <--> Proxy
        API --> ACME
        API --> Proxy
    end

    subgraph Public["🌐 Public Internet"]
        User["Client Browser / App"]
        DNS["Public DNS"]
    end

    WGAgent <-- "Encrypted WireGuard Tunnel" --> Gateway
    User <-- "HTTPS (Public URL)" --> Proxy
    Proxy --- DNS
```

### Backend Architecture (`api/`)

```text
api/
├── controller/    # REST API endpoints & request lifecycle (Flask MethodViews)
├── model/         # Validation schemas, DTOs & serializations (Marshmallow)
├── repository/    # DuckDB DAOs & persistence layer (DuckDAO)
├── services/      # Core business logic, DNS, IPXA & external integrations
└── tools/         # Workers: ACME certificate renewals, log rotation, cron jobs
```

---

## 🚀 Getting Started

### Prerequisites

- Docker & Docker Compose (or Python 3.11+ / Node.js 20+)
- Linux kernel with WireGuard support (`wireguard-tools`)

### Quick Start with Docker Compose

1. **Clone the repository:**
   ```bash
   git clone https://github.com/liberatti/linkon.git
   cd linkon
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your domain and secret keys
   ```

3. **Start the services:**
   ```bash
   docker compose up -d
   ```

4. **Access the Dashboard:**
   Open `http://localhost:4200` (or your configured domain) in your browser.

---

## 🔐 Keycloak OIDC Client Setup

Para autenticar no Linkon via Keycloak, crie um client OIDC no realm (por exemplo, `master` ou realm dedicado) com as seguintes configurações:

### Configurações Gerais do Client

- **Client ID:** `linkon-api`
- **Client authentication:** `On` (Client type: Confidential / `client-secret`)
- **Valid redirect URIs:** `http://localhost:4200/*` (ou `*`)
- **Valid post logout redirect URIs:** `http://localhost:4200/*` (ou `*`)
- **Web origins:** `http://localhost:4200` (ou `*`)
- **Base URL:** `http://localhost:4200`
- **Authentication flow:** Standard Flow (Authorization Code) habilitado

### Client Scopes & Mappers

1. **Default Client Scopes:**
   - Deixe apenas: `acr`, `profile`, `basic`, `email` *(remova o escopo `roles` para não incluir `realm_access` indesejado no token)*.
2. **Optional Client Scopes:**
   - Adicione: `offline_access` *(necessário para emissão de Refresh Tokens)*.
3. **Protocol Mappers (Mappers Dedicados em `Clients -> linkon-api -> Client scopes -> linkon-api-dedicated`):**
   - **`groups`**: Mapper do tipo **Group Membership** (`oidc-group-membership-mapper`), mapeando para a claim `groups` (Full path: `OFF`).
   - **`client roles`**: Mapper do tipo **User Client Role** (`oidc-usermodel-client-role-mapper`), mapeando para a claim `resource_access.${client_id}.roles`.
   - **`locale`**: Mapper do tipo **User Attribute** (`oidc-usermodel-attribute-mapper`), mapeando o atributo `locale`.

<details>
<summary><strong>📄 JSON de Importação do Client (Clique para expandir)</strong></summary>

Você pode importar este client diretamente no Keycloak em **Clients -> Import client**:

```json
{
  "clientId": "linkon-api",
  "name": "LinkON-api",
  "description": "",
  "rootUrl": "",
  "adminUrl": "",
  "baseUrl": "http://localhost:4200",
  "surrogateAuthRequired": false,
  "enabled": true,
  "alwaysDisplayInConsole": false,
  "clientAuthenticatorType": "client-secret",
  "secret": "wTvNcOcDP7w1iZiaXT4LYXDyFRsU5bdv",
  "redirectUris": [
    "*"
  ],
  "webOrigins": [
    "*"
  ],
  "notBefore": 0,
  "bearerOnly": false,
  "consentRequired": false,
  "standardFlowEnabled": true,
  "implicitFlowEnabled": false,
  "directAccessGrantsEnabled": true,
  "serviceAccountsEnabled": false,
  "publicClient": false,
  "frontchannelLogout": true,
  "protocol": "openid-connect",
  "attributes": {
    "logout.confirmation.enabled": "false",
    "client.secret.creation.time": "1791490138",
    "oauth2.jwt.authorization.grant.enabled": "false",
    "standard.token.exchange.enabled": "false",
    "frontchannel.logout.session.required": "true",
    "post.logout.redirect.uris": "*",
    "oauth2.device.authorization.grant.enabled": "false",
    "backchannel.logout.revoke.offline.tokens": "false",
    "realm_client": "false",
    "oidc.ciba.grant.enabled": "false",
    "backchannel.logout.session.required": "true",
    "display.on.consent.screen": "false",
    "dpop.bound.access.tokens": "false",
    "login_theme": "",
    "consent.screen.text": "",
    "frontchannel.logout.url": ""
  },
  "authenticationFlowBindingOverrides": {},
  "fullScopeAllowed": true,
  "nodeReRegistrationTimeout": -1,
  "protocolMappers": [
    {
      "name": "groups",
      "protocol": "openid-connect",
      "protocolMapper": "oidc-group-membership-mapper",
      "consentRequired": false,
      "config": {
        "full.path": "false",
        "introspection.token.claim": "true",
        "userinfo.token.claim": "true",
        "multivalued": "true",
        "id.token.claim": "true",
        "lightweight.claim": "false",
        "access.token.claim": "true",
        "claim.name": "groups"
      }
    },
    {
      "name": "client roles",
      "protocol": "openid-connect",
      "protocolMapper": "oidc-usermodel-client-role-mapper",
      "consentRequired": false,
      "config": {
        "user.attribute": "foo",
        "introspection.token.claim": "true",
        "access.token.claim": "true",
        "claim.name": "resource_access.${client_id}.roles",
        "jsonType.label": "String",
        "multivalued": "true"
      }
    },
    {
      "name": "locale",
      "protocol": "openid-connect",
      "protocolMapper": "oidc-usermodel-attribute-mapper",
      "consentRequired": false,
      "config": {
        "introspection.token.claim": "true",
        "userinfo.token.claim": "true",
        "user.attribute": "locale",
        "id.token.claim": "true",
        "access.token.claim": "true",
        "claim.name": "locale",
        "jsonType.label": "String"
      }
    }
  ],
  "defaultClientScopes": [
    "acr",
    "profile",
    "basic",
    "email"
  ],
  "optionalClientScopes": [
    "offline_access"
  ],
  "access": {
    "view": true,
    "configure": true,
    "manage": true
  },
  "authorizationServicesEnabled": false
}
```
</details>

---

## 🛠️ Development Setup

### Backend (API)
```bash
cd api
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Frontend (UI)
```bash
cd web
npm install
npm start
```

---

## 🗺️ Roadmap

- [ ] Multi-region mesh routing
- [ ] OIDC / OAuth2 Single Sign-On (SSO) & RBAC
- [ ] Native macOS, Windows & Linux CLI agents
- [ ] Prometheus & OpenTelemetry metric exporters
- [ ] Custom domain CNAME mapping with automatic HTTP challenges

---

## 🤝 Contributing

Contributions are warmly welcomed! Please read our contributing guidelines and feel free to open issues or submit pull requests.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the [Apache 2.0 License](LICENSE).

*WireGuard is a registered trademark of Jason A. Donenfeld.*

