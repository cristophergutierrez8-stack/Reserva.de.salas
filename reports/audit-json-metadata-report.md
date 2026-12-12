# Validación: metadatos JSON en AuditLog

## Alcance

Implementación iniciada desde `origin/main` en `ecefef0c172ba2c2adfb5ee2935916570031787d`, rama `feature/audit-json-metadata`. Se añadió `AuditLog.metadata` como `models.JSONField(default=dict, blank=True)` mediante la migración aditiva `audit/0003_auditlog_metadata.py`. Los campos existentes (`details`, usuario, acción, entidad, IP y fecha) no se modifican.

En PostgreSQL 16.16, Django almacena el campo como `jsonb`; se verificó `information_schema.columns.data_type = jsonb`. No se incorporó MongoDB ni otra base de datos: esto es almacenamiento semiestructurado dentro de la base PostgreSQL existente, no una base NoSQL independiente.

## Eventos y consultas

Se agregaron metadatos técnicos a los eventos existentes de autenticación, usuarios, reservas y salas. Incluyen `event_type`, `entity_type` y `entity_id`; los eventos de reserva también incluyen `room_id`. No se añadieron contraseñas, RUT, correos ni nombres de usuario a `metadata`. Los eventos existentes se enriquecen en su escritura original, sin crear registros duplicados.

Ejemplo ejercitado al crear una reserva:

```python
AuditLog.objects.filter(
    metadata__event_type="reservation.created",
    metadata__entity_id=reservation.pk,
    metadata__room_id=room.pk,
).exists()
```

La prueba `ReservationBusinessRulesTests.test_cp04_crear_reserva_valida` verifica tanto el contenido persistido como la consulta por varias claves JSON. Una creación de `AuditLog` sin especificar `metadata` produce `{}`, conservando compatibilidad con los registros y escritores previos.

## Migración y pruebas

Validaciones ejecutadas contra una instancia local aislada de PostgreSQL 16.16:

| Comprobación | Resultado |
|---|---|
| Suite Django (`manage.py test --verbosity=2`) | PASS: 99 pruebas en 56.737 s |
| Consulta JSON por `event_type`, `entity_id` y `room_id` | PASS, cubierta por prueba de reserva |
| Compatibilidad de migración con registro existente | PASS: creado con el estado `audit.0002_initial`; tras aplicar `0003`, acción, entidad y detalles permanecieron iguales y `metadata` quedó como `{}` |
| Tipo de columna PostgreSQL | PASS: `jsonb` |
| `makemigrations --check --dry-run` | PASS: no se detectó drift |
| `manage.py check` | PASS: sin incidencias |
| `git diff --check` | PASS |

Comandos principales (se omiten los valores locales de `SECRET_KEY` y `DATABASE_URL`):

```text
SECRET_KEY=<local> DEBUG=True .venv/bin/python manage.py makemigrations audit
SECRET_KEY=<local> DEBUG=True DATABASE_URL=<PostgreSQL local aislado> .venv/bin/python manage.py test --verbosity=2
SECRET_KEY=<local> DEBUG=True DATABASE_URL=<PostgreSQL local aislado> .venv/bin/python manage.py makemigrations --check --dry-run
SECRET_KEY=<local> DEBUG=True DATABASE_URL=<PostgreSQL local aislado> .venv/bin/python manage.py check
docker exec audit-json-metadata-pg psql ... -c "SELECT data_type FROM information_schema.columns WHERE table_name='audit_auditlog' AND column_name='metadata';"
git diff --check
```

La compatibilidad se comprobó adicionalmente con `MigrationExecutor`: se migró la instancia de prueba al estado anterior, se insertó un registro de auditoría con los campos existentes y se aplicó la migración nueva. El registro y sus valores originales se conservaron.

## Estado

Los cambios y validaciones son locales en la rama indicada. No se desplegó ni fusionó nada. La prueba se ejecutó en una base PostgreSQL temporal, no en producción.
