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
- ⚡ **Lightweight & High-Performance Core**: Python/Flask REST backend backed by embedded **DuckDB** persistence.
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

## 🔐 JWT Authentication & RBAC

Linkon uses built-in **JWT** authentication (`JWTManager` + `bcrypt` password hashing) and role-based access control (`authorities`: `superuser`, `admin`, `viewer`).

Configure the JWT parameters via environment variables (or `docker-compose.yml`):

- `JWT_SECRET_KEY`: Secret key used to sign and verify JWT tokens (change in production).
- `JWT_ALGORITHM`: Signing algorithm (default: `HS256`).
- `JWT_AUD`: Expected JWT audience claim (default: `linkon`).
- `JWT_EXPIRE`: Access token lifetime in seconds (default: `3600`).

Endpoints exposed under `/api/auth`:

- `POST /api/auth/register` — Register a new user and provision a default space.
- `POST /api/auth/login` — Authenticate with username/email and password.
- `POST /api/auth/refresh` — Renew access/refresh tokens.
- `GET /api/auth/me` — Retrieve the authenticated user profile.
- `POST /api/auth/logout` — Acknowledge client logout.

---

## 🛠️ Development Setup

### Backend (API)
```bash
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
- [x] JWT Authentication & RBAC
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

