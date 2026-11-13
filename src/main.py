"""Punto de entrada: carga datos, resuelve MILP y exporta resultados."""

from __future__ import annotations

import argparse
from pathlib import Path

from .cargar_datos import cargar_datos
from .exportar import exportar_resultados, imprimir_resumen
from .modelo import construir_y_resolver


def main() -> None:
    parser = argparse.ArgumentParser(
        description="FissileShift — asignación óptima de turnos (Mercado Luna)"
    )
    parser.add_argument(
        "--datos",
        type=str,
        default=None,
        help="Carpeta con CSV (por defecto: ./datos)",
    )
    parser.add_argument(
        "--salida",
        type=str,
        default=None,
        help="Carpeta de salida (por defecto: ./salida)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Oculta el log del solver CBC",
    )
    args = parser.parse_args()

    datos = cargar_datos(args.datos)
    resultado = construir_y_resolver(datos, mensaje=not args.quiet)

    if resultado.estado != "Optimal":
        print(f"No se encontró óptimo. Estado: {resultado.estado}")
        return

    carpeta = exportar_resultados(datos, resultado, args.salida)
    imprimir_resumen(resultado, carpeta)


if __name__ == "__main__":
    main()
