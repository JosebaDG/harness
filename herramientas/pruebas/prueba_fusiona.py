#!/usr/bin/env python3
"""Pruebas sin red de fusiona.py: las tres condiciones, el fork, el borrador, el modo aviso (por defecto) y el squash."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["GITHUB_REPOSITORY"] = "duena/repo"; os.environ["GITHUB_TOKEN"] = "x"   # nunca el repo real
import fusiona as f

SHA = "a" * 40


def mundo(**cambios):
    w = {"pr": {"state": "open", "draft": False, "title": "Arreglo (agente)", "mergeable": True,
                "head": {"sha": SHA, "repo": {"full_name": "duena/repo"}}},
         "revs": [{"id": 1, "user": {"login": "duena"}, "commit_id": SHA, "state": "COMMENTED",
                   "body": "Pasa. Revisión de lo público: limpio.", "submitted_at": "2026-12-05T10:00:00Z"}],
         "coms": [], "runs": [{"name": "Lo público", "status": "completed", "conclusion": "success"},
                              {"name": "Fusión", "status": "in_progress", "conclusion": None}]}
    w.update(cambios); llamadas = []

    def api(m, r, d=None):
        llamadas.append((m, r, d))
        if r.endswith("/reviews?per_page=100"): return w["revs"]
        if "/comments" in r: return w["coms"] if r.startswith("/issues") else []
        if "/check-runs" in r: return {"check_runs": w["runs"]}
        if r.endswith("/merge"): return {"sha": "b" * 40}
        return w["pr"]
    f.api = api
    return llamadas


def falta(**c):
    mundo(**c); return f.evalua(7)[1]


fallos = 0
def caso(nombre, cond):
    global fallos
    print(("ok    " if cond else "FALLO ") + nombre); fallos += (not cond)

caso("tres condiciones: se fusiona", falta() == [])
caso("sin «pasa»: no", any("pasa" in x for x in falta(revs=[])))
caso("«pasa» de otro usuario: no", any("pasa" in x for x in falta(revs=[{"id": 1, "user": {"login": "otro"},
    "commit_id": SHA, "state": "COMMENTED", "body": "Pasa.", "submitted_at": "2026-12-05T10:00:00Z"}])))
caso("«pasa» sobre un commit viejo: no", any("pasa" in x for x in falta(revs=[{"id": 1, "user": {"login": "duena"}, "commit_id": "c" * 40,
    "state": "COMMENTED", "body": "Pasa.", "submitted_at": "2026-12-05T10:00:00Z"}])))
caso("«Pasa una cosa…» no cuenta como pasa", not f.PASA.match("Pasa una cosa: el check falla, no lo fusiones"))
caso("«pasa» suelto sin la revisión de lo público: no", not f.PASA.match("Pasa."))
caso("los dos formatos de la revisión sí", bool(f.PASA.match("Revisión de lo público: pasa. Limpio.")) and bool(f.PASA.match("**Pasa.** Revisión de lo público: limpio.")))
caso("«no pasa» no cuenta como pasa", not f.PASA.match("No pasa: hay un nombre"))
caso("check en rojo: no", any("rojo" in x for x in falta(runs=[{"name": "Pruebas", "status": "completed", "conclusion": "failure"}])))
caso("check sin terminar: no", any("sin terminar" in x for x in falta(runs=[{"name": "Pruebas", "status": "queued", "conclusion": None}])))
caso("sin checks: no", any("no hay" in x for x in falta(runs=[])))
caso("objeción después del pasa: no", any("objeción" in x for x in falta(coms=[{"id": 9, "created_at": "2026-12-05T11:00:00Z",
    "body": "Objeción: falta un caso.", "html_url": "u"}])))
caso("comentario normal después del pasa: sí", falta(coms=[{"id": 9, "created_at": "2026-12-05T11:00:00Z", "body": "Gracias."}]) == [])
caso("cambios pedidos: no", any("cambios" in x for x in falta(revs=[
    {"id": 1, "user": {"login": "duena"}, "commit_id": SHA, "state": "COMMENTED", "body": "Pasa.", "submitted_at": "2026-12-05T10:00:00Z"},
    {"id": 2, "user": {"login": "otra"}, "commit_id": SHA, "state": "CHANGES_REQUESTED", "body": "x", "submitted_at": "2026-12-05T09:00:00Z"}])))
caso("fork: nunca", any("fork" in x for x in falta(pr={"state": "open", "draft": False, "title": "t", "mergeable": True,
    "head": {"sha": SHA, "repo": {"full_name": "intrusa/repo"}}})))
caso("borrador: no", any("borrador" in x for x in falta(pr={"state": "open", "draft": True, "title": "t", "mergeable": True,
    "head": {"sha": SHA, "repo": {"full_name": "duena/repo"}}})))

# Modo aviso (por defecto): nunca fusiona; etiqueta y una sola mención por commit.
os.environ.pop("FUSION_MODO", None)
ll = mundo(); sys.argv = ["fusiona.py", "7"]; f.main()
caso("aviso: por defecto no fusiona", not [x for x in ll if x[0] == "PUT"])
caso("aviso: pone la etiqueta", any(x[0] == "POST" and x[1].endswith("/labels") and x[2] == {"labels": [f.ETIQUETA]} for x in ll))
av = [x for x in ll if x[0] == "POST" and x[1].endswith("/comments")]
caso("aviso: menciona a la dueña una vez, con la marca del commit", len(av) == 1 and av[0][2]["body"].startswith("@duena ")
     and (f.MARCA % SHA) in av[0][2]["body"])
caso("aviso: recuerda Squash and merge con la flecha, título con sufijo y borrar la rama", bool(av) and all(
    t in av[0][2]["body"] for t in ("▾", "«Squash and merge»", "(agente)»", "borra la rama")))
caso("aviso: su propio texto no cuenta como objeción", not f.OBJECION.search(av[0][2]["body"]) if av else False)
ll = mundo(coms=[{"id": 5, "created_at": "2026-12-05T11:00:00Z", "body": "ya avisado " + f.MARCA % SHA}]); f.main()
caso("aviso: no repite la mención en el mismo commit", not [x for x in ll if x[0] == "POST" and x[1].endswith("/comments")])
pr_et = {"state": "open", "draft": False, "title": "t", "mergeable": True, "labels": [{"name": f.ETIQUETA}],
         "head": {"sha": SHA, "repo": {"full_name": "duena/repo"}}}
ll = mundo(pr=pr_et, revs=[]); f.main()
caso("aviso: si deja de estar listo, quita la etiqueta y no avisa", any(x[0] == "DELETE" and "/labels/" in x[1] for x in ll)
     and not [x for x in ll if x[0] == "POST"])
ll = mundo(); sys.argv = ["fusiona.py", "7", "--prueba"]; f.main()
caso("aviso --prueba no escribe nada", all(x[0] == "GET" for x in ll))
os.environ["FUSION_MODO"] = "otro"
try: mundo(); sys.argv = ["fusiona.py", "7"]; f.main(); caso("modo desconocido: se niega", False)
except SystemExit: caso("modo desconocido: se niega", True)

# Modo fusiona (repos privados): squash con sha fijo.
os.environ["FUSION_MODO"] = "fusiona"
ll = mundo(); sys.argv = ["fusiona.py", "7"]; f.main()
m = [x for x in ll if x[0] == "PUT"]
caso("squash con sha fijo y título terminado en (agente)", m and m[0][2]["merge_method"] == "squash" and m[0][2]["sha"] == SHA
     and m[0][2]["commit_title"] == "Arreglo (#7) (agente)")
ll = mundo(); sys.argv = ["fusiona.py", "7", "--prueba"]; f.main()
caso("--prueba no fusiona", not [x for x in ll if x[0] == "PUT"])
print("%d fallos" % fallos); sys.exit(1 if fallos else 0)
