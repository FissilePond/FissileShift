# FissileShift — Plan de definición (v1)

Documento de definición del proyecto. **Aún no incluye implementación.**

---

## 1. Identidad del producto

| Pieza | Definición |
|---|---|
| Nombre del sistema | **FissileShift** |
| Prefijo de marca | Fissile (línea de productos/programas) |
| Caso piloto | **Mercado Luna** — tienda de autoservicio de barrio (Monterrey) |
| Tipo de sistema | Apoyo a la decisión para asignación óptima de turnos |
| Despliegue inicial | **1 negocio / 1 sucursal por computadora** |
| Público de la entrega | Exposición de Optimización + base para producto comercial futuro |

**Pitch corto:**  
FissileShift propone el horario semanal de una sucursal al menor costo factible, cumpliendo cobertura, disponibilidad y reglas laborales básicas.

---

## 2. Problemática elegida

**Asignación óptima de turnos de personal.**  
Distribución de empleados en turnos considerando disponibilidad, horas máximas y cobertura.

### 2.1 Contexto — Mercado Luna

Mercado Luna es una tienda de autoservicio de barrio en el área metropolitana de Monterrey. Opera 7 días a la semana, de 7:00 a 23:00 hrs. Emplea alrededor de **18 colaboradores** en cuatro áreas: cajas, piso de venta, almacén y limpieza.

Hoy, el encargado arma los horarios semanales **a mano en Excel**, basándose en la experiencia y en lo que se hizo la semana anterior.

### 2.2 Problemas actuales

- **Sobrecobertura y subcobertura:** en horas pico (sábados tarde, días de quincena) faltan personas en caja; en horas flojas sobra personal.
- **Horas extra excesivas:** se tapan huecos con overtime, encareciendo la nómina.
- **Riesgo laboral:** jornadas que pueden pasar el límite, pocos descansos, inequidad en fines de semana.
- **Quejas e inequidad:** algunos colaboradores cargan siempre con fines de semana o turnos incómodos.
- **Tiempo administrativo:** varias horas semanales solo armando y corrigiendo el horario.

### 2.3 Pregunta de investigación

¿Cómo debe asignarse el personal a los turnos de **Mercado Luna** para cubrir la demanda esperada al **menor costo posible**, cumpliendo límites laborales básicos y mejorando la **equidad** entre colaboradores?

---

## 3. Alcance del sistema

### 3.1 Qué sí incluye (MVP académico / exposición)

- 1 sucursal, 1 semana de planeación.
- Empleados, áreas, turnos, cobertura requerida, disponibilidad, costos.
- Modelo de optimización (MILP) que propone un horario factible.
- Indicadores (KPIs) de costo, cobertura, horas extra y equidad.
- Entrada de datos por archivos (CSV/Excel) o formularios simples.
- Salida: horario semanal + resumen de KPIs.

### 3.2 Qué no incluye (por ahora)

- Multi-sucursal en una sola corrida.
- App móvil.
- Nómina contable real / timbrado / IMSS.
- Integración con sistemas legacy de RH.
- Preferencias muy finas de cada empleado (fase posterior).

### 3.3 Regla de producto

> Una computadora = una sucursal = un horario.

Escala futura (comercial): varias instalaciones de FissileShift, una por sucursal, o una versión centralizada después.

### 3.4 Visión de producto completo (al final, no al inicio)

1. Definición + datos sintéticos.
2. Modelo matemático escrito.
3. Programa solver (script) que lea datos y genere horario.
4. Interfaz (web o escritorio) para cargar datos y ver resultado.
5. Después: multi-sucursal, usuarios, reportes, etc.

---

## 4. Escala del caso piloto

| Elemento | Valor |
|---|---|
| Empleados | ~18 |
| Áreas | 4 (Cajas, Piso de venta, Almacén, Limpieza) |
| Turnos por día | 3 |
| Días | 7 (lunes a domingo) |
| Horizonte | 1 semana |
| Contratos | Tiempo completo (≤ 48 h/sem) y medio tiempo (≤ 24 h/sem) |

### 4.1 Turnos

| Código | Nombre | Horario | Duración |
|---|---|---|---|
| M | Mañana | 7:00–15:00 | 8 h |
| T | Tarde | 15:00–23:00 | 8 h |
| N | Noche (refuerzo) | 19:00–23:00 | 4 h |

