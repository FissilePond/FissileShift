"""Carga el caso operativo desde SQLite (migrando CSV si hace falta)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import db


@dataclass
class DatosCaso:
    empleados: pd.DataFrame
    areas: pd.DataFrame
    turnos: pd.DataFrame
    dias: pd.DataFrame
    habilidades: set[tuple[str, str]]
    cobertura: dict[tuple[int, str, str], int]
    no_disponibilidad: set[tuple[str, int, str]]
    parametros: dict[str, float]
    raiz: Path
    modo: str = db.MODO_COMPLETO

    @property
    def es_completo(self) -> bool:
        return self.modo == db.MODO_COMPLETO

    @property
    def es_tienda(self) -> bool:
        return self.modo == db.MODO_TIENDA

    @property
    def empleado_ids(self) -> list[str]:
        return self.empleados["empleado_id"].tolist()

    @property
    def area_ids(self) -> list[str]:
        return self.areas["area_id"].tolist()

    @property
    def turno_ids(self) -> list[str]:
        return self.turnos["turno_id"].tolist()

    @property
    def dia_ids(self) -> list[int]:
        return self.dias["dia_id"].astype(int).tolist()

    def horas_turno(self, turno_id: str) -> int:
        return int(self.turnos.set_index("turno_id").loc[turno_id, "horas"])

    def horas_max(self, empleado_id: str) -> int:
        return int(
            self.empleados.set_index("empleado_id").loc[empleado_id, "horas_max_semana"]
        )

    def turnos_max(self, empleado_id: str) -> int:
        return int(
            self.empleados.set_index("empleado_id").loc[empleado_id, "turnos_max_semana"]
        )

    def costo_hora(self, empleado_id: str) -> float:
        return float(
            self.empleados.set_index("empleado_id").loc[empleado_id, "costo_hora"]
        )

    def costo_turno(self, empleado_id: str) -> float:
        return float(
            self.empleados.set_index("empleado_id").loc[empleado_id, "costo_turno"]
        )

    def costo_asignacion(self, empleado_id: str, turno_id: str) -> float:
        if self.es_tienda:
            return self.costo_turno(empleado_id)
        return self.costo_hora(empleado_id) * self.horas_turno(turno_id)

    def nombre_empleado(self, empleado_id: str) -> str:
        return str(self.empleados.set_index("empleado_id").loc[empleado_id, "nombre"])

    def nombre_dia(self, dia_id: int) -> str:
        return str(self.dias.set_index("dia_id").loc[dia_id, "nombre"])

    def nombre_turno(self, turno_id: str) -> str:
        return str(self.turnos.set_index("turno_id").loc[turno_id, "nombre"])

    def nombre_area(self, area_id: str) -> str:
        return str(self.areas.set_index("area_id").loc[area_id, "nombre"])

    def es_fin_semana(self, dia_id: int) -> bool:
        return bool(self.dias.set_index("dia_id").loc[dia_id, "es_fin_semana"])

    def tiene_habilidad(self, empleado_id: str, area_id: str) -> bool:
        return (empleado_id, area_id) in self.habilidades

    def esta_disponible(self, empleado_id: str, dia_id: int, turno_id: str) -> bool:
        return (empleado_id, dia_id, turno_id) not in self.no_disponibilidad


def cargar_datos(ruta_datos: str | Path | None = None) -> DatosCaso:
    del ruta_datos  # compat; la fuente es SQLite
    db.asegurar_db()
    raiz = db.ROOT
    modo = db.get_modo()

    empleados = db.tabla("empleados")
    areas = db.tabla("areas")
    turnos = db.tabla("turnos")
    dias = db.tabla("dias")
    hab_df = db.tabla("habilidades")
    cob_df = db.tabla("cobertura")
    no_disp_df = db.tabla("no_disponibilidad")
    par_df = db.tabla("parametros")

    habilidades = {(r.empleado_id, r.area_id) for r in hab_df.itertuples(index=False)}
    cobertura = {
        (int(r.dia_id), r.turno_id, r.area_id): int(r.requeridos)
        for r in cob_df.itertuples(index=False)
    }
    no_disponibilidad = {
        (r.empleado_id, int(r.dia_id), r.turno_id)
        for r in no_disp_df.itertuples(index=False)
    }
    parametros = {r.parametro: float(r.valor) for r in par_df.itertuples(index=False)}

    return DatosCaso(
        empleados=empleados,
        areas=areas,
        turnos=turnos,
        dias=dias,
        habilidades=habilidades,
        cobertura=cobertura,
        no_disponibilidad=no_disponibilidad,
        parametros=parametros,
        raiz=raiz,
        modo=modo,
    )
