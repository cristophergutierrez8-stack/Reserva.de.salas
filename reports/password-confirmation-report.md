# Informe técnico: confirmación de contraseña en el registro

## Identificación de la problemática y retroalimentación

El alta administrativa solicitaba una sola contraseña. Un error de digitación podía guardar una contraseña distinta de la que la persona esperaba y no existía una confirmación visual antes de enviar el formulario. La retroalimentación del profesor solicitó incorporar «Confirmar contraseña», comprobar la igualdad, impedir altas con valores vacíos o diferentes y conservar los controles de seguridad existentes.

## Objetivo y alcance

Agregar la confirmación al formulario de creación de usuarios para todos los perfiles admitidos, con validación en navegador y servidor, mensajes claros y controles accesibles para mostrar u ocultar cada valor. La mejora no cambia roles, permisos, reglas de negocio, política de complejidad ni esquema de base de datos. La edición de usuarios mantiene su comportamiento anterior y no exige confirmación.

## Solución implementada

`UserAdminForm` incorpora `password_confirmation` como campo adicional —no como campo del modelo— y lo hace obligatorio solo en altas. La contraseña sigue pasando por `validate_password`; el servidor compara ambos valores antes de guardar. La vista existente utiliza `set_password()`, por lo que se conserva el hash de Django. El frontend muestra un aviso único cuando hay discrepancia y no sustituye la validación del backend.

Cada campo de contraseña tiene un botón independiente con SVG inline, nombre accesible, `aria-controls` y estado `aria-pressed`. El JavaScript alterna el tipo y el icono del campo correspondiente. Los controles se muestran solo durante la creación. No se agregó migración ni columna para la confirmación.

Ejemplo de validación del formulario (`users/forms.py`):

```python
if not self.instance.pk:
    password = cleaned_data.get('password')
    confirmation = cleaned_data.get('password_confirmation')
    if password and confirmation and password != confirmation:
        self.add_error(
            'password_confirmation',
            "Las contraseñas no coinciden.",
        )
```

El campo es obligatorio al crear y el validador de Django permanece activo:

```python
if not self.instance.pk:
    self.fields['password'].required = True
    self.fields['password_confirmation'].required = True
```

## Archivos modificados y referencias relevantes

| Archivo | Cambio |
|---|---|
| `users/forms.py:40-54,56-91` | Campo extra, obligatoriedad en altas, validador existente, igualdad backend y estado accesible de errores. |
| `templates/users/user_form.html:50-99,127-161` | Confirmación, dos botones accesibles con SVG inline y validación/visibilidad frontend. |
| `users/test_password_confirmation.py:1-139` | Siete pruebas nuevas de alta, seguridad, validación y permisos; tres perfiles se cubren con subtests. |
| `scripts/run_ui_evaluation.py:99-100,862-969` | Casos Playwright de validación y visibilidad móvil; evaluación Python compatible con la serie 3.12. |
| `scripts/run_ui_evaluation.py` | Devuelve estado no exitoso si hay casos fallidos o con error, además de informar el resultado. |
| `users/tests.py`, `users/test_eval2_security.py`, `users/test_eval2_validation.py`, `users/test_inc002_rut_regression.py`, `users/test_rut_compatibility_regression.py` | Fixtures de altas existentes actualizados para enviar confirmación, sin eliminar pruebas. |
| `specs/001-reserva-salas/spec.md`, `plan.md`, `tasks.md` | Requisito y plan actualizados para el cambio solicitado. |
| `docs/authentication.md` | Documentación de confirmación, validación y almacenamiento mediante hash. |
| `reports/traceability-matrix.md` | Trazabilidad de CP23 a este informe. |

## Comparación antes y después

| Aspecto | Antes | Después |
|---|---|---|
| Alta | Un campo de contraseña. | Contraseña y confirmación requerida. |
| Contraseñas distintas | No había campo para detectar el error. | Mensaje «Las contraseñas no coinciden.» y alta rechazada en cliente y servidor. |
| Confirmación vacía o ausente | No aplicaba. | El navegador y el formulario Django impiden crear la cuenta. |
| Políticas y persistencia | Validadores y hash de Django existentes. | Se conservan; el campo auxiliar no se persiste ni requiere migración. |
| Visibilidad | Campo enmascarado sin control por campo. | Controles accesibles independientes; no afectan el otro campo. |
| Edición y autorización | Flujo existente. | Sin cambios: edición no exige confirmación y crear usuarios permanece restringido a Administración. |

## Protocolo de pruebas y resultados

Se ejecutaron las pruebas localmente con datos ficticios y bases aisladas; no se realizaron solicitudes contra producción ni se desplegó la aplicación.

### Django

- **Ejecución final:** 98 pruebas; 98 aprobadas, 0 fallidas, 0 omitidas.
- **Base:** PostgreSQL 16 en contenedor local aislado, puerto 5433.
- **Baseline observado antes de implementar:** 91 pruebas con SQLite; 88 aprobadas, 0 fallidas y 3 omitidas por requerir bloqueo de filas. La comparación de omisiones debe considerar que la ejecución final utilizó PostgreSQL.
- **Cobertura nueva:** contraseñas iguales y válidas para alumno, Secretaría y Administración; discrepancia; confirmación ausente y vacía; ambos campos vacíos; política de complejidad; rechazo de alta sin crear usuario; hash de Django; ausencia del campo en el modelo; envío HTTP directo que evita JavaScript; permiso existente.

### Playwright

