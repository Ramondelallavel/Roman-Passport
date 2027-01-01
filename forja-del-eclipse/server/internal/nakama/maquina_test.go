package nakama

import (
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestMaquina(t *testing.T) {
	d := t.TempDir()
	q := maquina{d + "/pide", d + "/hecho", d + "/copias"}
	for _, x := range []string{q.Pide, q.Hecho, q.Copias} {
		if err := os.Mkdir(x, 0o755); err != nil {
			t.Fatal(err)
		}
	}
	pon := func(f, s string) {
		if err := os.WriteFile(f, []byte(s), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	a := time.Now()
	if q.pide("copia", a) == nil {
		t.Error("acepta órdenes sin el servicio instalado")
	}
	pon(q.Hecho+"/listo", "")
	pon(q.Copias+"/diaria-20270101.dump", "x")
	pon(q.Copias+"/.en-curso-1", "x")
	pon(q.Copias+"/otro.txt", "x")
	for _, m := range []string{"", "rm -rf /", "actualizar;ls", "copia\nvolver", "restaurar:", "restaurar:../../etc/passwd", "restaurar:no-existe.dump", "restaurar:.en-curso-1", "restaurar:otro.txt", "restaurar:diaria-20270101.dump x", "direccion:", "direccion:hola", "direccion:https://a.org", "direccion:a.org;ls", "direccion:a..org", "direccion:-a.org"} {
		if q.pide(m, a) == nil {
			t.Errorf("acepta %q", m)
		}
	}
	if _, err := os.Stat(q.Pide + "/pide"); err == nil {
		t.Error("una orden rechazada ha dejado rastro")
	}
	for _, b := range []string{"copia", "actualizar", "volver", "reiniciar", "restaurar:diaria-20270101.dump", "direccion:mi-reino.duckdns.org", "direccion:203.0.113.25"} {
		if err := q.pide(b, a); err != nil {
			t.Errorf("rechaza %q: %v", b, err)
		}
		if s, _ := os.ReadFile(q.Pide + "/pide"); string(s) != b+"\n" {
			t.Errorf("orden escrita %q", s)
		}
		if q.pide("copia", a) == nil {
			t.Error("acepta una segunda orden con otra esperando")
		}
		_ = os.Remove(q.Pide + "/pide")
	}
	pon(q.Hecho+"/estado.json", `{"que":"actualizar","ini":1,"fin":0,"ok":false}`)
	if q.ocupada(a) {
		t.Error("una orden de hace años sigue contando")
	}
	pon(filepath.Join(q.Hecho, "registro.txt"), "▸ hecho\n")
	v := q.mira(a)
	if c := v["copias"].([]Copia); len(c) != 1 || c[0].Archivo != "diaria-20270101.dump" || v["registro"] != "▸ hecho\n" || v["lista"] != true {
		t.Errorf("resumen: %v", v)
	}
}
