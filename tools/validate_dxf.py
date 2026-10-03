#!/usr/bin/env python3
"""
Validación independiente de los DXF generados con ezdxf (biblioteca de
referencia en Python). Complementa al validador interno de la aplicación.

    pip install ezdxf matplotlib        # matplotlib sólo para --png
    python tools/validate_dxf.py examples/marcus-valerius/*.dxf [--png]

Comprueba: lectura sin errores, auditoría (doc.audit) sin errores ni
reparaciones, unidades, capas presentes, contorno de CORTE cerrado y
recuento de entidades por capa. Con --png renderiza cada archivo a PNG.
"""
import sys
from collections import Counter

try:
    import ezdxf
except ImportError:
    sys.exit("Instala ezdxf:  pip install ezdxf")

REQUIRED = ["CORTE", "GRABADO", "TEXTO", "PLEGADO", "DECORACION", "MARGEN", "MARCA_FICCION"]
UNITS = {0: "sin unidades (R12)", 1: "pulgadas", 4: "milímetros", 5: "centímetros"}


def check(path, png=False):
    doc = ezdxf.readfile(path)
    auditor = doc.audit()
    msp = doc.modelspace()
    layers = {l.dxf.name for l in doc.layers}
    by_layer = Counter(e.dxf.layer for e in msp)
    by_type = Counter(e.dxftype() for e in msp)
    ok = not auditor.errors and not auditor.fixes
    print(f"\n{path}")
    print(f"  versión {doc.dxfversion} · unidades: {UNITS.get(doc.units, doc.units)}")
    print(f"  auditoría: {len(auditor.errors)} errores, {len(auditor.fixes)} reparaciones")
    for e in auditor.errors[:5]:
        print(f"    ERROR {e.message}")
    print(f"  entidades: {dict(by_type)}")
    print(f"  por capa:  {dict(by_layer)}")
    if "CORTE" in layers:  # diseño principal
        missing = [l for l in REQUIRED if l not in layers]
        cut = [e for e in msp if e.dxf.layer == "CORTE"]
        closed = all((e.dxftype() in ("LWPOLYLINE", "POLYLINE") and e.is_closed) or e.dxftype() == "CIRCLE" for e in cut)
        print(f"  capas obligatorias: {'OK' if not missing else 'faltan ' + ', '.join(missing)}")
        print(f"  contorno de corte cerrado: {'OK' if cut and closed else 'NO'}")
        ok = ok and not missing and cut and closed
    if png:
        import matplotlib
        matplotlib.use("Agg")
        from ezdxf.addons.drawing import matplotlib as dmpl
        out = path.rsplit(".", 1)[0] + "_ezdxf.png"
        dmpl.qsave(msp, out, bg="#FFFFFF", dpi=200)
        print(f"  render: {out}")
    print(f"  RESULTADO: {'VÁLIDO' if ok else 'CON PROBLEMAS'}")
    return ok


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    results = [check(p, png="--png" in sys.argv) for p in args]
    sys.exit(0 if all(results) else 1)
