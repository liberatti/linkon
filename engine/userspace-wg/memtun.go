package main

import (
	"encoding/binary"
	"io"
	"log"
	"net"
	"os"
	"sync"

	"golang.zx2c4.com/wireguard/tun"
)

// memTun implements tun.Device in memory without /dev/net/tun or NET_ADMIN.
// Decrypted packets written by wireguard-go are filtered by ACLEngine and
// looped back into the inbound channel for encryption to the destination peer.
type memTun struct {
	mtu     int
	acl     *ACLEngine
	events  chan tun.Event
	inbound chan []byte
	closed  chan struct{}
	once    sync.Once
}

func newMemTun(mtu int, acl *ACLEngine) *memTun {
	if mtu <= 0 {
		mtu = 1280
	}
	t := &memTun{
		mtu:     mtu,
		acl:     acl,
		events:  make(chan tun.Event, 4),
		inbound: make(chan []byte, 512),
		closed:  make(chan struct{}),
	}
	t.events <- tun.EventUp
	return t
}

func (t *memTun) File() *os.File { return nil }

func (t *memTun) Read(bufs [][]byte, sizes []int, offset int) (int, error) {
	select {
	case <-t.closed:
		return 0, io.EOF
	case pkt := <-t.inbound:
		if len(bufs) == 0 || len(bufs[0]) < offset+len(pkt) {
			return 0, nil
		}
		copy(bufs[0][offset:], pkt)
		sizes[0] = len(pkt)
		return 1, nil
	}
}

func (t *memTun) Write(bufs [][]byte, offset int) (int, error) {
	count := 0
	for _, buf := range bufs {
		if len(buf) <= offset {
			continue
		}
		pkt := buf[offset:]
		if reply, ok := t.tryGatewayICMPReply(pkt); ok {
			select {
			case t.inbound <- reply:
			case <-t.closed:
				return count, io.EOF
			default:
			}
			count++
			continue
		}
		if t.acl != nil && !t.acl.AllowPacket(pkt) {
			count++
			continue
		}
		cp := make([]byte, len(pkt))
		copy(cp, pkt)
		select {
		case t.inbound <- cp:
		case <-t.closed:
			return count, io.EOF
		default:
			// Drop when inbound queue is full rather than blocking wireguard-go
		}
		count++
	}
	return count, nil
}

func (t *memTun) MTU() (int, error)           { return t.mtu, nil }
func (t *memTun) Name() (string, error)       { return "linkon-virtual0", nil }
func (t *memTun) Events() <-chan tun.Event    { return t.events }
func (t *memTun) BatchSize() int              { return 1 }

func (t *memTun) Close() error {
	t.once.Do(func() {
		close(t.closed)
		close(t.events)
	})
	return nil
}

// tryGatewayICMPReply answers IPv4 ICMP Echo Requests from active peers targeting
// their Space gateway (x.x.x.1) or the hub address (10.100.0.1).
func (t *memTun) tryGatewayICMPReply(pkt []byte) ([]byte, bool) {
	if len(pkt) < 28 || (pkt[0]>>4) != 4 {
		return nil, false
	}
	ihl := int(pkt[0]&0x0f) * 4
	if ihl < 20 || len(pkt) < ihl+8 {
		return nil, false
	}
	totalLen := int(binary.BigEndian.Uint16(pkt[2:4]))
	if totalLen < ihl+8 || totalLen > len(pkt) {
		totalLen = len(pkt)
	}
	pkt = pkt[:totalLen]

	// Protocol 1 = ICMP; Type 8 Code 0 = Echo Request
	if pkt[9] != 1 || pkt[ihl] != 8 || pkt[ihl+1] != 0 {
		return nil, false
	}

	var srcIP, dstIP [4]byte
	copy(srcIP[:], pkt[12:16])
	copy(dstIP[:], pkt[16:20])

	if t.acl != nil && !t.acl.IsPeer(srcIP) {
		return nil, false
	}

	isSpaceGateway := dstIP[0] == srcIP[0] && dstIP[1] == srcIP[1] && dstIP[2] == srcIP[2] && dstIP[3] == 1
	isHubGateway := dstIP == [4]byte{10, 100, 0, 1}
	if !isSpaceGateway && !isHubGateway {
		return nil, false
	}

	reply := make([]byte, len(pkt))
	copy(reply, pkt)

	// Swap source and destination IPv4 addresses and reset TTL
	copy(reply[12:16], dstIP[:])
	copy(reply[16:20], srcIP[:])
	reply[8] = 64

	// Recalculate IPv4 header checksum
	reply[10], reply[11] = 0, 0
	binary.BigEndian.PutUint16(reply[10:12], ipChecksum(reply[:ihl]))

	// Set ICMP Type = 0 (Echo Reply) and recalculate ICMP checksum
	reply[ihl] = 0
	reply[ihl+2], reply[ihl+3] = 0, 0
	binary.BigEndian.PutUint16(reply[ihl+2:ihl+4], ipChecksum(reply[ihl:]))

	log.Printf("[wg-virtual] ICMP echo reply %s -> %s (%d bytes)", net.IP(dstIP[:]), net.IP(srcIP[:]), len(reply))
	return reply, true
}

func ipChecksum(data []byte) uint16 {
	var sum uint32
	for i := 0; i+1 < len(data); i += 2 {
		sum += uint32(binary.BigEndian.Uint16(data[i : i+2]))
	}
	if len(data)%2 == 1 {
		sum += uint32(data[len(data)-1]) << 8
	}
	for sum > 0xffff {
		sum = (sum >> 16) + (sum & 0xffff)
	}
	return ^uint16(sum)
}
