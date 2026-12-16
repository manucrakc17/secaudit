# Plan de Trabajo — `SecAudit`

**Descripción:** Escáner Pasivo Web y Higiene DNS/Correo para PyMEs (Días 21–38)
**Stack:** Python 3.13 · FastAPI · `uv` · `httpx` + `dnspython` + `cryptography` · Jinja2 (reporte HTML → PDF) · React + Vite + TypeScript estricto (`pnpm`) · Docker Compose · GitHub Actions.
**Regla de alcance:** solo se escanean dominios cuyo dueño demostró propiedad (registro TXT `_secaudit.<dominio>` o archivo `/.well-known/secaudit-verification.txt`). Los checks son pasivos: nada de fuerza bruta, fuzzing ni explotación.

## Estructura objetivo

```
proyectos/secaudit/
├── backend/                      # FastAPI (Python 3.13), dependencias con uv
│   ├── app/
│   │   ├── main.py               # create_app(): routers, CORS y servicios en app.state
│   │   ├── core/config.py        # Settings con pydantic-settings (prefijo SECAUDIT_)
│   │   ├── api/
│   │   │   ├── deps.py           # inyección de servicios en las rutas
│   │   │   └── routes/           # health.py, verifications.py, scans.py (solo HTTP, sin lógica)
│   │   ├── models/               # Finding, Severity, Category, ScanResult, Domain (validación)
│   │   ├── scanners/
│   │   │   ├── base.py           # contrato común: Scanner.run(target) -> list[Finding]
│   │   │   └── __init__.py       # registro de scanners (HTTP, TLS, DNS en días 22–24)
│   │   ├── services/
│   │   │   ├── verification.py   # verificación de propiedad (TXT o /.well-known)
│   │   │   └── scan_service.py   # orquesta los scanners (BackgroundTasks al inicio)
│   │   └── reports/              # reporte HTML con Jinja2 (base del PDF del día 27)
│   ├── tests/
│   │   ├── conftest.py           # fakes de DNS/HTTP y scanner falso: nunca sitios reales
│   │   ├── fixtures/             # respuestas y hallazgos de ejemplo en JSON
│   │   └── test_health.py
│   ├── pyproject.toml            # dependencias + configuración de ruff y pytest
│   ├── uv.lock
│   └── Dockerfile
├── frontend/                     # React + Vite + TypeScript estricto (pnpm)
├── .github/workflows/ci.yml      # ruff + pytest + build del front
├── docker-compose.yml            # backend + frontend
├── .env.example                  # variables documentadas (sin secretos reales)
├── .gitignore / .editorconfig
└── README.md                     # descripción, arquitectura (Mermaid) y cómo levantar
```

**Por qué así:** las rutas solo reciben y responden, la lógica vive en `services/`, y todos los scanners cumplen el mismo contrato, así que agregar HTTP, TLS o DNS es implementar `Scanner` y registrarlo. El reporte es lo que compraría un cliente, por eso tiene carpeta propia desde el inicio.

## Orden de trabajo

