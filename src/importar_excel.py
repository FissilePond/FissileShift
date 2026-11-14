"""Importa un horario desde Excel (hoja Detalle del export)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import db
from .cargar_datos import cargar_datos
from .heuristico import _metricas_desde_asigs
from .modelo import ResultadoModelo


def importar_horario_excel(ruta: str | Path) -> ResultadoModelo:
    path = Path(ruta)
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo: {path}")

    # Preferir hoja Detalle; si no, la primera
    xl = pd.ExcelFile(path, engine="openpyxl")
    hoja = "Detalle" if "Detalle" in xl.sheet_names else xl.sheet_names[0]
    df = pd.read_excel(path, sheet_name=hoja, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]

    ren = {
        "Dia": "Día",
        "Area": "Área",
        "Empleado": "Empleado",
        "ID": "ID",
        "Turno": "Turno",
        "Horas": "Horas",
        "Costo": "Costo",
    }
    df = df.rename(columns={k: v for k, v in ren.items() if k in df.columns})

    required = {"Día", "Turno", "Área", "ID"}
    if not required.issubset(set(df.columns)):
        raise ValueError(
            "El Excel debe tener columnas: Día, Turno, Área, ID "
            "(como la hoja Detalle exportada)."
        )

    datos = cargar_datos()
    dias_nom = {
        str(r["nombre"]).strip().lower(): int(r["dia_id"])
        for r in db.filas("dias")
    }
    turnos_nom = {
        str(r["nombre"]).strip().lower(): r["turno_id"]
        for r in db.filas("turnos")
    }
    # también aceptar códigos M/T/N
    for r in db.filas("turnos"):
        turnos_nom[str(r["turno_id"]).strip().lower()] = r["turno_id"]
    areas_nom = {
        str(r["nombre"]).strip().lower(): r["area_id"]
        for r in db.filas("areas")
    }
    for r in db.filas("areas"):
        areas_nom[str(r["area_id"]).strip().lower()] = r["area_id"]
    emp_ok = {e["empleado_id"] for e in db.filas("empleados")}

    asignaciones: list[dict] = []
    for vals in df.to_dict(orient="records"):
        eid = str(vals.get("ID", "") or "").strip()
        if not eid or eid not in emp_ok:
            continue
        dia_raw = str(vals.get("Día", "") or "").strip().lower()
        turno_raw = str(vals.get("Turno", "") or "").strip().lower()
        area_raw = str(vals.get("Área", "") or "").strip().lower()
        if dia_raw not in dias_nom or turno_raw not in turnos_nom or area_raw not in areas_nom:
            continue
        d = dias_nom[dia_raw]
        t = turnos_nom[turno_raw]
        a = areas_nom[area_raw]
        horas = datos.horas_turno(t)
        try:
            h_raw = vals.get("Horas")
            if h_raw is not None and str(h_raw).strip() != "" and str(h_raw).lower() != "nan":
                horas = int(float(h_raw))
        except (TypeError, ValueError):
            pass
        costo = datos.costo_asignacion(eid, t)
        try:
            c_raw = vals.get("Costo")
            if c_raw is not None and str(c_raw).strip() != "" and str(c_raw).lower() != "nan":
                costo = float(c_raw)
        except (TypeError, ValueError):
            pass
        nombre = datos.nombre_empleado(eid)
        emp_raw = vals.get("Empleado")
        if emp_raw is not None and str(emp_raw).strip() and str(emp_raw).lower() != "nan":
            nombre = str(emp_raw).strip()

        asignaciones.append(
            {
                "empleado_id": eid,
                "nombre": nombre,
                "dia_id": d,
                "dia": datos.nombre_dia(d),
                "turno_id": t,
                "turno": datos.nombre_turno(t),
                "area_id": a,
                "area": datos.nombre_area(a),
                "horas": horas,
                "costo": costo,
            }
        )

    if not asignaciones:
        raise ValueError("No se pudo leer ninguna asignación válida del Excel.")

    deficit_total, inequidad, costo = _metricas_desde_asigs(datos, asignaciones)
    n_asig = len(asignaciones)
    return ResultadoModelo(
        estado="Importado",
        costo_nomina=costo,
        penalizacion_cobertura=0.0,
        penalizacion_inequidad=0.0,
        objetivo=costo,
        deficit_total=deficit_total,
        inequidad_fines=inequidad,
        asignaciones=asignaciones,
        deficit_detalle=[],
        horas_por_empleado=[],
        logs=[
            "Horario importado desde Excel (hoja Detalle).",
            f"Leyó {n_asig} asignaciones.",
            f"Costo semanal recalculado: ${costo:,.0f}.",
            f"Huecos vs cobertura actual: {deficit_total}.",
            f"Fines desiguales: {inequidad}.",
        ],
    )
