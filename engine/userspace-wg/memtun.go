package main

import (
	"io"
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
