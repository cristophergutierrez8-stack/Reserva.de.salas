# Índice final de evidencias

## Base de revisión

La rama `main` local y `origin/main` apuntan a `6749970` (`Merge pull request #9 ...`). Los PR #5, #6, #7, #8 y #9 están fusionados. Los vínculos a los PR, commits, informes y capturas remiten a evidencia existente; los resultados históricos se citan como registrados y no como pruebas repetidas en este cierre.

## Pull requests #5–#9

| PR | Cambio y commits registrados | Validación comunicada en el PR | Artefactos/evidencia |
|---|---|---|---|
| [#5 — Confirmación de contraseña](https://github.com/cristophergutierrez8-stack/Reserva.de.salas/pull/5) | `bbe1f490` (implementación), `683c6df5` (informe) | PostgreSQL 16: 98 Django aprobadas; Playwright: 50 aprobadas; migración, compilación y diff checks aprobados. | [Informe](password-confirmation-report.md), [matriz de trazabilidad](traceability-matrix.md), [captura de discrepancia](screenshots/desktop/20261212-133743-UI-PASSWORD-01-confirmation-mismatch.png), [captura móvil](screenshots/mobile/20261212-133743-UI-PASSWORD-02-visibility-mobile.png), [`users/test_password_confirmation.py`](../users/test_password_confirmation.py). |
| [#6 — Tablas responsive](https://github.com/cristophergutierrez8-stack/Reserva.de.salas/pull/6) | `fc51d705` | PostgreSQL 16: 98 Django aprobadas; Playwright v5: 54 aprobadas; 7/7 tablas móviles, 335/335 celdas etiquetadas, sin overflow; checks y drift de migraciones aprobados. | [Informe](responsive-tables-report.md), [captura móvil de reservas antes](screenshots/mobile/20261212-responsive-before-reservations-mobile.png) y [después](screenshots/mobile/20261212-responsive-after-reservations-mobile.png), [usuarios antes](screenshots/mobile/20261212-responsive-before-users-mobile.png) y [después](screenshots/mobile/20261212-responsive-after-users-mobile.png). |
| [#7 — Metadata JSON de auditoría](https://github.com/cristophergutierrez8-stack/Reserva.de.salas/pull/7) | `1ba1a304` (implementación), `f50fb3d4` (actualización del informe) | PostgreSQL 16.16: 99 Django aprobadas; columna JSONB, metadata predeterminada `{}`, migración histórica preservó datos; checks aprobados. | [Informe](audit-json-metadata-report.md), [`audit/0003_auditlog_metadata.py`](../audit/migrations/0003_auditlog_metadata.py), [`audit/tests.py`](../audit/tests.py), [`audit/models.py`](../audit/models.py). |
| [#8 — Mensajes de RUT](https://github.com/cristophergutierrez8-stack/Reserva.de.salas/pull/8) | `c89eb26a` | Django: 99; 3 omitidas; regresión RUT focalizada: 6 aprobadas; `manage.py check` sin incidencias. Playwright verificó un único mensaje de error y ninguna creación del usuario inválido. | [Informe](rut-validation-report.md), [captura antes](screenshots/rut-validation-before.png), [captura después](screenshots/rut-validation-after.png), [`users/forms.py`](../users/forms.py), [`users/test_inc002_rut_regression.py`](../users/test_inc002_rut_regression.py). |
| [#9 — Disponibilidad y validación técnica](https://github.com/cristophergutierrez8-stack/Reserva.de.salas/pull/9) | `7d1247cf` | Django en PostgreSQL 16: 100 aprobadas; Playwright v5: 54 aprobadas; Locust PR06 (50 usuarios): p95 pasó de 4.000 ms a 230 ms, 0 % errores en ambas corridas; SELECT de reservas por sala: 100 a 1. | [Informe técnico](final-technical-validation.md), [captura escritorio](screenshots/desktop/20261212-151532-UI-05-availability.png), [captura móvil](screenshots/mobile/20261212-151532-RSP-availability.png), [`reservations/views.py`](../reservations/views.py), [`reservations/tests.py`](../reservations/tests.py). |

Las cifras de cada PR reflejan su propio informe/ejecución y pueden provenir de baselines distintos. No deben sumarse como una única corrida ni interpretarse como resultados de este cierre. Los logs históricos y CSVs se conservan en `reports/`.

## Cierre técnico realizado en esta rama

- [Validación de instalación limpia](installation-validation.md): instalación 3.12.10 desde cero; `check`, drift de migración y `collectstatic`; migración PostgreSQL; smoke test `/login/` HTTP 200.
- [Validación PostgreSQL de respaldo/restauración](backup-restore-validation.md): dump y restore de una base de prueba; 35 migraciones y marcador sintético preservados.
- [Matriz de trazabilidad](final-traceability-matrix.md): RF a archivos y pruebas; declara ausencia de 12 definiciones HU y desfase de IDs CP.
- [Guía de mantenimiento](../docs/maintenance-guide.md): operación, actualización, recuperación y rollback.
- [Contribuciones registradas](team-contributions.md): autores y coautores según metadatos de GitHub.

## Capturas

Los enlaces a imágenes anteriores son archivos existentes en `reports/screenshots/`; no se generaron capturas nuevas para este índice. La evidencia móvil responsive PR #6 es antes/después; las dos capturas de disponibilidad corresponden a PR #9. El resultado `curl` HTTP 200 de la instalación limpia se registró en `installation-validation.md`; no se fabricó captura de navegador.

## Evidencia no disponible/no verificada

- No se encontró fuente versionada para las otras doce historias referidas en la solicitud; solo está definida HU08.
- No se generó una corrida nueva de 100 Django, 54 Playwright o Locust para el cierre documental.
- No se ejecutó deploy, rollback ni restauración sobre Render/producción.
- No se verificó correo con SMTP externo ni las políticas de backup/retención propias del plan Render.
