"""FissileShift — FastAPI + HTML/CSS + SQLite."""

from __future__ import annotations

from collections import OrderedDict, defaultdict
from datetime import date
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

_MESES_ES = (
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
)
_MESES_FULL = (
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)


MOTIVOS_COMUNES = ("Médico", "Personal", "Vacaciones", "Escuela", "Familiar")


def _agrupar_permisos(rows: list[dict]) -> dict[str, list[dict]]:
    """Agrupa filas DB (empleado+día+turno) en tarjetas UI (día + turnos[] + motivo)."""
    grupos: OrderedDict[tuple[str, int, str], dict] = OrderedDict()
    for r in rows:
        eid = str(r.get("empleado_id") or "").strip()
        tid = str(r.get("turno_id") or "").strip()
        if not eid or not tid:
            continue
        try:
            dia = int(r["dia_id"])
        except (TypeError, ValueError, KeyError):
            continue
        motivo = str(r.get("motivo") or "").strip()
        key = (eid, dia, motivo)
        if key not in grupos:
            grupos[key] = {
                "empleado_id": eid,
                "dia_id": dia,
                "motivo": motivo,
                "turno_ids": [],
            }
        if tid not in grupos[key]["turno_ids"]:
            grupos[key]["turno_ids"].append(tid)

    por: dict[str, list[dict]] = defaultdict(list)
    for g in grupos.values():
        motivo = g["motivo"]
        if motivo in MOTIVOS_COMUNES:
            g["motivo_sel"] = motivo
            g["motivo_otro"] = ""
        elif motivo:
            g["motivo_sel"] = "otro"
            g["motivo_otro"] = motivo
        else:
            g["motivo_sel"] = "Personal"
            g["motivo_otro"] = ""
        por[g["empleado_id"]].append(g)
    return por


def _semana_actual() -> dict:
    """Fecha de hoy + número de semana ISO (nov 2026 ≈ 46)."""
    hoy = date.today()
    semana = hoy.isocalendar().week
    mes = _MESES_FULL[hoy.month - 1]
    return {
        "fecha_corta": f"{hoy.day} {_MESES_ES[hoy.month - 1]} {hoy.year}",
        "semana_num": semana,
        "semana_label": f"Semana {semana}",
        "semana_titulo": f"{hoy.day} de {mes} de {hoy.year}, Semana {semana}",
    }


def _flujo_inicio(resumen: dict, plan: dict | None) -> dict:
    """Siguiente paso claro del flujo desde Inicio.

    `mostrar` solo si aún falta armar el horario (no el mensaje 'Horario listo').
    """
    if int(resumen.get("empleados") or 0) <= 0:
        return {
            "texto": "Aún no tienes horario, configura el personal primero",
            "cta": "Comenzar",
            "href": "/semana?paso=1",
            "mostrar": True,
        }
    if int(resumen.get("celdas_con_demanda") or 0) <= 0:
        return {
            "texto": "Aún no tienes horario, define la cobertura primero",
            "cta": "Continuar",
            "href": "/semana?paso=2",
            "mostrar": True,
        }
    if not plan:
        return {
            "texto": "Aún no tienes horario — empieza por el personal",
            "cta": "Comenzar",
            "href": "/semana?paso=1",
            "mostrar": True,
        }
    return {
        "texto": "",
        "cta": "Ver horario",
        "href": "/horario",
        "mostrar": False,
    }


def _nav_pendientes() -> list[dict]:
    try:
        db.asegurar_db()
        return _pendientes_horario(db.resumen(), db.plan_activo())
    except Exception:
        return []


templates.env.globals["nav_pendientes"] = _nav_pendientes
templates.env.globals["semana_actual"] = _semana_actual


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


def _modo_ctx() -> dict:
    modo = db.get_modo()
    return {
        "modo": modo,
        "modo_completo": modo == db.MODO_COMPLETO,
        "modo_tienda": modo == db.MODO_TIENDA,
        "modo_label": "Normal" if modo == db.MODO_COMPLETO else "Simple",
    }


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


def _nombre_corto(nombre: str) -> str:
    """'Luis Mendoza' → 'Luis M.' (primer nombre + inicial del apellido)."""
    parts = [p for p in (nombre or "").strip().split() if p]
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    return f"{parts[0]} {parts[-1][0].upper()}."


