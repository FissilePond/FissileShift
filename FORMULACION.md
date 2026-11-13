# FissileShift — Formulación matemática (Mercado Luna)

Versión para diapositivas / exposición. Idioma de datos: español.

---

## 1. Problema en una frase

Asignar empleados a turnos y áreas durante una semana para **minimizar costo** (y penalizaciones), cumpliendo **cobertura**, **horas máximas**, **habilidades**, **disponibilidad** y **descanso**.

---

## 2. Conjuntos

| Símbolo | Significado | En el caso |
|---|---|---|
| \(I\) | Empleados | E01…E18 |
| \(D\) | Días | 1…7 (Lunes…Domingo) |
| \(T\) | Turnos | M, T, N |
| \(A\) | Áreas | CAJ, PIS, ALM, LIM |

---

## 3. Parámetros

| Símbolo | Significado |
|---|---|
| \(r_{d,t,a}\) | Personas requeridas el día \(d\), turno \(t\), área \(a\) |
| \(h_t\) | Duración del turno \(t\) (8 u 4 horas) |
| \(H_i\) | Horas máximas semanales de \(i\) (48 TC / 24 MT) |
| \(c_i\) | Costo por hora normal de \(i\) |
| \(S_{i,a}\) | 1 si \(i\) sabe trabajar en área \(a\) |
| \(Disp_{i,d,t}\) | 1 si \(i\) está disponible en \((d,t)\) |
| \(\lambda_1,\lambda_2,\lambda_3\) | Pesos de penalización |

---

## 4. Variables

**Decisión (binaria):**

\[
x_{i,d,t,a} \in \{0,1\}
\]

= 1 si el empleado \(i\) trabaja el día \(d\), turno \(t\), en el área \(a\).

**Auxiliares:**

\[
u_{d,t,a} \ge 0
\quad \text{(personas faltantes en cobertura)}
\]

---

## 5. Función objetivo

\[
\min
\sum_{i,d,t,a} c_i\, h_t\, x_{i,d,t,a}
+ \lambda_1 \sum_{d,t,a} u_{d,t,a}
+ \lambda_2 \cdot (\text{horas extra})
+ \lambda_3 \cdot (\text{inequidad de fines de semana})
\]

**En palabras:** minimizar nómina estimada + castigos por faltantes, overtime e inequidad.

Valores iniciales (\(`datos/parametros.csv`_):

- \(\lambda_1 = 5000\) (debe ser mayor que el costo de cubrir un turno, si no el modelo prefiere dejar huecos)
- \(\lambda_2 = 80\)
- \(\lambda_3 = 30\)

---

## 6. Restricciones (núcleo)

### R1. Cobertura

\[
\sum_{i \in I} x_{i,d,t,a} + u_{d,t,a} \ge r_{d,t,a}
\quad \forall d,t,a
\]

### R2. Horas máximas

\[
\sum_{d,t,a} h_t\, x_{i,d,t,a} \le H_i
\quad \forall i
\]

### R3. Un turno por día

\[
\sum_{t,a} x_{i,d,t,a} \le 1
\quad \forall i,d
\]

### R4. Habilidades

\[
x_{i,d,t,a} \le S_{i,a}
\quad \forall i,d,t,a
\]

### R5. Disponibilidad

\[
x_{i,d,t,a} \le Disp_{i,d,t}
\quad \forall i,d,t,a
\]

### R6. Descanso semanal

\[
\sum_{d,t,a} x_{i,d,t,a} \le 6
\quad \forall i
\]

### R7. Binarias / no negatividad

\[
x_{i,d,t,a} \in \{0,1\}, \quad u_{d,t,a} \ge 0
\]

---

## 7. Cómo se explica en clase

1. Es **Programación Lineal** (objetivo + restricciones).  
2. Las variables son **0/1** → extensión entera (MILP), necesaria porque “trabaja / no trabaja” no puede ser 0.37.  
3. Las **penalizaciones** funcionan como en transporte: se “paga” más por soluciones indeseables (faltantes, inequidad).  
4. El **solver** busca el óptimo dentro de la región factible (misma idea del simplex, en un motor industrial).

---

## 8. KPIs baseline vs meta

| Indicador | Actual | Meta |
|---|---|---|
| Horas extra (% nómina tienda) | 12% | < 5% |
| Horas armando horario | 7 h/sem | ≤ 1 h/sem |
| Incumplimientos en el plan | Frecuentes | 0 |
| Cobertura en picos | Fallas | Cumplida o con déficit mínimo justificado |
| Equidad fines de semana | Desigual | Más balanceada |

---

## 9. Tamaño del modelo (orden de magnitud)

- Variables \(x\): \(18 \times 7 \times 3 \times 4 = 1512\) binarias (muchas quedan fijas en 0 por skills/disponibilidad).
- Con 18 empleados es resoluble en segundos con un solver gratuito.
