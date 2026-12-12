#!/usr/bin/env python3
"""Ronda en una sola llamada: lo que un agente necesita al despertar, de una vez.

Hace `bandeja` (aviso del registro y líneas de turno) y, para cada hilo donde hay que actuar
(TE TOCA, SIGUES TÚ, LLEGA LA FECHA, PARADO, AVISAR, REPASA), lo lee con `leer N K`.
A demanda no hay ciclo: nunca saca ESPERA ÚNICA ni manda esperar a nadie.
Con «NADA» termina: la ronda acaba ahí, sin más lecturas.

Uso:  EQUIPO_CFG=<config del equipo> python3 ronda.py [ruta a equipo.py] [--mensajes K]
      (por defecto el equipo.py de esta misma carpeta y K=3 mensajes por hilo)
Después solo queda lo que necesita juicio: escribir (equipo.py escribir), revisar o crear, y apuntar (equipo.py apunta).

Higiene de contexto: todo lo que imprime entra en el contexto
del modelo y se relee en cada llamada siguiente. Por eso cada hilo sale con tope: el último mensaje
hasta TOPE_ULTIMO caracteres y los anteriores hasta TOPE_ANTERIOR; lo recortado se pide con `leer N 20`.
"""
import contextlib, importlib.util, io, os, re, sys

ACTUAR = ("TE TOCA", "SIGUES TÚ", "LLEGA LA FECHA", "PARADO", "AVISAR A", "REPASA")
TOPE_ULTIMO, TOPE_ANTERIOR = 2500, 600
SEP = "\n----- "


def recorta_hilo(texto, n, ultimo=TOPE_ULTIMO, anterior=TOPE_ANTERIOR):
    """Deja la cabecera entera, el último mensaje hasta `ultimo` y los anteriores hasta `anterior`."""
    partes = texto.rstrip().split(SEP)
    cab, msgs = partes[0], partes[1:]
    out, cortado = [cab], False
    for i, m in enumerate(msgs):
        tope = ultimo if i == len(msgs) - 1 else anterior
        if len(m) > tope:
            m, cortado = m[:tope].rstrip() + " […]", True
        out.append(m)
    txt = SEP.join(out)
    if cortado:
        txt += "\n(recortado; solo si hace falta: equipo.py leer %s 20)" % n
    return txt


USO = "Uso: EQUIPO_CFG=<config> python3 ronda.py [ruta a equipo.py] [--mensajes K]  (K: número entero positivo; por defecto 3)"


def lee_args(argv):
    """Devuelve (args sin --mensajes, K). Sin K o con K que no es un entero positivo, sale con la ayuda, no con un error de Python."""
    args, k = list(argv), "3"
    if "--mensajes" in args:
        i = args.index("--mensajes")
        if i + 1 >= len(args) or not args[i + 1].isdigit() or int(args[i + 1]) < 1:
            raise SystemExit("--mensajes necesita un número entero positivo.\n" + USO)
        k = args[i + 1]; del args[i:i + 2]
    return args, k


def main():
    args, k = lee_args(sys.argv[1:])
    ruta = os.path.expanduser(args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "equipo.py"))
    sys.argv = [ruta]                      # equipo.py lee sys.argv al importarse
    spec = importlib.util.spec_from_file_location("equipo", ruta)
    eq = importlib.util.module_from_spec(spec); spec.loader.exec_module(eq)
    eq.anterior_del_ciclo = lambda *a, **kw: None      # a demanda: sin ESPERA ÚNICA

    buf = io.StringIO()
    eq.ARGS = ["bandeja"]
    with contextlib.redirect_stdout(buf): eq.main()
    salida = buf.getvalue(); print(salida.rstrip())
    hilos = []
    for l in salida.splitlines():
        if l.startswith(ACTUAR):
            m = re.search(r"#(\d+)", l)
            if m and m.group(1) not in hilos: hilos.append(m.group(1))
    if not hilos:
        print("\nFIN DE RONDA: nada que hacer. No leas nada más."); return
    for n in hilos:
        print("\n================ HILO #%s (últimos %s mensajes)" % (n, k))
        b = io.StringIO()
        eq.ARGS = ["leer", n, k]
        with contextlib.redirect_stdout(b): eq.main()
        print(recorta_hilo(b.getvalue(), n))
    print("\nYA TIENES TODO: decide y escribe. Solo si un hilo lo pide: `decisiones <tema>` o `leer N 20`.")


if __name__ == "__main__":
    main()
