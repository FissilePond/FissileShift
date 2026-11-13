"""Horario 'burdo' / de referencia para showdown vs óptimo."""

from __future__ import annotations

import random
from collections import defaultdict

from .cargar_datos import DatosCaso
from .modelo import ResultadoModelo


def _metricas_desde_asigs(datos: DatosCaso, asignaciones: list[dict]) -> tuple[int, int, float]:
    fines = {d for d in datos.dia_ids if datos.es_fin_semana(d)}
    por_celda: dict[tuple[int, str, str], int] = defaultdict(int)
    for a in asignaciones:
        por_celda[(int(a["dia_id"]), a["turno_id"], a["area_id"])] += 1

    deficit_total = 0
    for (d, t, a), req in datos.cobertura.items():
        if req <= 0:
            continue
        deficit_total += max(0, int(req) - por_celda.get((d, t, a), 0))

    finde_por_emp: dict[str, int] = defaultdict(int)
    for a in asignaciones:
        if int(a["dia_id"]) in fines:
            finde_por_emp[a["empleado_id"]] += 1
    if finde_por_emp:
        inequidad = max(finde_por_emp.values()) - min(finde_por_emp.values())
    else:
        inequidad = 0

    costo = float(sum(float(a["costo"]) for a in asignaciones))
    return deficit_total, inequidad, costo


def construir_heuristico_burdo(
    datos: DatosCaso, seed: int = 7
) -> ResultadoModelo:
    """
    Asignación torpe a propósito:
    - prioriza gente cara
    - amontona fines de semana en los mismos
    - respeta skills, bloqueos, 1 turno/día, horas máx y ≤6 días
    """
    rng = random.Random(seed)
    I = list(datos.empleado_ids)
    D = list(datos.dia_ids)
    T = list(datos.turno_ids)
    A = list(datos.area_ids)

    # Caros primero (peor nómina)
    I.sort(key=lambda i: (-datos.costo_hora(i), i))
    # Turnos largos primero
    T.sort(key=lambda t: (-datos.horas_turno(t), t))

    horas_usadas: dict[str, int] = {i: 0 for i in I}
    dias_usados: dict[str, set[int]] = {i: set() for i in I}
    ocupado: set[tuple[str, int]] = set()  # (empleado, dia)
    asignaciones: list[dict] = []

    # Celdas con demanda, fines primero para inequidad fea
    celdas = [
        (d, t, a, int(datos.cobertura.get((d, t, a), 0)))
        for d in D
        for t in T
        for a in A
    ]
    celdas = [c for c in celdas if c[3] > 0]
    celdas.sort(
        key=lambda c: (
            0 if datos.es_fin_semana(c[0]) else 1,
            -c[3],
            c[0],
            c[1],
            c[2],
        )
    )

    for d, t, a, req in celdas:
        faltan = req
        candidatos = [
            i
            for i in I
            if datos.tiene_habilidad(i, a)
            and datos.esta_disponible(i, d, t)
            and (i, d) not in ocupado
            and len(dias_usados[i]) < 6
            and horas_usadas[i] + datos.horas_turno(t) <= datos.horas_max(i)
        ]
        # En finde, preferir quien ya tiene muchos findes (peor equidad)
        if datos.es_fin_semana(d):
            candidatos.sort(
                key=lambda i: (
                    -sum(1 for dd in dias_usados[i] if datos.es_fin_semana(dd)),
                    -datos.costo_hora(i),
                    i,
                )
            )
        else:
            candidatos.sort(key=lambda i: (-datos.costo_hora(i), i))

        # Pequeña mezcla para que no sea idéntico siempre
        cabeza = candidatos[: max(3, min(6, len(candidatos)))]
        rng.shuffle(cabeza)
        resto = candidatos[len(cabeza) :]
        orden = cabeza + resto

        for i in orden:
            if faltan <= 0:
                break
            horas = datos.horas_turno(t)
            costo = datos.costo_hora(i) * horas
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
                    "horas": horas,
                    "costo": costo,
                }
            )
            horas_usadas[i] += horas
            dias_usados[i].add(d)
            ocupado.add((i, d))
            faltan -= 1

    deficit_total, inequidad, costo = _metricas_desde_asigs(datos, asignaciones)
    return ResultadoModelo(
        estado="Referencia",
        costo_nomina=costo,
        penalizacion_cobertura=0.0,
        penalizacion_inequidad=0.0,
        objetivo=costo,
        deficit_total=deficit_total,
        inequidad_fines=inequidad,
        asignaciones=asignaciones,
        deficit_detalle=[],
        horas_por_empleado=[],
    )
