# Roda Credit API

API REST para simular y registrar créditos de bicicletas y motos eléctricas. El cálculo se hace en el servidor y las solicitudes se guardan en PostgreSQL.

## Tecnologías

- Python 3.12+
- FastAPI y Pydantic
- SQLAlchemy 2 asíncrono + asyncpg
- PostgreSQL 17
- Alembic para migraciones
- Pytest y Ruff
- uv para dependencias reproducibles

## Arquitectura

Se usa una arquitectura por capas pragmática:

```text
app/
├── api/             # rutas HTTP e inyección de dependencias
├── core/            # configuración
├── db/              # sesión y modelos SQLAlchemy
├── repositories/    # acceso a datos
├── schemas/         # contratos y validaciones Pydantic
└── services/        # casos de uso y cálculo del crédito
```

`CreditCalculator` es un servicio puro, sin acceso a HTTP ni base de datos. La capa de servicio orquesta el cálculo y el repositorio; esto mantiene la lógica fácil de probar y evita añadir abstracciones innecesarias para el alcance de la prueba.

## Regla financiera

El enunciado no especifica una tasa. Por defecto se usa una tasa fija de **1,5% mensual**, configurable mediante `MONTHLY_INTEREST_RATE`. La cuota se calcula con amortización francesa:

```text
cuota = principal × tasa × (1 + tasa)^n / ((1 + tasa)^n - 1)
```

Cada valor monetario se calcula con `Decimal` y se redondea a centavos con `ROUND_HALF_UP`. La última cuota absorbe cualquier diferencia de redondeo para dejar el saldo exactamente en cero. Si la cuota inicial cubre todo el vehículo, el plan queda vacío y los valores financiados son cero.

## Ejecución local

Requisitos: Docker y [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env
docker compose up -d
uv sync --dev
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

La API queda en `http://localhost:8000` y su documentación interactiva en `http://localhost:8000/docs`.

Para detener PostgreSQL sin borrar los datos:

```bash
docker compose down
```

## Variables de entorno

| Variable | Valor local | Propósito |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+asyncpg://roda:...@localhost:5432/roda_credit` | Conexión asíncrona a PostgreSQL |
| `MONTHLY_INTEREST_RATE` | `0.015` | Tasa mensual en formato decimal |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Orígenes permitidos, en JSON |
| `DB_POOL_SIZE` | `5` | Conexiones persistentes por proceso |
| `DB_MAX_OVERFLOW` | `5` | Conexiones temporales adicionales |
| `DB_POOL_TIMEOUT_SECONDS` | `10` | Espera máxima por una conexión |
| `DB_POOL_RECYCLE_SECONDS` | `1800` | Reciclaje preventivo de conexiones |

PostgreSQL local tiene `max_connections=40`. Un proceso de API puede ocupar como máximo 10 conexiones (`5 + 5`). En producción se debe cumplir:

```text
réplicas × workers × (pool_size + max_overflow) < max_connections - reserva_operativa
```

## Endpoints

| Método | Ruta | Descripción |
| --- | --- | --- |
| `POST` | `/api/v1/simulations` | Calcula resumen y plan de pagos, sin persistir |
| `POST` | `/api/v1/applications` | Recalcula y guarda solicitante + simulación |
| `GET` | `/api/v1/applications/{id}` | Consulta una solicitud |
| `GET` | `/health/live` | Estado del proceso |
| `GET` | `/health/ready` | Estado de la conexión a PostgreSQL |

Ejemplo de simulación:

```bash
curl -X POST http://localhost:8000/api/v1/simulations \
  -H 'Content-Type: application/json' \
  -d '{"vehicle_type":"electric_bicycle","vehicle_value":4500000,"down_payment":900000,"term_months":24}'
```

## Calidad y pruebas

```bash
uv run ruff check .
uv run pytest
```

La suite cubre el cálculo y sus invariantes, tasa cero, pago inicial completo, validaciones y contrato HTTP. Con PostgreSQL arriba puede ejecutarse una prueba de humo real:

```bash
./scripts/smoke_test.sh
```

## Despliegue

El `Dockerfile` aplica las migraciones al iniciar y expone el puerto indicado por `PORT`. Para un despliegue público:

1. Crear una base PostgreSQL administrada.
2. Configurar `DATABASE_URL`, `CORS_ORIGINS` y, si cambia, `MONTHLY_INTEREST_RATE`.
3. Construir el `Dockerfile` y publicar el servicio.
4. Añadir la URL pública del frontend a `CORS_ORIGINS`.

No se incluyen credenciales reales en el repositorio.

