# Plan de implementación

## Fase 1 — Preparación
Entorno virtual, Django, variables de entorno, MySQL/MariaDB y estructura base.

## Fase 2 — Modelo y autenticación
Modelos, migraciones, usuarios, roles, permisos, login/logout y datos de desarrollo.

## Fase 3 — Frontend
Layout, navegación por rol, formularios, mensajes y responsive.

## Fase 4 — Disponibilidad y reservas
Calendario, filtros, salas, horarios, duración máxima de 1 hora por reserva, capacidad, máximo diario, conflictos, consecutividad, bloqueo y concurrencia.

## Fase 5 — Cancelación e historial
Mis reservas, historial, cancelación y regla de 24 horas.

## Fase 6 — Secretaría
Búsqueda por RUT, validación de alumno regular y reserva asistida.

## Fase 7 — Administración
Salas, reportes, usuarios/permisos y auditoría. La baja de cuentas se limita a eliminación definitiva sin historial de negocio o desactivación cuando dicho historial existe; las auditorías se conservan.
La creación de cuentas valida en el servidor la confirmación de contraseña, conserva los validadores y el hash de Django y no persiste el dato de confirmación.

## Fase 8 — No-Show
Estado, registro autorizado, fecha, bloqueo de 3 días, rechazo durante bloqueo y visualización de término.

## Fase 9 — Seguridad y calidad
Autorización, CSRF, validaciones, errores, protección de datos, OWASP y pruebas.
Probar confirmación de contraseña en backend y navegador, sin alterar los permisos ni las reglas de complejidad existentes.

## Fase 10 — Evidencia
Ejecutar CP01–CP20, registrar resultados reales, capturas/logs reales y actualizar UML/trazabilidad.

## Dependencia
No declarar una funcionalidad como probada hasta ejecutarla. Los diagramas finales deben revisarse contra el código real.

## Tareas complementarias de seguridad y reportes
- Política de contraseña aplicada en creación y cambio.
- Protección de intentos fallidos con registro persistente y bloqueo temporal.
- Correo de confirmación tras el commit de una reserva.
- Reportes filtrables por fecha y sala con indicadores derivados de datos persistidos.
- Las operaciones que modifican datos usan POST y CSRF.
