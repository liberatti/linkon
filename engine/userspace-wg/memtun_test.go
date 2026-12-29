package main

import (
	"encoding/binary"
	"testing"
)

func buildICMPv4EchoRequest(src, dst [4]byte, payload []byte) []byte {
	totalLen := 20 + 8 + len(payload)
	pkt := make([]byte, totalLen)
	pkt[0] = 0x45 // IPv4, IHL=5 (20 bytes)
	binary.BigEndian.PutUint16(pkt[2:4], uint16(totalLen))
	pkt[8] = 128 // TTL
	pkt[9] = 1   // ICMP
	copy(pkt[12:16], src[:])
	copy(pkt[16:20], dst[:])
	binary.BigEndian.PutUint16(pkt[10:12], ipChecksum(pkt[:20]))

	pkt[20] = 8 // Echo Request
	pkt[21] = 0 // Code 0
	binary.BigEndian.PutUint16(pkt[24:26], 0x1234) // ID
	binary.BigEndian.PutUint16(pkt[26:28], 1)      // Seq
	copy(pkt[28:], payload)
	binary.BigEndian.PutUint16(pkt[22:24], ipChecksum(pkt[20:]))
	return pkt
}

func TestGatewayICMPReply(t *testing.T) {
	acl := NewACLEngine()
	acl.Update(map[string]int{"10.100.1.2": 1}, nil)
	mt := newMemTun(1280, acl)
	defer mt.Close()

	// 32-byte Windows ping payload + extra trailing padding bytes
	payload := []byte("abcdefghijklmnopqrstuvwabcdefghi")
	req := append(buildICMPv4EchoRequest([4]byte{10, 100, 1, 2}, [4]byte{10, 100, 1, 1}, payload), 0, 0, 0, 0)

	reply, ok := mt.tryGatewayICMPReply(req)
	if !ok {
		t.Fatal("expected ICMP echo reply for Space gateway 10.100.1.1")
	}
	if len(reply) != 60 {
		t.Fatalf("reply len = %d, want 60 (trimmed to IPv4 TotalLength)", len(reply))
	}
	if reply[20] != 0 {
		t.Fatalf("ICMP type = %d, want 0 (Echo Reply)", reply[20])
	}
	if ipChecksum(reply[:20]) != 0 {
		t.Fatalf("invalid IPv4 header checksum: 0x%x", ipChecksum(reply[:20]))
	}
	if ipChecksum(reply[20:]) != 0 {
		t.Fatalf("invalid ICMP checksum: 0x%x", ipChecksum(reply[20:]))
	}
	if [4]byte(reply[12:16]) != [4]byte{10, 100, 1, 1} || [4]byte(reply[16:20]) != [4]byte{10, 100, 1, 2} {
		t.Fatalf("unexpected swapped IPs: src=%v dst=%v", reply[12:16], reply[16:20])
	}
}
