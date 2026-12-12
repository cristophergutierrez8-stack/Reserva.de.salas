# Guía de mantenimiento, actualización, recuperación y reversión

## Alcance operativo

El despliegue declarado está en Render: Django 4.2, Python 3.12, Gunicorn, PostgreSQL, WhiteNoise y estáticos reunidos durante el build. El inicio ejecuta `migrate --noinput`, luego el comando `bootstrap_initial_admin` (sin cambios si `INITIAL_ADMIN_BOOTSTRAP` no es `true`) y finalmente Gunicorn. No ejecutar estos procedimientos contra producción sin autorización institucional y ventana de cambio.

## Configuración y secretos

- `SECRET_KEY` es obligatoria; producción la genera Render y `DEBUG=False`.
- `DATABASE_URL` conecta Django a PostgreSQL; no publicar su valor en logs, tickets, terminales compartidos o Git.
- Render debe proporcionar `RENDER_EXTERNAL_HOSTNAME`; Django lo agrega a `ALLOWED_HOSTS`.
- SMTP usa `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` y `DEFAULT_FROM_EMAIL`. No habilitar envío real hasta verificar el proveedor y el remitente.
- El bootstrap de administrador es una operación optativa y limitada a `INITIAL_ADMIN_USERNAME` (por defecto `admin`). Mantener `INITIAL_ADMIN_BOOTSTRAP` desactivado, y no conservar `INITIAL_ADMIN_PASSWORD`, salvo durante el procedimiento de bootstrap autorizado.
- Revisar `render.yaml`, `.env.example` y `.gitignore` cuando cambien variables; no copiar secretos del dashboard a ejemplos.

## Revisión antes de actualizar

1. Confirmar commit, PR aprobados, alcance, plan de reversión y responsable autorizado.
2. Leer los informes de pruebas correspondientes y la [matriz final](../reports/final-traceability-matrix.md); no asumir que una prueba histórica cubre cambios nuevos.
3. Si hay migraciones, revisar cada archivo generado y ejecutar `makemigrations --check --dry-run`, `migrate` y pruebas en una base PostgreSQL aislada restaurada desde respaldo.
4. Generar un respaldo previo conforme a la [validación PostgreSQL](../reports/backup-restore-validation.md) y verificar que se pueda restaurar a una base separada.
5. Confirmar compatibilidad de esquema/código antes de publicar; un deploy de Django ejecuta migraciones durante el arranque.
6. No enviar a Render valores SMTP o credenciales de base en commits o artefactos.

## Actualización/despliegue en Render

El procedimiento concreto de publicación se ejecuta en Render; no forma parte de este cierre ni fue validado contra producción.

1. Seleccionar el commit/branch autorizado para el servicio.
2. Observar el build: instalación de `requirements.txt` y `collectstatic --noinput`.
3. Observar logs de arranque: migraciones deben terminar correctamente antes de Gunicorn. Si fallan, no repetir con cambios improvisados; conservar el error y detener la promoción.
4. Tras el arranque, revisar el estado del servicio y verificar login, assets estáticos y los flujos aprobados en el entorno publicado.
5. Confirmar correo solo con un destinatario de prueba autorizado si SMTP fue configurado.
6. Revisar que `INITIAL_ADMIN_BOOTSTRAP` permanezca desactivado.

El cierre no verificó un dominio ni el panel de Render. Con `DEBUG=False`, la app depende de que Render termine HTTPS y pase `X-Forwarded-Proto=https` desde un proxy confiable; Django redirige HTTP, habilita cookies seguras y envía HSTS de un año. No activar `SECURE_HSTS_INCLUDE_SUBDOMAINS` ni `SECURE_HSTS_PRELOAD` sin inventariar y validar todos los subdominios afectados y la propiedad/elegibilidad del dominio.

## Respaldo PostgreSQL

### Respaldo planificado/operativo

El repositorio no configura respaldos periódicos ni demuestra las capacidades de snapshots/retención del plan Render. Antes de basar recuperación en el proveedor, verificar en el panel o con la documentación vigente el plan, permisos, retención, restauración y ventana/PITR disponible.

Para un respaldo lógico autorizado:

```bash
# DATABASE_URL se inyecta desde un gestor seguro; no escribir el valor en el historial.
pg_dump --format=custom --no-owner --no-acl \
  --file="$BACKUP_FILE" "$DATABASE_URL"
```

Guardar el archivo cifrado, con acceso limitado y retención institucional. Registrar fecha, commit y base objetivo sin copiar el URI. Verificar tamaño/lectura y restaurar en una base separada de pruebas antes de considerar el respaldo utilizable.

### Restauración

Crear primero una base PostgreSQL vacía de destino y proveer `RESTORE_DATABASE_URL` por el canal seguro. Después:

```bash
pg_restore --no-owner --no-acl \
  --dbname="$RESTORE_DATABASE_URL" "$BACKUP_FILE"
DATABASE_URL="$RESTORE_DATABASE_URL" python manage.py migrate --check
```

Completar con las verificaciones de integridad específicas aprobadas por el responsable de datos. No usar `--clean` contra una base con datos sin una autorización explícita y un plan de recuperación. Una restauración sustituye el estado temporalmente recuperado y puede perder transacciones posteriores al respaldo.

La prueba de cierre `reports/backup-restore-validation.md` usó dos bases efímeras y un marcador ficticio; no se conectó a Render ni ejercitó una restauración productiva.

## Reversión de aplicación

1. Si el build o el arranque falla, conservar logs y no anunciar el deploy como saludable.
2. Si el código ya publicado causa una regresión, seleccionar en Render el último deploy conocido como bueno conforme al flujo de rollback de la plataforma, o desplegar el commit autorizado anterior. No se hizo una reversión real durante este cierre.
3. Verificar compatibilidad entre el código anterior y el esquema ya migrado. El rollback de aplicación **no** revierte automáticamente las migraciones aplicadas al arranque.
4. No ejecutar `migrate <app> <migración-anterior>` a ciegas: una migración inversa puede perder datos y causar incompatibilidad. Revisar su operación inversa y migraciones posteriores en una copia de prueba; obtener aprobación y respaldo antes de cualquier reversión de esquema.
5. Si el esquema avanzado no es compatible con el código anterior, no restaurar sobre la única base ni aceptar pérdida de cambios posteriores. Preparar restauración a una base separada, validar integridad, coordinar cambio de conexión y comunicar el punto temporal recuperado.
6. Tras la reversión, verificar servicio, login, estáticos, DB y logs; registrar commit restaurado, migraciones visibles, alcance y acciones pendientes.

## Mantenimiento rutinario

- Mantener dependencias fijadas y revisar avisos de seguridad antes de actualizar; probar cambios en entorno aislado y no introducir paquetes sin justificación.
- Revisar periódicamente disponibilidad de respaldos, integridad de migraciones, errores de arranque, logs de Django/Gunicorn, login bloqueado por django-axes, correos SMTP y consumo del servicio según plan.
- No registrar contraseñas, RUT, tokens, `DATABASE_URL`, `SECRET_KEY` ni contenidos personales en logs o reportes.
- Documentar incidentes y cambios que afecten especificación, reglas, permisos, modelos, migrations, tests o deployment. Mantener matriz y UML coherentes con el código.
- No eliminar datos ni liberar espacio directamente con SQL en producción sin aprobación, respaldo y procedimiento revisado.
