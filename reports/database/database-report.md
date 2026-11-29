# Informe de implementación de base de datos

## Alcance y entorno

La verificación se realizó el 29-11-2026 en la rama `fix/authentication-lockout`, commit `7804d8b903348e7b62334645a909a950a2694fab`. Se creó una instancia aislada de PostgreSQL 16.16 (`postgres:16-alpine`) en Docker y se ejecutaron las migraciones existentes de Django 4.2.30. La base utilizada fue `reserva_eval2_schema`; el puerto se publicó únicamente en `127.0.0.1:55434`.

No se accedió a producción, no se cargaron registros de aplicación ni datos personales, no se modificaron modelos o migraciones y no se generaron migraciones nuevas. `showmigrations` marcó todas las migraciones como aplicadas y `migrate --check` terminó sin migraciones pendientes.

## Evidencia producida

- [`database-verification.log`](database-verification.log): salida real de `psql`, versión del servidor, listado completo de tablas, `\d+` de las cuatro tablas principales, restricciones e índices; también registra el estado de migraciones.
- [`schema.sql`](schema.sql): volcado `pg_dump --schema-only --no-owner --no-privileges`; contiene DDL, índices y restricciones de las 17 tablas, sin filas de aplicación.
- [`data-dictionary.md`](data-dictionary.md): atributos y tipos observados, nulabilidad, claves, índices, relaciones y análisis de normalización.
- [`screenshots/README.md`](screenshots/README.md): limitación documentada para obtener capturas gráficas auténticas.

El entorno no tenía servidor gráfico, `DISPLAY`/`WAYLAND_DISPLAY` ni herramienta de captura de terminal. Por ello no se fabricaron capturas. La salida completa y reproducible de PostgreSQL se conservó como evidencia textual en `database-verification.log`, incluyendo el listado, la estructura de las cuatro tablas, restricciones e índices.

## Tablas generadas

PostgreSQL reportó 17 tablas en el esquema `public`:

| Grupo | Tablas |
|---|---|
| Negocio (4) | `users_user`, `rooms_room`, `reservations_reservation`, `audit_auditlog` |
| Auxiliares de Django (9) | `auth_group`, `auth_group_permissions`, `auth_permission`, `django_admin_log`, `django_content_type`, `django_migrations`, `django_session`, `users_user_groups`, `users_user_user_permissions` |
| Auxiliares de Django Axes (4) | `axes_accessattempt`, `axes_accessattemptexpiration`, `axes_accessfailurelog`, `axes_accesslog` |

Las dos tablas de unión bajo `users_*` materializan las relaciones muchos-a-muchos del usuario con grupos y permisos. Se clasifican como auxiliares del sistema de autenticación de Django, no como entidades principales del negocio.

## Relaciones principales

- `rooms_room` 1:N `reservations_reservation`, mediante `room_id`.
- `users_user` 1:N `reservations_reservation`, mediante `student_id` para el alumno beneficiario y `created_by_id` para quien creó la reserva.
- `users_user` 1:N opcional `reservations_reservation`, mediante `noshow_registered_by_id`.
- `users_user` 1:N opcional `audit_auditlog`, mediante `user_id`.

Las claves foráneas observadas son diferibles inicialmente (`DEFERRABLE INITIALLY DEFERRED`). Las reglas Django `on_delete` (`CASCADE` o `SET_NULL`) pertenecen al comportamiento del ORM; en el DDL PostgreSQL observado no se declaran como acciones `ON DELETE`.

## Normalización hasta 3FN

El análisis se limita a las cuatro tablas principales y a la estructura efectivamente generada:

- **1FN:** cada columna almacena un valor por fila y las reservas no contienen listas repetidas. `audit_auditlog.details` y `entity_affected` son texto libre; la base no impone estructura interna a esos contenidos.
- **2FN:** las cuatro tablas tienen una clave primaria simple (`id`), por lo que no se observan dependencias parciales de una clave compuesta. Las asociaciones muchos-a-muchos de usuarios se separan en tablas de unión auxiliares.
- **3FN:** no se observa una dependencia transitiva entre atributos no clave en estas tablas: los atributos de usuario dependen de su usuario; los datos de sala, de su sala; los datos de reserva, de la reserva; y los atributos de auditoría, de su evento. Las referencias a otras entidades se almacenan como claves foráneas, no como copias de sus atributos.

### Limitaciones de integridad observadas

- `role` y `status` son `varchar` con opciones controladas por Django, pero no tienen `CHECK` en PostgreSQL. La base por sí sola puede aceptar valores que la aplicación no ofrece.
- `rut` permite `NULL` y tiene `UNIQUE`; PostgreSQL permite múltiples `NULL`. Además, la unicidad semántica tras normalizar formatos de RUT se valida en lógica Django, no con una restricción de la base.
- `reservations_reservation` tiene `CHECK` para que `attendees_count >= 0`, pero no se encontraron restricciones SQL para `start_time < end_time`, cupo frente a capacidad, solapamiento de reservas o unicidad de sala/fecha/horario.
- La prevención concurrente del solapamiento depende de la lógica transaccional de la aplicación. La prueba E2-10 ya existente aprobó sobre PostgreSQL 16; su evidencia se conserva en [`reports/test-run-v5.log`](../test-run-v5.log) y se resume en [`reports/test-report-v5.md`](../test-report-v5.md). La prueba no se vuelve a ejecutar ni se altera en este informe.
- `audit_auditlog.entity_affected` es texto, no una referencia foránea a una entidad concreta; `details` también es texto libre. No hay integridad referencial ni validación estructural de dichos valores.

Estos puntos describen límites de la estructura actual; no se cambiaron modelos ni migraciones para abordarlos.
