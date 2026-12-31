package marca

import (
	"archive/zip"
	"bytes"
	"io"
	"strings"
	"testing"
)

// apk fabrica un ZIP con un bloque de firma de mentira, con relleno o sin él.
func apk(t *testing.T, con bool) []byte {
	t.Helper()
	var z bytes.Buffer
	w := zip.NewWriter(&z)
	for n, s := range map[string]string{"AndroidManifest.xml": "hola", "assets/a.res": strings.Repeat("x", 9000)} {
		f, err := w.Create(n)
		if err != nil {
			t.Fatal(err)
		}
		io.WriteString(f, s)
	}
	w.Close()
	d := z.Bytes()
	e := len(d) - 22
	ind := int(le.Uint32(d[e+16:]))
	var b bytes.Buffer
	pon := func(id uint32, v []byte) {
		var h [12]byte
		le.PutUint64(h[:], uint64(len(v)+4))
		le.PutUint32(h[8:], id)
		b.Write(h[:])
		b.Write(v)
	}
	pon(0x7109871a, bytes.Repeat([]byte{7}, 1500))
	if con {
		pon(relleno, make([]byte, pagina-32-b.Len()-12))
	}
	var l [8]byte
	le.PutUint64(l[:], uint64(b.Len()+24))
	cola := bytes.Clone(d[ind:])
	le.PutUint32(cola[len(cola)-22+16:], uint32(ind+b.Len()+32))
	return bytes.Join([][]byte{d[:ind], l[:], b.Bytes(), l[:], []byte(magia), cola}, nil)
}

func graba(t *testing.T, a []byte, s string) []byte {
	t.Helper()
	var o bytes.Buffer
	if err := Graba(bytes.NewReader(a), int64(len(a)), &o, s); err != nil {
		t.Fatal(err)
	}
	return o.Bytes()
}

func lee(t *testing.T, a []byte) string {
	t.Helper()
	s, err := Lee(bytes.NewReader(a), int64(len(a)))
	if err != nil {
		t.Fatal(err)
	}
	return s
}

func TestGrabaYLee(t *testing.T) {
	for _, con := range []bool{false, true} {
		a := apk(t, con)
		if s := lee(t, a); s != "" {
			t.Fatalf("un APK sin marcar dice %q", s)
		}
		b := graba(t, a, "https://ardehm.duckdns.org")
		if s := lee(t, b); s != "https://ardehm.duckdns.org" {
			t.Fatalf("se lee %q", s)
		}
		// sigue siendo un ZIP correcto con lo mismo dentro
		z, err := zip.NewReader(bytes.NewReader(b), int64(len(b)))
		if err != nil || len(z.File) != 2 {
			t.Fatal("el ZIP ya no se abre:", err)
		}
		for _, f := range z.File {
			r, err := f.Open()
			if err != nil {
				t.Fatal(err)
			}
			if _, err := io.ReadAll(r); err != nil {
				t.Fatal(f.Name, err)
			}
		}
		p, err := abre(bytes.NewReader(b), int64(len(b)))
		if err != nil {
			t.Fatal(err)
		}
		if con && (p.indice-p.inicio)%pagina != 0 {
			t.Fatal("el bloque ya no ocupa páginas enteras:", p.indice-p.inicio)
		}
		if p.pares[0].id != 0x7109871a || len(p.pares[0].v) != 1500 {
			t.Fatal("la firma ha cambiado")
		}
		// cambiar de dirección no acumula, y quitarla devuelve el archivo de partida
		c := graba(t, b, "https://otro.example.org:8443")
		if s := lee(t, c); s != "https://otro.example.org:8443" {
			t.Fatalf("se lee %q", s)
		}
		if !bytes.Equal(graba(t, c, ""), a) {
			t.Fatal("quitar la marca no deja el archivo original")
		}
		// el relleno cuadra con cualquier longitud
		for i := 1; i < 1000; i += 7 {
			x := graba(t, a, strings.Repeat("a", i))
			if len(lee(t, x)) != i {
				t.Fatal("longitud", i)
			}
		}
	}
}

func TestMarcaRechaza(t *testing.T) {
	a := apk(t, true)
	for _, s := range []string{"con\nsalto", "ñandú", strings.Repeat("a", 1001)} {
		if Graba(bytes.NewReader(a), int64(len(a)), io.Discard, s) == nil {
			t.Errorf("acepta %q", s)
		}
	}
	for _, x := range [][]byte{nil, []byte("hola"), a[:len(a)-5], bytes.Repeat([]byte{0}, 5000)} {
		if _, err := Lee(bytes.NewReader(x), int64(len(x))); err == nil {
			t.Errorf("acepta un archivo de %d bytes que no es un APK", len(x))
		}
	}
	// un ZIP sin firmar, y bloques estropeados a propósito: error, nunca un fallo del programa
	i := bytes.Index(a, []byte(magia))
	for k := i - 5000; k < i+16; k++ {
		if k < 0 {
			continue
		}
		x := bytes.Clone(a)
		x[k] ^= 0xff
		Lee(bytes.NewReader(x), int64(len(x)))
		Graba(bytes.NewReader(x), int64(len(x)), io.Discard, "https://a.b")
	}
}
