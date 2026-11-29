# Historial de cambios de requerimientos

## INC-004 / RF01 / CP02 — alcance del bloqueo de autenticación

| Versión | Requerimiento | Alcance de bloqueo | Umbral y duración | Estado |
|---|---|---|---|---|
| Anterior, registrado en la evaluación inicial | Bloqueo de dirección IP después de intentos fallidos | Dirección IP, independientemente de la cuenta | Tres fallos; 60 minutos | Histórico; reemplazado |
| Actualizado, 2026-11-28 | Bloqueo de la combinación de nombre de usuario y dirección IP tras fallos consecutivos | Sólo la pareja `(username, ip_address)` | Tres fallos consecutivos; 60 minutos | Vigente para esta evaluación |

**Justificación del cambio:** en una institución educativa numerosos alumnos y funcionarios pueden compartir una misma IP pública. Un bloqueo únicamente por IP podría afectar el acceso de otras cuentas válidas. El nuevo alcance reduce ese impacto sin bloquear toda la red institucional.

**Criterios vigentes:** la tercera autenticación fallida bloquea la pareja; la pareja permanece bloqueada incluso si se presenta después una contraseña correcta; al cumplirse 60 minutos el acceso se restablece; una autenticación correcta previa a un bloqueo reinicia el contador; otras cuentas en la misma IP y la misma cuenta desde otra IP no se bloquean por esa pareja. No se confía en encabezados de IP controlables por el cliente.

**Historial conservado:** E2-11/E2-12 y cualquier informe anterior mantienen su resultado original frente al criterio que evaluaban. La expectativa IP-global deja de ser el criterio vigente y se reemplaza por los casos independientes SEG-01 a SEG-15. No se modifican las pruebas históricas.

**Riesgo residual:** un atacante puede repartir intentos sobre la misma cuenta desde distintas IP. Medidas complementarias para evaluación futura: MFA, detección de credenciales comprometidas, alertas y rate limiting adicional por cuenta con ventanas progresivas o CAPTCHA adaptativo; evitar bloqueos generales que perjudiquen a usuarios legítimos.

**Proxy e IP:** Axes recibe sólo `REMOTE_ADDR` (`AXES_IPWARE_META_PRECEDENCE_ORDER = ('REMOTE_ADDR',)`). `X-Forwarded-For` y demás cabeceras no confiables no pueden elegirse por un cliente para variar la clave de bloqueo. La verificación de cuál IP de usuario final establece el proxy público requiere probar la infraestructura de despliegue; no se consulta ni modifica producción en esta evaluación.

## Reserva directa — autorización y condición de alumno regular

La revisión del criterio E2-08 confirmó que RF02 exige validar la condición de alumno regular para reservas asistidas por Secretaría; no establece esa comprobación en reservas directas. La política operativa confirmada el 2026-11-29 es que solo Administración crea las cuentas de alumnos, verifica su regularidad usando la nómina institucional y desactiva la cuenta si el alumno deja de estar habilitado. Por ello, las reservas directas requieren sesión autenticada, rol Alumno, cuenta activa y ausencia de bloqueo; no repiten la verificación de regularidad. Se mantiene la comprobación de alumno activo y regular para la reserva asistida.

No se amplía RF02 ni se añade una condición de regularidad a las reservas directas. La prueba E2-08 fue actualizada para reflejar este alcance; la expectativa y el resultado fallido de la ejecución v5 permanecen conservados en `reports/test-report-v5.md` y `reports/test-run-v5.log`.

## HU08 / RF20 — Eliminación y desactivación de usuarios

Por solicitud del usuario del proyecto (2026-11-29), solo Administración puede eliminar cuentas y no puede eliminar la cuenta con la que inició sesión. La eliminación definitiva se permite únicamente cuando no hay reservas ni otros registros de negocio asociados. Si existe ese historial, la operación de eliminación se rechaza y se ofrece desactivar la cuenta. La eliminación, la creación de reservas y el registro de No-Show se serializan mediante bloqueos de usuario; No-Show adquiere primero el bloqueo del actor. Las entradas de auditoría se conservan y no bloquean por sí solas la eliminación; RUT y sus validaciones no cambian.
