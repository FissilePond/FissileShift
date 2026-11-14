"""Modelo MILP de asignación de turnos con PuLP."""

from __future__ import annotations

from dataclasses import dataclass

import pulp

from .cargar_datos import DatosCaso


@dataclass
class ResultadoModelo:
    estado: str
    costo_nomina: float
    penalizacion_cobertura: float
    penalizacion_inequidad: float
    objetivo: float
    deficit_total: int
    inequidad_fines: int
    asignaciones: list[dict]
    deficit_detalle: list[dict]
    horas_por_empleado: list[dict]
    logs: list[str] | None = None
    logs_resumen: list[str] | None = None


def construir_y_resolver(datos: DatosCaso, mensaje: bool = True) -> ResultadoModelo:
    I = datos.empleado_ids
    D = datos.dia_ids
    T = datos.turno_ids
    A = datos.area_ids
    fines = [d for d in D if datos.es_fin_semana(d)]

    lambda1 = datos.parametros["lambda_cobertura"]
    lambda3 = datos.parametros["lambda_inequidad"]

    # Solo variables factibles por skill + disponibilidad (reduce tamaño)
    indices = [
        (i, d, t, a)
        for i in I
        for d in D
        for t in T
        for a in A
        if datos.tiene_habilidad(i, a) and datos.esta_disponible(i, d, t)
    ]

    modelo = pulp.LpProblem("FissileShift_MercadoLuna", pulp.LpMinimize)

    x = pulp.LpVariable.dicts("x", indices, cat="Binary")
    u = pulp.LpVariable.dicts(
        "u",
        [(d, t, a) for d in D for t in T for a in A],
        lowBound=0,
        cat="Integer",
    )

    # Inequidad: minimizar (max - min) de turnos en fin de semana
    w = pulp.LpVariable.dicts("w_finde", I, lowBound=0, cat="Integer")
    w_max = pulp.LpVariable("w_max", lowBound=0, cat="Integer")
    w_min = pulp.LpVariable("w_min", lowBound=0, cat="Integer")

    costo_nomina = pulp.lpSum(
        datos.costo_asignacion(i, t) * x[i, d, t, a] for (i, d, t, a) in indices
    )
    deficit_expr = pulp.lpSum(u[d, t, a] for d in D for t in T for a in A)
    penal_cob = lambda1 * deficit_expr
    penal_eq = lambda3 * (w_max - w_min)

    # R1 cobertura (con holgura u; la fase 1 la empuja a mínimo)
    for d in D:
        for t in T:
            for a in A:
                req = datos.cobertura.get((d, t, a), 0)
                modelo += (
                    pulp.lpSum(x[i, d, t, a] for i in I if (i, d, t, a) in x) + u[d, t, a]
                    >= req,
                    f"cob_{d}_{t}_{a}",
                )

    # R2 capacidad: horas (completo) o turnos (tienda)
    if datos.es_tienda:
        for i in I:
            modelo += (
                pulp.lpSum(x[i, d, t, a] for (ii, d, t, a) in indices if ii == i)
                <= datos.turnos_max(i),
                f"turnos_{i}",
            )
    else:
        for i in I:
            modelo += (
                pulp.lpSum(
                    datos.horas_turno(t) * x[i, d, t, a]
                    for (ii, d, t, a) in indices
                    if ii == i
                )
                <= datos.horas_max(i),
                f"horas_{i}",
            )

    # R3 un turno por día
    for i in I:
        for d in D:
            modelo += (
                pulp.lpSum(x[i, d, t, a] for t in T for a in A if (i, d, t, a) in x) <= 1,
                f"un_turno_{i}_{d}",
            )

    # R6 descanso: al menos un día libre si la semana tiene 7 días;
    # con Lun–Sáb (6) se puede trabajar todos.
    max_dias = max(1, len(D) - (1 if len(D) >= 7 else 0))
    for i in I:
        dias_trabaja = []
        for d in D:
            trabaja_d = pulp.lpSum(
                x[i, d, t, a] for t in T for a in A if (i, d, t, a) in x
            )
            dias_trabaja.append(trabaja_d)
        modelo += pulp.lpSum(dias_trabaja) <= max_dias, f"descanso_{i}"

    # Definir w_i = turnos de fin de semana
    for i in I:
        modelo += (
            w[i]
            == pulp.lpSum(
                x[i, d, t, a]
                for d in fines
                for t in T
                for a in A
                if (i, d, t, a) in x
            ),
            f"w_def_{i}",
        )
        modelo += w[i] <= w_max, f"wmax_{i}"
        modelo += w[i] >= w_min, f"wmin_{i}"

    # R4 y R5 ya están embebidas al no crear variables inválidas

    solver = pulp.PULP_CBC_CMD(msg=mensaje)

    # Fase 1: máxima cobertura posible (mínimo de huecos).
    # Sin esto, costo+λ puede preferir dejar huecos si λ no domina la nómina.
    modelo.setObjective(deficit_expr)
    modelo.solve(solver)
    estado = pulp.LpStatus[modelo.status]
    if estado != "Optimal":
        return ResultadoModelo(
            estado=estado,
            costo_nomina=0.0,
            penalizacion_cobertura=0.0,
            penalizacion_inequidad=0.0,
            objetivo=float("nan"),
            deficit_total=0,
            inequidad_fines=0,
            asignaciones=[],
            deficit_detalle=[],
            horas_por_empleado=[],
        )

    min_deficit = int(round(pulp.value(deficit_expr) or 0))
    modelo += deficit_expr <= min_deficit, "fix_cobertura_minima"

    # Fase 2: entre planes con esa cobertura, minimizar costo + inequidad.
    modelo.setObjective(costo_nomina + penal_eq)
    modelo.solve(solver)
    estado = pulp.LpStatus[modelo.status]
    if estado != "Optimal":
        return ResultadoModelo(
            estado=estado,
            costo_nomina=0.0,
            penalizacion_cobertura=0.0,
            penalizacion_inequidad=0.0,
            objetivo=float("nan"),
            deficit_total=0,
            inequidad_fines=0,
            asignaciones=[],
            deficit_detalle=[],
            horas_por_empleado=[],
            logs=[
                "Fase 1: minimizó huecos.",
                f"Cobertura mínima alcanzada con {min_deficit} faltantes.",
                f"Fase 2 no llegó a óptimo ({estado}).",
            ],
        )

    asignaciones = []
    for (i, d, t, a) in indices:
        if pulp.value(x[i, d, t, a]) > 0.5:
            asignaciones.append(
                {
                    "empleado_id": i,
                    "nombre": datos.nombre_empleado(i),
                    "dia_id": d,
                    "dia": datos.nombre_dia(d),
                    "turno_id": t,
                    "turno": datos.nombre_turno(t),
                    "area_id": a,
                    "area": datos.nombre_area(a),
                    "horas": datos.horas_turno(t),
                    "costo": datos.costo_asignacion(i, t),
                }
            )

    deficit_detalle = []
    deficit_total = 0
    for d in D:
        for t in T:
            for a in A:
                val = int(round(pulp.value(u[d, t, a]) or 0))
                if val > 0:
                    deficit_total += val
                    deficit_detalle.append(
                        {
                            "dia": datos.nombre_dia(d),
                            "turno": datos.nombre_turno(t),
                            "area": datos.nombre_area(a),
                            "faltantes": val,
                            "requeridos": datos.cobertura.get((d, t, a), 0),
                        }
                    )

    horas_por_empleado = []
    for i in I:
        turnos_asig = sum(1 for row in asignaciones if row["empleado_id"] == i)
        horas = sum(row["horas"] for row in asignaciones if row["empleado_id"] == i)
        finde = sum(
            1
            for row in asignaciones
            if row["empleado_id"] == i and row["dia_id"] in fines
        )
        horas_por_empleado.append(
            {
                "empleado_id": i,
                "nombre": datos.nombre_empleado(i),
                "contrato": datos.empleados.set_index("empleado_id").loc[i, "contrato"],
                "horas_asignadas": horas,
                "turnos_asignados": turnos_asig,
                "turnos_max": datos.turnos_max(i),
                "horas_max": datos.horas_max(i),
                "turnos_fin_semana": finde,
            }
        )

    costo = float(pulp.value(costo_nomina) or 0)
    p_cob = float(pulp.value(penal_cob) or 0)
    p_eq = float(pulp.value(penal_eq) or 0)
    wmax_v = int(round(pulp.value(w_max) or 0))
    wmin_v = int(round(pulp.value(w_min) or 0))
    inequidad = int(round(wmax_v - wmin_v))
    n_asig = len(asignaciones)
    n_pers = len({a["empleado_id"] for a in asignaciones})
    pedidos = int(sum(int(v) for v in datos.cobertura.values() if int(v) > 0))
    cubiertos = max(0, pedidos - deficit_total)
    pct = round(100 * cubiertos / pedidos) if pedidos > 0 else 0
    obj2 = float(pulp.value(modelo.objective) or 0)
    cap_txt = (
        "turnos máximos por persona"
        if datos.es_tienda
        else "horas máximas por persona"
    )
    findes = [datos.nombre_dia(d) for d in fines] or ["(ninguno)"]

    logs: list[str] = [
        f"Modelo MILP con {len(indices)} variables binarias factibles "
        f"(solo skill ∩ disponibilidad) sobre {len(I)} personas, "
        f"{len(D)} días, {len(T)} turnos y {len(A)} áreas.",
        f"Puestos pedidos en la semana: {pedidos}.",
        "Fase 1: minimizó Σ u[d,t,a] (cantidad cruda de huecos), "
        "sin mirar costo todavía.",
        f"Fase 1 cerró en Σu = {min_deficit}. "
        f"Eso fija la cobertura en {cubiertos}/{pedidos} puestos ({pct}%).",
        f"Fase 2: añadió la restricción Σu ≤ {min_deficit} y minimizó "
        f"costo_nómina + λ_inequidad·(w_max − w_min), "
        f"con λ_inequidad = {lambda3:g}.",
        f"Fase 2: costo_nómina = ${costo:,.0f}; "
        f"w_max = {wmax_v}, w_min = {wmin_v}, "
        f"desigualdad = {wmax_v} − {wmin_v} = {inequidad}; "
        f"objetivo = ${obj2:,.0f}.",
        f"Escribió {n_asig} asignaciones (x=1) para {n_pers} personas.",
        f"Fines considerados: {', '.join(findes)}.",
        f"Restricciones activas: cobertura con holgura u, {cap_txt}, "
        f"≤1 turno por persona/día, descanso si la semana tiene 7 días, "
        f"y definición de w_i = turnos de finde.",
    ]
    if deficit_detalle:
        ejemplos = "; ".join(
            f"{d['dia']} {d['turno']} {d['area']}: faltan {d['faltantes']} "
            f"de {d['requeridos']}"
            for d in deficit_detalle[:6]
        )
        extra = f"; +{len(deficit_detalle) - 6} más" if len(deficit_detalle) > 6 else ""
        logs.append(f"Huecos finales: {ejemplos}{extra}.")
    else:
        logs.append("Huecos finales: 0 (todas las celdas de cobertura quedaron cubiertas).")

    hi_nombre = ""
    lo_nombre = ""
    hi_finde = 0
    lo_finde = 0
    if horas_por_empleado:
        por_finde = sorted(
            horas_por_empleado,
            key=lambda r: (int(r.get("turnos_fin_semana") or 0), r.get("nombre") or ""),
        )
        lo = por_finde[0]
        hi = por_finde[-1]
        hi_nombre = str(hi.get("nombre") or "")
        lo_nombre = str(lo.get("nombre") or "")
        hi_finde = int(hi.get("turnos_fin_semana") or 0)
        lo_finde = int(lo.get("turnos_fin_semana") or 0)
        logs.append(
            f"Carga de finde: {hi_nombre} con {hi_finde} turno(s); "
            f"{lo_nombre} con {lo_finde}."
        )

    logs_resumen: list[str] = [
        f"Había {pedidos} puestos que cubrir en la semana.",
        "Primero minimizó la cantidad de huecos (puestos vacíos), sin mirar el dinero.",
        (
            f"Quedaron {min_deficit} huecos: cubrió {cubiertos} de {pedidos} ({pct}%)."
            if min_deficit
            else f"Cubrió los {pedidos} puestos: 0 huecos ({pct}%)."
        ),
        "Después, sin empeorar esa cobertura, bajó el costo y equilibró los fines.",
        f"Costo semanal final: ${costo:,.0f}.",
        (
            f"En finde, {hi_nombre} quedó con {hi_finde} y {lo_nombre} con {lo_finde} "
            f"(diferencia {inequidad})."
            if hi_nombre
            else f"Desigualdad de finde: {inequidad}."
        ),
        f"Armó {n_asig} turnos para {n_pers} personas.",
    ]

    return ResultadoModelo(
        estado=estado,
        costo_nomina=costo,
        penalizacion_cobertura=p_cob,
        penalizacion_inequidad=p_eq,
        objetivo=obj2,
        deficit_total=deficit_total,
        inequidad_fines=inequidad,
        asignaciones=asignaciones,
        deficit_detalle=deficit_detalle,
        horas_por_empleado=horas_por_empleado,
        logs=logs,
        logs_resumen=logs_resumen,
    )
