# SecAudit

Escáner **pasivo** de seguridad web e higiene DNS/correo pensado para PyMEs. Analiza cabeceras HTTP, configuración TLS/SSL y registros DNS/correo (`SPF`, `DMARC`, `MX`, `CAA`) para entregar un puntaje claro (0–100, nota A+ a F) y un reporte ejecutivo en PDF.

> **Alcance:** SecAudit solo realiza verificaciones pasivas sobre dominios cuya propiedad fue demostrada previamente (registro TXT `_secaudit.<dominio>` o archivo `/.well-known/secaudit-verification.txt`). No realiza fuerza bruta, fuzzing ni explotación.

## Arquitectura

```mermaid
flowchart LR
    U[Usuario / Navegador] --> FE[Frontend React + Vite + TS]
    FE -->|/api, /health| API[Backend FastAPI Python 3.13]
    API --> VER[Servicio de Verificación TXT / .well-known]
    API --> SCAN[Orquestador de Scanners]
    SCAN --> H[HTTP Headers]
    SCAN --> T[TLS / SSL]
    SCAN --> D[DNS / Correo]
    API --> REP[Reporte HTML / PDF]
```

## Cómo levantar en local

### Requisitos
- Python 3.13 + `uv`
- Node.js 24 + `pnpm`

### Backend
```powershell
cd backend
uv sync
uv run uvicorn app.main:create_app --factory --reload
```
Disponible en `http://localhost:8000/health` y documentación en `http://localhost:8000/docs`.

### Frontend
```powershell
cd frontend
pnpm install
pnpm dev
```
Disponible en `http://localhost:5173`.

### Pruebas y calidad
```powershell
# Backend
cd backend
uv run pytest
uv run ruff check .
uv run ruff format --check .

# Frontend
cd frontend
pnpm build
pnpm lint
```