"""FissileShift — software de horarios (encargado, 1 sucursal)."""

from __future__ import annotations

import streamlit as st

from src.persistencia import cargar_tablas
from ui.chrome import configurar_pagina, inyectar_estilos, top_nav
from ui.vistas import (
    recargar_tablas,
    vista_ajustes,
    vista_horario,
    vista_inicio,
    vista_preparar,
)


def main() -> None:
    configurar_pagina()
    inyectar_estilos()

    if "tablas" not in st.session_state:
        recargar_tablas(cargar_tablas())
    if "sucursal" not in st.session_state:
        st.session_state.sucursal = "Mercado Luna"
    if "resultado" not in st.session_state:
        st.session_state.resultado = None
    if "salida" not in st.session_state:
        st.session_state.salida = None
    if "prep_paso" not in st.session_state:
        st.session_state.prep_paso = 1

    nav = top_nav(st.session_state.sucursal)

    if nav == "inicio":
        vista_inicio()
    elif nav == "horario":
        vista_horario()
    elif nav == "preparar":
        vista_preparar()
    elif nav == "ajustes":
        vista_ajustes()


if __name__ == "__main__":
    main()
