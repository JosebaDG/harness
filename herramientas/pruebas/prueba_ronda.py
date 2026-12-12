#!/usr/bin/env python3
"""Pruebas sin red de ronda.py: lectura de --mensajes (sin número sale la ayuda, no un error de Python)."""
import os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, ".."))
import ronda as r

fallos = 0


def caso(nombre, cond):
    global fallos
    print(("ok    " if cond else "FALLO ") + nombre); fallos += (not cond)


def sale_con_ayuda(argv):
    try:
        r.lee_args(argv)
    except SystemExit as e:
        return "Uso:" in str(e.code)
    return False


caso("sin --mensajes: K=3", r.lee_args([]) == ([], "3"))
caso("ruta y --mensajes 5", r.lee_args(["eq.py", "--mensajes", "5"]) == (["eq.py"], "5"))
caso("--mensajes antes de la ruta", r.lee_args(["--mensajes", "2", "eq.py"]) == (["eq.py"], "2"))
caso("--mensajes sin número: ayuda", sale_con_ayuda(["--mensajes"]))
caso("--mensajes seguido de la ruta: ayuda", sale_con_ayuda(["--mensajes", "eq.py"]))
caso("--mensajes 0: ayuda", sale_con_ayuda(["--mensajes", "0"]))

# De punta a punta: el proceso sale con código 1 y la ayuda, sin traza de Python.
p = subprocess.run([sys.executable, os.path.join(AQUI, "..", "ronda.py"), "--mensajes"], capture_output=True, text=True)
caso("proceso: código 1, ayuda y sin Traceback", p.returncode == 1 and "Uso:" in p.stderr and "Traceback" not in p.stderr)

print("%d fallos" % fallos); sys.exit(1 if fallos else 0)
