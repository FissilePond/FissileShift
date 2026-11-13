# Problemática real: Asignación óptima de turnos en una tienda de autoservicio

## Contexto de la empresa

*Mercado Luna* es una tienda de autoservicio de barrio en el área metropolitana de Monterrey. Opera 7 días a la semana, de 7:00 a 23:00 hrs, y emplea alrededor de **18 colaboradores** en cuatro áreas: **cajas, piso de venta, almacén y limpieza**.

El sistema se plantea para **una sucursal por instalación** (1 computadora = 1 tienda = 1 horario), pensado para el **encargado** de la tienda. El caso piloto es Mercado Luna; la misma lógica puede replicarse después en otras sucursales.

## El problema

Hoy, el encargado arma los horarios semanales *a mano en Excel*, basándose en la experiencia y en lo que se hizo la semana anterior. Esto genera varios problemas:

- *Sobrecobertura y subcobertura:* los sábados por la tarde y los días de quincena faltan personas en caja; en horas flojas (por ejemplo, martes por la mañana) sobra personal.
- *Horas extra y costo de nómina:* para tapar huecos se recurre a overtime o a asignaciones improvisadas, encareciendo la operación de la semana.
- *Riesgo laboral y malas jornadas:* se pueden asignar demasiadas horas, pocos descansos o turnos incómodos de forma desordenada, sin un control claro de límites (48 h tiempo completo / 24 h medio tiempo).
- *Inequidad y quejas:* algunos colaboradores cargan siempre con fines de semana o turnos difíciles, mientras otros no; eso genera malestar y desgaste.
- *Tiempo administrativo:* el encargado invierte varias horas semanales solo armando, corrigiendo y rehaciendo el horario.

## Datos disponibles

- Cobertura requerida por **día, turno y área** (cuánta gente hace falta).
- Plantilla de empleados con **jornada** (T. Completo / Medio T.), horas máximas y costo por hora.
- **Habilidades** de cada persona (en qué áreas puede trabajar).
- **Disponibilidad / bloqueos** (permisos, escuela, etc.): quién no puede en un día y turno.
- Catálogo de turnos: Mañana (7:00–15:00, 8 h), Tarde (15:00–23:00, 8 h), Noche/refuerzo (19:00–23:00, 4 h).
- Parámetros de penalización del modelo (faltantes de cobertura, inequidad de fines de semana, etc.).

## Variables de decisión

Para cada empleado \(i\), día \(d\), turno \(t\) y área \(a\):

\[
x_{i,d,t,a} = 1
\]

si el empleado \(i\) trabaja el día \(d\), en el turno \(t\), en el área \(a\); \(0\) en caso contrario.

*(A diferencia de un modelo solo “empleado–día–turno”, aquí también se decide el **área**, porque la cobertura se pide por puesto.)*

## Función objetivo

Minimizar el **costo estimado de nómina** de la semana, más penalizaciones por:

- personas faltantes en cobertura,
- (si aplica) horas / desvíos costosos,
- inequidad en la asignación de fines de semana.

En palabras: *cubrir lo más posible, respetando reglas, al menor costo factible y con un reparto más justo.*

## Restricciones

1. *Cobertura:* en cada día, turno y área debe haber al menos el número de personas requerido (si falta gente, el modelo lo registra como déficit \(u\) y lo penaliza fuerte).
2. *Horas máximas:* nadie excede su jornada semanal (48 h T. Completo, 24 h Medio T.).
3. *Un turno por día:* un colaborador no puede quedar en dos turnos el mismo día.
4. *Habilidades:* solo se asigna a un área a quien esté capacitado para ella.
5. *Disponibilidad:* se respetan bloqueos (permisos, escuela, etc.).
6. *Descanso semanal:* como máximo 6 días trabajados por persona en la semana.
7. *Equidad de fines de semana:* no es una restricción dura; se busca en el **objetivo** con una penalización por reparto desigual.
8. *Binaria / auxiliares:* \(x_{i,d,t,a} \in \{0,1\}\), \(u_{d,t,a} \ge 0\).

## Pregunta de investigación

¿Cómo debe asignarse el personal a los turnos y áreas de **Mercado Luna** para *cubrir la demanda esperada al menor costo posible, cumpliendo límites laborales básicos y mejorando la equidad* entre los colaboradores?

## Resultados esperados

| Indicador | Situación actual | Meta con optimización |
|---|---|---|
| Elaboración del horario | A mano en Excel, por ensayo y error | Generado por el sistema en minutos |
| Tiempo del encargado | Varias horas / semana armando y corrigiendo | Revisar, ajustar datos y regenerar |
| Cobertura en horas pico | Huecos frecuentes (cajas / piso) | Menos faltantes; huecos visibles y localizados |
| Control de horas | Difícil de vigilar en Excel | Respeta topes TC / MT del modelo |
| Equidad de fines de semana | Reparto informal / injusto | Penalizada y mejor balanceada |
| Uso del resultado | Archivo suelto | Grilla + Excel / impresión para la tienda |

## Qué cambió respecto a la problemática “grande” de cadena

| Original (plantilla) | Versión FissileShift / Mercado Luna |
|---|---|
| Cadena de 12 tiendas, ~45 personas, 6 áreas | **1 tienda**, ~18 personas, **4 áreas** |
| Enfoque de cadena / gerentes múltiples | **Un encargado**, un horario por PC |
| Solo “modelo de optimización” | **Producto:** Preparar → Generar → Revisar / exportar |
| Variable \(x(i,d,t)\) | Variable \(x(i,d,t,a)\) (incluye **área**) |
| Demanda por ventas/tickets | Cobertura operativa por día–turno–área (caso piloto) |
