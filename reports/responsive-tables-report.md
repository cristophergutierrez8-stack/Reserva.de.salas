# Informe de mejora responsive de tablas

- **Rama:** `feature/responsive-tables`
- **Base:** `main` actualizado en `aa3a9a480bdb8b1db59170ea112e304981cf258a`
- **Motivo:** observación del profesor de INACAP: las tablas obligaban a desplazarse horizontalmente en celulares.

## Cambio

Las nueve tablas declaradas en las plantillas de reservas, usuarios, salas, No-Show, reportes y auditoría ahora incluyen rótulos por celda. Bajo 576 px se muestran como tarjetas apiladas; el encabezado tabular se conserva accesible y los valores/acciones se mantienen. En escritorio el CSS no transforma las tablas, sus datos y acciones no cambian. Se conservaron las comprobaciones de permisos existentes y no se modificaron reglas de negocio, modelos ni migraciones.

También se conservó el formulario de alta de usuarios y su confirmación de contraseña. El cambio no toca `templates/users/user_form.html`.

## Evidencia visual

Las capturas “antes” se obtuvieron en la versión base, antes de modificar el código. En ellas las columnas siguientes quedan cortadas dentro del contenedor. Las capturas “después” corresponden a la ejecución Playwright final a 390×844:

| Vista | Antes | Después |
|---|---|---|
| Administración de usuarios | [Móvil, antes](screenshots/mobile/20261212-responsive-before-users-mobile.png) | [Móvil, después](screenshots/mobile/20261212-responsive-after-users-mobile.png) |
| Historial de reservas | [Móvil, antes](screenshots/mobile/20261212-responsive-before-reservations-mobile.png) | [Móvil, después](screenshots/mobile/20261212-responsive-after-reservations-mobile.png) |

## Validación

| Comprobación | Resultado |
|---|---|
| Suite Django, PostgreSQL 16 aislado en Docker | **98/98 aprobadas**, 0 fallidas, 0 omitidas; 56.784 s. |
| Suite Playwright `--version v5` | **54/54 aprobadas**, 0 fallidas, 0 errores, 0 omitidas; 58.5 s. |
| Caso `RSP-mobile-TABLE-CARDS`, 390×844 | 7/7 tablas pobladas en las vistas evaluadas usan tarjetas; 335/335 celdas tienen rótulos; 7/7 carecen de overflow horizontal. |
| Caso `RSP-desktop-TABLE-CARDS`, 1920×1080 | 7/7 tablas conservan `display: table`. |
| Casos `TABLE-CARDS` de notebook/tablet | 7/7 tablas conservan presentación tabular. |
| `manage.py check` | Sin incidencias. |
| `makemigrations --check --dry-run` | `No changes detected`. |
| `git diff --check` | Sin errores. |

La suite Playwright final incluye los 16 casos funcionales, cuatro regresiones de RUT, dos casos de autenticación y 32 comprobaciones responsive en cuatro viewports. Las validaciones de creación de usuarios, confirmación de contraseña y controles existentes permanecieron dentro de la ejecución.

La primera corrida exploratoria de `--version v5` omitía seis casos históricos de regresión RUT/autenticación. Se corrigió la selección del runner para conservarlos en v5 y se repitió la suite completa; los resultados anteriores no se contabilizan como resultado final.

## Comandos ejecutados

```bash
git fetch origin main
git switch -c feature/responsive-tables main

python manage.py collectstatic --noinput --verbosity 0
DATABASE_URL=postgresql://<usuario-de-prueba>:<clave-temporal>@127.0.0.1:5433/reserva_responsive_test \
  SECRET_KEY=<clave-temporal> DEBUG=True \
  python manage.py test --verbosity=1
SECRET_KEY=<clave-temporal> DEBUG=True \
  python scripts/run_ui_evaluation.py --version v5
SECRET_KEY=<clave-temporal> DEBUG=True python manage.py check
SECRET_KEY=<clave-temporal> DEBUG=True \
  python manage.py makemigrations --check --dry-run
git diff --check
```

Las pruebas usaron datos ficticios y bases aisladas locales. No se consultó ni modificó producción. No se inició un despliegue.

## Archivos cambiados

- `static/portal.css`
- Tablas en `templates/reservations/`, `templates/users/` y `templates/rooms/`
- Tablas en `templates/audit/`
- `scripts/run_ui_evaluation.py`
- Cuatro capturas antes/después en `reports/screenshots/mobile/`

## Resultado

La observación se resuelve en móvil sin alterar la presentación tabular de escritorio. Las pruebas Django y Playwright finalizaron aprobadas; no se requieren cambios de base de datos.
