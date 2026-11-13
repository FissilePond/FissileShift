# Datos sintéticos — Mercado Luna

Todos los nombres y textos están en **español**.  
Estos archivos alimentarán el solver en la Fase 2.

## Archivos

| Archivo | Contenido |
|---|---|
| `empleados.csv` | 18 colaboradores, contrato TC/MT, horas máx, costo/hora |
| `areas.csv` | 4 áreas |
| `turnos.csv` | Manana (8h), Tarde (8h), Noche (4h) |
| `dias.csv` | Lunes a domingo |
| `habilidades.csv` | Qué áreas puede cubrir cada empleado |
| `cobertura.csv` | Personas mínimas por día/turno/área |
| `no_disponibilidad.csv` | Excepciones: si no aparece, se asume disponible |
| `parametros.csv` | Pesos de penalización y KPIs baseline/meta |

## Regla de disponibilidad

- Por defecto: el empleado **sí** puede en cualquier `(día, turno)`.
- Si existe fila en `no_disponibilidad.csv` para `(empleado, día, turno)` → **no** puede.

## Notas de diseño

- Sábado es el día más cargado (tensión intencional para el optimizador).
- Turno Noche solo pide gente en Cajas y Piso (Almacén/Limpieza en 0).
- Hay estudiantes (medio tiempo) con bloqueos de mañana o fines de semana.