def _tablero_horario(plan: dict) -> dict:
    """Horario en tablero por día → turnos → asignaciones (y huecos)."""
    with db.connect() as con:
        dias = [
            {"dia_id": int(r["dia_id"]), "nombre": r["nombre"]}
            for r in con.execute("SELECT dia_id, nombre FROM dias ORDER BY dia_id")
        ]
        orden_t = {"M": 0, "T": 1, "N": 2}
        turnos = [dict(r) for r in con.execute("SELECT turno_id, nombre FROM turnos")]
        turnos.sort(key=lambda t: orden_t.get(t["turno_id"], 9))
        areas = [
            {"area_id": r["area_id"], "nombre": r["nombre"]}
            for r in con.execute("SELECT area_id, nombre FROM areas ORDER BY area_id")
        ]
        personas = sorted(
            {
                (a.get("empleado_id") or "", a.get("nombre") or "")
                for a in (plan.get("asignaciones") or [])
                if a.get("nombre")
            },
            key=lambda x: x[1].casefold(),
        )

    asigs = plan.get("asignaciones") or []
    por: dict[tuple[int, str], list[dict]] = defaultdict(list)
    for a in asigs:
        key = (int(a["dia_id"]), str(a["turno_id"]))
        nom = a.get("nombre") or ""
        por[key].append(
            {
                "empleado_id": a.get("empleado_id") or "",
                "nombre": nom,
                "nombre_corto": _nombre_corto(nom),
                "area_id": a.get("area_id") or "",
                "area": a.get("area") or "",
                "turno_id": a.get("turno_id") or "",
                "turno": a.get("turno") or "",
                "hueco": False,
            }
        )

    # Huecos como tarjetas vacías en el mismo tablero
    counts: dict[tuple[int, str, str], int] = {}
    for a in asigs:
        key = (int(a["dia_id"]), a["turno_id"], a["area_id"])
        counts[key] = counts.get(key, 0) + 1

    with db.connect() as con:
        cob = con.execute(
            "SELECT dia_id, turno_id, area_id, requeridos FROM cobertura WHERE requeridos > 0"
        ).fetchall()
        area_nom = {r["area_id"]: r["nombre"] for r in con.execute("SELECT area_id, nombre FROM areas")}
        turno_nom = {r["turno_id"]: r["nombre"] for r in con.execute("SELECT turno_id, nombre FROM turnos")}

    for r in cob:
        did = int(r["dia_id"])
        tid = str(r["turno_id"])
        aid = str(r["area_id"])
        req = int(r["requeridos"])
        tienen = counts.get((did, tid, aid), 0)
        for _ in range(max(0, req - tienen)):
            por[(did, tid)].append(
                {
                    "empleado_id": "",
                    "nombre": "Sin asignar",
                    "nombre_corto": "Hueco",
                    "area_id": aid,
                    "area": area_nom.get(aid, aid),
                    "turno_id": tid,
                    "turno": turno_nom.get(tid, tid),
                    "hueco": True,
                }
            )

    tablero = []
    for d in dias:
        cols = []
        for t in turnos:
            slots = sorted(
                por.get((d["dia_id"], t["turno_id"]), []),
                key=lambda s: (s["hueco"], s["area"].casefold(), s["nombre"].casefold()),
            )
            cols.append(
                {
                    "turno_id": t["turno_id"],
                    "turno": t["nombre"],
                    "slots": slots,
                }
            )
        tablero.append({"dia_id": d["dia_id"], "dia": d["nombre"], "turnos": cols})

    # Calendario: filas = área × turno; columnas = Área | Turno | Lun…Sáb
    por_ata: dict[tuple[str, str, int], list[dict]] = defaultdict(list)
    for (did, tid), slots in por.items():
        for s in slots:
            por_ata[(str(s["area_id"]), str(tid), int(did))].append(s)

    calendario = []
    for ar in areas:
        filas = []
        for t in turnos:
            celdas = []
            for d in dias:
                slots = sorted(
                    por_ata.get((ar["area_id"], t["turno_id"], d["dia_id"]), []),
                    key=lambda s: (s["hueco"], s["nombre"].casefold()),
                )
                celdas.append(
                    {
                        "dia_id": d["dia_id"],
                        "dia": d["nombre"],
                        "slots": slots,
                    }
                )
            filas.append(
                {
                    "turno_id": t["turno_id"],
                    "turno": t["nombre"],
                    "celdas": celdas,
                }
            )
        calendario.append(
            {
                "area_id": ar["area_id"],
                "area": ar["nombre"],
                "filas": filas,
            }
        )

    return {
        "tablero": tablero,
        "calendario": calendario,
        "filtro_dias": dias,
        "filtro_turnos": turnos,
        "filtro_areas": areas,
        "filtro_personas": [
            {"empleado_id": e, "nombre": n, "nombre_corto": _nombre_corto(n)}
            for e, n in personas
            if e
        ],
    }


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
                celdas[dia] = ""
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
                    celdas[dia] = ", ".join(
                        f'{x["turno"]} ({x["nombre"]})' for x in items
                    )
                else:
                    celdas[dia] = ", ".join(
                        f'{x["turno"]} ({x["area"]})' for x in items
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
    flash, flash_error = _flash(request)
    return templates.TemplateResponse(
        request,
        "bienvenida.html",
        {
            "sucursal": db.get_sucursal_nombre(),
            "flash": flash,
            "flash_error": flash_error,
        },
    )


@app.get("/entrar")
def entrar():
    return RedirectResponse(url="/bienvenida", status_code=303)


@app.get("/negocio", response_class=HTMLResponse)
def negocio(request: Request):
    # Misma pantalla unificada de bienvenida
    qs = request.url.query
    url = "/bienvenida" + (f"?{qs}" if qs else "")
    return RedirectResponse(url=url, status_code=303)


@app.post("/negocio")
def negocio_guardar(nombre: str = Form(...)):
    nombre = (nombre or "").strip()
    if not nombre:
        return RedirectResponse(
            url="/bienvenida?error=1&flash=Escribe%20un%20nombre%20para%20el%20negocio.",
            status_code=303,
        )
    db.set_sucursal_nombre(nombre)
    resp = RedirectResponse(url="/?entrar=1", status_code=303)
    resp.set_cookie(
        "fs_skip_welcome",
        "1",
        max_age=60 * 60 * 24 * 180,
        httponly=False,
        samesite="lax",
    )
    return resp


def _pendientes_horario(resumen: dict, plan: dict | None) -> list[dict]:
    """Pendientes enfocados en el horario (no checklist genérica)."""
    items: list[dict] = []
    tiene_gente = resumen.get("empleados", 0) > 0
    tiene_cobertura = resumen.get("celdas_con_demanda", 0) > 0
    tiene_plan = bool(plan and plan.get("asignaciones"))

    if not tiene_gente:
        items.append(
            {
                "titulo": "Falta cargar personal",
                "detalle": "Sin gente no se puede armar la semana.",
                "href": "/semana?paso=1",
                "cta": "Ir a Personal",
                "nivel": "alto",
            }
        )
    if not tiene_cobertura:
        items.append(
            {
                "titulo": "Falta pedir cobertura",
                "detalle": "Define cuánta gente necesitas por turno.",
                "href": "/semana?paso=2",
                "cta": "Necesidades",
                "nivel": "alto",
            }
        )
    if not tiene_plan:
        items.append(
            {
                "titulo": "Falta generar el horario",
                "detalle": "Cuando los datos estén listos, arma el plan.",
                "href": "/horario",
                "cta": "Ir a Horario",
                "nivel": "alto",
            }
        )
        return items

    deficit = int(plan.get("deficit_total") or 0)
    inequidad = int(plan.get("inequidad_fines") or 0)
    etiq = (plan.get("etiqueta") or "optimo").lower()

    if deficit > 0:
        items.append(
            {
                "titulo": f"{deficit} hueco{'s' if deficit != 1 else ''} sin cubrir",
                "detalle": "Hay puestos pedidos que nadie cubre.",
                "href": "/horario",
                "cta": "Ver huecos",
                "nivel": "alto",
            }
        )
    if inequidad > 1:
        items.append(
            {
                "titulo": "Fines de semana desiguales",
                "detalle": f"Diferencia de {inequidad} turnos entre personas.",
                "href": "/horario",
                "cta": "Revisar",
                "nivel": "medio",
            }
        )
    if etiq == "referencia":
        items.append(
            {
                "titulo": "Solo hay referencia (burdo)",
                "detalle": "Genera el óptimo para comparar y usar el mejor plan.",
                "href": "/horario",
                "cta": "Generar óptimo",
                "nivel": "medio",
            }
        )
    elif etiq == "importado":
        items.append(
            {
                "titulo": "Estás viendo un importado",
                "detalle": "Compara con el óptimo si ya lo generaste.",
                "href": "/horario",
                "cta": "Ver Horario",
                "nivel": "bajo",
            }
        )
    return items


def _etiqueta_label(etiqueta: str | None) -> str:
    """Etiqueta corta de origen del plan (showdown / interno)."""
    etiq = (etiqueta or "optimo").lower()
    if etiq == "referencia":
        return "Referencia"
    if etiq == "importado":
        return "Importado"
    return "Óptimo"


def _plan_estado_ui(plan: dict | None, cobertura_pct: int | None) -> str:
    """Rótulo de Inicio: solo 3 estados de negocio."""
    if not plan:
        return "Horario Pendiente"
    etiq = (plan.get("etiqueta") or "").lower()
    deficit = int(plan.get("deficit_total") or 0)
    cubierto = cobertura_pct is not None and cobertura_pct >= 100 and deficit <= 0
    if etiq == "optimo" and cubierto:
        return "Plan Óptimo"
    return "Plan no óptimo"


def _planes_ciclo(activo_id: int | None) -> dict:
    """Planes disponibles para flechas < > en Inicio."""
    raw = db.planes_showdown()
    orden = ("optimo", "referencia", "importado")
    labels = {
        "optimo": "Óptimo",
        "referencia": "Referencia",
        "importado": "Importado",
    }
    items = []
    for key in orden:
        p = raw.get(key)
        if not p:
            continue
        items.append(
            {
                "plan_id": p["plan_id"],
                "etiqueta": p["etiqueta"],
                "label": labels.get(key, key),
                "costo_label": p["costo_label"],
                "deficit_total": p["deficit_total"],
            }
        )
    if not items:
        return {"items": [], "idx": 0, "prev": None, "next": None, "actual": None}
    idx = 0
    if activo_id is not None:
        for i, it in enumerate(items):
            if it["plan_id"] == activo_id:
                idx = i
                break
    n = len(items)
    return {
        "items": items,
        "idx": idx,
        "prev": items[(idx - 1) % n] if n > 1 else None,
        "next": items[(idx + 1) % n] if n > 1 else None,
        "actual": items[idx],
    }


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    resumen = db.resumen()
    plan = _plan_view()
    flash, flash_error = _flash(request)
    enter_fade = request.query_params.get("entrar") == "1"
    pendientes = _pendientes_horario(resumen, plan)
    pedidos = int(resumen.get("puestos_pedidos") or 0)
    deficit = int(plan["deficit_total"]) if plan else 0
    cubiertos = max(0, pedidos - deficit) if plan else 0
    cobertura_pct = round(100 * cubiertos / pedidos) if plan and pedidos > 0 else None
    plan_label = _plan_estado_ui(plan, cobertura_pct)
    if cobertura_pct is None:
        cob_ton = "ton-cob-empty"
    elif cobertura_pct >= 100:
        cob_ton = "ton-cob-ok"
    elif cobertura_pct >= 80:
        cob_ton = "ton-cob-warn"
    else:
        cob_ton = "ton-cob-bad"
    preview_dias: list = []
    preview_cal: list = []
    if plan:
        tablero_ctx = _tablero_horario(plan)
        preview_dias = tablero_ctx.get("filtro_dias") or []
        preview_cal = tablero_ctx.get("calendario") or []
    return templates.TemplateResponse(
        request,
        "inicio.html",
        {
            "nav": "inicio",
            "sucursal": db.get_sucursal_nombre(),
            "resumen": resumen,
            "plan": plan,
            "plan_label": plan_label,
            "cob_ton": cob_ton,
            "pendientes": pendientes,
            "semana": _semana_actual(),
            "flujo": _flujo_inicio(resumen, plan),
            "cubiertos": cubiertos,
            "cobertura_pct": cobertura_pct,
            "preview_dias": preview_dias,
            "preview_cal": preview_cal,
            "flash": flash,
            "flash_error": flash_error,
            "enter_fade": enter_fade,
            **_modo_ctx(),
        },
    )


@app.get("/semana", response_class=HTMLResponse)
def semana(request: Request, paso: int = 1):
    paso = min(max(paso, 1), 3)
    flash, flash_error = _flash(request)
    ctx: dict = {
        "nav": "personal",
        "paso": paso,
        "flash": flash,
        "flash_error": flash_error,
        "sucursal": db.get_sucursal_nombre(),
        **_modo_ctx(),
    }
    modo = ctx["modo"]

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
            ctx["turnos"] = turnos
            ctx["areas"] = areas
            if modo == db.MODO_COMPLETO:
                dias_matriz = [
                    {"dia_id": int(r["dia_id"]), "nombre": r["nombre"]}
                    for r in con.execute(
                        "SELECT dia_id, nombre FROM dias ORDER BY dia_id"
                    )
                ]
                cob_map: dict[int, dict[str, dict[str, int]]] = {}
                for r in con.execute(
                    "SELECT dia_id, turno_id, area_id, requeridos FROM cobertura"
                ):
                    d = int(r["dia_id"])
                    cob_map.setdefault(d, {}).setdefault(r["area_id"], {})[
                        r["turno_id"]
                    ] = int(r["requeridos"])
                ctx["dias_matriz"] = dias_matriz
                ctx["cob_map"] = cob_map
            else:
                cob_map_t: dict[str, dict[str, int]] = {}
                for r in con.execute(
                    "SELECT dia_id, turno_id, area_id, requeridos FROM cobertura WHERE dia_id = 1"
                ):
                    cob_map_t.setdefault(r["area_id"], {})[r["turno_id"]] = int(
                        r["requeridos"]
                    )
                ctx["cob_map"] = cob_map_t
        else:
            empleados = [dict(r) for r in con.execute("SELECT * FROM empleados")]
            dias = [dict(r) for r in con.execute("SELECT * FROM dias ORDER BY dia_id")]
            orden_turno = {"M": 0, "T": 1, "N": 2}
            turnos = [dict(r) for r in con.execute("SELECT * FROM turnos")]
            turnos.sort(key=lambda t: orden_turno.get(t["turno_id"], 9))
            raw_bloq = [
                dict(r)
                for r in con.execute(
                    "SELECT * FROM no_disponibilidad ORDER BY empleado_id, dia_id, turno_id"
                )
            ]
            permisos_por = _agrupar_permisos(raw_bloq)
            empleados_con = sorted(
                [e for e in empleados if permisos_por.get(e["empleado_id"])],
                key=lambda e: e["nombre"].casefold(),
            )
            ctx["empleados"] = empleados
            ctx["empleados_con"] = empleados_con
            ctx["dias"] = dias
            ctx["turnos"] = turnos
            ctx["permisos_por"] = permisos_por
            ctx["motivos_comunes"] = list(MOTIVOS_COMUNES)

    return templates.TemplateResponse(request, "semana.html", ctx)


@app.post("/semana/plantilla")
async def guardar_plantilla(request: Request):
    form = await request.form()
    empleados = []
    modo = db.get_modo()
    if modo == db.MODO_COMPLETO:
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
    else:
        for eid, nombre, contrato, turnos, costo in zip(
            form.getlist("empleado_id"),
            form.getlist("nombre"),
            form.getlist("contrato"),
            form.getlist("turnos_max_semana"),
            form.getlist("costo_turno"),
        ):
            if not str(eid).strip():
                continue
            empleados.append(
                {
                    "empleado_id": str(eid).strip(),
                    "nombre": str(nombre).strip(),
                    "contrato": str(contrato).strip(),
                    "turnos_max_semana": turnos,
                    "costo_turno": costo,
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

    stay = str(form.get("stay") or "").strip() == "1"
    if stay:
        return RedirectResponse(url="/semana?paso=1", status_code=303)
    return RedirectResponse(url="/semana?paso=2", status_code=303)


@app.post("/semana/cobertura")
async def guardar_cobertura(request: Request):
    form = await request.form()
    rows = []
    if db.get_modo() == db.MODO_COMPLETO:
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
    else:
        with db.connect() as con:
            dias_ids = [
                int(r["dia_id"])
                for r in con.execute("SELECT dia_id FROM dias ORDER BY dia_id")
            ]
        for t, a, r in zip(
            form.getlist("turno_id"),
            form.getlist("area_id"),
            form.getlist("requeridos"),
        ):
            for d in dias_ids:
                rows.append(
                    {
                        "dia_id": d,
                        "turno_id": str(t),
                        "area_id": str(a),
                        "requeridos": int(r),
                    }
                )
    db.guardar_cobertura_rows(rows)
    return RedirectResponse(url="/semana?paso=3", status_code=303)


@app.post("/modo")
async def cambiar_modo(request: Request):
    form = await request.form()
    modo = str(form.get("modo") or db.DEFAULT_MODO)
    siguiente = str(form.get("siguiente") or "/ajustes")
    if not siguiente.startswith("/"):
        siguiente = "/ajustes"
    db.set_modo(modo)
    label = "Normal" if db.normalizar_modo(modo) == db.MODO_COMPLETO else "Simple"
    from urllib.parse import quote

    return RedirectResponse(
        url=f"{siguiente.split('?')[0]}?flash={quote('Modo ' + label + ' activo. Datos demo recargados.')}",
        status_code=303,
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
    # Tras cambiar permisos, el plan viejo ya no refleja la semana → a Horario.
    return RedirectResponse(url="/horario", status_code=303)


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
def horario(request: Request):
    plan = _plan_view()
    tablero_ctx: dict = {
        "tablero": [],
        "calendario": [],
        "filtro_dias": [],
        "filtro_turnos": [],
        "filtro_areas": [],
        "filtro_personas": [],
    }
    cobertura_pct = None
    if plan:
        tablero_ctx = _tablero_horario(plan)
        resumen_tmp = db.resumen()
        pedidos = int(resumen_tmp.get("puestos_pedidos") or 0)
        deficit = int(plan.get("deficit_total") or 0)
        cubiertos = max(0, pedidos - deficit)
        cobertura_pct = round(100 * cubiertos / pedidos) if pedidos > 0 else None
    flash, flash_error = _flash(request)
    showdown = _showdown_resumen()
    resumen = db.resumen()
    return templates.TemplateResponse(
        request,
        "horario.html",
        {
            "nav": "horario",
            "plan": plan,
            "plan_label": _plan_estado_ui(plan, cobertura_pct),
            "cobertura_pct": cobertura_pct,
            "flash": flash,
            "flash_error": flash_error,
            "sucursal": db.get_sucursal_nombre(),
            "showdown": showdown,
            "semana": _semana_actual(),
            "resumen": resumen,
            "flujo": _flujo_inicio(resumen, plan),
            **tablero_ctx,
            **_modo_ctx(),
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
    return RedirectResponse(url="/horario?top=1", status_code=303)


@app.post("/horario/burdo")
def horario_burdo():
    from src.cargar_datos import cargar_datos
    from src.heuristico import construir_heuristico_burdo

    datos = cargar_datos()
    resultado = construir_heuristico_burdo(datos)
    db.guardar_plan(resultado, etiqueta="referencia")
    return RedirectResponse(url="/horario?top=1", status_code=303)


@app.post("/horario/activar/{plan_id}")
def horario_activar(plan_id: int, siguiente: str = Form("/horario")):
    if not db.activar_plan(plan_id):
        dest = "/horario" if not siguiente.startswith("/") else siguiente.split("?")[0]
        return RedirectResponse(
            url=f"{dest}?error=1&flash=No%20se%20encontr%C3%B3%20ese%20plan.",
            status_code=303,
        )
    dest = siguiente if siguiente.startswith("/") else "/horario"
    if dest.rstrip("/") == "" or dest == "/":
        return RedirectResponse(url="/", status_code=303)
    return RedirectResponse(
        url=f"{dest}?flash=Viendo%20ese%20plan.",
        status_code=303,
    )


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
    tablero_ctx: dict = {"calendario": [], "filtro_dias": []}
    if plan:
        tablero_ctx = _tablero_horario(plan)
    return templates.TemplateResponse(
        request,
        "imprimir.html",
        {
            "nav": "horario",
            "plan": plan,
            "calendario": tablero_ctx.get("calendario") or [],
            "filtro_dias": tablero_ctx.get("filtro_dias") or [],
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
            **_modo_ctx(),
        },
    )


@app.post("/ajustes/sucursal")
def guardar_nombre(nombre: str = Form(...)):
    db.set_sucursal_nombre(nombre)
    return RedirectResponse(
        url="/ajustes?flash=Nombre%20guardado.", status_code=303
    )


def _nuevo_horario_resp() -> RedirectResponse:
    db.borrar_planes()
    return RedirectResponse(
        url="/horario?flash=Horario%20nuevo.%20Genera%20otra%20vez%20cuando%20quieras.",
        status_code=303,
    )


def _reiniciar_resp() -> RedirectResponse:
    db.reiniciar_proyecto()
    resp = RedirectResponse(url="/bienvenida", status_code=303)
    resp.delete_cookie("fs_skip_welcome", path="/")
    return resp


@app.api_route("/ajustes/nuevo-horario", methods=["GET", "POST"])
def ajustes_nuevo_horario():
    return _nuevo_horario_resp()


@app.api_route("/ajustes/reiniciar", methods=["GET", "POST"])
def ajustes_reiniciar():
    return _reiniciar_resp()
