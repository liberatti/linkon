# User Guide

This guide walks through every screen and dialog in the **LinkOn** Web Console.

---

## 1. Sign In

Access the LinkOn console at `http://<host>:5000` (or your configured HTTPS domain).

![Login Screen](/assets/screenshots/01-login.png)

- On a fresh installation without `/data/config.json`, sign in with the initial administrator account (`admin` / `admin`, customizable via `ADMIN_USERNAME` and `ADMIN_PASSWORD`).
- Use the language switcher in the footer to toggle between **Português** and **English** at any time.

---

## 2. Dashboard

After signing in, the **Dashboard** gives you a real-time overview of the active Space and runtime services.

![Dashboard](/assets/screenshots/02-dashboard.png)

- **Services Status**: Displays live state for **WireGuard**, **wstunnel**, and **Userspace**, along with the active `WG_MODE` (`native` or `virtual`).
- **Refresh**: Manually refreshes live metrics and service state.
- **Sidebar**: Switch Spaces, navigate between modules, or collapse the sidebar for more workspace.

---

## 3. Spaces Management

**Spaces** isolate peers into dedicated `/24` overlay subnets with default-`DROP` inter-Space forwarding.

### Switching & Managing Spaces

Click the Space selector at the top of the sidebar to switch the active Space or open the **Manage Spaces** dialog:

![Spaces Dialog](/assets/screenshots/03-spaces-dialog.png)

### Creating or Editing a Space

Click **New Space** (or edit an existing Space) to define its name, description, and `/24` subnet:

![New Space Dialog](/assets/screenshots/04-space-form-dialog.png)

---

## 4. Peer Management

Open **Peers** in the sidebar to view, filter, and manage all WireGuard spokes in the active Space.

![Peers List](/assets/screenshots/05-peers.png)

### Creating a Peer

Click **New Peer** to provision a new device. LinkOn automatically generates the WireGuard keypair, PresharedKey, and next available overlay IP in the Space subnet, and lets you choose the default transport mode (**Direct UDP** or **WebSocket / wstunnel**):

![New Peer Dialog](/assets/screenshots/06-peer-form-dialog.png)

### Peer Configuration — LinkOn Client (JSON)

Click the configuration icon on any peer row to open **Peer Configuration**. With **LinkOn Client** selected, copy or download the `.json` profile bundle containing `mode`, `config_content`, `direct_endpoint`, and `wstunnel` parameters:

![Peer Configuration - LinkOn Client](/assets/screenshots/07-peer-config-linkon.png)

### Peer Configuration — Native WireGuard (`.conf`)

Switch the **Client** selector to **Native WireGuard** and select your operating system (**Linux**, **macOS**, or **Windows**) to copy or download the standard `.conf` file (on Linux, the ready-to-run `wg-quick up` command is also displayed):

![Peer Configuration - Native WireGuard](/assets/screenshots/08-peer-config-wireguard.png)

### Peer Sessions

Click the sessions/history action on a peer to inspect its active connection state (remote endpoint, last handshake, RX/TX counters) and historical sessions:

![Peer Sessions Dialog](/assets/screenshots/09-peer-sessions-dialog.png)

---

## 5. Access Rules

Because intra-Space forwarding defaults to `DROP`, peers can only reach each other on explicitly allowed ports. Open **Access Rules** to manage allowlists for the active Space.

![Access Rules List](/assets/screenshots/10-rules.png)

### Creating an Access Rule

Click **New Rule** and choose one of the supported rule types:

- **Routing (`routing`)**: Authorizes internal peer-to-peer traffic (`src_peer -> dst_peer:port`) on a specific TCP or UDP port within the same Space (`nftables` in `native` mode, userspace ACL in `virtual` mode).
- **Service (`service`)**: Exposes a peer's internal TCP/UDP port externally through the WireGuard host (`internet -> listen_port -> dst_peer:port`) via `nftables` DNAT (`WG_MODE=native`).
- **Host / Docker (`host`)**: Grants a specific source peer — or **All peers in Space** — access to a service on the host or Docker network through the Hub overlay IP (`peer -> 10.100.0.1:hub_port -> target_host:port`), accepting Docker service names, `host.docker.internal`, or IPv4 addresses reachable from the LinkOn container (`WG_MODE=native`).

![New Access Rule Dialog](/assets/screenshots/11-rule-form-dialog.png)

---

## 6. Users & RBAC

Administrators can manage console accounts and role-based access control (`superuser`, `admin`, `viewer`) under **Users**.

![Users List](/assets/screenshots/12-users.png)

### Creating or Editing a User

Click **New User** to create an account, assign its role and authorities, and set its initial password:

![New User Dialog](/assets/screenshots/13-user-form-dialog.png)

---

## 7. Global Settings

Open **Settings** to configure the WireGuard hub and WebSocket tunnel (`wstunnel`) parameters.

![Global Settings](/assets/screenshots/14-settings.png)

- **WireGuard Hub**: Public Endpoint (DNS or IP), Public UDP Port, ListenPort, Server Overlay Address, DNS, PersistentKeepalive, and MTU.
- **WebSocket Tunnel (`wstunnel`)**: Toggle the built-in `wstunnel` server, set its TCP port (`8080`), public `ws://` or `wss://` URL, and optional HTTP upgrade path prefix.
- **Export / Import `config.json`**: Back up or restore your complete LinkOn configuration, Spaces, Peers, and Rules.
- **Apply Configuration**: Renders `wg0.conf`, `nftables.conf`, and `linkon_ports.nft` (or syncs the userspace hub in `WG_MODE=virtual`) and applies changes without dropping active tunnels.
