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

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        grilla.to_excel(writer, sheet_name="Grilla", index=False)
        detalle.to_excel(writer, sheet_name="Detalle", index=False)
        resumen.to_excel(writer, sheet_name="Resumen", index=False)

    return path
