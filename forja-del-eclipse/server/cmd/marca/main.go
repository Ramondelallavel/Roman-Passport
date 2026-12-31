// marca une las partes del APK del juego, graba en él la dirección del servidor y lo deja listo para descargar.
//
//	marca -url https://mijuego.duckdns.org -sal descargas/forja-del-eclipse.apk partes/forja-del-eclipse.apk.*
//	marca -lee archivo.apk
package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/hex"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"

	"forja/internal/marca"
)

// trozos junta varios archivos como si fueran uno.
type trozos struct {
	f   []*os.File
	ini []int64
	tam int64
}

func (t *trozos) ReadAt(p []byte, o int64) (n int, err error) {
	for i, f := range t.f {
		fin := t.tam
		if i+1 < len(t.ini) {
			fin = t.ini[i+1]
		}
		if o >= fin || len(p) == 0 {
			continue
		}
		q := p
		if int64(len(q)) > fin-o {
			q = q[:fin-o]
		}
		m, err := f.ReadAt(q, o-t.ini[i])
		n, o, p = n+m, o+int64(m), p[m:]
		if m < len(q) {
			return n, err
		}
	}
	if len(p) > 0 {
		return n, io.EOF
	}
	return n, nil
}

func main() {
	url := flag.String("url", "", "dirección del servidor que se graba en el juego")
	sal := flag.String("sal", "", "archivo que se crea")
	lee := flag.Bool("lee", false, "solo dice qué dirección lleva grabada")
	flag.Parse()
	if err := haz(*url, *sal, *lee, flag.Args()); err != nil {
		fmt.Fprintln(os.Stderr, "marca:", err)
		os.Exit(1)
	}
}

func haz(url, sal string, lee bool, l []string) error {
	var t trozos
	suma := ""
	sort.Strings(l)
	sello := "1 " + url + "\n"
	for _, n := range l {
		if strings.HasSuffix(n, ".sha256") {
			b, err := os.ReadFile(n)
			if err != nil {
				return err
			}
			if c := strings.Fields(string(b)); len(c) > 0 {
				suma = c[0]
			}
			continue
		}
		f, err := os.Open(n)
		if err != nil {
			return err
		}
		defer f.Close()
		s, err := f.Stat()
		if err != nil {
			return err
		}
		if s.IsDir() {
			continue
		}
		t.f, t.ini = append(t.f, f), append(t.ini, t.tam)
		t.tam += s.Size()
		sello += fmt.Sprintf("%s %d %d\n", filepath.Base(n), s.Size(), s.ModTime().Unix())
	}
	if len(t.f) == 0 {
		return fmt.Errorf("no hay ningún APK")
	}
	if lee {
		s, err := marca.Lee(&t, t.tam)
		if err == nil {
			fmt.Println(s)
		}
		return err
	}
	if sal == "" {
		return fmt.Errorf("falta -sal")
	}
	hecho := filepath.Join(filepath.Dir(sal), "."+filepath.Base(sal)+".marca")
	if b, err := os.ReadFile(hecho); err == nil && string(b) == sello+suma {
		if _, err := os.Stat(sal); err == nil {
			return nil
		}
	}
	if suma != "" {
		h := sha256.New()
		if _, err := io.Copy(h, io.NewSectionReader(&t, 0, t.tam)); err != nil {
			return err
		}
		if x := hex.EncodeToString(h.Sum(nil)); x != suma {
			return fmt.Errorf("el APK está incompleto o dañado (suma %s, se esperaba %s)", x, suma)
		}
	}
	f, err := os.CreateTemp(filepath.Dir(sal), ".apk-*")
	if err != nil {
		return err
	}
	defer os.Remove(f.Name())
	w := bufio.NewWriterSize(f, 1<<20)
	if err := marca.Graba(&t, t.tam, w, url); err != nil {
		return err
	}
	if err := w.Flush(); err != nil {
		return err
	}
	if err := f.Chmod(0o644); err != nil {
		return err
	}
	if err := f.Close(); err != nil {
		return err
	}
	if err := os.Rename(f.Name(), sal); err != nil {
		return err
	}
	fmt.Printf("%s listo para %s\n", filepath.Base(sal), url)
	return os.WriteFile(hecho, []byte(sello+suma), 0o644)
}
