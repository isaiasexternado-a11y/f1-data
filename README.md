# f1-data

Extracción y modelado de datos de Fórmula 1, a partir de la API pública de [OpenF1](https://openf1.org/).

## Pit Wall Schema

Modelo entidad-relación (5 tablas) para clima y condiciones de pista por sesión:

- `circuits`, `meetings`, `sessions` — jerarquía de dimensión (circuito → fin de semana de carrera → sesión)
- `weather_readings` — tabla de hechos, serie continua (~1 fila/min): temperatura de aire/pista, humedad, presión, viento, lluvia
- `track_conditions` — tabla de hechos, log de eventos: banderas, safety car, VSC

Ver [`schema/schema.sql`](schema/schema.sql) para el DDL en PostgreSQL, o abrir [`schema/pit-wall-schema.html`](schema/pit-wall-schema.html) en el navegador para el diagrama ER completo.

Fuente de los datos: endpoints `/meetings`, `/sessions`, `/weather` y `/race_control` de `api.openf1.org`.

## Levantar Postgres en local

Requiere Docker y Docker Compose instalados.

```bash
cp .env.example .env   # opcional, ajustá las credenciales si querés
docker compose up -d
```

Esto levanta un contenedor `postgres:16-alpine` en `localhost:5432` y crea las 5 tablas automáticamente a partir de `schema/schema.sql` la primera vez que se inicializa el volumen.

Conectarse con psql:

```bash
docker compose exec postgres psql -U f1 -d f1_data
```

String de conexión: `postgresql://f1:f1@localhost:5432/f1_data` (o los valores que hayas puesto en `.env`).

Para bajarlo y borrar los datos: `docker compose down -v`.

## Cargar los datos

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# carga completa (default: 2023 2024 2025 2026)
.venv/bin/python scripts/load_openf1.py

# o un solo meeting, útil para probar
.venv/bin/python scripts/load_openf1.py --meeting-key 1229
```

El script es re-ejecutable: hace upsert en `circuits`/`meetings`/`sessions` y reemplaza por completo `weather_readings`/`track_conditions` de cada sesión que procesa.
