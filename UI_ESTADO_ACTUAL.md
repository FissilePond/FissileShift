# FissileShift — Estado actual de la interfaz (contexto MVP)

Documento de **cómo está AHORA** (ni más ni menos), más fallas levantadas por el usuario.  
Sirve de contexto para seguir mejorando el MVP. No es un rediseño propuesto.

**Fecha de captura:** 2026-11-12  
**Stack UI:** FastAPI + Jinja2 + CSS (`web/static/css/app.css`)  
**Arranque:** `iniciar_fissileshift.bat` → http://127.0.0.1:8000

---

## 1. Qué hay al abrir (flujo real)

1. No existe pantalla de **bienvenida / intro**.  
2. El entrypoint es **`/` = Inicio** (panel de trabajo).  
3. Barra superior fija en todas las pantallas:

| Ítem nav | Ruta |
|---|---|
| FissileShift (logo) | `/` |
| Inicio | `/` |
| Preparar | `/semana?paso=1` |
| Horario | `/horario` |
| Ajustes | `/ajustes` |

4. Debajo del título de página aparece la barra **Camino** (macro `camino` en `macros.html`):

| # | Etiqueta | Link |
|---|---|---|
| 1 | Preparar | `/semana?paso=1` |
| 2 | Generar | `/horario` |
| 3 | Revisar | `/horario` |

**Lógica de “paso activo” del Camino:**

- En **Inicio**: si ya hay plan → marca **3 Revisar**; si no → marca **1 Preparar**.  
- En **Horario**: si hay plan → **3 Revisar**; si no → **2 Generar**.  
- En **Preparar (semana)**: siempre marca **1 Preparar**.

---

## 2. Pantallas (como están)

### 2.1 Inicio (`/`)

- Título = nombre de sucursal (ej. Mercado Luna) + `?` de ayuda.  
- Barra Camino 1–2–3.  
- Si **no** hay plan: banner naranja “Empezar a preparar”.  
- Si **sí** hay plan: nota gris de estado (costo) **sin** botón duplicado “Ver horario”.  
- 4 métricas: Gente, Quién no puede, Áreas, Último costo.  
- Atajos: “Ir a Preparar” + “Ir a Horario”.

### 2.2 Preparar (`/semana?paso=1|2|3`)

Sub-pasos propios (además del Camino global):

1. **Quién trabaja** — tabla unificada empleados + checks de áreas (scroll interno).  
2. **Qué se necesita** — tabs por día + matriz área × turno.  
3. **Quién no puede** — permisos por persona, filtros, “Ver todos”.

### 2.3 Horario (`/horario`)

- Camino + botón Generar / Volver a generar.  
- Excel, Imprimir, Cambiar datos.  
- Si hay plan: métricas + switch Por persona / Por área + **grilla**.  
- Celdas de la grilla (vista persona): texto tipo **`Manana/Cajas`** (turno/área pegados).  
- Sección “Huecos sin cubrir” si hay déficit.

### 2.4 Ajustes (`/ajustes`)

- Nombre de sucursal + tabla de parámetros del solver (solo lectura visual de params).

---

## 3. Look & feel actual

- Fondo gris claro, cards blancas, acento **naranja** (`#EA580C`).  
- Casi **no hay azul marino** de marca (aunque está en diseño/DB como idea).  
- Tipografía de sistema (Segoe), sin mucha atmósfera visual.  
- Sensación: **funcional y simple**, poca identidad / pocos tonos.

---

## 4. Fallas levantadas por el usuario (tal cual)

### A. Falta intro / bienvenida
Al abrir debería existir una interfaz de **bienvenida** y **después** entrar al panel de trabajo. Hoy caes directo al panel (Inicio).

### B. Muy plano de color
Está simple (no necesariamente malo), pero **casi sin tonos**; falta presencia de marca / color (marino + naranja, etc.).

### C. Barra “1 Preparar · 2 Generar · 3 Revisar” — problemas

1. **Al entrar marcas el paso 3**  
   Si ya hay un plan guardado, Inicio pone el Camino en **Revisar (3)**. Eso es **confuso y erróneo** para alguien que acaba de abrir el programa: parece que ya estás en el final del flujo.

2. **Varias formas de entrar a Preparar, mal ubicadas**  
   No es malo tener más de un acceso, pero hoy aparecen en sitios que **no se sienten ordenados** (nav “Preparar”, Camino paso 1, atajo “Ir a Preparar”, links “Cambiar datos / Revisar datos” desde Horario, etc.).

3. **Los 3 pasos se sienten “al azar” + scroll horrible en Preparar paso 1**  
   - La barra Camino + los sub-pasos de Semana + título ocupan arriba.  
   - En paso 1 la tabla tiene **scroll interno** (`table-scroll`) **y** la página también scrollea.  
   - Resultado: experiencia **muy incómoda** para ver la lista.

4. **En el paso 3 del Camino (Revisar / Horario), celdas `Mañana/Cajas`**  
   El formato turno/área en la grilla **se ve feo** y poco intuitivo; debería ordenarse de otra manera (no necesariamente “confunde”, pero **no se entiende bien de un vistazo**).

### D. Nota de contexto del autor (no es bug de UI)
El usuario no está emocionalmente atado a este proyecto como a **FissileBox**; por eso le cuesta más el flujo creativo/decisiones ( similarly FissilePos). Útil para quien retome: priorizar claridad MVP, no pulido infinito.

---

## 5. Cómo se enciende (recordatorio)

```text
Doble clic: acceso directo FissileShift
o
iniciar_fissileshift.bat
→ http://127.0.0.1:8000
```

Manual:

```powershell
cd c:\PROYECTOS\Python\FissileShift
py -3 -m uvicorn web.app:app --host 127.0.0.1 --port 8000
```

---

## 6. Archivos UI relevantes

| Archivo | Rol |
|---|---|
| `web/templates/base.html` | Nav global |
| `web/templates/macros.html` | `camino`, `page_head`, banners |
| `web/templates/inicio.html` | Home / panel |
| `web/templates/semana.html` | Preparar pasos 1–3 |
| `web/templates/horario.html` | Generar + revisar grilla |
| `web/templates/ajustes.html` | Ajustes |
| `web/static/css/app.css` | Estilos |
| `web/app.py` | Rutas + `etapa` del Camino |

---

## 7. Pedidos explícitos pendientes (para cuando regrese)

1. Intro / bienvenida antes del panel.  
2. Más color / tonos (marca).  
3. Corregir que al abrir no quede en “paso 3”.  
4. Reordenar / limpiar entradas a Preparar.  
5. Arreglar layout/scroll del Preparar paso 1.  
6. Reordenar visual de celdas del horario (dejar de verse como `Mañana/Cajas` crudo).  

*(Lista del usuario aún puede ampliarse; este doc fija el estado + estas fallas.)*