- **Ejecución final:** 50 casos; 50 aprobados, 0 fallidos, 0 errores, 0 omitidos.
- **Casos nuevos de contraseña:** discrepancia/confirmación vacía; visibilidad independiente, nombres y estados accesibles y viewport móvil de 390 × 844 sin desbordamiento horizontal.
- **Regresiones:** los demás casos funcionales, responsive, RUT y autenticación del runner se ejecutaron en la misma corrida.
- **Comparación:** el runner documenta una referencia histórica de 46 casos v3 y 50 casos v4 en esta ejecución. La referencia histórica de 48 aprobados mencionada en la evaluación anterior no coincide con la base v3 utilizada por este runner; no se presenta como comparación directa.

**Resultado conjunto:** 148 ejecuciones (98 Django + 50 Playwright), 148 aprobadas, 0 fallidas, 0 omitidas. Las pruebas corresponden a dos suites distintas y se reportan también por separado para evitar confundirlas.

### Comprobaciones adicionales

- `makemigrations --check --dry-run`: sin cambios detectados; no se requiere migración.
- `python -m compileall -q users scripts/run_ui_evaluation.py`: correcto.
- `git diff --check`: correcto.
- Comprobación del sistema Django: sin incidencias.

### Comandos utilizados

```bash
# Suite Django sobre PostgreSQL 16 local aislado
DATABASE_URL=postgresql://<usuario-de-prueba>:<clave-local>@127.0.0.1:5433/reserva_password_test \
SECRET_KEY=<clave-local-de-pruebas> DEBUG=True \
.venv/bin/python manage.py test --verbosity=1

# Suite Playwright; crea su base SQLite temporal y datos sintéticos
SECRET_KEY=<clave-local-de-pruebas> DEBUG=True \
.venv/bin/python scripts/run_ui_evaluation.py --version v4

# Esquema, sintaxis y espacios
SECRET_KEY=<clave-local-de-pruebas> DEBUG=True \
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python -m compileall -q users scripts/run_ui_evaluation.py
git diff --check
```

El informe omite valores de credenciales. PostgreSQL y SQLite fueron locales/temporales; no se utilizaron datos personales reales.

### Evidencias visuales

- Antes: `reports/screenshots/desktop/20261128-inc002-before-rut-user-form.png`.
- Después, discrepancia y aviso: `reports/screenshots/desktop/20261212-133743-UI-PASSWORD-01-confirmation-mismatch.png`.
- Después, controles y vista móvil: `reports/screenshots/mobile/20261212-133743-UI-PASSWORD-02-visibility-mobile.png`.

Las capturas posteriores se generaron en la ejecución Playwright final. No se conservaron las capturas ajenas a esta mejora.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Omitir JavaScript mediante una solicitud directa. | La obligatoriedad, igualdad y política se verifican en el formulario Django; hay pruebas de POST directo. |
| Almacenar texto claro o confirmación. | El flujo existente guarda usando `set_password()`; el campo auxiliar no pertenece al modelo. Pruebas comprueban hash y ausencia del campo. |
| Alterar perfiles o permisos al extender el alta. | Se verifican los tres perfiles válidos y que Secretaría no pueda crear usuarios; no se cambió la autorización. |
| Exponer temporalmente los valores al alternar visibilidad. | Cada botón controla solo su propio campo, informa su estado accesiblemente y permite volver a enmascararlo. |
| Regresión visual en pantalla pequeña. | Playwright verifica viewport móvil y ausencia de scroll horizontal; la evidencia se conserva. |
| Diferencias del entorno de pruebas. | Las suites se ejecutaron aisladas; el informe distingue SQLite del baseline y PostgreSQL de la ejecución final. |

## Relación con criterios INACAP

| Criterio | Evidencia de cumplimiento |
|---|---|
| **3.1.1.1. Funcionalidad de interfaces** | Campo de confirmación, validación, mensajes y toggles probados en navegador. |
| **3.1.1.2. Lineamientos estéticos y funcionales** | Se reutiliza el formulario Bootstrap existente; controles consistentes, independientes y responsive. |
| **3.1.3.5. Patrones de seguridad** | Validación en backend, validadores de Django, hash existente y campo auxiliar no persistido. |
| **3.1.4.8. Documentación de implementación** | Este informe documenta solución, alcance, evidencia, pruebas y commit. |
| **3.1.5.9. Cobertura del plan de pruebas** | Casos positivos, negativos, permisos, bypass del cliente, hash y responsive. |
| **3.1.5.10. Ejecución del protocolo de pruebas** | Se completaron las suites Django y Playwright en entornos aislados. |
| **3.1.5.11. Validación de resultados** | Las 98 pruebas Django y los 50 casos UI finalizaron aprobados. |
| **3.1.6.12. Comparación de resultados** | Se comparan baseline local y resultados finales con sus diferencias de motor y cantidad explícitas. |
| **4.1.2.2. Funcionalidad y características del proyecto** | El alta ahora previene errores de digitación sin cambiar funciones previas de usuarios. |

## Conclusiones

La confirmación queda aplicada a todas las altas de perfiles permitidos, validada en cliente y servidor, y no se guarda en la base de datos. Se mantuvieron los validadores, el hash de Django, los permisos y el flujo de edición. La verificación final no detectó fallos en las suites ejecutadas ni cambios de esquema.

**Commit de implementación:** `bbe1f4904080c9c8d9243b2597ff5b35fc91e959` (`feat(users): require password confirmation on account creation`). El informe y sus dos capturas se entregan en un commit posterior.
