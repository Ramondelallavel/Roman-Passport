// Package marca graba un texto corto (la dirección del servidor) en un APK ya firmado sin estropear su firma: el
// formato de firma v2/v3 de Android guarda parejas «identificador, valor» en un bloque propio y pasa por alto las que
// no conoce. Así cada servidor reparte un juego que ya sabe a dónde conectarse, sin claves ni herramientas de Android.
package marca

import (
	"bytes"
	"encoding/binary"
	"errors"
	"fmt"
	"io"
	"strings"
)

const (
	propio  = 0x464f524a // «FORJ»
	relleno = 0x42726577 // pareja de ceros con la que el bloque ocupa páginas enteras
	pagina  = 4096
	magia   = "APK Sig Block 42"
)

var le = binary.LittleEndian

type partes struct {
	inicio int64 // donde empieza el bloque de firma
	indice int64 // donde empieza el índice del ZIP
	cola   []byte
	fin    int // posición, dentro de la cola, del registro final del ZIP
	pares  []par
}

type par struct {
	id uint32
	v  []byte
}

func abre(in io.ReaderAt, tam int64) (*partes, error) {
	n := min(tam, 22+65535)
	if n < 22 {
		return nil, errors.New("no es un APK")
	}
	b := make([]byte, n)
	if _, err := in.ReadAt(b, tam-n); err != nil && err != io.EOF {
		return nil, err
	}
	e := -1
	for i := len(b) - 22; i >= 0; i-- {
		if le.Uint32(b[i:]) == 0x06054b50 && i+22+int(le.Uint16(b[i+20:])) == len(b) {
			e = i
			break
		}
	}
	if e < 0 {
		return nil, errors.New("no es un APK: falta el final del archivo")
	}
	ind := int64(le.Uint32(b[e+16:]))
	fin := tam - n + int64(e)
	if ind < 32 || ind > fin {
		return nil, errors.New("el índice del APK no es válido")
	}
	p := &partes{indice: ind, cola: make([]byte, tam-ind), fin: int(fin - ind)}
	if _, err := in.ReadAt(p.cola, ind); err != nil && err != io.EOF {
		return nil, err
	}
	pie := make([]byte, 24)
	if _, err := in.ReadAt(pie, ind-24); err != nil {
		return nil, err
	}
	if string(pie[8:]) != magia {
		return nil, errors.New("el APK no lleva firma v2 o v3")
	}
	largo := le.Uint64(pie)
	if largo < 24 || int64(largo) > ind-8 || largo > 1<<24 {
		return nil, errors.New("el bloque de firma no es válido")
	}
	p.inicio = ind - int64(largo) - 8
	q := make([]byte, largo-24+8)
	if _, err := in.ReadAt(q, p.inicio); err != nil {
		return nil, err
	}
	if le.Uint64(q) != largo {
		return nil, errors.New("el bloque de firma está dañado")
	}
	for q = q[8:]; len(q) > 0; {
		if len(q) < 12 {
			return nil, errors.New("el bloque de firma está cortado")
		}
		l := le.Uint64(q)
		if l < 4 || l > uint64(len(q)-8) {
			return nil, errors.New("el bloque de firma está cortado")
		}
		p.pares = append(p.pares, par{le.Uint32(q[8:]), q[12 : 8+l]})
		q = q[8+l:]
	}
	return p, nil
}

// Lee devuelve el texto grabado en el APK, o vacío si no lleva ninguno.
func Lee(in io.ReaderAt, tam int64) (string, error) {
	p, err := abre(in, tam)
	if err != nil {
		return "", err
	}
	for _, x := range p.pares {
		if x.id == propio {
			return strings.TrimRight(string(x.v), "\n"), nil
		}
	}
	return "", nil
}

// Graba copia el APK con el texto dentro. Con un texto vacío lo quita.
func Graba(in io.ReaderAt, tam int64, out io.Writer, texto string) error {
	if len(texto) > 1000 || strings.ContainsAny(texto, "\r\n") {
		return errors.New("el texto no es válido")
	}
	for i := 0; i < len(texto); i++ {
		if texto[i] < 0x20 || texto[i] > 0x7e {
			return errors.New("el texto solo puede llevar letras sin acentos, números y signos corrientes")
		}
	}
	p, err := abre(in, tam)
	if err != nil {
		return err
	}
	var b bytes.Buffer
	pon := func(id uint32, v []byte) {
		var h [12]byte
		le.PutUint64(h[:], uint64(len(v)+4))
		le.PutUint32(h[8:], id)
		b.Write(h[:])
		b.Write(v)
	}
	paginas := false
	for _, x := range p.pares {
		switch x.id {
		case propio:
		case relleno:
			paginas = true
		default:
			pon(x.id, x.v)
		}
	}
	if texto != "" {
		pon(propio, []byte(texto+"\n"))
	}
	if r := (b.Len() + 32) % pagina; paginas && r != 0 {
		f := pagina - r
		if f < 12 {
			f += pagina
		}
		pon(relleno, make([]byte, f-12))
	}
	var l [8]byte
	le.PutUint64(l[:], uint64(b.Len()+24))
	ind := p.inicio + int64(b.Len()) + 32
	if ind > 0xffffffff {
		return errors.New("el APK es demasiado grande")
	}
	le.PutUint32(p.cola[p.fin+16:], uint32(ind))
	if _, err := io.Copy(out, io.NewSectionReader(in, 0, p.inicio)); err != nil {
		return err
	}
	for _, x := range [][]byte{l[:], b.Bytes(), l[:], []byte(magia), p.cola} {
		if _, err := out.Write(x); err != nil {
			return fmt.Errorf("no se puede escribir: %w", err)
		}
	}
	return nil
}
