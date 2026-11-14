# FissileShift

**Horarios de personal que se sienten producto, no tarea.**

Software para el encargado de **una sucursal**: carga la plantilla, define cobertura y permisos, y genera un plan semanal óptimo en segundos.

Caso piloto: **Mercado Luna** (autoservicio · Monterrey).

---

## Qué resuelve

Armar el horario a mano en Excel suele terminar en huecos, overtime e inequidad de fines de semana.

FissileShift propone un plan que:

- **Cubre** la demanda por día, turno y área
- **Respeta** skills, permisos y límites de jornada
- **Equilibra** fines de semana
- **Baja el costo** de nómina entre los planes factibles

Si alguien falta: marcas el permiso, vuelves a optimizar, y el modelo reacomoda (o deja el hueco visible si no hay reemplazo).

---

## Cómo se usa

```
Inicio → Personal → Horario → Optimizar
```

1. **Personal** — gente, skills, cobertura y permisos  
2. **Horario** — optimizar, comparar, importar / exportar  
3. **Inicio** — resumen operativo de la semana  

Modos:

| Modo | Capacidad | Costo |
|------|-----------|--------|
| **Normal** | Horas máx. (48 / 24) | $/hora × horas del turno |
| **Simple** | Turnos máx. por semana | Costo fijo por turno |

---

## Método

**Programación lineal entera con variables binarias** \(x_{i,d,t,a} \in \{0,1\}\):

> ¿Esta persona trabaja este día, en este turno, en esta área?

Restricciones (cobertura, capacidad, un turno por día, skills, disponibilidad, descanso) + equidad de finde en el objetivo.

Se resuelve en **dos fases** con **PuLP + CBC**:

1. Maximizar cobertura (mínimo de huecos)  
2. Entre esos planes, minimizar costo + inequidad  

Más detalle académico: [`FORMULACION.md`](FORMULACION.md) · [`METODO.md`](METODO.md)

---

## Arranque

### Windows (rápido)

Doble clic en `iniciar_fissileshift.bat`

Opcional — acceso en el Escritorio:

```powershell
powershell -ExecutionPolicy Bypass -File .\crear_acceso_directo.ps1
```

### Manual

```bash
py -3 -m pip install -r requirements.txt
py -3 -m uvicorn web.app:app --reload --port 8000
```

Abre [http://localhost:8000](http://localhost:8000)

---

## Stack

| Capa | Tecnología |
|------|------------|
| UI | HTML / CSS + Jinja2 |
| API | FastAPI + Uvicorn |
| Optimización | PuLP 2.x + CBC |
| Datos | SQLite por sucursal (`datos/fissileshift.db`) |

Los CSV en `datos/` alimentan la carga inicial / respaldo. La app lee y escribe SQLite.

---

## Estructura

```
web/          # App FastAPI + plantillas + CSS
src/          # Modelo MILP, datos, export/import
datos/        # CSV semilla + DB local (ignorada en git)
ui/           # Vistas auxiliares / Streamlit legacy
```

---

## Exportar e importar

Desde **Horario** puedes:

- Exportar Excel (incluye vista calendario)
- Imprimir / PDF
- Importar un Excel de referencia para comparar contra el óptimo

---

## Créditos

Proyecto académico convertido en producto demostrable.  
Caso: asignación óptima de turnos — Mercado Luna.

Si te sirve o quieres llevarlo a otra sucursal: abre un issue o un fork.

---

## Licencia

Uso libre para estudio y demos. Si lo vas a comercializar, avisa al equipo.
