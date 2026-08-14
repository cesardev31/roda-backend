# Roda Credit API

API REST para simular y registrar créditos de bicicletas y motos eléctricas. El cálculo se hace en el servidor y las solicitudes se guardan en PostgreSQL.

## Estado de la entrega

- Simulación de crédito: implementada.
- Tabla de amortización: implementada.
- Registro y consulta de solicitudes: implementados.
- Persistencia PostgreSQL y migraciones: implementadas.
- Pruebas unitarias y prueba de humo con base real: implementadas.
- Imagen Docker de producción: implementada y verificada.
- URL pública y repositorio remoto: pendientes de seleccionar proveedor y publicar.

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

### Flujo de una solicitud

```text
HTTP request
    ↓
Pydantic schema (validación y normalización)
    ↓
Service (caso de uso)
    ├── CreditCalculator (reglas financieras puras)
    └── Repository (persistencia)
            ↓
    SQLAlchemy async → PostgreSQL
```

## Decisiones técnicas y por qué

### FastAPI

Se eligió FastAPI porque ofrece validación con tipos, OpenAPI automático, inyección de dependencias y buen soporte asíncrono. Para una prueba técnica reduce código incidental sin ocultar las reglas del negocio.

### Arquitectura por capas, no Clean Architecture completa

Se separaron rutas, esquemas, servicios, repositorios y base de datos. Esto permite cambiar la capa HTTP o la persistencia sin mezclarla con el cálculo. No se agregaron puertos, adaptadores e interfaces para cada clase porque solo existe una base de datos y un transporte; hacerlo ahora aumentaría la ceremonia sin aportar aislamiento adicional.

### Cálculo como función de dominio pura

`CreditCalculator` recibe los datos y devuelve el resultado sin abrir conexiones ni conocer FastAPI. Esta decisión permite probar los casos financieros rápidamente y evita que un fallo de infraestructura se confunda con un fallo de cálculo.

### El backend es la fuente de verdad

El frontend no calcula cuotas. Al registrar una solicitud, el backend vuelve a calcular usando los datos originales y no acepta totales enviados por el navegador. Así se evita persistir resultados manipulados o desactualizados.

### Simular no persiste; solicitar sí

`POST /simulations` es un cálculo sin efectos secundarios. Solo `POST /applications` guarda información. Esto evita llenar la base con cada cambio del formulario y distingue una cotización exploratoria de una intención formal.

### Snapshot financiero en la solicitud

Además de los datos de entrada se guardan tasa, valor financiado, cuota y totales. Es una desnormalización deliberada: permite auditar exactamente qué resultado recibió el usuario, aunque la tasa configurable cambie después. La tabla detallada no se almacena, para no duplicar hasta 60 filas por simulación: al consultar una solicitud se deriva a partir de esos mismos valores persistidos (valor financiado, cuota y tasa), de modo que plan y totales no pueden desviarse entre sí aunque la fórmula cambie.

### `Decimal` para dinero

No se usan `float` para valores monetarios porque su representación binaria puede introducir diferencias. Todos los cálculos usan `Decimal`, dos decimales y redondeo comercial `ROUND_HALF_UP`.

### SQLAlchemy asíncrono y asyncpg

La API hace I/O de red hacia PostgreSQL. El acceso asíncrono permite que un proceso atienda otras solicitudes mientras espera la base de datos. No convierte el cálculo en asíncrono: la lógica financiera sigue siendo síncrona porque es trabajo local y pequeño.

### UUID como identificador público

Las solicitudes usan UUID en lugar de enteros consecutivos. Evita exponer el volumen de registros y reduce la posibilidad de enumerar solicitudes mediante identificadores predecibles. Esto no reemplaza autenticación o autorización.

### Migraciones explícitas

Alembic crea y versiona el esquema. La aplicación no ejecuta `create_all()` durante el uso normal, porque eso no ofrece un historial auditable ni permite evolucionar la base de forma controlada.

### Configuración mediante variables de entorno

Credenciales, tasa, CORS y límites del pool no están escritos en el código. `.env.example` documenta el contrato local y `.env` está ignorado por Git.

## Modelo de datos

Se usa una tabla `credit_applications` con cuatro grupos de columnas:

