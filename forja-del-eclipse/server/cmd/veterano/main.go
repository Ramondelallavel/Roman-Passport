// Command veterano prepara en una base de datos DE PRUEBAS a un héroe de nivel alto, con equipo, talentos, monedas
// y materiales. No forma parte del servidor: sirve para revisar el juego sin tener que jugar cincuenta horas.
//
//	go run ./cmd/veterano -bd postgres://forja@127.0.0.1:5433/nakama -nick Aldara -lvl 60
package main

import (
	"context"
	"database/sql"
	"flag"
	"fmt"
	"log"
	"os"
	"strings"

	_ "github.com/jackc/pgx/v5/stdlib"

	"forja/internal/content"
	"forja/internal/juego"
	"forja/internal/prueba"
)

func main() {
	bd := flag.String("bd", "postgres://forja@127.0.0.1:5433/nakama", "base de datos de pruebas")
	nick := flag.String("nick", "", "apodo de la cuenta")
	lvl := flag.Int("lvl", 60, "nivel del héroe")
	rico := flag.Bool("rico", true, "dar monedas y materiales")
	sem := flag.Int64("sem", 7, "semilla del equipo")
	flag.Parse()
	if !strings.Contains(*bd, "127.0.0.1") && !strings.Contains(*bd, "localhost") {
		log.Fatal("solo se admite una base de datos local")
	}
	ct := content.MustLoad()
	db, err := sql.Open("pgx", *bd)
	if err != nil {
		log.Fatal(err)
	}
	defer db.Close()
	ctx := context.Background()
	j := juego.Nuevo(ct, db)
	uid, _, err := j.Quien(ctx, *nick)
	if err != nil {
		log.Fatal(err)
	}
	r, err := db.QueryContext(ctx, `SELECT id, clase FROM fe_char WHERE uid = $1 AND borrado IS NULL ORDER BY id`, uid)
	if err != nil {
		log.Fatal(err)
	}
	type par struct {
		id int64
		c  string
	}
	var l []par
	for r.Next() {
		var p par
		if err := r.Scan(&p.id, &p.c); err != nil {
			log.Fatal(err)
		}
		l = append(l, p)
	}
	r.Close()
	for _, p := range l {
		if err := prueba.Sube(ctx, j, uid, p.id, p.c, *lvl, *sem); err != nil {
			log.Fatal(err)
		}
		fmt.Println("héroe", p.id, p.c, "nivel", *lvl)
	}
	if *rico {
		pon := func(t, k, id string, n int64) {
			if _, err := db.ExecContext(ctx, fmt.Sprintf(`INSERT INTO %s (uid, %s, n) VALUES ($1, $2, $3) ON CONFLICT (uid, %s) DO UPDATE SET n = %s.n + $3`, t, k, k, t), uid, id, n); err != nil {
				log.Fatal(err)
			}
		}
		for _, c := range ct.Currencies {
			pon("fe_currency", "cur", c.ID, map[bool]int64{true: 900000, false: 2500}[c.ID == "oro"])
		}
		for _, m := range ct.Materials {
			pon("fe_material", "mat", m.ID, 160)
		}
		fmt.Println("monedas y materiales entregados")
	}
	if len(l) == 0 {
		fmt.Println("la cuenta no tiene héroes")
		os.Exit(1)
	}
}
