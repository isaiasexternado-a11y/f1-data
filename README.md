# f1-data

Extracción y modelado de datos de Fórmula 1, a partir de la API pública de [OpenF1](https://openf1.org/).

## Pit Wall Schema

Modelo entidad-relación (5 tablas) para clima y condiciones de pista por sesión:

- `circuits`, `meetings`, `sessions` — jerarquía de dimensión (circuito → fin de semana de carrera → sesión)
- `weather_readings` — tabla de hechos, serie continua (~1 fila/min): temperatura de aire/pista, humedad, presión, viento, lluvia
- `track_conditions` — tabla de hechos, log de eventos: banderas, safety car, VSC

Ver [`schema/schema.sql`](schema/schema.sql) para el DDL en PostgreSQL, o abrir [`schema/pit-wall-schema.html`](schema/pit-wall-schema.html) en el navegador para el diagrama ER completo.

Fuente de los datos: endpoints `/meetings`, `/sessions`, `/weather` y `/race_control` de `api.openf1.org`.

## Próximos pasos

- Script de extracción (Python) que descargue de OpenF1 y llene estas tablas.