El turno Noche es un refuerzo corto en horas pico (útil para demo y costos distintos).

### 4.2 Áreas

1. Cajas  
2. Piso de venta  
3. Almacén  
4. Limpieza  

---

## 5. Enfoque matemático

### 5.1 Decisión de modelado

- **Enfoque elegido:** Programación Lineal Entera (MILP) con variables binarias \(0/1\).
- Se presenta como **extensión de Programación Lineal** vista en clase:
  - misma lógica de función objetivo + restricciones;
  - costos y penalizaciones (idea cercana a métodos de transporte);
  - el solver actúa como motor de solución (análogo industrial al simplex para modelos grandes / enteros).

### 5.2 Temas de la materia a los que se conecta

Vistos / cercanos:

- Programación lineal (objetivo, restricciones, variables).
- Método gráfico (solo como intuición 2 variables; el caso real es de muchas variables).
- Método simplex (idea de buscar óptimo en región factible).
- Problemas de transporte / asignación (costos, oferta-demanda, penalizaciones).

Extensión explícita para el proyecto:

- Variables binarias / enteras para decisiones sí/no de asignación de turnos.

---

## 6. Modelo matemático

### 6.1 Conjuntos

- \(I\): empleados  
- \(D\): días \(\{1,\ldots,7\}\)  
- \(T\): turnos \(\{M, T, N\}\)  
- \(A\): áreas \(\{\text{Cajas}, \text{Piso}, \text{Almacén}, \text{Limpieza}\}\)

### 6.2 Parámetros (datos de entrada)

- \(r_{d,t,a}\): cobertura mínima requerida el día \(d\), turno \(t\), área \(a\)
- \(h_t\): duración en horas del turno \(t\)
- \(H_i\): horas máximas semanales del empleado \(i\) (48 o 24)
- \(c_{i,t}\): costo de asignar a \(i\) en turno \(t\) (puede incluir recargos)
- \(S_{i,a} \in \{0,1\}\): 1 si \(i\) está capacitado para el área \(a\)
- \(Disp_{i,d,t} \in \{0,1\}\): 1 si \(i\) está disponible el día \(d\) en turno \(t\)
- \(\lambda_1, \lambda_2, \lambda_3\): pesos de penalización (cobertura, overtime, inequidad)

### 6.3 Variable de decisión

\[
x_{i,d,t,a} \in \{0,1\}
\]

\(x_{i,d,t,a} = 1\) si el empleado \(i\) trabaja el día \(d\), en el turno \(t\), en el área \(a\); \(0\) en caso contrario.

> Variante simplificada (si se necesita reducir tamaño): \(x_{i,d,t}\) y el área se asigna por habilidad primaria del empleado.

### 6.4 Variables auxiliares (recomendadas)

- \(u_{d,t,a} \ge 0\): déficit de cobertura (personas faltantes) en \((d,t,a)\)
- \(o_i \ge 0\): horas extra del empleado \(i\) (si se modelan aparte del costo base)
- medidas simples de inequidad (por ejemplo, desviación de fines de semana trabajados respecto a un promedio)

### 6.5 Función objetivo

Minimizar el costo total de asignación + penalizaciones:

\[
\min
\sum_{i \in I} \sum_{d \in D} \sum_{t \in T} \sum_{a \in A} c_{i,t}\, x_{i,d,t,a}
+ \lambda_1 \sum_{d,t,a} u_{d,t,a}
+ \lambda_2 \sum_{i} o_i
+ \lambda_3 \cdot (\text{medida de inequidad})
\]

**Interpretación:**  
entre todos los horarios factibles, elegir el de menor costo, castigando faltantes de personal, overtime e inequidad.

---

## 7. Restricciones

### 7.1 Núcleo (MVP — deben ir)

1. **Cobertura mínima**  
   En cada día, turno y área, el número de asignados + déficit debe alcanzar lo requerido:

   \[
   \sum_{i \in I} x_{i,d,t,a} + u_{d,t,a} \ge r_{d,t,a}
   \quad \forall d,t,a
   \]

