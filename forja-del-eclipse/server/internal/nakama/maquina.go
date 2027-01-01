package nakama

import (
	"encoding/json"
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"time"
)

// Órdenes para la máquina: actualizar, volver a la versión anterior, reiniciar y copias de seguridad. El juego vive en
// un contenedor sin permiso para hacer nada de eso, así que solo deja escrita la orden en una carpeta compartida; fuera,
// un servicio del sistema ejecuta «forja atiende», que vuelve a comprobarla y deja el resultado en otra carpeta que
// desde aquí solo se puede leer.
type maquina struct {
	Pide   string // carpeta donde se escribe la orden
	Hecho  string // carpeta con el resultado (solo lectura)
	Copias string // carpeta de las copias de seguridad (solo lectura)
}

var laMaquina = maquina{Pide: "/ordenes", Hecho: "/hecho", Copias: "/copias"}

// Trabajo es la última orden que ha recibido la máquina.
type Trabajo struct {
	Que string `json:"que"`
	Ini int64  `json:"ini"`
	Fin int64  `json:"fin"`
	OK  bool   `json:"ok"`
}

// Copia es una copia de seguridad guardada.
type Copia struct {
	Archivo string `json:"archivo"`
	Bytes   int64  `json:"bytes"`
	At      int64  `json:"at"`
}

var (
	ordenSuelta = map[string]bool{"actualizar": true, "volver": true, "reiniciar": true, "copia": true}
	dominioOK   = regexp.MustCompile(`^([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$`)
	copiaOK     = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9_-]{0,80}\.dump$`)
)

// lista indica si la máquina atiende las órdenes del panel (el servicio deja una señal al instalarse).
func (q maquina) lista() bool {
	_, err := os.Stat(filepath.Join(q.Hecho, "listo"))
	return err == nil
}

func (q maquina) trabajo() *Trabajo {
	b, err := os.ReadFile(filepath.Join(q.Hecho, "estado.json"))
	if err != nil {
		return nil
	}
	t := &Trabajo{}
	if json.Unmarshal(b, t) != nil {
		return nil
	}
	return t
}

// ocupada dice si hay una orden esperando o en marcha. Pasadas dos horas se da por perdida.
func (q maquina) ocupada(ahora time.Time) bool {
	if f, err := os.Stat(filepath.Join(q.Pide, "pide")); err == nil && ahora.Sub(f.ModTime()) < 2*time.Hour {
		return true
	}
	t := q.trabajo()
	return t != nil && t.Fin == 0 && ahora.Sub(time.Unix(t.Ini, 0)) < 2*time.Hour
}

// pide deja escrita una orden. Las únicas válidas son las de ordenSuelta, «restaurar:<copia que existe>» y
// «direccion:<dominio o IP>».
func (q maquina) pide(o string, ahora time.Time) error {
	if n, ok := strings.CutPrefix(o, "restaurar:"); ok {
		if !copiaOK.MatchString(n) {
			return no("Copia no válida")
		}
		if _, err := os.Stat(filepath.Join(q.Copias, n)); err != nil {
			return no("Esa copia ya no existe")
		}
	} else if d, ok := strings.CutPrefix(o, "direccion:"); ok {
		if len(d) > 100 || !dominioOK.MatchString(d) {
			return no("Escribe solo el nombre, por ejemplo mireino.duckdns.org")
		}
	} else if !ordenSuelta[o] {
		return no("Orden no válida")
	}
	if !q.lista() {
		return no("Esta instalación solo se administra desde la terminal (orden «forja»)")
	}
	if q.ocupada(ahora) {
		return no("Ya hay una orden en marcha. Espera a que termine")
	}
	t := filepath.Join(q.Pide, ".pide")
	if err := os.WriteFile(t, []byte(o+"\n"), 0o600); err != nil {
		return err
	}
	return os.Rename(t, filepath.Join(q.Pide, "pide"))
}

// mira reúne lo que enseña el panel.
func (q maquina) mira(ahora time.Time) map[string]any {
	v := map[string]any{"version": Version, "lista": q.lista(), "ocupada": q.ocupada(ahora), "trabajo": q.trabajo()}
	if b, err := os.ReadFile(filepath.Join(q.Hecho, "registro.txt")); err == nil {
		if len(b) > 6000 {
			b = b[len(b)-6000:]
		}
		v["registro"] = strings.ToValidUTF8(string(b), "")
	}
	l, err := os.ReadDir(q.Copias)
	if err != nil && !errors.Is(err, fs.ErrNotExist) {
		v["registro"] = "No se pueden leer las copias: " + err.Error()
	}
	c := []Copia{}
	for _, x := range l {
		if i, err := x.Info(); err == nil && copiaOK.MatchString(x.Name()) && i.Mode().IsRegular() {
			c = append(c, Copia{x.Name(), i.Size(), i.ModTime().Unix()})
		}
	}
	sort.Slice(c, func(i, k int) bool { return c[i].At > c[k].At })
	v["copias"] = c
	return v
}
