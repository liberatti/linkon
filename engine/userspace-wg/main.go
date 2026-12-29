package main

import (
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"strings"
	"syscall"

	"golang.zx2c4.com/wireguard/conn"
	"golang.zx2c4.com/wireguard/device"
)

type PeerSyncSpec struct {
	PublicKey    string `json:"public_key"`
	PresharedKey string `json:"preshared_key"`
	IP           string `json:"ip"`
	SpaceID      int    `json:"space_id"`
}

type SyncPayload struct {
	PrivateKey string         `json:"private_key"`
	ListenPort int            `json:"listen_port"`
	Peers      []PeerSyncSpec `json:"peers"`
	Rules      []RuleSpec     `json:"rules"`
}

type PeerDump struct {
	Endpoint          string `json:"endpoint"`
	LastHandshakeSec  int64  `json:"last_handshake_sec"`
	RxBytes           int64  `json:"rx_bytes"`
	TxBytes           int64  `json:"tx_bytes"`
}

func b64ToHex(s string) (string, error) {
	raw, err := base64.StdEncoding.DecodeString(strings.TrimSpace(s))
	if err != nil || len(raw) != 32 {
		return "", fmt.Errorf("invalid base64 key")
	}
	return hex.EncodeToString(raw), nil
}

func hexToB64(s string) (string, error) {
	raw, err := hex.DecodeString(strings.TrimSpace(s))
	if err != nil || len(raw) != 32 {
		return "", fmt.Errorf("invalid hex key")
	}
	return base64.StdEncoding.EncodeToString(raw), nil
}

func main() {
	sockPath := flag.String("sock", "/tmp/linkon_wg_virtual.sock", "Unix control socket path")
	mtu := flag.Int("mtu", 1280, "Virtual TUN MTU")
	flag.Parse()

	acl := NewACLEngine()
	tunDev := newMemTun(*mtu, acl)
	wgLogger := &device.Logger{
		Verbosef: func(format string, args ...any) {
			msg := fmt.Sprintf(format, args...)
			if strings.Contains(msg, "handshake") || strings.Contains(msg, "Handshake") || strings.Contains(msg, "Keypair") {
				log.Printf("[wg-virtual] %s", msg)
			}
		},
		Errorf: func(format string, args ...any) {
			log.Printf("[wg-virtual] ERROR: "+format, args...)
		},
	}
	wgDev := device.NewDevice(tunDev, conn.NewDefaultBind(), wgLogger)
	defer wgDev.Close()

	if err := wgDev.Up(); err != nil {
		log.Fatalf("failed to bring up virtual wireguard device: %v", err)
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte("ok"))
	})

	mux.HandleFunc("/sync", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodPost {
			http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
			return
		}
		var payload SyncPayload
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		privHex, err := b64ToHex(payload.PrivateKey)
		if err != nil {
			http.Error(w, "invalid private_key", http.StatusBadRequest)
			return
		}
		if payload.ListenPort <= 0 {
			payload.ListenPort = 51820
		}

		var sb strings.Builder
		sb.WriteString(fmt.Sprintf("private_key=%s\n", privHex))
		sb.WriteString(fmt.Sprintf("listen_port=%d\n", payload.ListenPort))
		sb.WriteString("replace_peers=true\n")

		peerSpaces := make(map[string]int, len(payload.Peers))
		for _, p := range payload.Peers {
			pubHex, err := b64ToHex(p.PublicKey)
			if err != nil {
				continue
			}
			sb.WriteString(fmt.Sprintf("public_key=%s\n", pubHex))
			if p.PresharedKey != "" {
				if pskHex, err := b64ToHex(p.PresharedKey); err == nil {
					sb.WriteString(fmt.Sprintf("preshared_key=%s\n", pskHex))
				}
			}
			sb.WriteString("replace_allowed_ips=true\n")
			sb.WriteString(fmt.Sprintf("allowed_ip=%s/32\n", strings.TrimSpace(p.IP)))
			peerSpaces[strings.TrimSpace(p.IP)] = p.SpaceID
		}

		if err := wgDev.IpcSet(sb.String()); err != nil {
			http.Error(w, fmt.Sprintf("IpcSet failed: %v", err), http.StatusInternalServerError)
			return
		}
		acl.Update(peerSpaces, payload.Rules)

		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]any{
			"success": true,
			"peers":   len(peerSpaces),
			"rules":   len(payload.Rules),
		})
	})

	mux.HandleFunc("/dump", func(w http.ResponseWriter, r *http.Request) {
		raw, err := wgDev.IpcGet()
		if err != nil {
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
		result := make(map[string]PeerDump)
		var curPub string
		var cur PeerDump
		flush := func() {
			if curPub != "" {
				result[curPub] = cur
			}
		}
		for _, line := range strings.Split(raw, "\n") {
			line = strings.TrimSpace(line)
			if line == "" {
				continue
			}
			k, v, ok := strings.Cut(line, "=")
			if !ok {
				continue
			}
			switch k {
			case "public_key":
				flush()
				cur = PeerDump{}
				if b64, err := hexToB64(v); err == nil {
					curPub = b64
				} else {
					curPub = ""
				}
			case "endpoint":
				cur.Endpoint = v
			case "last_handshake_time_sec":
				if n, err := strconv.ParseInt(v, 10, 64); err == nil {
					cur.LastHandshakeSec = n
				}
			case "rx_bytes":
				if n, err := strconv.ParseInt(v, 10, 64); err == nil {
					cur.RxBytes = n
				}
			case "tx_bytes":
				if n, err := strconv.ParseInt(v, 10, 64); err == nil {
					cur.TxBytes = n
				}
			}
		}
		flush()

		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]any{"peers": result})
	})

	_ = os.Remove(*sockPath)
	ln, err := net.Listen("unix", *sockPath)
	if err != nil {
		log.Fatalf("failed listening on %s: %v", *sockPath, err)
	}
	defer func() {
		_ = ln.Close()
		_ = os.Remove(*sockPath)
	}()

	srv := &http.Server{Handler: mux}
	go func() {
		if err := srv.Serve(ln); err != nil && err != http.ErrServerClosed {
			log.Printf("control server error: %v", err)
		}
	}()

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, syscall.SIGINT, syscall.SIGTERM)
	<-sigCh
	_ = srv.Close()
}