2. **Horas máximas**  
   Ningún empleado excede su jornada semanal contratada:

   \[
   \sum_{d,t,a} h_t\, x_{i,d,t,a} \le H_i
   \quad \forall i
   \]

   (Si se modelan horas extra explícitas, esta restricción se adapta para permitir \(o_i\) con costo/penalización.)

3. **Un turno por persona por día**  
   \[
   \sum_{t \in T} \sum_{a \in A} x_{i,d,t,a} \le 1
   \quad \forall i,d
   \]

4. **Habilidades**  
   \[
   x_{i,d,t,a} \le S_{i,a}
   \quad \forall i,d,t,a
   \]

5. **Disponibilidad**  
   \[
   x_{i,d,t,a} \le Disp_{i,d,t}
   \quad \forall i,d,t,a
   \]

6. **Descanso semanal (versión simple)**  
   Al menos un día libre:

   \[
   \sum_{d \in D} \sum_{t \in T} \sum_{a \in A} x_{i,d,t,a} \le 6
   \quad \forall i
   \]

7. **Naturaleza de las variables**  
   \[
   x_{i,d,t,a} \in \{0,1\}, \quad u_{d,t,a} \ge 0
   \]

### 7.2 Opcionales (fase 2, si hay tiempo)

- No asignar Noche seguido de Mañana del día siguiente (descanso entre jornadas).
- Balancear fines de semana trabajados entre empleados.
- Tope de turnos noche por persona.
- Preferencias suaves (penalización, no restricción dura).

### 7.3 Lectura práctica de las restricciones

| Restricción | Qué controla del horario |
|---|---|
| Cobertura | Cuánta gente hay en cada franja/área |
| Horas máximas | Tope semanal por empleado |
| Un turno/día | Evita doblar jornada el mismo día |
| Habilidades | Solo gente capacitada en cada área |
| Disponibilidad | Respeta permisos / no disponibilidad |
| Descanso | Evita trabajar los 7 días |
| Binarias | Decisión sí/no de asignación |

El solver **elige** quién trabaja dónde, pero **solo** entre planes que cumplan estas reglas.

---

## 8. Datos a inventar (sintéticos, coherentes)

Como el equipo no entregó insumos completos, el proyecto genera datos ficticios realistas para Mercado Luna.

### 8.1 Catálogos

- Lista de empleados (id, nombre, contrato TC/MT, costo/hora).
- Skills por empleado (áreas en las que puede trabajar).
- Disponibilidad semanal (y algunos permisos/vacaciones de ejemplo).
- Cobertura requerida \(r_{d,t,a}\) (más alta en sábados y horarios pico).
- Costos de hora normal y, si aplica, recargo de hora extra.
- Pesos \(\lambda_1, \lambda_2, \lambda_3\) iniciales (explicables en exposición).

### 8.2 Baseline “antes de optimizar”

Inventar una situación actual coherente para contrastar:

- % de horas extra sobre nómina de la tienda.
- Horas semanales del encargado armando horarios.
- Incumplimientos / quejas de inequidad.
- Fallas de cobertura en picos.

---

## 9. KPIs de exposición

| Indicador | Situación actual (estimada) | Meta con FissileShift |
|---|---|---|
| Horas extra | ~12% de la nómina de la tienda | < 5% |
| Tiempo elaborando horarios | 6–8 h/semana | < 1 h/semana |
| Incumplimientos de jornada/descanso en el plan | Frecuentes | 0 en el plan propuesto |
| Cobertura en horas pico | Fallas repetidas | Cobertura mínima cumplida |
| Equidad en fines de semana | Muy desigual | Distribución más balanceada |

---

## 10. Entregables esperados (cuando se implemente)

Orden sugerido; **esta fase solo documenta el plan**:

1. **Documento de problemática** (este plan + versión corta para diapositivas).
2. **Dataset sintético** (empleados, coberturas, disponibilidades).
3. **Formulación matemática limpia** para presentación.
4. **Solver** (Python + PuLP u OR-Tools) que lea datos y produzca horario.
5. **Visualización de resultados** (tabla de horario + KPIs).
6. **Interfaz** (web o escritorio) — al final, si el tiempo alcanza.
7. **Guion de exposición** (problema → modelo → demo → KPIs → conclusión).

---

## 11. Roadmap de trabajo

### Fase 0 — Definición

