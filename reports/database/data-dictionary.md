# Diccionario de datos PostgreSQL

Estructura obtenida de `psql \d+` tras migrar con Django sobre PostgreSQL 16.16. `NN` indica `NOT NULL`; `Sí`/`No` en la columna PK/FK/UQ indica participación en la restricción correspondiente. Los valores predeterminados de modelos Django no equivalen necesariamente a defaults SQL: aparte de la identidad de `id`, no se registran defaults de servidor en las cuatro tablas.

## `users_user` — Usuario

| Atributo | Tipo PostgreSQL | Longitud | NN | PK | FK | UQ / observación |
|---|---|---:|:---:|:---:|---|---|
| `id` | `bigint` | — | Sí | Sí | — | Identity, generado por defecto |
| `password` | `character varying` | 128 | Sí | No | — | Hash de contraseña |
| `last_login` | `timestamp with time zone` | — | No | No | — | — |
| `is_superuser` | `boolean` | — | Sí | No | — | — |
| `username` | `character varying` | 150 | Sí | No | — | UQ |
| `first_name` | `character varying` | 150 | Sí | No | — | — |
| `last_name` | `character varying` | 150 | Sí | No | — | — |
| `email` | `character varying` | 254 | Sí | No | — | — |
| `is_staff` | `boolean` | — | Sí | No | — | — |
| `is_active` | `boolean` | — | Sí | No | — | — |
| `date_joined` | `timestamp with time zone` | — | Sí | No | — | — |
| `rut` | `character varying` | 12 | No | No | — | UQ; nullable |
| `role` | `character varying` | 20 | Sí | No | — | Opciones validadas por Django; sin `CHECK` |
| `is_regular_student` | `boolean` | — | Sí | No | — | — |
| `blocked_until` | `timestamp with time zone` | — | No | No | — | — |

**Restricciones:** PK `users_user_pkey (id)`; UQ `users_user_rut_key (rut)` y `users_user_username_key (username)`. `rut` nullable y único admite varios `NULL` en PostgreSQL.

**Índices:** PK/únicos anteriores; `users_user_rut_f091af2a_like` sobre `rut varchar_pattern_ops` y `users_user_username_06e46fe6_like` sobre `username varchar_pattern_ops` (no únicos).

**Relaciones entrantes:** auditoría por `audit_auditlog.user_id`; reservas por `student_id`, `created_by_id` y opcionalmente `noshow_registered_by_id`; administración por `django_admin_log.user_id`; uniones de grupo y permisos por `users_user_groups.user_id` y `users_user_user_permissions.user_id`.

## `rooms_room` — Sala

| Atributo | Tipo PostgreSQL | Longitud | NN | PK | FK | UQ / observación |
|---|---|---:|:---:|:---:|---|---|
| `id` | `bigint` | — | Sí | Sí | — | Identity, generado por defecto |
| `name` | `character varying` | 100 | Sí | No | — | UQ |
| `code` | `character varying` | 20 | Sí | No | — | UQ |
| `capacity` | `integer` | — | Sí | No | — | `CHECK (capacity >= 0)` |
| `description` | `text` | Sin límite declarado | Sí | No | — | — |
| `is_active` | `boolean` | — | Sí | No | — | — |
| `created_at` | `timestamp with time zone` | — | Sí | No | — | — |
| `updated_at` | `timestamp with time zone` | — | Sí | No | — | — |

**Restricciones:** PK `rooms_room_pkey (id)`; UQ `rooms_room_name_key (name)` y `rooms_room_code_key (code)`; CHECK `rooms_room_capacity_check`.

**Índices:** PK/únicos anteriores; `rooms_room_code_96ee11a0_like` (`code varchar_pattern_ops`) y `rooms_room_name_ee62aac2_like` (`name varchar_pattern_ops`), ambos no únicos.

**Relación entrante:** `reservations_reservation.room_id` referencia `rooms_room.id`.

## `reservations_reservation` — Reserva

