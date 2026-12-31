// Comando plugin es el módulo que carga Nakama. Se compila con «go build -buildmode=plugin» y la misma versión
// de Go y de dependencias que el servidor (véase el Dockerfile).
package main

import (
	"context"
	"database/sql"

	"github.com/heroiclabs/nakama-common/runtime"

	"forja/internal/nakama"
)

// InitModule es el punto de entrada que busca Nakama.
func InitModule(ctx context.Context, log runtime.Logger, db *sql.DB, nk runtime.NakamaModule, ini runtime.Initializer) error {
	return nakama.Arranca(ctx, log, db, nk, ini)
}

func main() {}
