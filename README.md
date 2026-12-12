# Reserva de Salas

Aplicación web responsive para autenticación por roles, disponibilidad y reserva de salas, cancelación e historial, reserva asistida, administración de salas y usuarios, reportes, No-Show, bloqueo temporal y auditoría. La implementación actual usa Python 3.12, Django 4.2, PostgreSQL en Render, Django Auth, Bootstrap 5 y WhiteNoise.

## Desarrollo local desde cero

Requiere Python 3.12.x y `pip`. SQLite es la base local predeterminada; PostgreSQL se configura mediante `DATABASE_URL`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

Edita `.env` localmente y asigna una `SECRET_KEY` generada para desarrollo; no copies credenciales de producción. Para la base local predeterminada:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py runserver
```

La aplicación queda disponible en `http://127.0.0.1:8000/`. Las pruebas Django se ejecutan con `python manage.py test`. Para las evaluaciones adicionales instala `requirements-ui.txt` o `requirements-performance.txt`; Playwright requiere además un navegador compatible instalado. Las pruebas de concurrencia deben ejecutarse con PostgreSQL, no se acreditan con SQLite.

Variables locales opcionales y de correo están descritas en `.env.example`. `SECRET_KEY` es obligatoria. `DATABASE_URL`, cuando existe, prevalece sobre `DB_ENGINE`/`DB_NAME` y los demás parámetros locales. Sin ella, la aplicación usa SQLite. En desarrollo el backend de correo predeterminado es la consola.

## Funcionalidad implementada

- Alumno: login, consulta de disponibilidad, reserva directa, historial y cancelación conforme a las reglas de negocio.
- Secretaría: reserva asistida mediante RUT, sujeta a las mismas reglas de reserva.
- Administración: usuarios y permisos, salas, No-Show, auditoría y reportes.
- El backend valida permisos, disponibilidad, duración máxima de una hora, capacidad, límite diario, conflictos, bloqueo y ventana de cancelación.
- Las reservas confirmadas envían correo después del commit si el alumno tiene un email válido. SMTP se configura con `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` y `DEFAULT_FROM_EMAIL`.
- La autenticación bloquea la combinación exacta de usuario e IP tras **3 intentos fallidos consecutivos durante 60 minutos**, mediante django-axes. El contador se restablece al autenticar correctamente.
- Los reportes de Secretaría y Administración están en `/reportes/`; incluyen filtros por fecha y sala. Las horas reservadas no representan un porcentaje de ocupación.

## Despliegue configurado en Render

`render.yaml` declara un servicio web Python y una base PostgreSQL. El build instala `requirements.txt` y ejecuta `collectstatic --noinput`; al iniciar, el servicio aplica `migrate --noinput`, ejecuta el comando de bootstrap inicial y luego Gunicorn. El bootstrap no crea ni modifica cuentas mientras `INITIAL_ADMIN_BOOTSTRAP` no sea `true`. `SECRET_KEY` se genera en Render y `DATABASE_URL` se enlaza a la base declarada.

Render termina HTTPS antes de enviar el tráfico a Django. Con `DEBUG=False`, la aplicación confía en `X-Forwarded-Proto: https`, redirige a HTTPS y marca las cookies de sesión y CSRF como seguras. HSTS está activo con max-age de un año. `SECURE_HSTS_INCLUDE_SUBDOMAINS` y `SECURE_HSTS_PRELOAD` permanecen desactivados deliberadamente: habilitarlos requiere confirmar que todos los subdominios afectados sirven exclusivamente HTTPS.

SMTP y los valores marcados `sync: false` deben configurarse en el entorno de Render, no en Git. El bootstrap inicial es optativo y debe desactivarse y eliminarse su contraseña del entorno inmediatamente después de crear/recuperar la cuenta `admin`. Consulta [Acceso inicial en Render](#acceso-inicial-en-render) y la [guía de mantenimiento](docs/maintenance-guide.md).

La configuración del blueprint usa planes gratuitos; confirma límites, retención y disponibilidad de respaldos directamente con Render antes de depender de ellos o almacenar datos reales.

### Acceso inicial en Render

Solo durante el bootstrap inicial, configura en **Render > servicio web > Environment**:

- `INITIAL_ADMIN_BOOTSTRAP=true`
- `INITIAL_ADMIN_USERNAME=admin`
- `INITIAL_ADMIN_PASSWORD`: una contraseña única que cumpla los validadores actuales.

Tras el arranque y el primer acceso, cambia `INITIAL_ADMIN_BOOTSTRAP` a `false` o elimínala y elimina `INITIAL_ADMIN_PASSWORD` del servicio. El comando solo gestiona el username configurado `admin`; no crea alumnos ni Secretaría ni modifica otras cuentas. Las altas normales de cuentas se realizan desde la interfaz administrativa. Nunca pongas la contraseña en el repositorio, informes o chat.

## Documentación y evidencias

- Especificación, plan y tareas: `specs/001-reserva-salas/`.
- Configuración y comprobaciones desde cero: [informe de instalación](reports/installation-validation.md).
- Trazabilidad y límites de cobertura: [matriz final](reports/final-traceability-matrix.md).
- Prueba PostgreSQL de respaldo/restauración: [informe](reports/backup-restore-validation.md).
- Evidencia de los PR #5–#9: [índice final](reports/final-evidence-index.md).
- [Contribuciones](reports/team-contributions.md) y [mantenimiento, recuperación y reversión](docs/maintenance-guide.md).
- Resultados previos de pruebas: `reports/final-technical-validation.md`, `reports/test-report-v6.md`, `reports/ui-test-report-v4.md` y `reports/performance-report.md`.

La validación de cierre no alteró producción ni infraestructura y no repitió las suites completas Django, Playwright o Locust.
