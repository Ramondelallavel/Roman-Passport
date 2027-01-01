package sim

import "forja/internal/content"

// Derriba hace caer a un héroe (solo en las pruebas).
func (w *World) Derriba(u *Unit) { w.downPlayer(u, nil) }

// Golpea corta la tarea de un héroe como lo haría un golpe (solo en las pruebas).
func (w *World) Golpea(u *Unit) { w.interrupt(u) }

// Vuelve son los segundos que le quedan a una ranura, tal como los ve el jugador (solo en las pruebas).
func (w *World) Vuelve(u *Unit, slot int) float64 { return *u.P.vuelve(slot) - w.T }

// Acorta reduce las esperas como lo haría un efecto (solo en las pruebas).
func (w *World) Acorta(u *Unit, v float64) { w.cdr(u, &content.Step{V: v}, nil) }
