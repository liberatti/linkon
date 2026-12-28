package main

import (
	"encoding/binary"
	"net"
	"strings"
	"sync"
	"time"
)

type RuleSpec struct {
	SrcIP string `json:"src_ip"`
	DstIP string `json:"dst_ip"`
	Proto string `json:"proto"`
	Port  uint16 `json:"port"`
}

type ruleKey struct {
	srcIP [4]byte
	dstIP [4]byte
	proto uint8
	port  uint16
}

type flowKey struct {
	srcIP [4]byte
	dstIP [4]byte
	proto uint8
	sPort uint16
	dPort uint16
}

type ACLEngine struct {
	mu        sync.RWMutex
	allowed   map[ruleKey]struct{}
	peerSpace map[[4]byte]int
	conntrack map[flowKey]int64
}

func NewACLEngine() *ACLEngine {
	return &ACLEngine{
		allowed:   make(map[ruleKey]struct{}),
		peerSpace: make(map[[4]byte]int),
		conntrack: make(map[flowKey]int64),
	}
}

func parseIPv4(s string) ([4]byte, bool) {
	var out [4]byte
	ip := net.ParseIP(strings.TrimSpace(s)).To4()
	if ip == nil {
		return out, false
	}
	copy(out[:], ip)
	return out, true
}

func (a *ACLEngine) Update(peerSpaces map[string]int, rules []RuleSpec) {
	nextAllowed := make(map[ruleKey]struct{}, len(rules))
	for _, r := range rules {
		src, ok1 := parseIPv4(r.SrcIP)
		dst, ok2 := parseIPv4(r.DstIP)
		if !ok1 || !ok2 || r.Port == 0 {
			continue
		}
		var proto uint8
		switch strings.ToLower(strings.TrimSpace(r.Proto)) {
		case "tcp":
			proto = 6
		case "udp":
			proto = 17
		default:
			continue
		}
		nextAllowed[ruleKey{srcIP: src, dstIP: dst, proto: proto, port: r.Port}] = struct{}{}
	}

	nextSpaces := make(map[[4]byte]int, len(peerSpaces))
	for ipStr, spaceID := range peerSpaces {
		if ip4, ok := parseIPv4(ipStr); ok {
			nextSpaces[ip4] = spaceID
		}
	}

	a.mu.Lock()
	a.allowed = nextAllowed
	a.peerSpace = nextSpaces
	a.conntrack = make(map[flowKey]int64)
	a.mu.Unlock()
}

// IsPeer reports whether ip belongs to an active registered peer.
func (a *ACLEngine) IsPeer(ip [4]byte) bool {
	a.mu.RLock()
	_, ok := a.peerSpace[ip]
	a.mu.RUnlock()
	return ok
}

// AllowPacket inspects an IPv4 packet and enforces Space isolation + allowlist rules.
func (a *ACLEngine) AllowPacket(pkt []byte) bool {
	if len(pkt) < 20 || (pkt[0]>>4) != 4 {
		return false
	}
	ihl := int(pkt[0]&0x0f) * 4
	if ihl < 20 || len(pkt) < ihl {
		return false
	}

	proto := pkt[9]
	if proto != 6 && proto != 17 {
		return false
	}
	if len(pkt) < ihl+4 {
		return false
	}

	var srcIP, dstIP [4]byte
	copy(srcIP[:], pkt[12:16])
	copy(dstIP[:], pkt[16:20])

	sPort := binary.BigEndian.Uint16(pkt[ihl : ihl+2])
	dPort := binary.BigEndian.Uint16(pkt[ihl+2 : ihl+4])
	now := time.Now().Unix()

	a.mu.RLock()
	srcSpace, okSrc := a.peerSpace[srcIP]
	dstSpace, okDst := a.peerSpace[dstIP]
	if !okSrc || !okDst || srcSpace != dstSpace {
		a.mu.RUnlock()
		return false
	}

	rk := ruleKey{srcIP: srcIP, dstIP: dstIP, proto: proto, port: dPort}
	_, ruleMatch := a.allowed[rk]
	if !ruleMatch {
		fk := flowKey{srcIP: srcIP, dstIP: dstIP, proto: proto, sPort: sPort, dPort: dPort}
		exp, ok := a.conntrack[fk]
		a.mu.RUnlock()
		return ok && exp >= now
	}
	a.mu.RUnlock()

	// Record reverse flow for established/return traffic (5-minute TTL)
	revKey := flowKey{srcIP: dstIP, dstIP: srcIP, proto: proto, sPort: dPort, dPort: sPort}
	a.mu.Lock()
	if len(a.conntrack) > 16384 {
		for k, exp := range a.conntrack {
			if exp < now {
				delete(a.conntrack, k)
			}
		}
	}
	a.conntrack[revKey] = now + 300
	a.mu.Unlock()
	return true
}
