#!/usr/bin/env python3
"""Red de móvil simulada: un intermediario entre el juego y el servidor que añade retraso, variación, atascos, cortes y
zonas sin cobertura. El juego se abre con  servidor=http://127.0.0.1:<puerto>.

    python3 red_mala.py --puerto 7361 --destino 127.0.0.1:7350 --retraso 60 --variacion 25 \\
                        [--atasco 0.03:900] [--corta 40,75] [--sin-cobertura 55:12] [--kbps 256] [--segundos 120]

  --retraso      milisegundos de ida y vuelta añadidos             --variacion  milisegundos de más, al azar, por envío
  --atasco P:MS  probabilidad por segundo de que todo se pare MS (lo que nota una app cuando se pierden paquetes)
  --corta        segundos (desde la primera conexión) en los que se cierran de golpe todas las conexiones
  --sin-cobertura S:N[,S:N]  desde el segundo S y durante N no pasa nada y nadie avisa (ascensor, túnel, cambio de red)
  --kbps         velocidad máxima en cada sentido

Con  -- orden…  al final, ejecuta esa orden dentro de un espacio de red propio (Linux, administrador): para ella, el
servidor sigue estando en el mismo puerto de 127.0.0.1, pero todo pasa por la red mala. Así cada cliente tiene la suya."""
import argparse, asyncio, fcntl, os, random, signal, socket, struct, sys, time


class Red:
    def __init__(self, a):
        self.a, self.t0, self.vivas, self.parada = a, None, set(), 0.0
        self.cortes = sorted(float(x) for x in a.corta.split(",") if x)
        self.huecos = [tuple(map(float, x.split(":"))) for x in a.sin_cobertura.split(",") if x]
        p, _, ms = a.atasco.partition(":")
        self.p_atasco, self.ms_atasco = float(p or 0), float(ms or 0)
        self.cuenta = {"conexiones": 0, "subidos": 0, "bajados": 0, "atascos": 0, "cortes": 0, "rechazadas": 0}

    def t(self):
        return time.monotonic() - self.t0 if self.t0 else 0.0

    def muda(self):
        t = self.t()
        return any(s <= t < s + n for s, n in self.huecos)

    async def vigila(self):
        while True:
            await asyncio.sleep(.1)
            if not self.t0:
                continue
            if self.cortes and self.t() >= self.cortes[0]:
                self.cortes.pop(0)
                self.cuenta["cortes"] += 1
                for w in list(self.vivas):
                    w.transport.abort()
            if random.random() < self.p_atasco * .1:
                self.cuenta["atascos"] += 1
                self.parada = time.monotonic() + self.ms_atasco / 1000

    async def lleva(self, r, w, clave):
        """Lee de un lado y escribe en el otro, en orden y a su debido tiempo."""
        cola = asyncio.Queue()

        async def escribe():
            libre = 0.0
            while True:
                cuando, b = await cola.get()
                if b is None:
                    break
                while (x := max(cuando, self.parada, libre) - time.monotonic()) > 0 or self.muda():
                    await asyncio.sleep(max(.002, min(x, .05)) if x > 0 else .05)
                if self.a.kbps:
                    libre = time.monotonic() + len(b) * 8 / 1000 / self.a.kbps
                w.write(b)
                await w.drain()
                self.cuenta[clave] += len(b)
            if w.can_write_eof():
                w.write_eof()

        e = asyncio.create_task(escribe())
        ult = 0.0
        try:
            while b := await r.read(65536):
                ult = max(ult, time.monotonic() + (self.a.retraso / 2 + random.random() * self.a.variacion) / 1000)
                cola.put_nowait((ult, b))
            cola.put_nowait((ult, None))
            await e
        except (ConnectionError, asyncio.IncompleteReadError, OSError):
            pass
        finally:
            e.cancel()

    async def atiende(self, r, w):
        self.t0 = self.t0 or time.monotonic()
        if self.muda():  # sin cobertura: la conexión se queda esperando y acaba fallando
            self.cuenta["rechazadas"] += 1
            await asyncio.sleep(6)
            w.transport.abort()
            return
        self.cuenta["conexiones"] += 1
        h, _, p = self.a.destino.partition(":")
        try:
            r2, w2 = await asyncio.open_connection(h, int(p))
        except OSError:
            w.transport.abort()
            return
        self.vivas |= {w, w2}
        try:
            await asyncio.gather(self.lleva(r, w2, "subidos"), self.lleva(r2, w, "bajados"))
        finally:
            self.vivas -= {w, w2}
            for x in (w, w2):
                x.transport.abort()


def aparta(puerto, orden):
    """Lanza la orden en un espacio de red nuevo y devuelve (su proceso, el oído abierto allí dentro)."""
    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    pid = os.fork()
    if pid == 0:
        os.setsid()
        os.unshare(os.CLONE_NEWNET)
        fcntl.ioctl(socket.socket(socket.AF_INET, socket.SOCK_DGRAM), 0x8914, struct.pack("16sh14s", b"lo", 0x41, b""))  # levanta «lo»
        s = socket.create_server(("127.0.0.1", puerto), backlog=64)
        socket.send_fds(b, [b"x"], [s.fileno()])
        s.close()
        os.execvp(orden[0], orden)
    _, f, _, _ = socket.recv_fds(a, 1, 1)
    return pid, socket.socket(fileno=f[0])


async def main():
    orden = []
    if "--" in sys.argv:
        i = sys.argv.index("--")
        orden = sys.argv[i + 1:]
        del sys.argv[i:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--puerto", type=int, default=7350)
    p.add_argument("--destino", default="127.0.0.1:7350")
    p.add_argument("--retraso", type=float, default=0)
    p.add_argument("--variacion", type=float, default=0)
    p.add_argument("--atasco", default="")
    p.add_argument("--corta", default="")
    p.add_argument("--sin-cobertura", default="")
    p.add_argument("--kbps", type=float, default=0)
    p.add_argument("--segundos", type=float, default=0)
    a = p.parse_args()
    red = Red(a)
    pid, oido = aparta(a.puerto, orden) if orden else (0, None)
    s = await asyncio.start_server(red.atiende, sock=oido) if oido else await asyncio.start_server(red.atiende, "127.0.0.1", a.puerto)
    v = asyncio.create_task(red.vigila())
    fin = time.monotonic() + (a.segundos or 1e9)
    try:
        while time.monotonic() < fin and not (pid and os.waitpid(pid, os.WNOHANG)[0]):
            await asyncio.sleep(.2)
        else:
            if pid and time.monotonic() >= fin:
                os.killpg(pid, signal.SIGTERM)
    finally:
        v.cancel()
        s.close()
        print(f"red mala {a.puerto}:", ", ".join(f"{k} {n}" for k, n in red.cuenta.items()), flush=True)


try:
    asyncio.run(main())
except KeyboardInterrupt:
    sys.exit(0)
