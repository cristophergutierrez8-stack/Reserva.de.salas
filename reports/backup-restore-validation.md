# Validación de respaldo y restauración PostgreSQL

## Alcance y aislamiento

Se ejecutó el procedimiento real con PostgreSQL 16 (`postgres:16-alpine`) en un contenedor efímero publicado únicamente en `127.0.0.1:55436`. Se usaron dos bases temporales: `reserva_validation` y `reserva_restore_validation`. No se conectó a Render, a una base compartida ni a producción.

La única fila de datos agregada manualmente fue el marcador sintético `restore-ok`; el resto de datos fueron esquema y metadatos de migración de la aplicación. No se usaron RUT, nombres, emails ni datos institucionales.

## Procedimiento realizado y resultado

1. En `reserva_validation`, se aplicó `python manage.py migrate --noinput`.
2. Se comprobó `python manage.py migrate --check`.
3. Se creó `validation_marker(id, marker)` y se insertó `(1, 'restore-ok')`.
4. Se produjo un dump custom-format con `pg_dump -Fc`.
5. Se creó la base vacía `reserva_restore_validation` en el mismo servidor PostgreSQL aislado.
6. Se restauró con `pg_restore --no-owner --no-acl`.
7. En ambas bases se consultaron `django_migrations` y `validation_marker`; ambas mostraron **35 migraciones** y `restore-ok`.
8. Se ejecutó `python manage.py migrate --check` contra la base restaurada: PASS, no había migraciones pendientes.

**Resultado:** respaldo/restauración de prueba PASS. Se verificó tanto la recuperación de esquema e historial de migraciones como del marcador de datos. El dump temporal y el contenedor se eliminaron después de la prueba.

## Comandos reproducibles

Ejecutar únicamente con una base autorizada de prueba. Mantener el URI fuera de archivos de shell compartidos, historial y documentación:

```bash
# DATABASE_URL debe apuntar exclusivamente a una base de prueba.
python manage.py migrate --noinput
python manage.py migrate --check

# Respaldo custom-format.
pg_dump --format=custom --no-owner --no-acl \
  --file="$BACKUP_FILE" "$DATABASE_URL"

# Crear previamente una base vacía y asignarle un DATABASE_URL de prueba.
pg_restore --no-owner --no-acl \
  --dbname="$RESTORE_DATABASE_URL" "$BACKUP_FILE"

DATABASE_URL="$RESTORE_DATABASE_URL" python manage.py migrate --check
```

La ejecución registrada usó `docker exec ... pg_dump -Fc -U validation -d reserva_validation` y `pg_restore --no-owner --no-acl`; los nombres, puerto y clave usados eran locales y temporales. El bloque anterior muestra el procedimiento portable recomendado, no una transcripción literal de esa ejecución.

Para validar la restauración de datos funcionales, añadir un marcador ficticio en el origen antes del dump y comprobar el mismo valor en el destino. No restaurar sobre producción para “probar” el procedimiento. La identidad/roles del dueño de la base de destino deben prepararse por separado; se omitieron owner y ACL en esta prueba.

## Límites de aplicación productiva

Esta ejecución valida herramientas y pasos contra PostgreSQL local, **no** verifica snapshots administrados, permisos `pg_dump`/`pg_restore`, retención, PITR, tamaño, tiempos, conexiones externas ni límites del plan de Render. Esas capacidades y el destino de almacenamiento cifrado deben confirmarse en la cuenta/proveedor antes de depender de una recuperación. El blueprint actual declara un plan gratuito y el repositorio no configura una política de backup programada.

Antes de una actualización de producción, generar y verificar un respaldo aprobado fuera de la misma base/servicio; retener la copia según la política institucional y limitar el acceso a su URL/credenciales. Para recuperación, restaurar primero a una base separada y validar migraciones, conteos acordados y funcionamiento antes de cambiar el servicio. Una restauración pierde las escrituras posteriores al punto del respaldo; coordinar ventana y comunicación. Consultar `docs/maintenance-guide.md`.
