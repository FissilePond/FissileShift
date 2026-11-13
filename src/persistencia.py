"""Lectura y guardado de la base operativa (CSV por sucursal)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATOS = ROOT / "datos"


def carpeta_datos() -> Path:
    DATOS.mkdir(parents=True, exist_ok=True)
    return DATOS


def leer_csv(nombre: str) -> pd.DataFrame:
    path = carpeta_datos() / nombre
    return pd.read_csv(path)


def guardar_csv(df: pd.DataFrame, nombre: str) -> Path:
    path = carpeta_datos() / nombre
    df.to_csv(path, index=False)
    return path


def cargar_tablas() -> dict[str, pd.DataFrame]:
    return {
        "empleados": leer_csv("empleados.csv"),
        "habilidades": leer_csv("habilidades.csv"),
        "areas": leer_csv("areas.csv"),
        "turnos": leer_csv("turnos.csv"),
        "dias": leer_csv("dias.csv"),
        "cobertura": leer_csv("cobertura.csv"),
        "no_disponibilidad": leer_csv("no_disponibilidad.csv"),
        "parametros": leer_csv("parametros.csv"),
    }


def resumen_sucursal(tablas: dict[str, pd.DataFrame]) -> dict[str, int | str]:
    emp = tablas["empleados"]
    return {
        "empleados": len(emp),
        "tiempo_completo": int((emp["contrato"] == "TC").sum()),
        "medio_tiempo": int((emp["contrato"] == "MT").sum()),
        "areas": len(tablas["areas"]),
        "turnos": len(tablas["turnos"]),
        "bloqueos": len(tablas["no_disponibilidad"]),
        "celdas_cobertura": len(tablas["cobertura"]),
    }
