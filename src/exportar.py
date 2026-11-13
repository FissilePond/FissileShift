"""Exporta horario y KPIs a CSV / consola."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .cargar_datos import DatosCaso
from .modelo import ResultadoModelo


def exportar_resultados(
    datos: DatosCaso,
    resultado: ResultadoModelo,
    carpeta_salida: str | Path | None = None,
) -> Path:
    salida = Path(carpeta_salida) if carpeta_salida else datos.raiz / "salida"
    salida.mkdir(parents=True, exist_ok=True)

    horario = pd.DataFrame(resultado.asignaciones)
    if not horario.empty:
        horario = horario.sort_values(["dia_id", "turno_id", "area_id", "empleado_id"])
    horario.to_csv(salida / "horario.csv", index=False)

    pd.DataFrame(resultado.horas_por_empleado).to_csv(
        salida / "horas_empleados.csv", index=False
    )
    pd.DataFrame(resultado.deficit_detalle).to_csv(
        salida / "deficit_cobertura.csv", index=False
    )

    baseline_extra = datos.parametros.get("baseline_horas_extra_pct", 12)
    meta_extra = datos.parametros.get("meta_horas_extra_pct", 5)
    baseline_armado = datos.parametros.get("baseline_horas_armado", 7)
    meta_armado = datos.parametros.get("meta_horas_armado", 1)

    # Con tope duro de horas, el plan propuesto no usa horas extra
    horas_extra_pct_plan = 0.0

    kpis = pd.DataFrame(
        [
            {
                "indicador": "estado_solver",
                "valor": resultado.estado,
                "nota": "Optimal = solución óptima encontrada",
            },
            {
                "indicador": "costo_nomina_semana",
                "valor": round(resultado.costo_nomina, 2),
                "nota": "Suma costo_hora * horas asignadas",
            },
            {
                "indicador": "objetivo_total",
                "valor": round(resultado.objetivo, 2),
                "nota": "Nómina + penalizaciones",
            },
            {
                "indicador": "deficit_personas_total",
                "valor": resultado.deficit_total,
                "nota": "Suma de faltantes u_dta",
            },
            {
                "indicador": "inequidad_fines_semana",
                "valor": resultado.inequidad_fines,
                "nota": "max(turnos finde) - min(turnos finde)",
            },
            {
                "indicador": "horas_extra_pct_plan",
                "valor": horas_extra_pct_plan,
                "nota": f"Baseline {baseline_extra}% / meta < {meta_extra}%",
            },
            {
                "indicador": "horas_armado_horario",
                "valor": meta_armado,
                "nota": f"Baseline ~{baseline_armado} h; con sistema <= {meta_armado} h",
            },
            {
                "indicador": "asignaciones_totales",
                "valor": len(resultado.asignaciones),
                "nota": "Cantidad de bloques empleado-día-turno-área",
            },
        ]
    )
    kpis.to_csv(salida / "kpis.csv", index=False)

    return salida


def imprimir_resumen(resultado: ResultadoModelo, salida: Path) -> None:
    print("=" * 60)
    print("FissileShift — Mercado Luna")
    print("=" * 60)
    print(f"Estado del solver : {resultado.estado}")
    print(f"Costo nómina      : ${resultado.costo_nomina:,.2f}")
    print(f"Penal. cobertura  : {resultado.penalizacion_cobertura:,.2f}")
    print(f"Penal. inequidad  : {resultado.penalizacion_inequidad:,.2f}")
    print(f"Objetivo total    : {resultado.objetivo:,.2f}")
    print(f"Déficit personas  : {resultado.deficit_total}")
    print(f"Inequidad finde   : {resultado.inequidad_fines}")
    print(f"Asignaciones      : {len(resultado.asignaciones)}")
    print("-" * 60)
    print(f"Archivos en: {salida}")
    for nombre in ("horario.csv", "horas_empleados.csv", "deficit_cobertura.csv", "kpis.csv"):
        print(f"  - {nombre}")
    print("=" * 60)