| Grupo | Campos principales | Razón |
| --- | --- | --- |
| Identidad | `id`, `created_at` | Identificación y trazabilidad |
| Solicitante | nombre, apellido, correo, teléfono, ciudad | Datos requeridos por RF-05 |
| Entrada | tipo, valor, cuota inicial, plazo | Permite reproducir la simulación |
| Resultado | tasa, financiado, cuota, intereses, total | Conserva el resultado aceptado |

Hay índices por correo y fecha de creación para búsquedas operativas habituales. No existe relación entre usuarios y solicitudes porque autenticación y cuentas no forman parte del alcance.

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

### Decisión sobre conexiones

El pool no queda ilimitado. Cada proceso conserva 5 conexiones y puede abrir temporalmente otras 5; si todas están ocupadas, espera hasta 10 segundos. PostgreSQL local acepta 40 conexiones, dejando margen para Alembic, administración y herramientas. En un despliegue con múltiples réplicas estos valores deben reducirse o complementarse con PgBouncer.

`pool_pre_ping` descarta conexiones rotas y `pool_recycle=1800` evita reutilizar indefinidamente conexiones que un proveedor administrado podría cerrar.

## Endpoints

| Método | Ruta | Descripción |
| --- | --- | --- |
| `POST` | `/api/v1/simulations` | Calcula resumen y plan de pagos, sin persistir |
| `POST` | `/api/v1/applications` | Recalcula y guarda solicitante + simulación |
| `GET` | `/api/v1/applications/{id}` | Consulta una solicitud |
| `GET` | `/health/live` | Estado del proceso |
| `GET` | `/health/ready` | Estado de la conexión a PostgreSQL |

### Contratos principales

Simulación:

```json
{
  "vehicle_type": "electric_bicycle",
  "vehicle_value": 4500000,
  "down_payment": 900000,
  "term_months": 24
}
```

Registro:

```json
{
  "applicant": {
    "first_name": "Ada",
    "last_name": "Lovelace",
    "email": "ada@example.com",
    "phone": "3001234567",
    "city": "Bogotá"
  },
  "simulation": {
    "vehicle_type": "electric_motorcycle",
    "vehicle_value": 6500000,
    "down_payment": 1300000,
    "term_months": 24
  }
}
```

Las respuestas monetarias se serializan como cadenas decimales, por ejemplo `"3600000.00"`, para no perder precisión durante el transporte JSON.

## Validaciones

- Tipo de vehículo limitado a bicicleta o moto eléctrica.
- Valor mínimo del vehículo: `$500.000 COP`.
- Cuota inicial desde cero y nunca superior al vehículo.
- Plazo entero entre 1 y 60 meses.
- Nombre, apellido y ciudad obligatorios, sin aceptar solo espacios.
- Correo validado con formato estándar.
- Teléfono de 7 a 15 caracteres, únicamente números.
- Límites de longitud antes de llegar a PostgreSQL.

FastAPI responde `422` con el detalle de los campos inválidos. Una solicitud inexistente responde `404`; readiness responde `503` cuando PostgreSQL no está disponible.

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

### Estrategia de pruebas

- **Unitarias de dominio:** validan principal, intereses, saldo final y que la suma de abonos coincida con el financiado.
- **Unitarias de validación:** ejercitan mínimos, relaciones entre campos y teléfono.
- **Contrato HTTP:** verifica respuestas correctas y errores `422` sin requerir PostgreSQL.
- **Smoke test:** arranca Uvicorn temporalmente y registra una solicitud contra PostgreSQL real.

La separación mantiene rápida la suite normal y deja la infraestructura real para una comprobación explícita.

## Despliegue

El `Dockerfile` aplica las migraciones al iniciar y expone el puerto indicado por `PORT`. Para un despliegue público:

1. Crear una base PostgreSQL administrada.
2. Configurar `DATABASE_URL`, `CORS_ORIGINS` y, si cambia, `MONTHLY_INTEREST_RATE`.
3. Construir el `Dockerfile` y publicar el servicio.
4. Añadir la URL pública del frontend a `CORS_ORIGINS`.

No se incluyen credenciales reales en el repositorio.

## Alcance no implementado

- Autenticación, autorización y cifrado de campos personales.
- Catálogo de tasas por perfil o tipo de vehículo.
- Seguros, comisiones, impuestos, mora o pagos extraordinarios.
- Edición, aprobación y eliminación de solicitudes.
- Observabilidad centralizada y rate limiting.

Estas capacidades serían necesarias en una fintech productiva, pero no se infirieron porque cambiarían de forma material el modelo y las reglas solicitadas.
