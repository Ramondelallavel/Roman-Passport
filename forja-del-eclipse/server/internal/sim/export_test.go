package sim

// Derriba hace caer a un héroe (solo en las pruebas).
func (w *World) Derriba(u *Unit) { w.downPlayer(u, nil) }

// Golpea corta la tarea de un héroe como lo haría un golpe (solo en las pruebas).
func (w *World) Golpea(u *Unit) { w.interrupt(u) }
