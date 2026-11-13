"""SQLite por sucursal — fuente de verdad de FissileShift."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "datos" / "fissileshift.db"
CSV_DIR = ROOT / "datos"
CONFIG_JSON = ROOT / "datos" / "sucursal.json"

SCHEMA = """
CREATE TABLE IF NOT EXISTS sucursal (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  nombre TEXT NOT NULL,
  color_primario TEXT,
  color_acento TEXT
);

CREATE TABLE IF NOT EXISTS empleados (
  empleado_id TEXT PRIMARY KEY,
  nombre TEXT NOT NULL,
  contrato TEXT NOT NULL,
  horas_max_semana INTEGER NOT NULL,
  costo_hora REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS areas (
  area_id TEXT PRIMARY KEY,
  nombre TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS turnos (
  turno_id TEXT PRIMARY KEY,
  nombre TEXT NOT NULL,
  hora_inicio TEXT,
  hora_fin TEXT,
  horas INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS dias (
  dia_id INTEGER PRIMARY KEY,
  nombre TEXT NOT NULL,
  es_fin_semana INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS habilidades (
  empleado_id TEXT NOT NULL,
  area_id TEXT NOT NULL,
  PRIMARY KEY (empleado_id, area_id),
  FOREIGN KEY (empleado_id) REFERENCES empleados(empleado_id),
  FOREIGN KEY (area_id) REFERENCES areas(area_id)
);

CREATE TABLE IF NOT EXISTS cobertura (
  dia_id INTEGER NOT NULL,
  turno_id TEXT NOT NULL,
  area_id TEXT NOT NULL,
  requeridos INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (dia_id, turno_id, area_id)
);

CREATE TABLE IF NOT EXISTS no_disponibilidad (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  empleado_id TEXT NOT NULL,
  dia_id INTEGER NOT NULL,
  turno_id TEXT NOT NULL,
  motivo TEXT,
  UNIQUE (empleado_id, dia_id, turno_id)
);

CREATE TABLE IF NOT EXISTS parametros (
  parametro TEXT PRIMARY KEY,
  valor REAL NOT NULL,
  descripcion TEXT
);

CREATE TABLE IF NOT EXISTS planes (
  plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
  creado_en TEXT NOT NULL,
  estado TEXT NOT NULL,
  costo_nomina REAL NOT NULL,
  deficit_total INTEGER NOT NULL,
  inequidad_fines INTEGER NOT NULL,
  objetivo REAL NOT NULL,
  activo INTEGER NOT NULL DEFAULT 0,
  etiqueta TEXT NOT NULL DEFAULT 'optimo'
);

CREATE TABLE IF NOT EXISTS asignaciones (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plan_id INTEGER NOT NULL,
  empleado_id TEXT NOT NULL,
  nombre TEXT NOT NULL,
  dia_id INTEGER NOT NULL,
  dia TEXT NOT NULL,
  turno_id TEXT NOT NULL,
  turno TEXT NOT NULL,
  area_id TEXT NOT NULL,
  area TEXT NOT NULL,
  horas INTEGER NOT NULL,
  costo REAL NOT NULL,
  FOREIGN KEY (plan_id) REFERENCES planes(plan_id)
);
"""


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=5)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db() -> None:
    with connect() as con:
        con.executescript(SCHEMA)


def db_tiene_datos() -> bool:
    if not DB_PATH.exists():
        return False
    with connect() as con:
        n = con.execute("SELECT COUNT(*) AS c FROM empleados").fetchone()["c"]
        return n > 0


def migrar_csv_a_sqlite(forzar: bool = False) -> None:
    """Carga inicial desde CSV si la DB está vacía (o si forzar=True)."""
    init_db()
    if db_tiene_datos() and not forzar:
        return

    with connect() as con:
        if forzar:
            for t in (
                "asignaciones",
                "planes",
                "no_disponibilidad",
                "cobertura",
                "habilidades",
                "empleados",
                "areas",
                "turnos",
                "dias",
                "parametros",
                "sucursal",
            ):
                con.execute(f"DELETE FROM {t}")

        nombre = "Mercado Luna"
        if CONFIG_JSON.exists():
            nombre = json.loads(CONFIG_JSON.read_text(encoding="utf-8")).get(
                "nombre", nombre
            )
        con.execute(
            "INSERT OR REPLACE INTO sucursal (id, nombre, color_primario, color_acento) VALUES (1, ?, ?, ?)",
            (nombre, "#0F1C2E", "#EA580C"),
        )

        def _csv(nombre: str) -> list[dict[str, str]]:
            with (CSV_DIR / nombre).open(encoding="utf-8", newline="") as f:
                return list(csv.DictReader(f))

        for r in _csv("empleados.csv"):
            con.execute(
                "INSERT INTO empleados VALUES (?,?,?,?,?)",
                (
                    r["empleado_id"],
                    r["nombre"],
                    r["contrato"],
                    int(r["horas_max_semana"]),
                    float(r["costo_hora"]),
                ),
            )

        for r in _csv("areas.csv"):
            con.execute("INSERT INTO areas VALUES (?,?)", (r["area_id"], r["nombre"]))

        for r in _csv("turnos.csv"):
            con.execute(
                "INSERT INTO turnos VALUES (?,?,?,?,?)",
                (
                    r["turno_id"],
                    r["nombre"],
                    r["hora_inicio"],
                    r["hora_fin"],
                    int(r["horas"]),
                ),
            )

        for r in _csv("dias.csv"):
            con.execute(
                "INSERT INTO dias VALUES (?,?,?)",
                (int(r["dia_id"]), r["nombre"], int(r["es_fin_semana"])),
            )

        for r in _csv("habilidades.csv"):
            con.execute(
                "INSERT INTO habilidades VALUES (?,?)",
                (r["empleado_id"], r["area_id"]),
            )

        for r in _csv("cobertura.csv"):
            con.execute(
                "INSERT INTO cobertura VALUES (?,?,?,?)",
                (int(r["dia_id"]), r["turno_id"], r["area_id"], int(r["requeridos"])),
            )

        for r in _csv("no_disponibilidad.csv"):
            con.execute(
                "INSERT INTO no_disponibilidad (empleado_id, dia_id, turno_id, motivo) VALUES (?,?,?,?)",
                (r["empleado_id"], int(r["dia_id"]), r["turno_id"], r["motivo"]),
            )

        for r in _csv("parametros.csv"):
            con.execute(
                "INSERT INTO parametros VALUES (?,?,?)",
                (r["parametro"], float(r["valor"]), r["descripcion"]),
            )
        con.commit()


_DB_LISTA = False


def _migrar_esquema(con: sqlite3.Connection) -> None:
    cols = {r[1] for r in con.execute("PRAGMA table_info(planes)")}
    if "etiqueta" not in cols:
        con.execute(
            "ALTER TABLE planes ADD COLUMN etiqueta TEXT NOT NULL DEFAULT 'optimo'"
        )
        # Planes Optimal previos → etiqueta optimo; resto se deja en optimo por defecto
        con.execute(
            "UPDATE planes SET etiqueta = 'optimo' WHERE etiqueta IS NULL OR etiqueta = ''"
        )


def asegurar_db() -> None:
    global _DB_LISTA
    if _DB_LISTA:
        return
    init_db()
    if not db_tiene_datos():
        migrar_csv_a_sqlite()
    with connect() as con:
        _migrar_esquema(con)
        con.commit()
    with connect() as con:
        con.execute("PRAGMA journal_mode = WAL")
        con.execute("PRAGMA synchronous = NORMAL")
        con.execute("PRAGMA temp_store = MEMORY")
    _DB_LISTA = True


def tabla(nombre: str):
    """DataFrame (pandas) — solo para el solver / exportes."""
    import pandas as pd

    asegurar_db()
    with connect() as con:
        return pd.read_sql_query(f"SELECT * FROM {nombre}", con)


def filas(nombre: str) -> list[dict]:
    """Lectura rápida sin pandas (para la web)."""
    asegurar_db()
    with connect() as con:
        return [dict(r) for r in con.execute(f"SELECT * FROM {nombre}")]


def get_sucursal_nombre() -> str:
    asegurar_db()
    with connect() as con:
        row = con.execute("SELECT nombre FROM sucursal WHERE id = 1").fetchone()
        return row["nombre"] if row else "Mercado Luna"


def set_sucursal_nombre(nombre: str) -> None:
    asegurar_db()
    with connect() as con:
        con.execute(
            "INSERT INTO sucursal (id, nombre) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET nombre = excluded.nombre",
            (nombre.strip() or "Mercado Luna",),
        )
        con.commit()


def resumen() -> dict[str, int]:
    asegurar_db()
    with connect() as con:
        emp_row = con.execute(
            """
            SELECT
              COUNT(*) AS emp,
              SUM(CASE WHEN contrato = 'TC' THEN 1 ELSE 0 END) AS tc,
              SUM(CASE WHEN contrato = 'MT' THEN 1 ELSE 0 END) AS mt
            FROM empleados
            """
        ).fetchone()
        areas = con.execute("SELECT COUNT(*) c FROM areas").fetchone()["c"]
        turnos = con.execute("SELECT COUNT(*) c FROM turnos").fetchone()["c"]
        bloq = con.execute("SELECT COUNT(*) c FROM no_disponibilidad").fetchone()["c"]
        cob = con.execute("SELECT COUNT(*) c FROM cobertura").fetchone()["c"]
    return {
        "empleados": int(emp_row["emp"] or 0),
        "tiempo_completo": int(emp_row["tc"] or 0),
        "medio_tiempo": int(emp_row["mt"] or 0),
        "areas": areas,
        "turnos": turnos,
        "bloqueos": bloq,
        "celdas_cobertura": cob,
    }


def guardar_cobertura_rows(rows: list[dict]) -> None:
    asegurar_db()
    with connect() as con:
        con.execute("DELETE FROM cobertura")
        for r in rows:
            con.execute(
                "INSERT INTO cobertura VALUES (?,?,?,?)",
                (int(r["dia_id"]), r["turno_id"], r["area_id"], int(r["requeridos"])),
            )
        con.commit()


def guardar_empleados_rows(rows: list[dict]) -> None:
    asegurar_db()
    limpios: list[dict] = []
    ids: set[str] = set()
    for r in rows:
        eid = str(r.get("empleado_id", "")).strip()
        if not eid or eid in ids:
            continue
        contrato = str(r.get("contrato", "TC")).strip().upper()
        if contrato not in ("TC", "MT"):
            contrato = "TC"
        horas = int(r.get("horas_max_semana") or (48 if contrato == "TC" else 24))
        limpios.append(
            {
                "empleado_id": eid,
                "nombre": str(r.get("nombre", "")).strip() or eid,
                "contrato": contrato,
                "horas_max_semana": horas,
                "costo_hora": float(r.get("costo_hora") or 50),
            }
        )
        ids.add(eid)

    if not limpios:
        raise ValueError("La plantilla no puede quedar vacía.")

    with connect() as con:
        # Dependientes primero (FK / integridad)
        con.execute("DELETE FROM habilidades")
        placeholders = ",".join("?" for _ in ids)
        con.execute(
            f"DELETE FROM no_disponibilidad WHERE empleado_id NOT IN ({placeholders})",
            tuple(ids),
        )
        con.execute("DELETE FROM empleados")
        for r in limpios:
            con.execute(
                "INSERT INTO empleados VALUES (?,?,?,?,?)",
                (
                    r["empleado_id"],
                    r["nombre"],
                    r["contrato"],
                    r["horas_max_semana"],
                    r["costo_hora"],
                ),
            )
        con.commit()


def guardar_habilidades_rows(rows: list[dict]) -> None:
    asegurar_db()
    with connect() as con:
        empleados_ok = {
            r["empleado_id"]
            for r in con.execute("SELECT empleado_id FROM empleados")
        }
        areas_ok = {r["area_id"] for r in con.execute("SELECT area_id FROM areas")}
        con.execute("DELETE FROM habilidades")
        vistos: set[tuple[str, str]] = set()
        batch: list[tuple[str, str]] = []
        for r in rows:
            eid = str(r.get("empleado_id", "")).strip()
            aid = str(r.get("area_id", "")).strip()
            if (
                not eid
                or not aid
                or (eid, aid) in vistos
                or eid not in empleados_ok
                or aid not in areas_ok
            ):
                continue
            vistos.add((eid, aid))
            batch.append((eid, aid))
        if batch:
            con.executemany("INSERT INTO habilidades VALUES (?,?)", batch)
        con.commit()


def guardar_bloqueos_rows(rows: list[dict]) -> None:
    asegurar_db()
    with connect() as con:
        con.execute("DELETE FROM no_disponibilidad")
        vistos: set[tuple[str, int, str]] = set()
        for r in rows:
            eid = str(r.get("empleado_id", "")).strip()
            tid = str(r.get("turno_id", "")).strip()
            if not eid or not tid:
                continue
            try:
                dia = int(r.get("dia_id"))
            except (TypeError, ValueError):
                continue
            key = (eid, dia, tid)
            if key in vistos:
                continue
            vistos.add(key)
            con.execute(
                "INSERT INTO no_disponibilidad (empleado_id, dia_id, turno_id, motivo) VALUES (?,?,?,?)",
                (eid, dia, tid, str(r.get("motivo") or "")),
            )
        con.commit()


def _plan_dict(plan: sqlite3.Row, asigs: list) -> dict:
    etiqueta = plan["etiqueta"] if "etiqueta" in plan.keys() else "optimo"
    return {
        "plan_id": plan["plan_id"],
        "estado": plan["estado"],
        "etiqueta": etiqueta or "optimo",
        "costo_nomina": plan["costo_nomina"],
        "costo_label": f"${plan['costo_nomina']:,.0f}",
        "deficit_total": plan["deficit_total"],
        "inequidad_fines": plan["inequidad_fines"],
        "objetivo": plan["objetivo"],
        "asignaciones": [dict(a) for a in asigs],
        "deficit_detalle": [],
    }


def _etiqueta_de_resultado(resultado, etiqueta: str | None) -> str:
    if etiqueta:
        return etiqueta
    estado = (resultado.estado or "").strip().lower()
    if estado == "referencia":
        return "referencia"
    if estado == "importado":
        return "importado"
    return "optimo"


def guardar_plan(resultado, etiqueta: str | None = None) -> int:
    """Guarda un ResultadoModelo. El nuevo queda activo. Devuelve plan_id."""
    from datetime import datetime, timezone

    etiq = _etiqueta_de_resultado(resultado, etiqueta)
    asegurar_db()
    with connect() as con:
        con.execute("UPDATE planes SET activo = 0")
        cur = con.execute(
            """
            INSERT INTO planes
              (creado_en, estado, costo_nomina, deficit_total, inequidad_fines,
               objetivo, activo, etiqueta)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                resultado.estado,
                float(resultado.costo_nomina),
                int(resultado.deficit_total),
                int(resultado.inequidad_fines),
                float(resultado.objetivo),
                etiq,
            ),
        )
        plan_id = int(cur.lastrowid)
        for a in resultado.asignaciones:
            con.execute(
                """
                INSERT INTO asignaciones
                  (plan_id, empleado_id, nombre, dia_id, dia, turno_id, turno,
                   area_id, area, horas, costo)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    plan_id,
                    a["empleado_id"],
                    a["nombre"],
                    int(a["dia_id"]),
                    a["dia"],
                    a["turno_id"],
                    a["turno"],
                    a["area_id"],
                    a["area"],
                    int(a["horas"]),
                    float(a["costo"]),
                ),
            )
        con.commit()
    return plan_id


def plan_activo() -> dict | None:
    asegurar_db()
    with connect() as con:
        plan = con.execute(
            "SELECT * FROM planes WHERE activo = 1 ORDER BY plan_id DESC LIMIT 1"
        ).fetchone()
        if not plan:
            return None
        asigs = con.execute(
            "SELECT * FROM asignaciones WHERE plan_id = ? ORDER BY dia_id, turno_id, area_id, empleado_id",
            (plan["plan_id"],),
        ).fetchall()
    return _plan_dict(plan, asigs)


def plan_por_etiqueta(etiqueta: str) -> dict | None:
    """Último plan guardado con esa etiqueta (sin cambiar activo)."""
    asegurar_db()
    with connect() as con:
        plan = con.execute(
            """
            SELECT * FROM planes
            WHERE etiqueta = ?
            ORDER BY plan_id DESC LIMIT 1
            """,
            (etiqueta,),
        ).fetchone()
        if not plan:
            return None
        asigs = con.execute(
            "SELECT * FROM asignaciones WHERE plan_id = ? ORDER BY dia_id, turno_id, area_id, empleado_id",
            (plan["plan_id"],),
        ).fetchall()
    return _plan_dict(plan, asigs)


def activar_plan(plan_id: int) -> bool:
    asegurar_db()
    with connect() as con:
        row = con.execute(
            "SELECT plan_id FROM planes WHERE plan_id = ?", (plan_id,)
        ).fetchone()
        if not row:
            return False
        con.execute("UPDATE planes SET activo = 0")
        con.execute("UPDATE planes SET activo = 1 WHERE plan_id = ?", (plan_id,))
        con.commit()
    return True


def planes_showdown() -> dict[str, dict | None]:
    """Planes para comparar en la expo: óptimo vs referencia (y opcional importado)."""
    return {
        "optimo": plan_por_etiqueta("optimo"),
        "referencia": plan_por_etiqueta("referencia"),
        "importado": plan_por_etiqueta("importado"),
    }
