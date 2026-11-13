# CAMBIOS_CLAUDE_1.md — Auditoría de diseño y aplicación de identidad

**Sesión:** 2026-11-12  
**Agente:** Claude Sonnet 4.6  
**Skill usada:** impeccable (context + colorize) + frontend-design  
**Base de identidad:** `DESIGN.md` (ya existía, mundo definido: *mesa de operaciones de sucursal retail*)

---

## Parte 1 — Auditoría del estado anterior

### ✅ Lo que estaba bien

| Elemento | Por qué es correcto |
|---|---|
| Token system con CSS custom properties | Cambios globales desde un solo punto |
| Concepto del Camino 1→2→3 | Encaja exactamente con el flujo del producto |
| Sistema `.btn / .btn-primary / .btn-ghost` | Consistente y semánticamente claro |
| Sticky bar de acciones en Preparar | `sticky-actions` siempre visible, correcto ergonómicamente |
| Breakpoints a 860px y 560px | Suficiente para una herramienta de escritorio local |

### ❌ Lo que estaba mal (ordenado de mayor a menor impacto)

#### A · Navbar sin identidad de marca
La navbar era blanca (`var(--card)`). El logo "FissileShift" era solo texto bold negro sobre fondo blanco.  
El DESIGN.md define `Foreground #0F1C2E` como navy oscuro y lo establece como la base del mundo visual.  
La zona más visible de la pantalla (siempre presente, pegada arriba) no tenía ningún color de marca.

#### B · Bug de UX severo: Camino marcaba Paso 3 en Inicio
En `app.py` línea 148:
```python
"etapa": "revisar" if plan else "preparar",
```
Al abrir el programa por la mañana con un plan guardado, el Camino mostraba **"3 Revisar"** en naranja.  
Psicológicamente comunica "ya terminaste" cuando el usuario acaba de llegar.  
El Camino debe reflejar *dónde estás*, no *qué hay en la base de datos*.

#### C · Doble scroll en Preparar Paso 1
La tabla tiene `max-height: min(62vh, 560px)` + `overflow: auto` (scroll interno),  
pero el `<main class="wrap">` también scrollea. El usuario tenía que manejar dos zonas de scroll simultáneas.

#### D · Doble capa de navegación apilada en Preparar
Orden real de elementos antes del contenido en `/semana`:
1. Encabezado de página (h1 + botón ?)
2. Camino global (1 Preparar · 2 Generar · 3 Revisar)
3. Sub-pasos propios (Paso 1 · Paso 2 · Paso 3)
4. Panel con tabla ← recién aquí empieza el trabajo

El Camino global en Preparar siempre dice "Preparar activo" — información redundante.

#### E · Celdas del horario: `Mañana/Cajas` sin jerarquía visual
El slash `/` como separador de turno y área es ambiguo y la barra da sensación de ruta de archivo.  
Turno y área tienen el mismo peso tipográfico cuando debería destacar el área.

#### F · Métricas de Inicio sin jerarquía
Las 4 métricas tienen el mismo peso visual. "Gente: 18" es casi estático,  
"Último costo" es el KPI que cambia semana a semana y merece más prominencia.

#### G · Múltiples entradas a Preparar sin jerarquía
Navbar "Preparar", Camino paso 1, atajo "Ir a Preparar", "Cambiar datos"/"Revisar datos" desde Horario —  
todos con el mismo peso visual, ninguno claramente primario.

#### H · Sin pantalla de bienvenida
El usuario cae directo al panel. Sin intro para el primer uso ni orientación del flujo.

#### I · Tipografía sin carácter propio (Segoe UI para todo)
El DESIGN.md define Rubik (display) + Nunito Sans (body). La implementación usaba solo Segoe UI.  
Cf. craft-floor: "A system display face as the display voice of an own-world page is a failure."

---

## Parte 2 — Sistema de identidad (basado en DESIGN.md)

El mundo visual definido en DESIGN.md:
> *Mesa de operaciones de sucursal retail: superficie clara de trabajo, azul de seguimiento operativo, naranja de acción.*

### Paleta completa

