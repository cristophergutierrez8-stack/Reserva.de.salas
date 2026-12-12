# Validación técnica final

- **Fecha:** 2026-12-12
- **Base:** `main` actualizado hasta el merge de PR #8 (`e1948d4`).
- **Entorno:** local y aislado; PostgreSQL 16 efímero, Locust contra `127.0.0.1`, Playwright con SQLite temporal.
- **Producción/despliegue:** no se ejecutaron pruebas ni cambios.

## Resultado

Se corrigió un N+1 en la consulta de disponibilidad mediante `Prefetch` de las reservas confirmadas para la fecha seleccionada. La respuesta mantiene las salas filtradas, reservas ordenadas por hora y el contrato que usa el template. La medición SQL con 100 salas pasó de **100 a 1 SELECT de reservas** (104 a 5 consultas SQL totales en la petición instrumentada).

No se agregaron índices ni migraciones: los planes medidos no justificaron un índice compuesto con el volumen disponible. La prueba Locust de 50 usuarios pasó de p95 **4.000 ms** a **230 ms**; error técnico **0 %** en ambas ejecuciones.

## Locust antes y después

Se usó el mismo `scripts/run_performance_eval2.py` sin modificarlo: Python 3.12.10, Locust 2.47.0, PostgreSQL 16, 100 usuarios ficticios y 100 salas, seis escenarios, 30 segundos por escenario y el mismo host local de 2 CPU lógicas/7,5 GiB. La base de carga no contiene reservas. En ambas corridas el servidor, PostgreSQL y el generador de carga compartieron el host.

| Escenario | Usuarios | Antes: solicitudes objetivo / p95 / errores | Después: solicitudes objetivo / p95 / errores | Resultado |
|---|---:|---:|---:|---|
| PR02 disponibilidad | 1 | 46 / 120 ms / 0 (0 %) | 56 / 25 ms / 0 (0 %) | p95 dentro del umbral |
| PR06 disponibilidad | 50 | 483 / 4.000 ms / 0 (0 %) | 2.142 / 230 ms / 0 (0 %) | p95 ≤ 3.000 ms; errores < 1 % |

La latencia p95 de PR06 se redujo **94,25 %**. El aumento de solicitudes completadas corresponde a la misma ventana de 30 segundos con la respuesta más rápida. Los otros escenarios del harness también se ejecutaron en ambas corridas; se muestran PR02 y PR06, los escenarios comparables relevantes para la disponibilidad y el objetivo de 50 usuarios.

El harness escribió cada salida en un directorio temporal para no reemplazar `reports/performance-report.md`, `reports/performance-results.csv` ni sus logs históricos. No se retuvieron los temporales.

## PostgreSQL, EXPLAIN ANALYZE e índices

Mediciones en PostgreSQL 16 efímero con 100 salas y **0 reservas**, reproduciendo los datos del harness:

| Consulta | Antes | Después |
|---|---|---|
| Disponibilidad para una sala (`room_id`, fecha, estado) | `Bitmap Index Scan` sobre el índice FK de `room_id`; 0 filas; ejecución 0,106 ms. | No se conserva un lookup por sala; se prefetchea en lote. |
| Disponibilidad en lote (`room_id IN` de 100 salas, fecha, estado) | `Seq Scan`; 0 filas; ejecución 0,032 ms. | `Seq Scan`; 0 filas; ejecución 0,060 ms. El plan es el esperado para una tabla vacía; la mejora es eliminar 99 round-trips, no alterar este plan. |
| Límite diario y conflictos de sala/alumno | Sin cambio funcional. | `EXPLAIN (ANALYZE, BUFFERS)` usó `Bitmap Index Scan` en los índices FK de `student_id` o `room_id`; las cuatro consultas ejecutaron entre 0,023 y 0,049 ms con 0 filas. |

La tabla ya tiene índices B-tree para sus FK (`student_id`, `room_id`, `created_by_id`, `noshow_registered_by_id`) y su PK. No se añadió un índice compuesto: los datos aislados no permiten demostrar una mejora para filtros por fecha/estado con historial real, y el plan de disponibilidad en lote no encontró filas que justificaran uno. No se infiere rendimiento sobre datos de producción.

La consulta medida antes fue `Reservation.objects.filter(date=..., status=..., room=...).order_by('start_time')`, ejecutada por cada sala. Después se usó `Prefetch('reservations', queryset=Reservation.objects.filter(date=..., status=...).order_by('start_time'))`. En ambos casos se comprobó el plan con `QuerySet.explain(analyze=True, buffers=True)`. Además se instrumentó `GET /disponibilidad/` con `CaptureQueriesContext`: antes, 100 SELECT de reservas; después, uno.

## Pruebas y seguridad

