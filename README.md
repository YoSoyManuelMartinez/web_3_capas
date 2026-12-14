# Infraestructura web en 3 capas con hardening (Docker Compose)

## Arquitectura



Cliente / Host

&#x20;     │  puerto 8080 (único publicado)

&#x20;     ▼

┌───────────┐

│   nginx   │   Capa 1: balanceador y proxy inverso

└─────┬─────┘

&#x20;     │        red "frontend"

&#x20;┌────┴────┐

&#x20;▼         ▼

app1      app2    Capa 2: réplicas stateless (Flask + gunicorn)

&#x20;│         │

&#x20;└────┬────┘      red "backend" (internal: true)

&#x20;     ▼

┌───────────┐

│    db     │   Capa 3: PostgreSQL + volumen pgdata

└───────────┘



## Controles aplicados

* Dockerfile multi-stage, usuario UID 10001, HEALTHCHECK, sin caché de pip.
* Compose: `read\\\_only`, `tmpfs`, `cap\\\_drop: ALL`, `no-new-privileges`, límites de CPU/memoria/PIDs, secrets para la contraseña de BD, healthchecks y `depends\\\_on: service\\\_healthy`.
* nginx: sin versión, cabeceras de seguridad, rate limit, métodos limitados, timeouts, failover entre réplicas.

## 

## Despliegue

```bash
mkdir -p secrets \\\&\\\& openssl rand -base64 18 > secrets/db\\\_password.txt
docker compose up -d --build
```



