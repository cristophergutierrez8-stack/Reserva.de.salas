# Especificación — Sistema de Reserva de Salas

## 1. Objetivo
Construir un sistema web responsive para gestionar reservas de salas en una institución educativa.

## 2. Problema
El proceso actual se realiza mediante correo electrónico y Excel, dificultando la consulta de disponibilidad, los controles automáticos y la prevención de conflictos.

## 3. Alcance MVP
### Incluido
Autenticación; roles/permisos; disponibilidad; creación de reservas; reglas de negocio; cancelación; historial; reserva asistida por Secretaría; gestión básica de salas; reportes; No-Show; bloqueo de 3 días; auditoría.

### Fuera del MVP
Aplicación móvil nativa; integración obligatoria con sistema académico existente; WhatsApp como dependencia obligatoria; integraciones externas no definidas.

## 4. Requisitos
- RF01: autenticación.
- RF02: validación de alumno regular para reserva asistida.
- RF03: consulta de disponibilidad por fecha.
- RF04: capacidad y características de sala.
- RF05: creación de reserva. La reserva directa requiere una sesión autenticada de un usuario activo con rol Alumno y sin bloqueo vigente; la condición de alumno regular se verifica en la reserva asistida (RF02).
- RF06: prevención de conflicto sala/fecha/hora.
- RF07: validación de capacidad.
- RF08: máximo 2 reservas diarias.
- RF09: prevención de solapamiento/consecutividad.
- RF10: cancelación.
- RF11: regla de 24 horas.
- RF12: historial.
- RF13: enviar confirmación por correo después de crear satisfactoriamente una reserva, cuando el alumno tenga una dirección válida. SMTP se configura mediante variables de entorno.
- RF14: reportes para Secretaría y Administración con filtros por fecha y sala; mostrar reservas por estado, sala y período, bloqueos vigentes y horas de reservas confirmadas. Las horas reservadas no representan porcentaje de ocupación porque no se definen horarios de disponibilidad por sala.
- RF15: gestión de salas.
- RF16: gestión de usuarios y permisos, exclusiva de Administración. Al crear una cuenta, Administración debe confirmar la contraseña; el servidor valida que ambas entradas coincidan y aplica los validadores existentes de Django. La confirmación es transitoria y no se almacena.
- RF17: registro de No-Show.
- RF18: bloqueo temporal de 3 días.
- RF19: cada reserva individual tiene una duración máxima de 1 hora. Esta regla se valida en backend para reservas directas y asistidas.
- RF20: Administración puede eliminar definitivamente cuentas sin reservas ni registros de negocio asociados. Si existen reservas o historial de negocio, la eliminación definitiva se bloquea y se ofrece desactivar la cuenta. La comprobación y el borrado se serializan con creación de reservas y registro de No-Show para evitar perder historial concurrente. Las auditorías se conservan y no bloquean la eliminación. No se permite eliminar la propia cuenta. La operación requiere POST, CSRF, autorización backend y registro de auditoría.

## 5. Casos de uso
- CU01 Autenticación — Usuario.
- CU02 Consultar disponibilidad — Alumno.
- CU03 Gestionar reserva — Alumno; Secretaría en reserva asistida.
- CU04 Cancelar reserva — Alumno/usuario autorizado según permisos.
- CU05 Historial, reportes y No-Show — según operación y permisos.
- CU06 Eliminar o desactivar usuarios — Administrador.

### HU08 — Gestionar eliminación y desactivación de usuarios

Como Administrador, quiero eliminar definitivamente cuentas que no tengan reservas ni registros de negocio asociados y desactivar las que sí los tengan, para mantener la administración de usuarios sin perder historial.

Criterios de aceptación:
- Solo Administración puede ejecutar la operación y el backend rechaza cualquier otro rol.
- No se permite eliminar la cuenta autenticada del Administrador.
- La eliminación definitiva requiere confirmación y solo procede si no hay reservas relacionadas.
- Si existen reservas o registros de negocio, no se elimina la cuenta y se ofrece desactivarla.
- Los registros de auditoría se conservan; por sí solos no impiden la eliminación.
- La mutación solo se acepta por POST con protección CSRF y se registra en auditoría.
- El control y la confirmación son utilizables en pantallas móviles.
- La gestión de usuarios conserva la validación existente del RUT.

## 6. Entidades mínimas
Usuario/Perfil, Alumno, Sala, Reserva y Auditoría. Se pueden separar o extender si existe justificación y se actualiza la documentación.

