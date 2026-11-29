# Informe de mejora de autenticación — INC-004

## Alcance y entorno

Se actualizó el bloqueo de autenticación para que afecte sólo a la combinación de nombre de usuario y dirección IP. La rama `fix/authentication-lockout` parte de `fix/rut-validation` y conserva la corrección INC-002 y las evidencias anteriores.

La verificación usó Python 3.12.10, Django 4.2.30, Django Axes 8.3.1 y PostgreSQL 16.16 en un contenedor local aislado, enlazado a `127.0.0.1:5433`. No se usaron datos reales ni la base de producción. `collectstatic --noinput` se ejecutó antes de las pruebas.

## Cambio implementado

La configuración de Axes establece:

```python
AXES_FAILURE_LIMIT = 3
AXES_COOLOFF_TIME = timedelta(minutes=60)
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
AXES_RESET_ON_SUCCESS = True
```

También se habilitó el registro de fallos y se añadió una plantilla dedicada con el mensaje temporal. Axes 8.3.1 admite la lista anidada para combinar los parámetros con semántica AND. La resolución de IP usa sólo `REMOTE_ADDR`; no se confía en `X-Forwarded-For` controlado por el cliente.

### Registros y contraseñas

La auditoría se verificó con datos ficticios: se registran los intentos y el bloqueo, pero los valores de contraseña no se almacenan en `AccessAttempt` ni en `AccessFailureLog`. Los eventos visibles en `reports/test-run-v5.log` tienen los valores sensibles enmascarados por Axes.

## Resultados SEG-01 a SEG-15

Las 15 pruebas independientes aprobaron. El tiempo de bloqueo se simuló controlando la antigüedad de registros ficticios, sin esperar una hora real.

| ID | Objetivo y datos de entrada | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|
| SEG-01 | Iniciar sesión con las credenciales ficticias válidas `seg_target`. | Acceso autenticado. | HTTP 302 y sesión autenticada. | Aprobada |
| SEG-02 | Primer intento con contraseña incorrecta desde `198.51.100.27`. | Rechazo normal; contador en 1, sin bloqueo. | HTTP 200; un fallo registrado. | Aprobada |
| SEG-03 | Segundo intento incorrecto de la misma pareja. | Contador en 2; sin bloqueo. | Dos fallos registrados; sin sesión autenticada. | Aprobada |
| SEG-04 | Tercer intento incorrecto de la misma pareja. | Activar bloqueo y explicar que dura 60 minutos. | HTTP 429; mensaje de bloqueo y duración presentes. | Aprobada |
| SEG-05 | Cuarto intento incorrecto de la pareja bloqueada. | Mantener el rechazo. | HTTP 429; continúa bloqueada. | Aprobada |
| SEG-06 | Contraseña correcta para la pareja durante el bloqueo. | No permitir el acceso mientras el bloqueo esté activo. | HTTP 429; no se creó sesión autenticada. | Aprobada |
| SEG-07 | Otro alumno con credenciales correctas desde la misma IP. | No heredar el bloqueo de la primera cuenta. | HTTP 302; acceso del segundo alumno. | Aprobada |
| SEG-08 | Secretaría con credenciales correctas desde la misma IP. | No heredar el bloqueo de la primera cuenta. | HTTP 302; acceso de Secretaría. | Aprobada |
| SEG-09 | Administración con credenciales correctas desde la misma IP. | No heredar el bloqueo de la primera cuenta. | HTTP 302; acceso de Administración. | Aprobada |
| SEG-10 | `seg_target` con credenciales correctas desde `203.0.113.44`. | La otra pareja usuario/IP no debe quedar bloqueada. | HTTP 302; acceso permitido desde la segunda IP ficticia. | Aprobada |
| SEG-11 | Intento correcto a los 59 minutos y 59 segundos del bloqueo. | El bloqueo aún debe estar activo. | HTTP 429. | Aprobada |
| SEG-12 | Intento correcto a los 60 minutos y 1 segundo. | Restablecer el acceso al expirar el periodo. | HTTP 302; sesión autenticada. | Aprobada |
| SEG-13 | Un fallo, autenticación correcta, cierre de sesión y tres fallos nuevos. | El éxito reinicia la secuencia; el tercer fallo nuevo bloquea. | El registro anterior desapareció; luego el tercer fallo nuevo devolvió HTTP 429. | Aprobada |
| SEG-14 | Tres intentos fallidos ficticios. | Registrar el bloqueo sin persistir contraseñas. | `AccessAttempt` y `AccessFailureLog` registraron el evento; no contienen las contraseñas enviadas ni un campo `password`. | Aprobada |
| SEG-15 | Tres fallos con `X-Forwarded-For` alternados y un intento correcto con otro valor falsificado. | Los encabezados no deben cambiar la pareja ni evadir el bloqueo. | HTTP 429; Axes conservó `REMOTE_ADDR` (`198.51.100.27`) como IP. | Aprobada |

**Evidencia automatizada:** `reports/test-run-v5.log`, sección `AuthenticationLockoutRegressionTests`; código de los casos: `users/test_inc004_lockout_regression.py`.

## Evidencia visual

