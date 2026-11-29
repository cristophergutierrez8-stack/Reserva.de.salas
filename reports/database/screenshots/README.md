# Capturas de PostgreSQL

No fue posible obtener capturas gráficas auténticas en este entorno: no hay servidor gráfico (`DISPLAY` y `WAYLAND_DISPLAY` vacíos) ni utilidad de captura de pantalla/terminal. No se generaron imágenes simuladas.

Se conservó la salida textual original de PostgreSQL en [`../database-verification.log`](../database-verification.log). Incluye `\dt public.*`, `\d+` de `users_user`, `rooms_room`, `reservations_reservation` y `audit_auditlog`, más las consultas completas de restricciones e índices. El DDL reproducible y sin datos está en [`../schema.sql`](../schema.sql).
