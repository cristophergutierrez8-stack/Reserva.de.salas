# Informe de regresión — mensajes de RUT inválido

## Alcance

- **Base:** `main` actualizado.
- **Rama:** `feature/rut-validation-fix`.
- **Entorno:** SQLite temporal local y cuenta/datos ficticios; no se usó una base productiva.
- **Estado:** corrección verificada; sin despliegue.

## Reproducción antes del cambio

Se envió `12345678-4` en el alta administrativa de un alumno. El formulario mostró tres errores para el mismo campo: el mensaje correcto de dígito verificador y dos copias de «El RUT es obligatorio para alumnos». La validación del formulario añadía obligatoriedad y el modelo repetía esa regla; además, al fallar la limpieza del campo el modelo recibía un valor vacío.

![Formulario de usuario antes del cambio: tres mensajes para el RUT](screenshots/rut-validation-before.png)

## Cambio

`UserAdminForm` ahora limpia espacios del RUT y deja que la validación del modelo aplique formato, dígito verificador, normalización, obligatoriedad y unicidad semántica. Se eliminó la comprobación de obligatoriedad duplicada del formulario. No se modificaron el validador compartido, las reglas de negocio ni las autorizaciones.

La prueba de regresión de registro ahora exige exactamente una aparición del error esperado en cada caso inválido (vacío, formato, dígito verificador y caracteres) y que un RUT no vacío inválido no reciba también el mensaje de obligatorio.

## Resultados después del cambio

- **Django, suite completa:** `Ran 99 tests`; `OK (skipped=3)`.
- **Django, regresiones RUT focalizadas:** 6 pruebas; todas aprobadas.
- **Django, `manage.py check`:** sin errores.
- **Playwright, formulario real:** tras enviar `12345678-4`, el formulario mostró exactamente «El dígito verificador del RUT no es válido.»; cero errores visibles de obligatoriedad.
- **Persistencia:** el envío inválido mantuvo el formulario y no creó la cuenta.

![Formulario de usuario después del cambio: un único mensaje de dígito verificador](screenshots/rut-validation-after.png)

El navegador registró cuatro errores de carga de recursos externos (`fonts.googleapis.com` y `cdn.jsdelivr.net`) por falta de resolución DNS en el entorno. Esto afectó estilos/iconos externos, no el envío ni la validación del formulario; las capturas muestran el resultado funcional observado.

## Compatibilidad conservada

La comprobación del dígito verificador y normalización siguen en `users.rut`/`User.clean()`. La suite completa incluye las regresiones de permisos y contraseña de usuarios y las mejoras responsive y de auditoría incorporadas por los PR #5, #6 y #7; no se cambiaron sus implementaciones.
