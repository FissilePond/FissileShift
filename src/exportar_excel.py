"""Exporta el plan activo a Excel."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import db

ROOT = Path(__file__).resolve().parents[1]


def exportar_horario_excel(ruta: Path | None = None) -> Path | None:
    plan = db.plan_activo()
    if not plan or not plan.get("asignaciones"):
        return None

    salida = Path(ruta) if ruta else ROOT / "salida"
    salida.mkdir(parents=True, exist_ok=True)
    path = salida / "horario_semana.xlsx"

    asigs = pd.DataFrame(plan["asignaciones"])
    detalle = asigs[
        ["dia", "turno", "area", "nombre", "empleado_id", "horas", "costo"]
    ].rename(
        columns={
            "dia": "Día",
            "turno": "Turno",
            "area": "Área",
            "nombre": "Empleado",
            "empleado_id": "ID",
            "horas": "Horas",
            "costo": "Costo",
        }
    )

    # Grilla por persona
    dias = (
        asigs[["dia_id", "dia"]]
        .drop_duplicates()
        .sort_values("dia_id")["dia"]
        .tolist()
    )
    filas = []
    for nombre, g in asigs.groupby("nombre", sort=True):
        row = {"Empleado": nombre}
        for dia in dias:
            sub = g[g["dia"] == dia]
            if sub.empty:
                row[dia] = ""
            else:
                row[dia] = " | ".join(
                    f"{r.turno}/{r.area}" for r in sub.itertuples(index=False)
                )
        filas.append(row)
    grilla = pd.DataFrame(filas)

    resumen = pd.DataFrame(
        [
            {"Indicador": "Estado", "Valor": plan["estado"]},
            {"Indicador": "Costo nómina", "Valor": plan["costo_nomina"]},
            {"Indicador": "Déficit", "Valor": plan["deficit_total"]},
            {"Indicador": "Inequidad finde", "Valor": plan["inequidad_fines"]},
            {"Indicador": "Sucursal", "Valor": db.get_sucursal_nombre()},
        ]
    )

    # Calendario: Área × Turno × días
    cal_rows = []
    dias_ord = (
        asigs[["dia_id", "dia"]]
        .drop_duplicates()
        .sort_values("dia_id")
        .itertuples(index=False)
    )
    dias_list = list(dias_ord)
    orden_t = {"M": 0, "T": 1, "N": 2}
    turnos_ord = sorted(
        asigs[["turno_id", "turno"]].drop_duplicates().itertuples(index=False),
        key=lambda r: orden_t.get(r.turno_id, 9),
    )
    areas_ord = (
        asigs[["area_id", "area"]]
        .drop_duplicates()
        .sort_values("area")
        .itertuples(index=False)
    )
    for ar in areas_ord:
        for t in turnos_ord:
            row = {"Área": ar.area, "Turno": t.turno}
            for d in dias_list:
                sub = asigs[
                    (asigs["area_id"] == ar.area_id)
                    & (asigs["turno_id"] == t.turno_id)
                    & (asigs["dia_id"] == d.dia_id)
                ]
                if sub.empty:
                    row[d.dia] = ""
                else:
                    names = [str(n) for n in sub["nombre"].tolist()]
                    if len(names) == 1:
                        row[d.dia] = names[0] + "."
                    else:
                        row[d.dia] = ", ".join(names[:-1]) + ", " + names[-1] + "."
            cal_rows.append(row)
    calendario = pd.DataFrame(cal_rows)

    logs = plan.get("logs") or []
    log_df = pd.DataFrame({"Paso": list(range(1, len(logs) + 1)), "Detalle": logs}) if logs else pd.DataFrame({"Detalle": []})

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        calendario.to_excel(writer, sheet_name="Calendario", index=False)
        grilla.to_excel(writer, sheet_name="Grilla", index=False)
        detalle.to_excel(writer, sheet_name="Detalle", index=False)
        resumen.to_excel(writer, sheet_name="Resumen", index=False)
        if not log_df.empty:
            log_df.to_excel(writer, sheet_name="Logs", index=False)

    return path
