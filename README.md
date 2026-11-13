# FissileShift

Software de horarios para **una sucursal** (supervisor).  
Caso piloto: **Mercado Luna**.

## En fácil

1. **Semana** → preparas gente, cobertura y bloqueos  
2. **Horario** → pulsas Optimizar  
3. Revisas la grilla  

Guía corta: `PARA_TI.md`

## Arranque fácil (Windows)

Doble clic en:

```
iniciar_fissileshift.bat
```

O crea acceso en el Escritorio:

```powershell
powershell -ExecutionPolicy Bypass -File .\crear_acceso_directo.ps1
```

## Arranque manual

```bash
py -3 -m pip install -r requirements.txt
py -3 -m uvicorn web.app:app --reload --port 8000
```

Abre http://localhost:8000

## Stack

- FastAPI + HTML/CSS  
- PuLP (optimización)  
- **SQLite** por sucursal (`datos/fissileshift.db`)  

Los CSV en `datos/` sirven para la carga inicial / respaldo.
