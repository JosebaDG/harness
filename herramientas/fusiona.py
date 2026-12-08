#!/usr/bin/env python3
"""Fusión automática de un PR cuando se cumplen las tres condiciones del registro, sin modelo.

  1. Visto bueno de lo público: una revisión del dueño del repo cuyo texto empieza por
     «Revisión de lo público: pasa» o «Pasa. Revisión de lo público», hecha sobre el último commit del PR.
  2. Comprobaciones en verde en ese mismo commit (todas terminadas, ninguna en rojo).
  3. Ninguna objeción abierta: ninguna revisión vigente que pida cambios y ningún comentario
     posterior al «pasa» que diga objeción, no pasa, espera, bloquea o no fusiones.
Además: el PR no es borrador, sale de una rama del propio repo (nunca de un fork) y GitHub lo ve fusionable.
Fusiona con squash; el título del commit termina en el sufijo (por defecto «(agente)»). Si no se cumple,
explica qué falta y no hace nada.

Uso:  python3 fusiona.py <número de PR> [--prueba]
Entorno: GITHUB_TOKEN, GITHUB_REPOSITORY (dueño/repo), FUSION_SUFIJO (opcional),
         FUSION_IGNORA (opcional: prefijo de los checks que no cuentan; por defecto «Fusión», este mismo).
"""
import json, os, re, sys, urllib.request

# Solo los dos formatos de la revisión de lo público: «Revisión de lo público: pasa…» o «Pasa. Revisión de lo público…».
# Un «pasa» suelto («Pasa una cosa…», «pasa» sin la revisión) no cuenta: todos firman con la misma cuenta.
PASA = re.compile(r"^\s*\**\s*(Revisi[oó]n de lo p[uú]blico\s*:?\s*\**\s*pasa\b|pasa\s*[.!:]\s*\**\s*Revisi[oó]n de lo p[uú]blico)", re.I)
OBJECION = re.compile(r"objeci[oó]n|\bno pasa\b|\bespera\b|\bbloque|no (lo )?fusion", re.I)
VERDE = {"success", "neutral", "skipped"}


def api(metodo, ruta, datos=None):
    url = "https://api.github.com/repos/%s%s" % (os.environ["GITHUB_REPOSITORY"], ruta)
    r = urllib.request.Request(url, method=metodo, data=json.dumps(datos).encode() if datos is not None else None,
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(r, timeout=30) as x:
        b = x.read(); return json.loads(b) if b else {}


def evalua(n):
    """Devuelve (pr, lista de lo que falta). Lista vacía = se puede fusionar."""
    repo = os.environ["GITHUB_REPOSITORY"]; dueno = repo.split("/")[0].lower()
    pr = api("GET", "/pulls/%d" % n); falta = []
    if pr["state"] != "open": return pr, ["no está abierto"]
    if pr.get("draft"): falta.append("es borrador")
    if (pr["head"].get("repo") or {}).get("full_name") != repo: falta.append("viene de un fork: nunca se fusiona solo")
    sha = pr["head"]["sha"]
    revs = api("GET", "/pulls/%d/reviews?per_page=100" % n)
    pasa = [v for v in revs if v["user"]["login"].lower() == dueno and v["commit_id"] == sha and PASA.match(v.get("body") or "")]
    if not pasa: falta.append("falta el «pasa» de lo público sobre el último commit (%s)" % sha[:7])
    ultima = {}
    for v in revs:
        if v["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"): ultima[v["user"]["login"]] = v["state"]
    if "CHANGES_REQUESTED" in ultima.values(): falta.append("hay una revisión que pide cambios")
    if pasa:
        desde = pasa[-1]["submitted_at"]
        coms = api("GET", "/issues/%d/comments?per_page=100" % n)
        coms += api("GET", "/pulls/%d/comments?per_page=100" % n)
        coms += [dict(v, created_at=v["submitted_at"]) for v in revs if v["id"] != pasa[-1]["id"]]
        for c in coms:
            if (c.get("created_at") or "") > desde and OBJECION.search(c.get("body") or ""):
                falta.append("objeción abierta después del «pasa»: %s" % (c.get("html_url") or c["id"])); break
    ign = os.environ.get("FUSION_IGNORA", "Fusión")
    runs = api("GET", "/commits/%s/check-runs?per_page=100" % sha).get("check_runs", [])
    runs = [r for r in runs if not r["name"].startswith(ign)]
    if not runs: falta.append("no hay comprobaciones en ese commit")
    for r in runs:
        if r["status"] != "completed": falta.append("comprobación sin terminar: %s" % r["name"])
        elif r["conclusion"] not in VERDE: falta.append("comprobación en rojo: %s (%s)" % (r["name"], r["conclusion"]))
    if pr.get("mergeable") is False: falta.append("GitHub dice que no es fusionable (conflictos)")
    return pr, falta


def main():
    args = [a for a in sys.argv[1:] if a != "--prueba"]; prueba = "--prueba" in sys.argv
    if not args: print(__doc__); return
    n = int(args[0]); pr, falta = evalua(n)
    informe = ["PR #%d «%s»" % (n, pr["title"])]
    if falta:
        informe += ["No se fusiona. Falta:"] + ["- " + f for f in falta]
    else:
        suf = os.environ.get("FUSION_SUFIJO", "(agente)")
        tit = re.sub(r"\s*\((agente|[A-ZÁÉÍÓÚ][a-záéíóúñ]+)\)\s*$", "", pr["title"], flags=re.I)
        tit = "%s (#%d) %s" % (tit, n, suf)
        if prueba:
            informe.append("[PRUEBA] Se fusionaría con squash: «%s» sobre %s" % (tit, pr["head"]["sha"][:7]))
        else:
            r = api("PUT", "/pulls/%d/merge" % n, {"merge_method": "squash", "commit_title": tit,
                                                "sha": pr["head"]["sha"]})   # sha: si alguien empuja otro commit, no fusiona
            informe.append("FUSIONADO con squash: «%s» (%s)" % (tit, r.get("sha", "?")[:7]))
            out = os.environ.get("GITHUB_OUTPUT")
            if out: open(out, "a").write("fusionado=1\n")
    print("\n".join(informe))
    s = os.environ.get("GITHUB_STEP_SUMMARY")
    if s: open(s, "a").write("\n".join(informe) + "\n")


if __name__ == "__main__":
    main()
