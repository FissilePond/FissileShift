"""FissileShift — FastAPI + HTML/CSS + SQLite."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.gzip import GZipMiddleware

from src import db

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent

app = FastAPI(title="FissileShift")
app.add_middleware(GZipMiddleware, minimum_size=400)
app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")
templates = Jinja2Templates(directory=str(WEB / "templates"))


@app.on_event("startup")
def _startup() -> None:
    db.asegurar_db()


@app.middleware("http")
async def _cache_static(request: Request, call_next):
    response: Response = await call_next(request)
    if request.url.path.startswith("/static/"):
        # Versionado por query (?v=); cache corta para no servir CSS viejo
        response.headers["Cache-Control"] = "public, max-age=300"
    return response


def _flash(request: Request) -> tuple[str | None, bool]:
    flash = request.query_params.get("flash")
    err = request.query_params.get("error") == "1"
    return flash, err


def _plan_view() -> dict | None:
    plan = db.plan_activo()
    if not plan:
        return None

    counts: dict[tuple[int, str, str], int] = {}
    for a in plan["asignaciones"] or []:
        key = (int(a["dia_id"]), a["turno_id"], a["area_id"])
        counts[key] = counts.get(key, 0) + 1

    with db.connect() as con:
        cob = con.execute(
            "SELECT dia_id, turno_id, area_id, requeridos FROM cobertura WHERE requeridos > 0"
        ).fetchall()
        dias = {
            int(r["dia_id"]): r["nombre"]
            for r in con.execute("SELECT dia_id, nombre FROM dias")
        }
        turnos = {
            r["turno_id"]: r["nombre"]
            for r in con.execute("SELECT turno_id, nombre FROM turnos")
        }
        areas = {
            r["area_id"]: r["nombre"]
            for r in con.execute("SELECT area_id, nombre FROM areas")
        }

    deficit = []
    total = 0
    for r in cob:
        req = int(r["requeridos"])
        tienen = counts.get((int(r["dia_id"]), r["turno_id"], r["area_id"]), 0)
        faltan = req - tienen
        if faltan > 0:
            total += faltan
            deficit.append(
                {
                    "dia": dias.get(int(r["dia_id"]), r["dia_id"]),
                    "turno": turnos.get(r["turno_id"], r["turno_id"]),
                    "area": areas.get(r["area_id"], r["area_id"]),
                    "faltantes": faltan,
                    "requeridos": req,
                }
            )

    plan["deficit_detalle"] = deficit
    if deficit:
        plan["deficit_total"] = total
    return plan


def _grilla(
    plan: dict, vista: str, *, html: bool = True
) -> tuple[list[str], list[dict]]:
    asigs = plan.get("asignaciones") or []
    if not asigs:
        return [], []

    dias_map: dict[int, str] = {}
    grupos: dict[str, list[dict]] = {}
    for a in asigs:
        dias_map[int(a["dia_id"])] = a["dia"]
        clave = a["area"] if vista == "area" else a["nombre"]
        grupos.setdefault(clave, []).append(a)

    dias = [dias_map[i] for i in sorted(dias_map)]
    filas: list[dict] = []
    for nombre in sorted(grupos):
        por_dia: dict[str, list[dict]] = {}
        for a in grupos[nombre]:
            por_dia.setdefault(a["dia"], []).append(a)
        celdas = {}
        for dia in dias:
            items = por_dia.get(dia) or []
            if not items:
                celdas[dia] = "—"
            elif html:
                if vista == "area":
                    celdas[dia] = "<br>".join(
                        f'<span class="cell-turno">{x["turno"]}</span>'
                        f'<span class="cell-area">{x["nombre"]}</span>'
                        for x in items
                    )
                else:
                    celdas[dia] = "<br>".join(
                        f'<span class="cell-turno">{x["turno"]}</span>'
                        f'<span class="cell-area">{x["area"]}</span>'
                        for x in items
                    )
            else:
                if vista == "area":
                    celdas[dia] = " · ".join(
                        f'{x["turno"]} — {x["nombre"]}' for x in items
                    )
                else:
                    celdas[dia] = " · ".join(
                        f'{x["turno"]} — {x["area"]}' for x in items
                    )
        filas.append({"nombre": nombre, "celdas": celdas})
    return dias, filas


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/bienvenida", response_class=HTMLResponse)
def bienvenida(request: Request):
    if request.cookies.get("fs_skip_welcome") == "1":
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        request,
        "bienvenida.html",
        {"sucursal": db.get_sucursal_nombre()},
    )


@app.get("/entrar")
def entrar():
    resp = RedirectResponse(url="/", status_code=303)
    resp.set_cookie(
        "fs_skip_welcome",
        "1",
        max_age=60 * 60 * 24 * 180,
        httponly=False,
        samesite="lax",
    )
    return resp


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    resumen = db.resumen()
    plan = _plan_view()
    flash, flash_error = _flash(request)
    return templates.TemplateResponse(
        request,
        "inicio.html",
        {
            "nav": "inicio",
            "sucursal": db.get_sucursal_nombre(),
            "resumen": resumen,
            "plan": plan,
            "etapa": "none",
            "flash": flash,
            "flash_error": flash_error,
        },
    )


@app.get("/semana", response_class=HTMLResponse)
def semana(request: Request, paso: int = 1):
    paso = min(max(paso, 1), 3)
    flash, flash_error = _flash(request)
    ctx: dict = {
        "nav": "semana",
        "paso": paso,
        "flash": flash,
        "flash_error": flash_error,
        "sucursal": db.get_sucursal_nombre(),
    }

    db.asegurar_db()
    with db.connect() as con:
        if paso == 1:
            ctx["empleados"] = [dict(r) for r in con.execute("SELECT * FROM empleados")]
            ctx["areas"] = [dict(r) for r in con.execute("SELECT * FROM areas")]
            ctx["hab_set"] = {
                (r["empleado_id"], r["area_id"])
                for r in con.execute("SELECT empleado_id, area_id FROM habilidades")
            }
        elif paso == 2:
            dias_matriz = [
                {"dia_id": int(r["dia_id"]), "nombre": r["nombre"]}
                for r in con.execute("SELECT dia_id, nombre FROM dias ORDER BY dia_id")
            ]
            orden_turno = {"M": 0, "T": 1, "N": 2}
            turnos = [
                dict(r)
                for r in con.execute("SELECT turno_id, nombre FROM turnos")
            ]
            turnos.sort(key=lambda t: orden_turno.get(t["turno_id"], 9))
            areas = [
                dict(r)
                for r in con.execute("SELECT area_id, nombre FROM areas ORDER BY area_id")
            ]
            # cob_map[dia_id][area_id][turno_id] = requeridos
            cob_map: dict[int, dict[str, dict[str, int]]] = {}
            for r in con.execute(
                "SELECT dia_id, turno_id, area_id, requeridos FROM cobertura"
            ):
                d = int(r["dia_id"])
                cob_map.setdefault(d, {}).setdefault(r["area_id"], {})[
                    r["turno_id"]
                ] = int(r["requeridos"])
            ctx["dias_matriz"] = dias_matriz
            ctx["turnos"] = turnos
            ctx["areas"] = areas
            ctx["cob_map"] = cob_map
        else:
            empleados = [dict(r) for r in con.execute("SELECT * FROM empleados")]
            dias = [dict(r) for r in con.execute("SELECT * FROM dias ORDER BY dia_id")]
            orden_turno = {"M": 0, "T": 1, "N": 2}
            turnos = [dict(r) for r in con.execute("SELECT * FROM turnos")]
            turnos.sort(key=lambda t: orden_turno.get(t["turno_id"], 9))
            bloqueos_por: dict[str, list[dict]] = {e["empleado_id"]: [] for e in empleados}
            for r in con.execute(
                "SELECT * FROM no_disponibilidad ORDER BY empleado_id, dia_id, turno_id"
            ):
                eid = r["empleado_id"]
                if eid not in bloqueos_por:
                    bloqueos_por[eid] = []
                bloqueos_por[eid].append(dict(r))
            empleados_con = sorted(
                [e for e in empleados if bloqueos_por.get(e["empleado_id"])],
                key=lambda e: e["nombre"].casefold(),
            )
            empleados_sin = sorted(
                [e for e in empleados if not bloqueos_por.get(e["empleado_id"])],
                key=lambda e: e["nombre"].casefold(),
            )
            ctx["empleados"] = empleados
            ctx["empleados_con"] = empleados_con
            ctx["empleados_sin"] = empleados_sin
            ctx["dias"] = dias
            ctx["turnos"] = turnos
            ctx["bloqueos_por"] = bloqueos_por

    return templates.TemplateResponse(request, "semana.html", ctx)


@app.post("/semana/plantilla")
async def guardar_plantilla(request: Request):
    form = await request.form()
    empleados = []
    for eid, nombre, contrato, horas, costo in zip(
        form.getlist("empleado_id"),
        form.getlist("nombre"),
        form.getlist("contrato"),
        form.getlist("horas_max_semana"),
        form.getlist("costo_hora"),
    ):
        if not str(eid).strip():
            continue
        empleados.append(
            {
                "empleado_id": str(eid).strip(),
                "nombre": str(nombre).strip(),
                "contrato": str(contrato).strip(),
                "horas_max_semana": horas,
                "costo_hora": costo,
            }
        )
    if not empleados:
        return RedirectResponse(
            url="/semana?paso=1&error=1&flash=La%20plantilla%20no%20puede%20quedar%20vac%C3%ADa.",
            status_code=303,
        )

    try:
        db.guardar_empleados_rows(empleados)
    except ValueError as exc:
        return RedirectResponse(
            url=f"/semana?paso=1&error=1&flash={str(exc)}",
            status_code=303,
        )

    habilidades = []
    for item in form.getlist("hab"):
        raw = str(item).strip()
        if "|" not in raw:
            continue
        eid, aid = raw.split("|", 1)
        eid, aid = eid.strip(), aid.strip()
        if eid and aid:
            habilidades.append({"empleado_id": eid, "area_id": aid})
    db.guardar_habilidades_rows(habilidades)

    return RedirectResponse(
        url="/semana?paso=2&flash=Plantilla%20guardada.", status_code=303
    )


@app.post("/semana/cobertura")
async def guardar_cobertura(request: Request):
    form = await request.form()
    rows = []
    for d, t, a, r in zip(
        form.getlist("dia_id"),
        form.getlist("turno_id"),
        form.getlist("area_id"),
        form.getlist("requeridos"),
    ):
        rows.append(
            {
                "dia_id": int(d),
                "turno_id": str(t),
                "area_id": str(a),
                "requeridos": int(r),
            }
        )
    db.guardar_cobertura_rows(rows)
    return RedirectResponse(
        url="/semana?paso=3&flash=Cobertura%20guardada.", status_code=303
    )


@app.post("/semana/bloqueos")
async def guardar_bloqueos(request: Request):
    form = await request.form()
    rows = []
    for eid, dia, turno, motivo in zip(
        form.getlist("empleado_id"),
        form.getlist("dia_id"),
        form.getlist("turno_id"),
        form.getlist("motivo"),
    ):
        if not str(eid).strip() or not str(dia).strip() or not str(turno).strip():
            continue
        rows.append(
            {
                "empleado_id": str(eid).strip(),
                "dia_id": dia,
                "turno_id": str(turno).strip(),
                "motivo": str(motivo or "").strip(),
            }
        )
    db.guardar_bloqueos_rows(rows)
    return RedirectResponse(
        url="/horario?flash=Datos%20listos.%20Ahora%20genera%20el%20horario.",
        status_code=303,
    )


def _showdown_resumen() -> dict:
    """Métricas ligeras (sin asignaciones) para la franja de comparación."""
    raw = db.planes_showdown()
    out: dict[str, dict | None] = {}
    for key, plan in raw.items():
        if not plan:
            out[key] = None
            continue
        out[key] = {
            "plan_id": plan["plan_id"],
            "etiqueta": plan["etiqueta"],
            "estado": plan["estado"],
            "costo_nomina": plan["costo_nomina"],
            "costo_label": plan["costo_label"],
            "deficit_total": plan["deficit_total"],
            "inequidad_fines": plan["inequidad_fines"],
        }
    return out


@app.get("/horario", response_class=HTMLResponse)
def horario(request: Request, vista: str = "persona"):
    if vista not in ("persona", "area"):
        vista = "persona"
    plan = _plan_view()
    dias, grilla = ([], [])
    if plan:
        dias, grilla = _grilla(plan, vista)
    flash, flash_error = _flash(request)
    showdown = _showdown_resumen()
    return templates.TemplateResponse(
        request,
        "horario.html",
        {
            "nav": "horario",
            "plan": plan,
            "vista": vista,
            "dias": dias,
            "grilla": grilla,
            "etapa": "revisar" if plan else "generar",
            "flash": flash,
            "flash_error": flash_error,
            "sucursal": db.get_sucursal_nombre(),
            "showdown": showdown,
        },
    )


@app.post("/optimizar")
def optimizar():
    # Imports pesados solo al optimizar (arranque de la app más rápido)
    from src.cargar_datos import cargar_datos
    from src.exportar import exportar_resultados
    from src.modelo import construir_y_resolver
    from src.resultado_store import guardar_resultado

    datos = cargar_datos()
    resultado = construir_y_resolver(datos, mensaje=False)
    if resultado.estado != "Optimal":
        return RedirectResponse(
            url=f"/horario?error=1&flash=No%20se%20pudo%20optimizar%20({resultado.estado}).",
            status_code=303,
        )
    db.guardar_plan(resultado, etiqueta="optimo")
    # CSV de respaldo / curso: no bloquea la respuesta de la UI
    try:
        exportar_resultados(datos, resultado, ROOT / "salida")
        guardar_resultado(resultado)
    except Exception:
        pass
    return RedirectResponse(
        url="/horario?flash=Horario%20%C3%B3ptimo%20listo.%20Compara%20con%20la%20referencia%20si%20ya%20la%20generaste.",
        status_code=303,
    )


@app.post("/horario/burdo")
def horario_burdo():
    from src.cargar_datos import cargar_datos
    from src.heuristico import construir_heuristico_burdo

    datos = cargar_datos()
    resultado = construir_heuristico_burdo(datos)
    db.guardar_plan(resultado, etiqueta="referencia")
    return RedirectResponse(
        url="/horario?flash=Referencia%20lista%20(horario%20burdo).%20Genera%20el%20%C3%B3ptimo%20y%20compara.",
        status_code=303,
    )


@app.post("/horario/activar/{plan_id}")
def horario_activar(plan_id: int):
    if not db.activar_plan(plan_id):
        return RedirectResponse(
            url="/horario?error=1&flash=No%20se%20encontr%C3%B3%20ese%20plan.",
            status_code=303,
        )
    return RedirectResponse(url="/horario?flash=Viendo%20ese%20plan.", status_code=303)


@app.post("/horario/importar")
async def horario_importar(archivo: UploadFile = File(...)):
    import tempfile
    from pathlib import Path as P

    from src.importar_excel import importar_horario_excel

    nombre = (archivo.filename or "").lower()
    if not nombre.endswith((".xlsx", ".xlsm")):
        return RedirectResponse(
            url="/horario?error=1&flash=Sube%20un%20Excel%20.xlsx%20(hoja%20Detalle).",
            status_code=303,
        )
    raw = await archivo.read()
    if not raw:
        return RedirectResponse(
            url="/horario?error=1&flash=El%20archivo%20est%C3%A1%20vac%C3%ADo.",
            status_code=303,
        )
    tmp_path: P | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            tmp.write(raw)
            tmp_path = P(tmp.name)
        resultado = importar_horario_excel(tmp_path)
        db.guardar_plan(resultado, etiqueta="importado")
    except Exception as exc:
        from urllib.parse import quote

        msg = quote(f"No se pudo importar: {exc}"[:180])
        return RedirectResponse(
            url=f"/horario?error=1&flash={msg}",
            status_code=303,
        )
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
    return RedirectResponse(
        url="/horario?flash=Horario%20importado.%20Ya%20puedes%20compararlo%20con%20el%20%C3%B3ptimo.",
        status_code=303,
    )


@app.get("/horario/excel")
def horario_excel():
    from src.exportar_excel import exportar_horario_excel

    path = exportar_horario_excel()
    if path is None:
        return RedirectResponse(
            url="/horario?error=1&flash=No%20hay%20plan%20para%20exportar.",
            status_code=303,
        )
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="horario_semana.xlsx",
    )


@app.get("/horario/imprimir", response_class=HTMLResponse)
def horario_imprimir(request: Request):
    plan = _plan_view()
    dias, grilla = ([], [])
    if plan:
        dias, grilla = _grilla(plan, "persona", html=False)
    return templates.TemplateResponse(
        request,
        "imprimir.html",
        {
            "nav": "horario",
            "plan": plan,
            "dias": dias,
            "grilla": grilla,
            "sucursal": db.get_sucursal_nombre(),
            "flash": None,
            "flash_error": False,
        },
    )


@app.get("/ajustes", response_class=HTMLResponse)
def ajustes(request: Request):
    flash, flash_error = _flash(request)
    return templates.TemplateResponse(
        request,
        "ajustes.html",
        {
            "nav": "ajustes",
            "sucursal": db.get_sucursal_nombre(),
            "parametros": db.filas("parametros"),
            "flash": flash,
            "flash_error": flash_error,
        },
    )


@app.post("/ajustes/sucursal")
def guardar_nombre(nombre: str = Form(...)):
    db.set_sucursal_nombre(nombre)
    return RedirectResponse(
        url="/ajustes?flash=Nombre%20guardado.", status_code=303
    )