| Token CSS | Valor | Rol |
|---|---|---|
| `--navy` | `#0F1C2E` | Navbar, foreground base |
| `--navy-nav-link` | `rgba(255,255,255,0.65)` | Links inactivos en navbar |
| `--ink` | `#0F1C2E` | Texto principal |
| `--muted` | `#4B6282` | Texto secundario (tintado de navy, no gris neutro) |
| `--line` | `#C9D7EB` | Bordes (tintados de azul, no gris neutro) |
| `--bg` | `#F4F7FC` | Fondo de página (azul muy claro) |
| `--card` | `#FFFFFF` | Fondo de cards |
| `--primary` | `#2563EB` | Azul operativo (antes no existía en CSS) |
| `--primary-dark` | `#1d4ed8` | Hover de azul |
| `--accent` | `#EA580C` | Naranja CTA (sin cambio) |
| `--accent-dark` | `#c2410c` | Hover naranja (sin cambio) |
| `--ok` | `#15803D` | Verde éxito |
| `--danger` | `#DC2626` | Rojo destructivo |

### Tipografía

| Rol | Fuente | Fallback |
|---|---|---|
| Display / headings | Rubik | Segoe UI, sans-serif |
| Body | Nunito Sans | Segoe UI, Candara, sans-serif |

Fuente: Google Fonts CDN (carga desde internet; si la conexión falla, los fallbacks del sistema toman el relevo).

---

## Parte 3 — Cambios aplicados en esta sesión

### 3.1 `web/templates/base.html`
- Agregado: Google Fonts preconnect + import (Rubik 400/500/600/700 + Nunito Sans 400/500/600/700)
- Bump de versión CSS: `?v=4` → `?v=5`

### 3.2 `web/static/css/app.css`
- Actualización de todos los tokens `:root` al sistema de DESIGN.md
- Navbar: fondo `#0F1C2E` (navy), sin border-bottom, logo en blanco, links en blanco semitransparente
- Active nav pill: naranja sobre navy (coherente con el acento de acción)
- Hover nav: `rgba(255,255,255,0.10)` — sutil, no disturba
- Tipografía: `--font-display: "Rubik"` / `--font-body: "Nunito Sans"`
- Celdas del horario: clase `.cell-turno` (pequeño, muted) + `.cell-area` (bold, visible)
- Scrollbar de tabla: coloreada con navy (señal sutil de que es la herramienta, no un portal genérico)

### 3.3 `web/app.py`
- **Fix Bug B**: `"etapa"` en la ruta `/` cambiado de `"revisar" if plan else "preparar"` a `"none"`
  → El Camino en Inicio ya no marca ningún paso activo (el usuario no está en ningún paso del flujo, está en casa)
- **Fix celda horario**: `_grilla()` ahora genera HTML inline para celdas de asignación:
  `<span class="cell-turno">…</span><span class="cell-area">…</span>`

### 3.4 `web/templates/horario.html`
- Celdas de la grilla: `{{ row.celdas.get(d, '—') | safe }}` para renderizar el HTML de las celdas

---

## Parte 4 — Pendientes de la sesión Claude (estado)

| # | Qué | Estado |
|---|---|---|
| P1 | Pantalla de bienvenida / primer arranque | ✅ Hecho (Composer: `/bienvenida` + cookie) |
| P2 | Colapsar/ocultar el Camino global dentro de Preparar | ✅ Hecho (solo `prep-steps` locales) |
| P3 | Arreglar doble scroll Preparar P1 | ✅ Hecho (sin max-height interno) |
| P4 | Dar más peso visual a "Último costo" en Inicio | ✅ Hecho (`.metric-featured`) |
| P5 | Unificar y jerarquizar los accesos a Preparar | ✅ Parcial (CTA primaria según haya plan) |
| P6 | `init` de PRODUCT.md (schema legacy) | 🟡 Baja / pendiente |

### Extra Composer (misma pasada UX)

- Camino global rediseñado (rail 1–2–3 con hints, estados on/done)
- Fix imprimir: grilla en texto plano (`html=False`)
- `.bat` abre `/bienvenida`

---

## Notas del proceso

- El DESIGN.md ya existía con el mundo visual correcto pero **no se había implementado en CSS**.
- Los tokens del DESIGN.md y los del CSS viejo eran inconsistentes (Segoe UI vs Rubik, blanco vs navy, etc.).
- La identidad no se inventó: se leyó del DESIGN.md y se trasladó fielmente al código.
- El "azul de seguimiento operativo" (`#2563EB`) quedó registrado en tokens pero no se usa aún como botón primario — los botones primarios siguen siendo naranja (CTA). El azul está disponible para estados, badges de estado, y elementos informativos.
