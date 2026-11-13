# Stack — FissileShift

| Capa | Tecnología |
|---|---|
| UI | HTML + CSS (Jinja2) |
| Servidor | FastAPI + Uvicorn |
| Optimización | PuLP 2.x + CBC |
| Datos | **SQLite** (`datos/fissileshift.db`) |
| Arranque | `iniciar_fissileshift.bat` + acceso directo |

## Flujo de datos

1. Al iniciar, si la DB está vacía → migra CSV → SQLite  
2. La web lee/escribe SQLite  
3. Optimizar guarda el plan activo en SQLite (+ CSV de salida opcional)

## Abrir

```bash
iniciar_fissileshift.bat
```