- [x] Elegir problemática
- [x] Elegir dominio (retail)
- [x] Elegir escala (media)
- [x] Elegir enfoque matemático (MILP binario)
- [x] Nombrar caso piloto (Mercado Luna)
- [x] Documentar plan completo

### Fase 1 — Datos y modelo escrito (ACTUAL / hecha)

- [x] Congelar tablas de empleados (18) → `datos/empleados.csv`
- [x] Congelar coberturas por día/turno/área → `datos/cobertura.csv`
- [x] Disponibilidad (excepciones) → `datos/no_disponibilidad.csv`
- [x] Escribir formulación final para slides → `FORMULACION.md`
- [x] Definir baseline y metas KPI → `datos/parametros.csv`
- [x] Documentar stack (PuLP) → `STACK.md`
- [x] Turno Noche: se mantiene (3 turnos)

### Fase 2 — Solver (programa) (HECHA)

- [x] Estructura del proyecto Python (`src/`)
- [x] Lectura de datos (`src/cargar_datos.py`)
- [x] Modelo MILP con PuLP 2.x + CBC (`src/modelo.py`)
- [x] Exportar horario + KPIs (`src/exportar.py`, carpeta `salida/`)
- [x] Corrida de verificación: estado Optimal
- [ ] Casos de prueba adicionales (opcional)

### Fase 2 notas técnicas

- Comando: `py -3 -m src.main` (en Windows el launcher `py` es más fiable que `python`)
- `lambda_cobertura` debe ser **mayor** que el costo de un turno; si no, el óptimo deja huecos a propósito
- Déficit residual pequeño es normal (picos + skills + topes de horas)

### Fase 3 — Presentación / UI / Producto

- [x] FastAPI + HTML/CSS (`web/`)
- [x] Navbar + `?` circular de ayuda
- [x] SQLite por sucursal (`src/db.py`) + migración CSV
- [x] Planes activos en DB
- [x] Arranque fácil (`iniciar_fissileshift.bat` + `crear_acceso_directo.ps1`)
- [x] Guía fácil (`PARA_TI.md`)
- [ ] Guion de exposición
- [ ] Identidad de marca / logo SVG
- [ ] Colores configurables en Ajustes

### Fase 4 — Evolución comercial (después de la materia)

- [ ] Empaquetado instalable por sucursal
- [ ] Usuarios y roles
- [ ] Multi-sucursal / panel central
- [ ] Preferencias avanzadas y reglas laborales más finas

---

## 12. Decisiones cerradas

| # | Tema | Decisión |
|---|---|---|
| 1 | Dominio | A) Retail / tienda |
| 2 | Escala | B) Media (~18 empleados, 3 turnos, 4 áreas) |
| 3 | Modelo | B) PL/MILP con variables 0/1 |
| 4 | Nombre del negocio | Mercado Luna (sin prefijo Fissile) |
| 5 | Alcance operativo | 1 sucursal por computadora |
| 6 | Momento de implementación | Fase 1 hecha; Fase 2 cuando se autorice |
| 7 | Turno Noche | Se mantiene (si en solver complica de más, se puede apagar) |
| 8 | Stack | Python + PuLP + CBC (+ pandas); UI Streamlit al final |
| 9 | Idioma de datos | Español |

---

## 13. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Equipo incompleto / datos faltantes | Generar dataset sintético propio y documentado |
| Modelo demasiado grande / lento | Empezar con \(x_{i,d,t}\) simplificado; 18 empleados es manejable |
| Querer hacer app web demasiado pronto | Primero solver + resultados; UI al final |
| Desalineación con temas de clase | Narrativa explícita: PL + costos/penalizaciones + extensión binaria |
| Sobreprometer ley laboral completa | Usar reglas simples (máx. horas, 1 día libre, skills, disponibilidad) |

---

## 14. Resumen ejecutivo

**FissileShift** optimizará la asignación semanal de turnos de **Mercado Luna** (1 tienda) mediante un modelo **MILP** con variables binarias. Minimizará costo (y penalizaciones) sujeto a cobertura, horas máximas, un turno por día, habilidades, disponibilidad y descanso semanal. El entregable académico es un sistema demostrable; la visión posterior es un producto vendible a empresas, instalable por sucursal.

---

*Versión: v3.1 — SQLite + arranque por acceso directo + guía PARA_TI.md.*