- [x] **Día 21 (Parte 1):** `git init` en `proyectos\secaudit`, `uv init` del backend con Python 3.13, FastAPI con `create_app()` y `GET /health`, `core/config.py` con pydantic-settings, `ruff` + `pytest` configurados en `pyproject.toml` y `tests/test_health.py` en verde. Front con `pnpm create vite` (React + TS) activando `strict`, `noUncheckedIndexedAccess` y `exactOptionalPropertyTypes`, con proxy `/api` → `localhost:8000`. `.gitignore`, `.editorconfig`, `.env.example` y `README.md` inicial con la arquitectura.
- [x] **Día 21 (Parte 2):** `Dockerfile` del backend (imagen slim + uv, usuario no root) y del front, `docker-compose.yml` con healthcheck del backend, y `.github/workflows/ci.yml` con dos jobs (backend: `uv sync`, `ruff check`, `ruff format --check`, `pytest`; frontend: `pnpm install --frozen-lockfile` + `pnpm build`). Primer push a GitHub con CI en verde *(pendiente probar `docker compose up --build` en local cuando Docker esté libre)*.
- [x] **Día 21 (Parte 3):** Base de dominio: modelo `Finding` (id, categoría, severidad, título, descripción, evidencia, recomendación, referencias) y `ScanResult`, tipo `Domain` que normaliza y rechaza URLs/IPs/localhost, `scanners/base.py` con la clase abstracta `Scanner`, `services/scan_service.py` que ejecuta los scanners en paralelo (`asyncio.gather`) con `BackgroundTasks`, y rutas `POST /api/scans` (`202`) + `GET /api/scans/{id}`. Probarlo con un scanner falso que lea `tests/fixtures/findings.json`.
- [ ] **Día 21 (Parte 4):** **Verificación de propiedad del dominio**: `POST /api/verifications` entrega un token `HMAC-SHA256(secreto, dominio)` (sin guardarlo en BD) con instrucciones TXT y `/.well-known`, `POST /api/verifications/check` lo comprueba con `dnspython`/`httpx`, y `POST /api/scans` responde `403` si el dominio no está verificado. Tests con resolver DNS y cliente HTTP falsos inyectados (token correcto, incorrecto, TXT, well-known). El secreto por defecto debe fallar en producción. *(Avance: `core/config.py` con validación del secreto en producción y `models/verification.py` ya creados; falta `services/verification.py`, rutas, protección `403` en `POST /api/scans`, dependencias `dnspython`/`httpx` y tests.)*
- [ ] **Día 22:** Módulo pasivo de **Cabeceras HTTP de Seguridad** en `scanners/http_headers.py` (`CSP`, `HSTS`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, cabeceras CORS `Access-Control-Allow-Origin`/`Access-Control-Allow-Credentials`, cookies `HttpOnly/Secure/SameSite`). Tests con respuestas HTTP simuladas (`httpx.MockTransport`).
- [ ] **Día 23:** Módulo pasivo de **TLS/SSL** en `scanners/tls.py` (vigencia de certificado, días para vencer, versión TLS, redirección HTTP → HTTPS). Tests con certificados de fixture generados con `cryptography`.
- [ ] **Día 24:** Módulo pasivo de **DNS y Entregabilidad de Correo** en `scanners/dns.py` (`SPF`, `DMARC`, `MX`, `CAA`, detección de `SPF +all` o falta de `DMARC` que hace que correos caigan en spam). Tests con respuestas DNS de fixture.
- [ ] **Día 25:** Motor de **Scoring (0–100, nota A+ a F)** con severidades (`Crítico/Alto/Medio/Bajo`) y recomendaciones accionables en español claro para gerencia PyME.
- [ ] **Día 26:** Endurecer la API: rate limiting estricto (sobre todo en `/api/verifications/check` y `/api/scans`), protección **anti-SSRF** al resolver el dominio (bloquear IPs privadas/localhost/metadata cloud, también en la verificación `/.well-known`) y persistencia de escaneos y dominios verificados en SQLite/PostgreSQL (hasta aquí en memoria). Evaluar pasar la cola a ARQ o Celery con Redis.
- [ ] **Día 27:** Reporte: plantilla HTML con Jinja2 en `reports/` y **Reporte Ejecutivo PDF** descargable generado desde ese HTML (limpio, con logo/score y tabla de remediación lista para entregar a un cliente real).
- [ ] **Día 28–30:** Frontend React/TypeScript: flujo de verificación de dominio (mostrar TXT / archivo y botón "Verificar"), barra de análisis de dominio, vista visual del score por categoría (HTTP, SSL, Correo/DNS), vista previa de hallazgos y botón de descarga PDF.
- [ ] **Día 31–33:** Ampliar la suite `pytest` (fixtures por scanner + tests explícitos anti-SSRF + cobertura) y la CI (build de imágenes Docker y E2E del front).
- [ ] **Día 34–36:** Deploy público (Cloudflare Pages + Render/Fly.io) + pruebas con 5 dominios propios o con autorización escrita.
- [ ] **Día 37–38:** `README.md` profesional con capturas del reporte PDF + post corto en LinkedIn + agregar a CV Tech.
