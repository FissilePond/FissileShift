# Método usado — FissileShift (para exposición)

## En una frase

Usamos **Programación Lineal Entera (MILP)** con variables **binarias \(0/1\)**, resuelta en Python con **PuLP + CBC**.

---

## Cómo decirlo en clase (30 segundos)

> El problema es de **asignación**: quién trabaja qué día, turno y área.  
> Lo modelamos como **programación lineal**: una función objetivo (minimizar costo) y restricciones (cobertura, horas, skills, disponibilidad).  
> Como la decisión es “sí trabaja / no trabaja”, las variables son **binarias \(0\) o \(1\)**. Por eso es **programación lineal entera**, una extensión de la LP que vimos en clase.  
> El **solver** busca la mejor solución factible (la misma idea del simplex, en un motor industrial).

---

## Qué NO es

| No digan | Por qué |
|---|---|
| Método de la **gran M** | No usamos una constante \(M\) para apagar/prender restricciones |
| “Si \(x=0\) se suma la penalización” | \(x=0\) solo significa “no asignado”. La penalización de faltantes va en la variable \(u\) |
| Solo transporte / Vogel / esquina noroeste | Esos son métodos clásicos de transporte; nuestro caso tiene más reglas (área, skills, bloqueos) |

---

## Relación con lo visto en clase

1. **LP** → objetivo + restricciones (igual que en clase).  
2. **Variables enteras \(0/1\)** → porque no tiene sentido asignar “0.37 de persona”.  
3. **Penalizaciones** → idea cercana a costos altos en transporte: se “paga” más por soluciones indeseables (faltantes, inequidad).  
4. **Solver** → encuentra el óptimo dentro de la región factible.

---

## Piezas del modelo (versión simple)

### Variable principal

\[
x_{i,d,t,a} =
\begin{cases}
1 & \text{si el empleado } i \text{ trabaja el día } d,\text{ turno } t,\text{ área } a \\
0 & \text{si no}
\end{cases}
\]

### Qué se minimiza

1. **Costo de nómina** (horas × costo/hora de quien sí quedó asignado, \(x=1\)).  
2. **Penalización por faltantes** \(P \cdot u\) (si no hay gente suficiente).  
3. **Penalización por inequidad** de fines de semana \(\lambda (z^{\max}-z^{\min})\).

### Restricciones (decir en lista, sin ecuación si no piden)

1. Cobertura por día / turno / área  
2. Horas máximas (48 TC / 24 MT)  
3. Un turno por día  
4. Solo áreas que sabe hacer  
5. Respetar bloqueos (permisos, etc.)  
6. A lo más 6 días trabajados  

---

## Si preguntan: “¿Por qué no transporte?”

> El transporte clásico manda oferta a demanda con un solo tipo de enlace.  
> Aquí además hay **área**, **skills**, **bloqueos** y **límites de horas**.  
> Por eso usamos LP entera, que generaliza esa idea de costos y asignación.

---

## Si preguntan: “¿Quién resuelve el modelo?”

> Lo formulamos nosotros; lo resuelve el solver **CBC** vía **PuLP** en Python.  
> Nosotros definimos variables, objetivo y restricciones; el software calcula el óptimo.

---

## Frase de cierre (demo)

> FissileShift toma los datos de la tienda, arma este modelo MILP y en segundos propone el horario de menor costo que cumple las reglas.