## 7. Seguridad
Django Auth, autorización por rol, CSRF, validación de entradas, protección de datos, contraseñas gestionadas por Django con mínimo de 8 caracteres y mayúscula, minúscula, número y carácter especial, bloqueo temporal de la combinación de nombre de usuario y dirección IP durante 60 minutos después de tres intentos fallidos consecutivos, secretos fuera del repositorio y auditoría de acciones sensibles.

## 8. UX
Interfaz clara, responsive, consistente, con mensajes de error comprensibles y acciones según rol.

## 9. Criterios de aceptación
Una reserva válida pertenece a usuario autenticado, dura como máximo 1 hora, usa sala disponible, respeta capacidad y máximo diario, no genera solapamiento ni consecutividad y no está impedida por bloqueo. Debe quedar `CONFIRMADA`.

La creación directa está restringida a cuentas activas con rol Alumno. La condición de alumno regular se valida para reservas asistidas por Secretaría; Administración verifica dicha condición al crear y mantener las cuentas de alumnos. Si un alumno deja de estar habilitado, Administración retira su acceso desactivando su cuenta.

La nueva duración máxima aplica a reservas creadas después del cambio; no cancela automáticamente reservas ya confirmadas.

Una reserva inválida debe rechazarse indicando la causa.

La eliminación de una cuenta no borra reservas ni otros registros de negocio. Cualquier cuenta vinculada a ellos debe conservarse desactivándola.

## 10. Pruebas
Casos de prueba:
- CP01 inicio de sesión correcto.
- CP02: después de tres intentos fallidos consecutivos, bloquear durante 60 minutos la combinación exacta de nombre de usuario y dirección IP; otros usuarios en la misma IP y el mismo usuario desde otra IP no quedan bloqueados por esa combinación. Un inicio de sesión correcto previo al bloqueo reinicia el contador. Los encabezados de IP aportados por el cliente no se consideran fuente confiable.
- CP03 consulta de disponibilidad.
- CP04 reserva válida.
- CP05 capacidad máxima.
- CP06 concurrencia ante intentos simultáneos (requiere validar contra PostgreSQL).
- CP07 conflicto de sala.
- CP08 máximo de dos reservas diarias.
- CP09 cancelación con menos de 24 horas.
- CP10 cancelación con al menos 24 horas.
- CP11 reserva asistida.
- CP12 entradas de filtros tratadas como datos (sin inyección SQL).
- CP13 historial y autorización de lectura.
- CP14 registro de auditoría.
- CP15 correo de confirmación.
- CP16 autorización por rol.
- CP17 regresión: una petición GET no cambia el estado de una sala.
- CP18 registro autorizado de No-Show.
- CP19 bloqueo temporal de tres días.
- CP20 rechazo de reservas durante el bloqueo.
- CP21 duración máxima de una hora, validada en formulario y backend.
- CP22 consulta de reportes e indicadores, añadido sin renumerar los casos existentes.
- CP23 alta administrativa con contraseñas iguales y válidas para cada rol, rechazo de confirmación vacía/distinta o contraseña débil, hash de Django, ausencia de persistencia del campo de confirmación, permisos y controles accesibles/responsive.

Los resultados se completan únicamente después de ejecutar cada caso. CP06 requiere una base PostgreSQL y solicitudes concurrentes; una prueba secuencial con SQLite no acredita concurrencia.

### Criterios de aceptación para autenticación

- El tercer fallo consecutivo para la misma combinación de usuario e IP activa el bloqueo; intentos adicionales, incluso con contraseña correcta, reciben la respuesta de bloqueo mientras siga vigente.
- Al cumplirse 60 minutos, la combinación puede volver a autenticarse.
- Una autenticación correcta cuando no existe bloqueo activo reinicia los intentos fallidos consecutivos.
- Otro usuario desde la misma IP y el usuario afectado desde una IP distinta conservan acceso, siempre que sus credenciales sean válidas.
- Las credenciales y contraseñas no se escriben en registros de intentos ni de bloqueo.
- La dirección remota se obtiene únicamente de `REMOTE_ADDR`; no se confía en cabeceras de reenvío suministradas por el cliente. La infraestructura de producción debe confirmar que el proxy de confianza entrega una dirección remota adecuada y que no existe acceso directo alternativo a la aplicación.
- No se aplica un bloqueo general de una dirección IP ni de una red institucional.
