# Informe de pruebas — HU08 concurrencia de eliminación

## Resultado

- Suite completa: **91/91 aprobadas**, 0 fallidas, 0 errores y 0 omitidas.
- Base de datos: PostgreSQL 16 aislado en Docker; Django creó y eliminó su base de pruebas.
- Evidencia completa: `reports/test-run-hu08-racefix.log`.
- `collectstatic --noinput`: completado.
- `manage.py check`: sin problemas.
- `makemigrations --check --dry-run`: no detectó cambios.
- Revisión de seguridad: sin hallazgos; verificación de carrera cubierta por las pruebas de PostgreSQL.

## Casos de concurrencia añadidos

1. Eliminación administrativa concurrente con creación de reserva asistida. El usuario creador se elimina solo si la reserva no llega a asociarse; si la reserva se crea, la cuenta y la reserva se conservan.
2. Eliminación administrativa concurrente con registro de No-Show. El usuario se elimina solo si no queda asociado al No-Show; si el registro se realiza, se conserva su cuenta y la referencia de auditoría.

## Integridad de datos y alcance

Las pruebas usaron datos ficticios en una base PostgreSQL temporal local. No se conectó ni modificó la base de producción y no se eliminaron usuarios, salas, reservas ni registros reales. Las evidencias históricas previas permanecen sin modificar.
