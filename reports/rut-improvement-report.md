# Informe de mejora — INC-002: validación del RUT

## Alcance y estado

- **Rama:** `fix/rut-validation`, creada desde `eval/automated-test-baseline`.
- **Incidencia:** INC-002, validación y consistencia del RUT al registrar, editar y buscar alumnos.
- **Estado:** corregida y verificada en esta rama; no desplegada. Las pruebas históricas con aserciones incompatibles se conservaron y se describen abajo.
- **Entorno:** Python 3.12.10, SQLite aislado en memoria para Django y SQLite temporal para Playwright. No se conectó a Render ni a producción.

## Problema y causa identificada

El registro aceptaba RUT en distintos formatos y no imponía uniformemente su presencia, formato canónico, dígito verificador módulo 11 ni unicidad semántica. Por ello, un mismo RUT podía representarse con puntos, con `k`/`K` o en formatos inválidos y no necesariamente coincidir en la validación del formulario y en la búsqueda de reservas asistidas.

## Retroalimentación interna recibida

- David Castañeda: apreciación general favorable de la aplicación.
- Constanza Gutiérrez: apreciación general favorable de la aplicación.
- Cristopher Gutiérrez: identificó que el formulario de registro permite ingresar el RUT en diferentes formatos, lo que puede generar inconsistencias y duplicidad de usuarios.

No se agregan puntuaciones, citas ni respuestas de encuesta que no hayan sido proporcionadas.

## Solución implementada

- Se agregó una utilidad compartida para validar el formato sin puntos, comprobar módulo 11, normalizar `k` a `K` y obtener claves de comparación que reconocen representaciones heredadas con puntos.
- Las validaciones se aplican en backend al crear y editar alumnos; la validación de modelo también exige RUT válido para alumnos.
- La búsqueda de reservas asistidas ahora reconoce el RUT canónico y representaciones heredadas equivalentes, sin modificar esos registros en bloque.
- Los formularios muestran la indicación solicitada y errores comprensibles para campos vacíos, formato/dígito incorrecto y duplicados.
- Se actualizaron exclusivamente los datos ficticios del runner UI que debían satisfacer la nueva validación. Se agregaron seis pruebas de regresión en un archivo separado; las pruebas originales y sus aserciones no se editaron.
- No se generó migración de esquema ni se normalizaron datos persistidos.

## Archivos modificados

**Aplicación, limitados a la incidencia RUT**

- `users/rut.py` (nuevo): reglas compartidas de validación y comparación.
- `users/models.py`: validación de RUT al validar el modelo y prevención de duplicados equivalentes.
- `users/forms.py`: validación backend, conversión de `k` y mensajes.
- `reservations/forms.py`, `reservations/views.py`: validación y búsqueda asistida consistente.
- `templates/users/user_form.html`, `templates/reservations/assisted_reservation_form.html`: instrucciones y errores del campo.

**Pruebas, runner y evidencias**

- `users/test_inc002_rut_regression.py` (nuevo): seis regresiones independientes.
- `performance/seed_ui_data.py`: RUT ficticios válidos y un registro heredado ficticio para probar la búsqueda.
- `scripts/run_ui_evaluation.py`: cuatro casos UI adicionales para registro, edición, validación y búsqueda asistida.
- `.gitignore`: excepción para conservar `reports/ui-test-run-v3.log`.
- `reports/test-report-v4.md`, `reports/test-run-v4.log`.
- `reports/ui-test-report-v3.md`, `reports/ui-test-results-v3.csv`, `reports/ui-test-run-v3.log`.
- Capturas UI nuevas bajo `reports/screenshots/{desktop,notebook,tablet,mobile}/`.
- Evidencia previa conservada en `reports/inc-002-before/` y en la captura anterior referenciada abajo.

## Evidencia visual antes y después

Capturas tomadas con el navegador de evaluación y datos ficticios:

**Antes de la corrección**

![Formulario de usuario antes de INC-002](screenshots/desktop/20261128-inc002-before-rut-user-form.png)

**Después de la corrección**

![Errores de validación RUT después de INC-002](screenshots/desktop/20261128-193339-UI-RUT-01-validation-errors.png)

La ejecución UI v3 incluye **46 casos ejecutados y aprobados, 0 fallidos, 0 errores, 0 omitidos y 71 capturas**. Se validaron los cuatro casos RUT añadidos junto con escenarios funcionales y responsive. El informe y el CSV detallan resultados, dimensiones, observaciones y rutas de evidencia. Es una inspección automatizada; no se presenta como evaluación de usuarios reales.

## Resultados de pruebas

| Ejecución | Planificadas | Aprobadas | Fallidas | Errores | Omitidas | Aprobación entre ejecutadas |
|---|---:|---:|---:|---:|---:|---:|
| Suite original, antes del cambio (SQLite) | 56 | 48 | 7 | 0 | 1 | 87,27 % (48/55) |
| Suite original, después del cambio (SQLite) | 56 | 49 | 6 | 0 | 1 | 89,09 % (49/55) |
| Regresiones nuevas INC-002 | 6 | 6 | 0 | 0 | 0 | 100 % |
| UI v3 | 46 | 46 | 0 | 0 | 0 | 100 % |

En la suite original la aprobación subió en una prueba; el porcentaje usa únicamente pruebas ejecutadas y no incluye la omitida. De los seis fallos actuales de la suite original, tres son expectativas históricas que contradicen el requisito nuevo: E2-04 y dos altas con RUT punteado. Las otras tres son E2-08 (INC-003), E2-11 y E2-12 (INC-004), que no se corrigieron. E2-10 se omitió porque SQLite no ofrece el bloqueo de filas requerido. Las seis nuevas regresiones RUT sí aprobaron.

La ejecución histórica de 56 casos en PostgreSQL documentada en `reports/test-report-v3.md` registró 49 aprobadas y 7 fallidas. No se combina estadísticamente con la comparación SQLite por ser distinto el motor.

`manage.py check` terminó sin errores y `makemigrations --check --dry-run` no encontró cambios de esquema. El detalle individual de las pruebas está en `reports/test-report-v4.md` y el registro completo en `reports/test-run-v4.log`.

## Integridad de los datos existentes

No se accedió a la base real y, por tanto, no se puede afirmar cuántos usuarios existentes tienen RUT inválidos o duplicados. No se eliminó ni se alteró automáticamente ningún registro real. La comparación con formatos heredados se probó solo con datos ficticios en SQLite aislado. Antes de una eventual normalización de datos se requiere un inventario de solo lectura sobre una copia autorizada, revisar cada conflicto y acordar el tratamiento manual; esta tarea no forma parte de este cambio.

## Incidencias no abordadas

- **INC-003:** E2-08 sigue fallida; no se modificó la regla de regularidad.
- **INC-004:** E2-11 y E2-12 siguen fallidas; no se modificó el bloqueo de autenticación.
- **INC-005:** permanece pendiente según su evidencia anterior; no se re-evaluó.
- **E2-10:** limitación técnica de SQLite para la prueba de concurrencia; no se ejecutó PostgreSQL en esta etapa.

Los resultados históricos y sus archivos se conservaron. No se modificó `main`, no se desplegó la aplicación y no se cambió ninguna funcionalidad ajena a INC-002.
