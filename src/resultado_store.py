"""Guarda/carga el último plan optimizado (JSON)."""

from __future__ import annotations

import json
from pathlib import Path

from .modelo import ResultadoModelo

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "salida" / "ultimo_plan.json"


def guardar_resultado(resultado: ResultadoModelo) -> Path:
    PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "estado": resultado.estado,
        "costo_nomina": resultado.costo_nomina,
        "penalizacion_cobertura": resultado.penalizacion_cobertura,
        "penalizacion_inequidad": resultado.penalizacion_inequidad,
        "objetivo": resultado.objetivo,
        "deficit_total": resultado.deficit_total,
        "inequidad_fines": resultado.inequidad_fines,
        "asignaciones": resultado.asignaciones,
        "deficit_detalle": resultado.deficit_detalle,
        "horas_por_empleado": resultado.horas_por_empleado,
    }
    PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return PATH


def cargar_resultado() -> dict | None:
    if not PATH.exists():
        return None
    return json.loads(PATH.read_text(encoding="utf-8"))
