package mapa_test

import (
	"testing"

	"forja/internal/content"
	"forja/internal/mapa"
)

func BenchmarkRegion(b *testing.B) {
	ct := content.MustLoad()
	for i := 0; i < b.N; i++ {
		mapa.Region(ct, ct.Regions[i%8])
	}
}

func BenchmarkMazmorra(b *testing.B) {
	ct := content.MustLoad()
	for i := 0; i < b.N; i++ {
		mapa.Mazmorra(ct.DungeonL[i%len(ct.DungeonL)], int64(i))
	}
}
