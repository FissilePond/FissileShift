"""Chrome: barra superior fija (logo izq + nav der)."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
CSS_PATH = ROOT / "ui" / "styles.css"

NAV = [
    ("inicio", "Inicio"),
    ("horario", "Horario"),
    ("preparar", "Semana"),
    ("ajustes", "Ajustes"),
]


def configurar_pagina() -> None:
    st.set_page_config(
        page_title="FissileShift",
        page_icon=None,
        layout="wide",
        initial_sidebar_state="collapsed",
    )


def inyectar_estilos() -> None:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def top_nav(sucursal: str = "Mercado Luna") -> str:
    del sucursal  # se muestra como título de página en Inicio
    if "nav" not in st.session_state:
        st.session_state.nav = "inicio"

    # Primera fila horizontal = navbar (estilizada por CSS)
    logo_c, grow, *link_cols = st.columns(
        [2.2, 4.8, 1.0, 1.0, 1.0, 1.05],
        gap="small",
    )

    with logo_c:
        st.markdown(
            '<div class="fs-nav-logo">FissileShift</div>',
            unsafe_allow_html=True,
        )
    with grow:
        st.write("")

    for col, (key, label) in zip(link_cols, NAV):
        with col:
            activo = st.session_state.nav == key
            if st.button(
                label,
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if activo else "secondary",
            ):
                st.session_state.nav = key
                if key == "preparar":
                    st.session_state.prep_paso = 1
                st.rerun()

    return st.session_state.nav


def titulo_pagina(titulo: str) -> None:
    st.markdown(f"<h1 class='fs-page-title'>{titulo}</h1>", unsafe_allow_html=True)


def leer_mas(clave: str, texto: str) -> None:
    flag = f"leer_{clave}"
    opened = st.session_state.get(flag, False)
    label = "Ocultar" if opened else "Leer"
    if st.button(label, key=f"btn_{flag}", use_container_width=True):
        st.session_state[flag] = not opened
        st.rerun()
    if opened:
        st.markdown(f'<p class="fs-note">{texto}</p>', unsafe_allow_html=True)


def aviso_ok(texto: str) -> None:
    st.markdown(
        f'<p class="fs-banner-ok"><strong>Listo.</strong> {texto}</p>',
        unsafe_allow_html=True,
    )


def ir_a(nav: str, prep_paso: int | None = None) -> None:
    st.session_state.nav = nav
    if prep_paso is not None:
        st.session_state.prep_paso = prep_paso
    st.rerun()