La evaluación de navegador v4 registró 48 casos aprobados, 0 fallidos, 0 errores y 0 omitidos. Se conservaron 75 capturas de las cuatro resoluciones; las dos comprobaciones adicionales de autenticación fueron ejecutadas en escritorio.

- Mensaje de bloqueo de 60 minutos: `reports/screenshots/desktop/20261128-205736-UI-AUTH-01-lockout-message.png`.
- Acceso de otro alumno desde la misma IP: `reports/screenshots/desktop/20261128-205736-UI-AUTH-02-ui_student_assisted-same-ip.png`.
- Acceso de Secretaría desde la misma IP: `reports/screenshots/desktop/20261128-205736-UI-AUTH-02-ui_secretaria-same-ip.png`.
- Acceso de Administración desde la misma IP: `reports/screenshots/desktop/20261128-205736-UI-AUTH-02-ui_admin-same-ip.png`.

Informe, resultados y log UI: `reports/ui-test-report-v4.md`, `reports/ui-test-results-v4.csv` y `reports/ui-test-run-v4.log`.

## Regresión y resultados generales

| Ejecución | Planificadas | Aprobadas | Fallidas | Errores | Omitidas | Aprobación |
|---|---:|---:|---:|---:|---:|---:|
| Suite completa v5: 62 casos previos y 19 pruebas nuevas | 81 | 76 | 5 | 0 | 0 | 93,83 % |
| Casos SEG nuevos | 15 | 15 | 0 | 0 | 0 | 100 % |
| UI v4: 46 casos previos más dos comprobaciones de autenticación | 48 | 48 | 0 | 0 | 0 | 100 % |

Los cinco fallos de la suite completa se conservan y se explican en `reports/test-report-v5.md`: E2-08/INC-003 sigue como observación preventiva; E2-11 espera el requisito IP-global reemplazado; y tres pruebas RUT históricas esperan formatos/comportamientos anteriores. No se alteraron sus aserciones. E2-10 de concurrencia aprobó en PostgreSQL 16. Las seis pruebas de regresión RUT y cuatro pruebas independientes de compatibilidad aprobaron.

## INC-002 — verificación del RUT

La corrección existente se mantuvo intacta. Las seis pruebas de regresión RUT y los cuatro casos independientes de compatibilidad usaron cuentas y RUT ficticios válidos; todos aprobaron. Se verificaron alta con contraseña explícita, acceso de los tres roles, edición rechazando un RUT inválido, permisos de Secretaría, unicidad frente a una representación antigua con puntos y búsqueda de reserva asistida usando la forma canónica.

La revisión de flujos encontró que el alta y edición públicas pasan por `UserAdminForm`, que valida los datos. Como es comportamiento estándar de Django, guardar directamente por ORM o `QuerySet.update()` no ejecuta `full_clean()` automáticamente; no se encontró evidencia en esta evaluación de una ruta HTTP pública que omita el formulario. La integridad de registros heredados se comprobó sólo con registros ficticios; no se inspeccionó ni modificó información real.

## Requerimiento, riesgo y limitaciones

El historial formal está en `reports/requirements-change-log.md`; la especificación y matriz de trazabilidad se actualizaron sin borrar el criterio anterior:

- **Anterior:** bloqueo de dirección IP durante 60 minutos después de tres intentos fallidos.
- **Vigente:** bloqueo de la pareja usuario+IP durante 60 minutos después de tres intentos fallidos consecutivos.
- **Justificación:** evitar que errores de una cuenta impidan ingresar a otros alumnos o funcionarios que comparten la red institucional.

**Riesgo residual:** una persona atacante puede repartir intentos desde varias IP contra una sola cuenta. Se proponen para evaluación futura MFA, alertas, detección de contraseñas comprometidas y limitación progresiva por cuenta; no se implementaron medidas adicionales ni bloqueos de red.

**Limitación de proxy:** SEG-15 confirma que encabezados enviados por el cliente no permiten cambiar la clave de bloqueo en el entorno aislado. No se accedió a producción, así que queda pendiente confirmar que el proxy confiable entregue en `REMOTE_ADDR` la IP de cliente esperada y que no exista una ruta que evite ese proxy.

## Archivos de implementación y estado

- `config/settings.py`: política Axes, registro y selección explícita de IP.
- `templates/users/lockout.html`: mensaje de bloqueo temporal.
- `users/test_inc004_lockout_regression.py`: 15 casos SEG independientes.
- `users/test_rut_compatibility_regression.py`: cuatro regresiones de flujo compatibles con la validación RUT.
- `scripts/run_ui_evaluation.py`: casos de evidencia UI de autenticación y soporte de versión v4.
- `specs/001-reserva-salas/spec.md`, `docs/authentication.md`, `reports/requirements-change-log.md`, `reports/incidents-report.md` y `reports/traceability-matrix.md`: requerimiento, límites, trazabilidad e incidencias.
- `reports/test-report-v5.md` y `reports/test-run-v5.log`: salida completa de pruebas y resultados individuales.

**Estado INC-004:** corregida y verificada frente al requerimiento actualizado en las pruebas aisladas. La verificación del proxy de producción permanece pendiente. **INC-003 e INC-005:** no modificadas.
