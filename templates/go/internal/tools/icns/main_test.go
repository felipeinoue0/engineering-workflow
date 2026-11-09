package main

import (
	"bytes"
	"encoding/binary"
	"image"
	"image/color"
	"image/png"
	"testing"
)

// testPNG draws a square image large enough for every entry type.
func testPNG(t *testing.T, side int) []byte {
	t.Helper()

	img := image.NewNRGBA(image.Rect(0, 0, side, side))

	for y := 0; y < side; y++ {
		for x := 0; x < side; x++ {
			img.SetNRGBA(x, y, color.NRGBA{R: uint8(x % 256), G: uint8(y % 256), B: 40, A: 255})
		}
	}

	var buffer bytes.Buffer

	if err := png.Encode(&buffer, img); err != nil {
		t.Fatalf("encode fixture: %v", err)
	}

	return buffer.Bytes()
}

// parseICNS reads the header and every entry, returning the PNG payloads keyed
// by type.
func parseICNS(t *testing.T, container []byte) map[string][]byte {
	t.Helper()

	if len(container) < 8 || string(container[:4]) != "icns" {
		t.Fatalf("not an icns container: %q", container[:min(8, len(container))])
	}

	total := binary.BigEndian.Uint32(container[4:8])
	if int(total) != len(container) {
		t.Errorf("header length = %d, file length = %d", total, len(container))
	}

	entries := make(map[string][]byte)

	for at := 8; at+8 <= len(container); {
		kind := string(container[at : at+4])
		length := int(binary.BigEndian.Uint32(container[at+4 : at+8]))

		if length < 8 || at+length > len(container) {
			t.Fatalf("entry %q claims %d bytes at %d, past the %d-byte container", kind, length, at, len(container))
		}

		entries[kind] = container[at+8 : at+length]
		at += length
	}

	return entries
}

// Every entry holds a decodable PNG at the size its type names.
func TestBuildCoversEverySize(t *testing.T) {
	container, err := build(bytes.NewReader(testPNG(t, 512)))
	if err != nil {
		t.Fatalf("build: %v", err)
	}

	entries := parseICNS(t, container)

	if len(entries) != len(entryTypes) {
		t.Errorf("entries = %d, want %d", len(entries), len(entryTypes))
	}

	for _, want := range entryTypes {
		payload, ok := entries[want.kind]
		if !ok {
			t.Errorf("no %q entry", want.kind)
			continue
		}

		decoded, err := png.Decode(bytes.NewReader(payload))
		if err != nil {
			t.Errorf("%q entry does not decode: %v", want.kind, err)
			continue
		}

		if got := decoded.Bounds().Dx(); got != want.size || decoded.Bounds().Dy() != want.size {
			t.Errorf("%q is %dx%d, want %dx%d", want.kind, got, decoded.Bounds().Dy(), want.size, want.size)
		}
	}
}

// A small source fills only the entries it can, instead of upscaling a blurry
// 512 px image out of a 64 px one.
func TestBuildNeverUpscales(t *testing.T) {
	container, err := build(bytes.NewReader(testPNG(t, 64)))
	if err != nil {
		t.Fatalf("build: %v", err)
	}

	entries := parseICNS(t, container)

	for _, kind := range []string{"ic07", "ic08", "ic09"} {
		if _, ok := entries[kind]; ok {
			t.Errorf("%q was written from a 64 px source", kind)
		}
	}

	for _, kind := range []string{"icp4", "icp5", "icp6"} {
		if _, ok := entries[kind]; !ok {
			t.Errorf("%q is missing from a 64 px source", kind)
		}
	}
}

// The container length is the sum of its entries, not an estimate.
func TestHeaderLengthMatchesEntries(t *testing.T) {
	container, err := build(bytes.NewReader(testPNG(t, 512)))
	if err != nil {
		t.Fatalf("build: %v", err)
	}

	sum := 8

	for at := 8; at+8 <= len(container); {
		length := int(binary.BigEndian.Uint32(container[at+4 : at+8]))
		sum += length
		at += length
	}

	if sum != len(container) {
		t.Errorf("entries sum to %d, container is %d", sum, len(container))
	}
}

// A source smaller than the smallest entry is a build error, not an empty file.
func TestTooSmallSourceFails(t *testing.T) {
	if _, err := build(bytes.NewReader(testPNG(t, 8))); err == nil {
		t.Fatal("an 8 px source produced an icon; it should have failed")
	}
}
