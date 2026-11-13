"""Vistas del producto FissileShift (flujo A+B)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.cargar_datos import cargar_datos
from src.exportar import exportar_resultados
from src.modelo import ResultadoModelo, construir_y_resolver
from src.persistencia import guardar_csv, resumen_sucursal
from ui.chrome import aviso_ok, ir_a, leer_mas, titulo_pagina

ROOT = Path(__file__).resolve().parents[1]


def _tablas() -> dict[str, pd.DataFrame]:
    return st.session_state.tablas


def recargar_tablas(tablas: dict[str, pd.DataFrame]) -> None:
    st.session_state.tablas = {k: v.copy() for k, v in tablas.items()}


# ─── Inicio ───────────────────────────────────────────────


def vista_inicio() -> None:
    titulo_pagina(st.session_state.get("sucursal", "Mercado Luna"))
    t = _tablas()
    r = resumen_sucursal(t)
    resultado: ResultadoModelo | None = st.session_state.get("resultado")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Colaboradores", r["empleados"])
    c2.metric("Bloqueos de agenda", r["bloqueos"])
    c3.metric("Áreas", r["areas"])
    if resultado and resultado.estado == "Optimal":
        c4.metric("Último plan", f"${resultado.costo_nomina:,.0f}")
    else:
        c4.metric("Último plan", "Sin publicar")

    with st.expander("Leer"):
        st.markdown(
            "Resumen de la sucursal. "
            "Primero prepara la semana; después genera el horario óptimo."
        )

    st.markdown('<div class="fs-section-gap"></div>', unsafe_allow_html=True)
    st.markdown("### ¿Qué quieres hacer?")

    a, b = st.columns(2)
    with a:
        st.markdown(
            '<div class="fs-action-card"><div class="fs-action-title">1. Preparar semana</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Preparar semana", type="primary", use_container_width=True, key="home_prep"):
            ir_a("preparar", prep_paso=1)
    with b:
        st.markdown(
            '<div class="fs-action-card"><div class="fs-action-title">2. Ver / optimizar horario</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Ir al horario", type="primary", use_container_width=True, key="home_hor"):
            ir_a("horario")


# ─── Preparar semana (wizard) ─────────────────────────────


def vista_preparar() -> None:
    if "prep_paso" not in st.session_state:
        st.session_state.prep_paso = 1
    paso = st.session_state.prep_paso

    titulo_pagina("Preparar semana")
    leer_mas(
        "prep_help",
        "Paso 1: gente y skills. Paso 2: cuántos necesitas. Paso 3: quién no puede. Luego ve a Horario.",
    )

    p1, p2, p3 = st.columns(3)
    p1.markdown(
        f"<div class='fs-step {'fs-step-on' if paso == 1 else ''}'>1 · Plantilla</div>",
        unsafe_allow_html=True,
    )
    p2.markdown(
        f"<div class='fs-step {'fs-step-on' if paso == 2 else ''}'>2 · Cobertura</div>",
        unsafe_allow_html=True,
    )
    p3.markdown(
        f"<div class='fs-step {'fs-step-on' if paso == 3 else ''}'>3 · Disponibilidad</div>",
        unsafe_allow_html=True,
    )

    t = _tablas()

    if paso == 1:
        _editor_plantilla(t)
        c1, c2 = st.columns(2)
        with c2:
            if st.button("Siguiente →", type="primary", use_container_width=True):
                st.session_state.prep_paso = 2
                st.rerun()

    elif paso == 2:
        _editor_cobertura(t)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("← Atrás", use_container_width=True):
                st.session_state.prep_paso = 1
                st.rerun()
        with c2:
            if st.button("Siguiente →", type="primary", use_container_width=True):
                st.session_state.prep_paso = 3
                st.rerun()

    else:
        _editor_disponibilidad(t)
        c1, c2 = st.columns(2)
        with c1:
            if st.button("← Atrás", use_container_width=True):
                st.session_state.prep_paso = 2
                st.rerun()
        with c2:
            if st.button("Ir al horario", type="primary", use_container_width=True):
                ir_a("horario")


def _editor_plantilla(t: dict[str, pd.DataFrame]) -> None:
    tab_emp, tab_hab = st.tabs(["Colaboradores", "Habilidades"])
    with tab_emp:
        edit_emp = st.data_editor(
            t["empleados"],
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "empleado_id": st.column_config.TextColumn("ID", required=True),
                "nombre": st.column_config.TextColumn("Nombre", required=True),
                "contrato": st.column_config.SelectboxColumn("Contrato", options=["TC", "MT"]),
                "horas_max_semana": st.column_config.NumberColumn("Horas máx.", min_value=1, max_value=60),
                "costo_hora": st.column_config.NumberColumn("Costo / hora", min_value=1, format="%.0f"),
                "turnos_max_semana": st.column_config.NumberColumn("Turnos/sem", min_value=1, max_value=7),
                "costo_turno": st.column_config.NumberColumn("Costo / turno", min_value=1, format="%.0f"),
            },
            key="prep_empleados",
        )
        if st.button("Guardar colaboradores", key="save_emp"):
            guardar_csv(edit_emp, "empleados.csv")
            t["empleados"] = edit_emp
            aviso_ok("Colaboradores guardados.")
    with tab_hab:
        areas = t["areas"]["area_id"].tolist()
        empleados = t["empleados"]["empleado_id"].tolist()
        edit_hab = st.data_editor(
            t["habilidades"],
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "empleado_id": st.column_config.SelectboxColumn("Empleado", options=empleados),
                "area_id": st.column_config.SelectboxColumn("Área", options=areas),
            },
            key="prep_hab",
        )
        if st.button("Guardar habilidades", key="save_hab"):
            guardar_csv(edit_hab, "habilidades.csv")
            t["habilidades"] = edit_hab
            aviso_ok("Habilidades guardadas.")


def _editor_cobertura(t: dict[str, pd.DataFrame]) -> None:
    dias = {int(r.dia_id): r.nombre for r in t["dias"].itertuples(index=False)}
    turnos = {r.turno_id: r.nombre for r in t["turnos"].itertuples(index=False)}
    areas = {r.area_id: r.nombre for r in t["areas"].itertuples(index=False)}
    cob = t["cobertura"].copy()
    cob["día"] = cob["dia_id"].map(dias)
    cob["turno"] = cob["turno_id"].map(turnos)
    cob["área"] = cob["area_id"].map(areas)
    edit = st.data_editor(
        cob[["día", "turno", "área", "dia_id", "turno_id", "area_id", "requeridos"]],
        use_container_width=True,
        hide_index=True,
        disabled=["día", "turno", "área", "dia_id", "turno_id", "area_id"],
        column_config={
            "requeridos": st.column_config.NumberColumn("Requeridos", min_value=0, max_value=20),
        },
        key="prep_cob",
    )
    if st.button("Guardar cobertura", key="save_cob"):
        out = edit[["dia_id", "turno_id", "area_id", "requeridos"]].copy()
        guardar_csv(out, "cobertura.csv")
        t["cobertura"] = out
        aviso_ok("Cobertura guardada.")


def _editor_disponibilidad(t: dict[str, pd.DataFrame]) -> None:
    empleados = t["empleados"]["empleado_id"].tolist()
    dias_ids = t["dias"]["dia_id"].astype(int).tolist()
    turnos = t["turnos"]["turno_id"].tolist()
    edit = st.data_editor(
        t["no_disponibilidad"],
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "empleado_id": st.column_config.SelectboxColumn("Empleado", options=empleados),
            "dia_id": st.column_config.SelectboxColumn("Día (1=Lun … 7=Dom)", options=dias_ids),
            "turno_id": st.column_config.SelectboxColumn("Turno", options=turnos),
            "motivo": st.column_config.TextColumn("Motivo"),
        },
        key="prep_disp",
    )
    if st.button("Guardar disponibilidad", key="save_disp"):
        guardar_csv(edit, "no_disponibilidad.csv")
        t["no_disponibilidad"] = edit
        aviso_ok("Disponibilidad guardada.")


# ─── Horario (centro del producto) ────────────────────────


def _grilla_por_persona(horario: pd.DataFrame, dias_orden: list[str]) -> pd.DataFrame:
    filas = []
    for nombre, g in horario.groupby("nombre", sort=True):
        row = {"Empleado": nombre}
        for dia in dias_orden:
            celdas = g[g["dia"] == dia]
            if celdas.empty:
                row[dia] = "—"
            else:
                row[dia] = " · ".join(
                    f"{r.turno}/{r.area}" for r in celdas.itertuples(index=False)
                )
        filas.append(row)
    return pd.DataFrame(filas)


def _grilla_por_area(horario: pd.DataFrame, dias_orden: list[str]) -> pd.DataFrame:
    filas = []
    for area, g in horario.groupby("area", sort=True):
        row = {"Área": area}
        for dia in dias_orden:
            celdas = g[g["dia"] == dia]
            if celdas.empty:
                row[dia] = "—"
            else:
                row[dia] = " · ".join(
                    f"{r.nombre} ({r.turno})" for r in celdas.itertuples(index=False)
                )
        filas.append(row)
    return pd.DataFrame(filas)


def vista_horario() -> None:
    titulo_pagina("Horario")
    leer_mas(
        "horario_help",
        "Genera el plan óptimo. Si cambiaste plantilla o cobertura, vuelve a optimizar.",
    )

    correr = st.button("Optimizar horario", type="primary")

    if correr:
        with st.spinner("Calculando el mejor plan…"):
            datos = cargar_datos(ROOT / "datos")
            resultado = construir_y_resolver(datos, mensaje=False)
            if resultado.estado != "Optimal":
                st.error(
                    f"No se pudo optimizar ({resultado.estado}). "
                    "Revisa Preparar semana."
                )
            else:
                salida = exportar_resultados(datos, resultado, ROOT / "salida")
                st.session_state.resultado = resultado
                st.session_state.salida = str(salida)
                aviso_ok("Horario generado. Revisa la grilla abajo.")

    resultado: ResultadoModelo | None = st.session_state.get("resultado")
    if resultado is None:
        st.markdown(
            """
            <div class="fs-empty">
              <span class="fs-empty-title">Todavía no hay plan</span>
              <span class="fs-empty-body">
                Prepara la semana y pulsa Optimizar horario.
              </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Ir a Preparar semana"):
            ir_a("preparar", prep_paso=1)
        return

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Estado", resultado.estado)
    k2.metric("Costo / semana", f"${resultado.costo_nomina:,.0f}")
    k3.metric("Déficit", resultado.deficit_total)
    k4.metric("Inequidad finde", resultado.inequidad_fines)

    horario = pd.DataFrame(resultado.asignaciones)
    if horario.empty:
        st.warning("El plan no tiene asignaciones.")
        return

    dias_orden = (
        horario[["dia_id", "dia"]]
        .drop_duplicates()
        .sort_values("dia_id")["dia"]
        .tolist()
    )

    modo = st.radio(
        "Ver grilla",
        ["Por persona", "Por área"],
        horizontal=True,
    )

    if modo == "Por persona":
        grilla = _grilla_por_persona(horario, dias_orden)
    else:
        grilla = _grilla_por_area(horario, dias_orden)

    st.dataframe(grilla, use_container_width=True, hide_index=True)

    with st.expander("Detalle en lista y huecos de cobertura"):
        tab_lista, tab_horas, tab_def = st.tabs(["Asignaciones", "Horas", "Huecos"])
        with tab_lista:
            st.dataframe(
                horario[["dia", "turno", "area", "nombre", "horas", "costo"]].rename(
                    columns={
                        "dia": "Día",
                        "turno": "Turno",
                        "area": "Área",
                        "nombre": "Empleado",
                        "horas": "Horas",
                        "costo": "Costo",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        with tab_horas:
            horas = pd.DataFrame(resultado.horas_por_empleado)
            st.dataframe(horas, use_container_width=True, hide_index=True)
        with tab_def:
            deficit = pd.DataFrame(resultado.deficit_detalle)
            if deficit.empty:
                aviso_ok("Sin huecos de cobertura.")
            else:
                st.dataframe(deficit, use_container_width=True, hide_index=True)

    if st.session_state.get("salida"):
        with st.expander("Archivos exportados"):
            st.code(st.session_state.salida)


# ─── Ajustes ──────────────────────────────────────────────


def vista_ajustes() -> None:
    titulo_pagina("Ajustes")
    t = _tablas()

    st.markdown("### Sucursal")
    nombre = st.text_input(
        "Nombre",
        value=st.session_state.get("sucursal", "Mercado Luna"),
    )
    if st.button("Guardar nombre"):
        st.session_state.sucursal = nombre
        aviso_ok(f"Sucursal: {nombre}.")

    st.markdown("### Parámetros")
    edit = st.data_editor(
        t["parametros"],
        use_container_width=True,
        hide_index=True,
        disabled=["parametro", "descripcion"],
        column_config={"valor": st.column_config.NumberColumn("Valor", min_value=0)},
        key="aj_params",
    )
    if st.button("Guardar parámetros", type="primary"):
        guardar_csv(edit, "parametros.csv")
        t["parametros"] = edit
        aviso_ok("Parámetros guardados.")

    st.markdown("### Catálogos")
    c1, c2 = st.columns(2)
    with c1:
        st.dataframe(t["areas"], use_container_width=True, hide_index=True)
    with c2:
        st.dataframe(t["turnos"], use_container_width=True, hide_index=True)
