# Informe de pruebas de rendimiento — Evaluación N.º 2

- **Inicio:** 2026-11-28T17:14:07+00:00
- **Duración total (preparación y seis escenarios):** 214.0 s
- **Rama de evaluación:** `eval/automated-test-baseline`
- **Aplicación:** Django ejecutado exclusivamente en `127.0.0.1:8000`.
- **Base de datos:** PostgreSQL 16 (`postgres:16-alpine`) efímero, publicado solo en `127.0.0.1:55433`; se elimina al terminar.
- **Datos:** 100 usuarios ficticios y 100 salas ficticias; no se importa información real.
- **Correo:** backend local en memoria; no se envían correos.
- **Carga:** Locust 2.47.0, 30 s por escenario, pausa de 0,25–0,75 s entre tareas; ramp-up igual al número de usuarios/segundo.
- **Host observado:** 2 CPU(s) lógica(s), 7.46 GiB de memoria.
- **Servidor de aplicación:** Gunicorn, 2 workers, 4 threads; Django con `DEBUG=True`; archivos estáticos preparados con `collectstatic`.

## Criterios propuestos

Se evalúa p95 ≤ 3.000 ms y errores técnicos < 1 %. Son umbrales propuestos para esta evaluación, no un SLA ni un requisito funcional vigente. Los rechazos de reglas de negocio se contabilizan aparte y no se suman como errores técnicos.

## Resultados

| Caso | Escenario | Usuarios | Solicitudes del caso | Solicitudes totales | Prom. (ms) | Mín. (ms) | Máx. (ms) | p95 (ms) | req/s | Errores técnicos | Error técnico (%) | Rechazos de negocio | CPU app pico (%) | RAM app pico (MB) | CPU PostgreSQL pico (%) | RAM PostgreSQL pico (MB) | p95 ≤ 3 s | Error < 1 % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|:---:|
| PR01 | Inicio de sesión | 1 | 45 | 181 | 127.44 | 122.31 | 146.47 | 140.0 | 1.501 | 0 | 0.0 | 0 | 25.9 | 124.17 | 3.89 | 37.09 | Cumple | Cumple |
| PR02 | Consulta de disponibilidad | 1 | 46 | 48 | 96.91 | 90.09 | 123.15 | 110.0 | 1.555 | 0 | 0.0 | 0 | 13.9 | 129.6 | 6.71 | 38.33 | Cumple | Cumple |
| PR03 | Creación de reserva | 1 | 53 | 108 | 10.58 | 8.91 | 19.12 | 15.0 | 1.83 | 0 | 0.0 | 0 | 6.4 | 129.62 | 3.83 | 39.83 | Cumple | Cumple |
| PR04 | Disponibilidad con 10 usuarios simultáneos | 10 | 358 | 378 | 332.46 | 92.78 | 925.31 | 530.0 | 11.921 | 0 | 0.0 | 0 | 95.8 | 149.57 | 31.41 | 47.87 | Cumple | Cumple |
| PR05 | Disponibilidad con 25 usuarios simultáneos | 25 | 487 | 537 | 1014.43 | 128.35 | 2117.8 | 1700.0 | 15.685 | 0 | 0.0 | 0 | 148.5 | 157.31 | 38.65 | 54.83 | Cumple | Cumple |
| PR06 | Disponibilidad con 50 usuarios simultáneos | 50 | 498 | 598 | 2416.3 | 1480.56 | 3301.41 | 3100.0 | 15.533 | 0 | 0.0 | 0 | 174.6 | 158.31 | 38.8 | 56.14 | No cumple | Cumple |

## Resumen estadístico

- Escenarios planificados/ejecutados: **6/6**.
- Usuarios simultáneos máximos configurados: **50**.
- Solicitudes procesadas en los endpoints medidos: **1487**.
- Solicitudes HTTP totales, incluidos login/CSRF de preparación: **1850**.
- Errores técnicos: **0** (0.0000% de solicitudes HTTP totales).
- Rechazos de negocio observados: **0**.
- Escenarios que cumplen p95 ≤ 3 s: **5/6**; que cumplen error técnico < 1 %: **6/6**.
- Duración de escenario acumulada: **193.1 s**; duración total con configuración: **214.0 s**.

## Conclusiones y recomendaciones

El umbral p95 se cumple en 5 de 6 escenarios. PR06 registró p95 3100 ms (supera el umbral propuesto).
La tasa de errores técnicos cumple el umbral en 6/6 escenarios; los rechazos de negocio se reportan por separado y no se observaron en esta ejecución.
Recomendaciones no aplicadas: repetir PR-06 en varias ejecuciones controladas para confirmar la variabilidad; perfilar la consulta de disponibilidad y sus consultas SQL en el nivel de 50 usuarios; y evaluar ajustes de capacidad del servidor solo después de medirlos con un host de carga separado. No se modificó código funcional ni configuración de producción.

## Condiciones, interpretación y limitaciones

PR-01 mide el POST de login; la obtención de CSRF, la consulta del dashboard y el cierre de sesión son tráfico de preparación y no forman parte de su latencia objetivo. PR-02 y PR-04–PR-06 miden la consulta de disponibilidad autenticada. PR-03 mide el POST de creación; las solicitudes de formulario/CSRF se clasifican como preparación. El conteo de «solicitudes del caso» y sus latencias corresponden solo al endpoint objetivo; la tasa de error técnico usa todas las solicitudes HTTP de Locust en ese escenario.

Un HTTP 200 al crear una reserva se clasifica como rechazo de negocio (por ejemplo, validación de dominio) y se cuenta aparte, no como aprobación de reserva. Cualquier otro estado inesperado y errores de conexión se contabilizan como errores técnicos de Locust. Las reservas aceptadas se crean en la base efímera con fechas futuras únicas para reducir conflictos artificiales.

No existía una medición previa de PR-01–PR-06, por lo que estos resultados no tienen una comparación de rendimiento histórica. La ejecución funcional anterior reportó 56 pruebas, 49 aprobadas y 7 fallidas (87,50 %); esta métrica no es comparable con latencias ni tasas de error de carga. Las ejecuciones funcionales históricas se conservan sin cambios.

La prueba es una caracterización local de un único host, no una medición de producción ni una prueba distribuida. CPU y memoria corresponden al proceso Gunicorn y al contenedor PostgreSQL; el porcentaje de CPU de la aplicación es la suma de procesos respecto de un núcleo lógico. La generación de carga comparte el host con el servidor y la base de datos, lo que limita la extrapolación.

## INC-003

Conforme a la aclaración operativa, INC-003 se reclasifica como oportunidad de mejora preventiva: Administración registra a los alumnos después de revisar la nómina institucional de Excel. El resultado histórico fallido de E2-08 y su evidencia no se alteran.

## Reproducción

Con Python 3.12.10 y las dependencias del proyecto instaladas en `.venv`: `uv pip install --python .venv/bin/python -r requirements-performance.txt` y luego `.venv/bin/python scripts/run_performance_eval2.py`. El script rechaza un puerto local ocupado, crea una contraseña PostgreSQL aleatoria solo para el contenedor efímero, enlaza ambos servicios a loopback y detiene/elimina el contenedor al finalizar.

Evidencia completa y salida de Locust: `reports/performance-run.log`. Datos estructurados: `reports/performance-results.csv`.