| Atributo | Tipo PostgreSQL | Longitud | NN | PK | FK | UQ / observación |
|---|---|---:|:---:|:---:|---|---|
| `id` | `bigint` | — | Sí | Sí | — | Identity, generado por defecto |
| `date` | `date` | — | Sí | No | — | — |
| `start_time` | `time without time zone` | — | Sí | No | — | — |
| `end_time` | `time without time zone` | — | Sí | No | — | — |
| `attendees_count` | `integer` | — | Sí | No | — | `CHECK (attendees_count >= 0)` |
| `status` | `character varying` | 20 | Sí | No | — | Opciones validadas por Django; sin `CHECK` |
| `noshow_registered_at` | `timestamp with time zone` | — | No | No | — | — |
| `created_at` | `timestamp with time zone` | — | Sí | No | — | — |
| `updated_at` | `timestamp with time zone` | — | Sí | No | — | — |
| `created_by_id` | `bigint` | — | Sí | No | `users_user.id` | — |
| `noshow_registered_by_id` | `bigint` | — | No | No | `users_user.id` | Nullable |
| `room_id` | `bigint` | — | Sí | No | `rooms_room.id` | — |
| `student_id` | `bigint` | — | Sí | No | `users_user.id` | — |

**Restricciones:** PK `reservations_reservation_pkey (id)`; CHECK `reservations_reservation_attendees_count_check`; FKs `reservations_reserva_created_by_id_c9002bab_fk_users_use`, `reservations_reserva_noshow_registered_by_c5259718_fk_users_use`, `reservations_reservation_room_id_f7d9ba76_fk_rooms_room_id` y `reservations_reservation_student_id_8ff232f7_fk_users_user_id`. No hay restricción UNIQUE de sala, fecha y horario.

**Índices:** PK y `reservations_reservation_created_by_id_c9002bab`, `reservations_reservation_noshow_registered_by_id_c5259718`, `reservations_reservation_room_id_f7d9ba76` y `reservations_reservation_student_id_8ff232f7` (índices B-tree de las FKs). No se observaron índices sobre `date`, `start_time`, `end_time` ni `status`.

**Relaciones:** N:1 con sala; N:1 con usuario alumno; N:1 con usuario creador; N:1 opcional con usuario que registró el no-show.

## `audit_auditlog` — Auditoría

| Atributo | Tipo PostgreSQL | Longitud | NN | PK | FK | UQ / observación |
|---|---|---:|:---:|:---:|---|---|
| `id` | `bigint` | — | Sí | Sí | — | Identity, generado por defecto |
| `action` | `character varying` | 255 | Sí | No | — | — |
| `entity_affected` | `character varying` | 255 | Sí | No | — | Texto, no FK |
| `details` | `text` | Sin límite declarado | Sí | No | — | Texto libre |
| `ip_address` | `inet` | — | No | No | — | — |
| `created_at` | `timestamp with time zone` | — | Sí | No | — | — |
| `user_id` | `bigint` | — | No | No | `users_user.id` | Nullable |

**Restricciones:** PK `audit_auditlog_pkey (id)`; FK `audit_auditlog_user_id_c1cca96c_fk_users_user_id`.

**Índices:** `audit_auditlog_pkey` y `audit_auditlog_user_id_c1cca96c` (B-tree sobre `user_id`).

**Relación:** N:1 opcional con usuario ejecutor; borrar un usuario usa `SET_NULL` en la lógica Django.

## Integridad y efectos de ORM

Las cuatro PK son `bigint` autogeneradas con identidad. Las FKs registradas en PostgreSQL son `DEFERRABLE INITIALLY DEFERRED`. En las restricciones observadas, `NOT NULL` se aplica también a los `TextField` con `blank=True` (`description` y `details`): `blank` afecta validación de formularios, no nulabilidad de la columna.

Los `PositiveIntegerField` se implementaron como `integer` más CHECK no negativo. Las opciones de `role` y `status`, el llenado automático de marcas de tiempo, la normalización semántica del RUT y las reglas de disponibilidad de reservas no se traducen en restricciones SQL adicionales en esta estructura.
