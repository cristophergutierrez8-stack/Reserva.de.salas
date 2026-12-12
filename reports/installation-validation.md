# Validación de instalación limpia

## Alcance

Validación local y aislada desde un entorno Python nuevo sobre el código de `main` actualizado hasta PR #9 (`6749970`). No se usaron credenciales, datos ni servicios de producción. La prueba no cambia el blueprint ni crea infraestructura persistente.

## Entorno y procedimiento ejecutado

- Python 3.12.10 instalado con `uv` y virtualenv nuevo `/tmp/reserva-final-venv`.
- Instaladas juntas las dependencias de `requirements.txt`, `requirements-ui.txt` y `requirements-performance.txt`: resolución e instalación completadas (50 paquetes). No se añadieron dependencias al proyecto.
- PostgreSQL 16 aislado en Docker, expuesto solo en `127.0.0.1:55436`, bases `reserva_validation` y `reserva_restore_validation`; datos únicamente sintéticos.
- En la base original se aplicaron las migraciones de Django; se creó el objeto sintético `validation_marker` como parte de la comprobación de respaldo/restauración.

## Resultados observados

| Comprobación | Resultado |
|---|---|
| Instalación limpia de dependencias base, UI y rendimiento | PASS; 50 paquetes instalados en Python 3.12.10. |
| `python manage.py check` con `DEBUG=True` | PASS; sin incidencias. |
| `python manage.py makemigrations --check --dry-run` | PASS; `No changes detected`. |
| `python manage.py collectstatic --noinput --verbosity 0` | PASS; manifiesto/estáticos generados con WhiteNoise. |
| Migración inicial en PostgreSQL 16 aislado | PASS; aplicó todas las migraciones de `admin`, `audit`, `auth`, `axes`, `contenttypes`, `reservations`, `rooms`, `sessions` y `users`. |
| `python manage.py migrate --check` | PASS en la base migrada y en la base restaurada; no quedaron migraciones pendientes. |
| Smoke test del servidor local | PASS; `GET /login/` devolvió HTTP 200 con Django en `127.0.0.1:8093`. |
| `python manage.py check --deploy`, clave temporal de validación larga | Finalizó con solo W005 y W021, las advertencias HSTS descritas abajo. |

Las 35 filas de historial de migraciones se verificaron en las bases PostgreSQL de prueba antes y después de restaurar. La instalación no ejecutó la suite completa Django, Playwright ni Locust; sus resultados previos se enlazan en `reports/final-technical-validation.md`.

## Configuración de producción revisada

### Render, variables y arranque

`render.yaml` declara PostgreSQL y un servicio web Python 3.12.10. El build ejecuta `pip install -r requirements.txt` y `collectstatic --noinput`; el comando de inicio ejecuta `migrate --noinput`, el bootstrap inicial optativo y Gunicorn, en ese orden. Un fallo de migración detiene la cadena antes de iniciar Gunicorn.

`SECRET_KEY` se genera en Render y `DATABASE_URL` se enlaza desde la base declarada. `DEBUG=False`; `RENDER_EXTERNAL_HOSTNAME` se incluye en `ALLOWED_HOSTS` cuando Render lo proporciona. Las variables SMTP y los tres parámetros `INITIAL_ADMIN_*` sensibles se configuran en Environment y no en Git. `.env.example` contiene solo valores de muestra locales.

`requirements.txt` fija Django 4.2.30 y dependencias de PostgreSQL, MySQL/MariaDB, Gunicorn y WhiteNoise. Las herramientas de Playwright y Locust están separadas en `requirements-ui.txt` y `requirements-performance.txt`; la instalación desde cero resolvió e instaló ambos grupos sin modificar manifiestos.

### HTTPS, proxy y HSTS

En `DEBUG=False`, `config/settings.py` establece `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`, `SECURE_SSL_REDIRECT=True`, cookies de sesión/CSRF seguras y `SECURE_HSTS_SECONDS=31536000`. La solicitud local sintética con `X-Forwarded-Proto: https` fue reconocida por Django como HTTPS. El ajuste es coherente con TLS terminado en el proxy de Render **si** el tráfico de la app llega por el proxy confiable de Render, que controla ese encabezado; no se accedió a producción para inspeccionar sus cabeceras reales.

`check --deploy` reprodujo:

- **W005:** `SECURE_HSTS_INCLUDE_SUBDOMAINS` no es True.
- **W021:** `SECURE_HSTS_PRELOAD` no es True.

Son advertencias de endurecimiento, no ausencia de HTTPS ni ausencia de HSTS: el max-age de un año está configurado. No se recomienda activar `includeSubDomains` o `preload` hasta confirmar que todos los subdominios aplicables están disponibles exclusivamente por HTTPS y que el dominio es elegible/está destinado a preload. No se modifica la configuración en este cierre porque ese requisito no está verificado. La ejecución inicial con una clave deliberadamente corta de laboratorio también produjo W009; al repetir con una clave temporal larga no sensible, W009 desapareció. W009 no describe la `SECRET_KEY` generada en Render.

## Límites

No se comprobaron variables privadas, nombre de dominio, certificado, configuración de confianza del proxy, SMTP, límites/retención del plan Render ni deploy real. No se inició ni alteró producción. Véase `docs/maintenance-guide.md` para los procedimientos de operación y recuperación.