- **Django en PostgreSQL 16:** `manage.py test --verbosity=1` — **100 pruebas; OK**, 60,47 s.
- **Regresión N+1 en PostgreSQL:** prueba `reservations.tests.ReservationBusinessRulesTests.test_disponibilidad_consulta_reservas_en_lote_para_todas_las_salas` — **OK**; 10 salas con reservas y un único SELECT de reservas.
- **Playwright:** `scripts/run_ui_evaluation.py --version v5` — **54 casos; 54 aprobados, 0 fallidos, 0 errores, 0 omitidos**; 77 capturas generadas en cuatro resoluciones. Se retienen dos capturas representativas:
  - [Disponibilidad escritorio](screenshots/desktop/20261212-151532-UI-05-availability.png)
  - [Disponibilidad móvil](screenshots/mobile/20261212-151532-RSP-availability.png)
- **Migraciones/sintaxis/diff:** `makemigrations --check --dry-run` — sin cambios; `compileall` y `git diff --check` — OK.
- **Configuración Django:** `manage.py check --deploy` no reportó errores, pero sí W005 (`SECURE_HSTS_INCLUDE_SUBDOMAINS`) y W021 (`SECURE_HSTS_PRELOAD`). No se cambiaron: activar subdominios o preload exige confirmar que todos los subdominios aplicables cumplen HSTS. La configuración actual mantiene redirección HTTPS y cookies de sesión/CSRF seguras cuando `DEBUG=False`.
- **Revisión focalizada:** no se encontraron `csrf_exempt`, `RawSQL`, `.raw()`, `.extra()` ni `mark_safe` en las apps revisadas. No se hicieron cambios de seguridad no relacionados.

## Comandos ejecutados

Preparación local (el directorio `.venv/` está ignorado por Git):

```bash
uv python install 3.12.10
uv venv --python 3.12.10 .venv
uv pip install --python .venv/bin/python -r requirements.txt -r requirements-performance.txt -r requirements-ui.txt
docker pull postgres:16-alpine
```

El contenedor PostgreSQL para las pruebas se publicó únicamente en `127.0.0.1:55434` y se detuvo al terminar. La configuración usó credenciales locales efímeras, omitidas de este informe. Suite y comprobaciones:

```bash
DATABASE_URL="$LOCAL_TEST_DATABASE_URL" SECRET_KEY="$LOCAL_TEST_SECRET_KEY" \
  DEBUG=True ALLOWED_HOSTS=127.0.0.1,localhost \
  .venv/bin/python manage.py test --verbosity=1

SECRET_KEY="$LOCAL_TEST_SECRET_KEY" DEBUG=True ALLOWED_HOSTS=127.0.0.1,localhost \
  .venv/bin/python scripts/run_ui_evaluation.py --version v5

SECRET_KEY="$LOCAL_TEST_SECRET_KEY" DEBUG=False ALLOWED_HOSTS=localhost \
  .venv/bin/python manage.py check --deploy

DATABASE_URL="$LOCAL_TEST_DATABASE_URL" SECRET_KEY="$LOCAL_TEST_SECRET_KEY" DEBUG=True \
  .venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python -m compileall -q reservations/views.py reservations/tests.py
git diff --check
```

Antes de ejecutar esos comandos, `LOCAL_TEST_DATABASE_URL` y `LOCAL_TEST_SECRET_KEY` deben apuntar a valores locales efímeros. Las corridas de Locust usaron un wrapper en memoria para invocar el harness existente y dirigir sus salidas a directorios temporales, conservando las evidencias previas:

```bash
.venv/bin/python - <<'PY'
import csv
import importlib.util
import tempfile
from pathlib import Path

script = Path('scripts/run_performance_eval2.py').resolve()
spec = importlib.util.spec_from_file_location('performance_eval', script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with tempfile.TemporaryDirectory(prefix='.validation-run-', dir=module.ROOT) as output_dir:
    module.REPORTS = Path(output_dir)
    module.main()
    rows = csv.DictReader((Path(output_dir) / 'performance-results.csv').open())
    for row in rows:
        if row['scenario'] in {'PR02', 'PR06'}:
            print(row['scenario'], row['concurrent_users'], row['requests_processed'],
                  row['p95_response_ms'], row['technical_errors'],
                  row['technical_error_percent'])
PY
```

Se ejecutó una vez antes y otra después del cambio, usando prefijos temporales distintos. El propio harness configura seis escenarios, incluidos PR06 con 50 usuarios.

## Archivos cambiados

- `reservations/views.py`: prefetched filtrado y ordenado de reservas confirmadas, evitando el N+1.
- `reservations/tests.py`: regresión que verifica un solo SELECT de reservas a través de varias salas.
- `reports/final-technical-validation.md`: métricas, comandos, resultados y decisiones de índices.
- Dos capturas Playwright enlazadas arriba.

No se modificaron reglas de negocio, permisos, modelos, migraciones, dependencias ni infraestructura.

## Informe de confirmación de contraseña

No está disponible `reports/password-confirmation-post-merge.md`. El informe equivalente ya existe como `reports/password-confirmation-report.md` y fue incluido en la documentación de PR #5 (`683c6df`, mergeado); por tanto no se creó un duplicado ni un commit documental adicional.
