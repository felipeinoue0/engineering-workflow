// Command icns writes a macOS .icns container from one PNG, the same PNG the
// Windows resources are generated from.
//
// macOS reads an application icon from an .icns file, and the only official
// writer is `iconutil`, which exists on macOS only. The container is simple
// (a header and length-prefixed entries, each holding either raw pixels or a
// PNG), so this writes it on any host and needs no Apple toolchain:
//
//	go run ./internal/tools/icns -icon assets/logo.png -out build/icons/icon.icns
//
// Each entry is PNG-compressed, which the format has accepted since 10.7, so a
// 512 px icon stays a few kilobytes instead of a megabyte of raw ARGB.
package main

import (
	"bytes"
	"encoding/binary"
	"flag"
	"fmt"
	"image"
	"image/color"
	"image/png"
	"io"
	"math"
	"os"
)

// icnsType is one entry type and the pixel size macOS expects in it. The set is
// the flat (non-retina) ladder from 16 to 512 px; every macOS version that runs
// Fyne reads it.
type icnsType struct {
	kind string
	size int
}

var entryTypes = []icnsType{
	{"icp4", 16},
	{"icp5", 32},
	{"icp6", 64},
	{"ic07", 128},
	{"ic08", 256},
	{"ic09", 512},
}

func main() {
	icon := flag.String("icon", "", "PNG image to convert (required)")
	out := flag.String("out", "", "path of the .icns file to write (required)")
	flag.Parse()

	if *icon == "" || *out == "" {
		fmt.Fprintln(os.Stderr, "icns: -icon and -out are required")
		flag.Usage()
		os.Exit(2)
	}

	file, err := os.Open(*icon)
	if err != nil {
		fmt.Fprintln(os.Stderr, "icns:", err)
		os.Exit(1)
	}
	defer file.Close()

	container, err := build(file)
	if err != nil {
		fmt.Fprintln(os.Stderr, "icns:", err)
		os.Exit(1)
	}

	if err := os.WriteFile(*out, container, 0o644); err != nil {
		fmt.Fprintln(os.Stderr, "icns:", err)
		os.Exit(1)
	}
}

// build converts the source PNG into the bytes of an .icns container.
func build(source io.Reader) ([]byte, error) {
	decoded, err := png.Decode(source)
	if err != nil {
		return nil, fmt.Errorf("decode icon: %w", err)
	}

	side := min(decoded.Bounds().Dx(), decoded.Bounds().Dy())

	var body bytes.Buffer

	for _, entry := range entryTypes {
		// Never upscale: a 256 px source fills 16..256 and stops there, so the
		// .icns carries no blurry magnified entry.
		if entry.size > side {
			continue
		}

		var encoded bytes.Buffer
		if err := png.Encode(&encoded, resize(decoded, entry.size)); err != nil {
			return nil, fmt.Errorf("encode %d px entry: %w", entry.size, err)
		}

		body.WriteString(entry.kind)
		// The entry length counts its own 8-byte header.
		if err := binary.Write(&body, binary.BigEndian, uint32(8+encoded.Len())); err != nil {
			return nil, err
		}
		body.Write(encoded.Bytes())
	}

	if body.Len() == 0 {
		return nil, fmt.Errorf("icon is smaller than 16 px, so there is nothing to write")
	}

	var container bytes.Buffer
	container.WriteString("icns")
	if err := binary.Write(&container, binary.BigEndian, uint32(8+body.Len())); err != nil {
		return nil, err
	}
	container.Write(body.Bytes())

	return container.Bytes(), nil
}

// resize box-filters the image to a square of the given size. Averaging the
// source pixels keeps the rounded tile and the fine strokes legible at 16 px,
// where nearest-neighbour would lose them.
func resize(source image.Image, size int) *image.NRGBA {
	bounds := source.Bounds()
	width, height := bounds.Dx(), bounds.Dy()

	target := image.NewNRGBA(image.Rect(0, 0, size, size))

	for y := 0; y < size; y++ {
		y0 := bounds.Min.Y + y*height/size
		y1 := bounds.Min.Y + max((y+1)*height/size, y*height/size+1)

		for x := 0; x < size; x++ {
			x0 := bounds.Min.X + x*width/size
			x1 := bounds.Min.X + max((x+1)*width/size, x*width/size+1)

			var red, green, blue, alpha float64

			count := 0

			for sy := y0; sy < y1; sy++ {
				for sx := x0; sx < x1; sx++ {
					// Average premultiplied colour: a transparent pixel would
					// otherwise darken the edge of the icon.
					r, g, b, a := source.At(sx, sy).RGBA()
					weight := float64(a) / 0xffff

					red += float64(r) / 0xffff * weight
					green += float64(g) / 0xffff * weight
					blue += float64(b) / 0xffff * weight
					alpha += weight

					count++
				}
			}

			if count == 0 || alpha == 0 {
				continue
			}

			target.SetNRGBA(x, y, color.NRGBA{
				R: uint8(math.Round(math.Min(1, red/alpha) * 255)),
				G: uint8(math.Round(math.Min(1, green/alpha) * 255)),
				B: uint8(math.Round(math.Min(1, blue/alpha) * 255)),
				A: uint8(math.Round(math.Min(1, alpha/float64(count)) * 255)),
			})
		}
	}

	return target
}
