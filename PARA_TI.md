# FissileShift — en palabras fáciles

## ¿Qué es este programa?

Es una herramienta para el **supervisor de UNA tienda**.

Le ayuda a armar el **horario de la semana**: quién trabaja qué día, en qué turno y en qué área (cajas, piso, etc.), sin hacerlo a mano en Excel.

La computadora **propone el mejor horario** según reglas (horas máximas, skills, quién puede, cuánta gente se necesita).

---

## ¿Para quién?

Solo el supervisor (encargado).  
IT lo deja instalado en la tienda. El supervisor solo abre el acceso y lo usa.

---

## Flujo (lo único que debes recordar)

Piensa en **3 pasos**:

```
1. PREPARAR   →  2. OPTIMIZAR   →  3. REVISAR
   (datos)         (botón)         (grilla)
```

### 1) Preparar semana
Metes / revisas la información de la tienda:

- **Plantilla:** quiénes trabajan y qué saben hacer  
- **Cobertura:** cuánta gente necesitas (ej. 3 en cajas el sábado tarde)  
- **Disponibilidad:** quién NO puede (permiso, escuela, etc.)

### 2) Optimizar
En **Horario**, pulsas **Optimizar horario**.  
El motor de optimización calcula un plan que:

- cubre lo más posible  
- respeta horas y skills  
- intenta costar menos  
- reparte fines de semana más justo  

### 3) Revisar
Ves la **grilla** (por persona o por área), los números (costo, huecos) y ya tienes el plan de la semana.

---

## Pantallas del menú

| Botón | ¿Para qué? |
|---|---|
| **Inicio** | Resumen + atajos (“¿qué hago?”) |
| **Semana** | Preparar datos (los 3 pasos de arriba) |
| **Horario** | Generar y ver el plan |
| **Ajustes** | Nombre de la tienda (y luego colores, etc.) |

---

## Analogía rápida

- **Semana** = llenar la receta (ingredientes)  
- **Optimizar** = el horno cocina el plan  
- **Horario** = el plato listo para servir  

Si cambias ingredientes (cobertura, gente), hay que **volver a hornear** (optimizar otra vez).

---

## Fases de construcción (esto es lo que estamos haciendo)

| Fase | Qué |
|---|---|
| **1** | Guardar todo en SQLite (base de datos de la tienda) |
| **2** | Que el optimizador lea/escriba esa base |
| **3** | Que la web use la base y se sienta fácil |
| **4** | Acceso directo: doble clic → se abre el programa |
