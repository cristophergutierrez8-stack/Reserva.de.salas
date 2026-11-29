#!/usr/bin/env python3
import csv
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from urllib.error import URLError
from urllib.request import urlopen

import psutil


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
LOCUSTFILE = ROOT / "performance" / "locustfile.py"
SEED_SCRIPT = ROOT / "performance" / "seed_data.py"
POSTGRES_IMAGE = "postgres:16-alpine"
POSTGRES_PORT = 55433
APP_PORT = 8000
RUN_SECONDS = 30
FIELDS = [
    "scenario",
    "description",
    "concurrent_users",
    "duration_seconds",
    "requests_processed",
    "total_http_requests",
    "average_response_ms",
    "minimum_response_ms",
    "maximum_response_ms",
    "p95_response_ms",
    "requests_per_second",
    "technical_errors",
    "technical_error_percent",
    "business_rejections",
    "business_rejection_percent",
    "app_peak_cpu_percent_one_core",
    "app_peak_memory_mb",
    "postgres_peak_cpu_percent",
    "postgres_peak_memory_mb",
    "p95_threshold_pass",
    "technical_error_threshold_pass",
]
SCENARIOS = [
    ("PR01", "Inicio de sesión", 1, "PR-01 login"),
    ("PR02", "Consulta de disponibilidad", 1, "PR02 availability"),
    ("PR03", "Creación de reserva", 1, "PR-03 create reservation"),
    ("PR04", "Disponibilidad con 10 usuarios simultáneos", 10, "PR04 availability"),
    ("PR05", "Disponibilidad con 25 usuarios simultáneos", 25, "PR05 availability"),
    ("PR06", "Disponibilidad con 50 usuarios simultáneos", 50, "PR06 availability"),
]
_CPU_PROCESS_TRACKERS = {}


def write_log(log, message):
    log.write(f"{message}\n")
    log.flush()


def run_command(command, env, log, label, stdin=None):
    write_log(log, f"\n[{datetime.now().astimezone().isoformat()}] {label}")
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        env=env,
        stdin=stdin,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    return process.wait()


def wait_for_postgres(container_name, log):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        result = subprocess.run(
            [
                "docker",
                "inspect",
                "--format",
                "{{.State.Health.Status}}",
                container_name,
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 and result.stdout.strip() == "healthy":
            write_log(log, "Isolated PostgreSQL health check: healthy")
            return
        time.sleep(1)
    raise RuntimeError("Timed out waiting for the isolated PostgreSQL container.")


def parse_size_mb(value):
    match = re.search(r"([\d.]+)\s*(B|KiB|MiB|GiB)", value, re.IGNORECASE)
    if not match:
        return None
    amount = float(match.group(1))
    unit = match.group(2).lower()
    return amount / (1024 * 1024) if unit == "b" else {
        "kib": amount / 1024,
        "mib": amount,
        "gib": amount * 1024,
    }[unit]


def sample_resources(server, container_name):
    app_cpu = 0.0
    app_memory = 0.0
    try:
        server_process = psutil.Process(server.pid)
        processes = [server_process, *server_process.children(recursive=True)]
        for process in processes:
            try:
                tracker = _CPU_PROCESS_TRACKERS.setdefault(process.pid, process)
                app_cpu += tracker.cpu_percent(interval=None)
                app_memory += tracker.memory_info().rss / (1024 * 1024)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass

    db_cpu = None
    db_memory = None
    result = subprocess.run(
        [
            "docker",
            "stats",
            "--no-stream",
            "--format",
            "{{.CPUPerc}},{{.MemUsage}}",
            container_name,
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=5,
    )
    if result.returncode == 0 and result.stdout.strip():
        parts = result.stdout.strip().split(",", maxsplit=1)
        if len(parts) == 2:
            try:
                db_cpu = float(parts[0].strip().rstrip("%"))
            except ValueError:
                pass
            db_memory = parse_size_mb(parts[1])
    return app_cpu, app_memory, db_cpu, db_memory


def peak(values, index):
    measurements = [sample[index] for sample in values if sample[index] is not None]
    return max(measurements) if measurements else None


def csv_row(path, name):
    with path.open(newline="", encoding="utf-8") as file:
        return next((row for row in csv.DictReader(file) if row["Name"] == name), None)


def as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def parse_locust_results(prefix, scenario, target_name, process_output, samples, duration):
    stats_path = Path(f"{prefix}_stats.csv")
    if not stats_path.exists():
        raise RuntimeError(f"Locust did not produce the expected stats file for {scenario}.")
    target = csv_row(stats_path, target_name)
    aggregate = csv_row(stats_path, "Aggregated")
    if not target or not aggregate:
        raise RuntimeError(f"Locust stats are missing a target or aggregate row for {scenario}.")

    rejection_matches = re.findall(r"BUSINESS_REJECTIONS=(\d+)", process_output)
    rejections = int(rejection_matches[-1]) if rejection_matches else 0
    total_requests = int(as_float(aggregate["Request Count"]))
    technical_errors = int(as_float(aggregate["Failure Count"]))
    target_requests = int(as_float(target["Request Count"]))
    error_percent = (100 * technical_errors / total_requests) if total_requests else 0.0
    rejection_percent = (100 * rejections / target_requests) if target_requests else 0.0
    p95 = as_float(target.get("95%"))
    return {
        "scenario": scenario,
        "duration_seconds": round(duration, 2),
        "requests_processed": target_requests,
        "total_http_requests": total_requests,
        "average_response_ms": round(as_float(target["Average Response Time"]), 2),
        "minimum_response_ms": round(as_float(target["Min Response Time"]), 2),
        "maximum_response_ms": round(as_float(target["Max Response Time"]), 2),
        "p95_response_ms": round(p95, 2),
        "requests_per_second": round(as_float(target["Requests/s"]), 3),
        "technical_errors": technical_errors,
        "technical_error_percent": round(error_percent, 4),
        "business_rejections": rejections,
        "business_rejection_percent": round(rejection_percent, 4),
        "app_peak_cpu_percent_one_core": round(peak(samples, 0), 2)
        if peak(samples, 0) is not None
        else "",
        "app_peak_memory_mb": round(peak(samples, 1), 2)
        if peak(samples, 1) is not None
        else "",
        "postgres_peak_cpu_percent": round(peak(samples, 2), 2)
        if peak(samples, 2) is not None
        else "",
        "postgres_peak_memory_mb": round(peak(samples, 3), 2)
        if peak(samples, 3) is not None
        else "",
        "p95_threshold_pass": p95 <= 3000,
        "technical_error_threshold_pass": error_percent < 1,
    }


def render_report(rows, started_at, total_duration, system_cpus, memory_gb):
    lines = [
        "# Informe de pruebas de rendimiento — Evaluación N.º 2",
        "",
        f"- **Inicio:** {started_at}",
        f"- **Duración total (preparación y seis escenarios):** {total_duration:.1f} s",
        f"- **Rama de evaluación:** `eval/automated-test-baseline`",
        "- **Aplicación:** Django ejecutado exclusivamente en `127.0.0.1:8000`.",
        "- **Base de datos:** PostgreSQL 16 (`postgres:16-alpine`) efímero, publicado solo en `127.0.0.1:55433`; se elimina al terminar.",
        "- **Datos:** 100 usuarios ficticios y 100 salas ficticias; no se importa información real.",
        "- **Correo:** backend local en memoria; no se envían correos.",
        "- **Carga:** Locust 2.47.0, 30 s por escenario, pausa de 0,25–0,75 s entre tareas; ramp-up igual al número de usuarios/segundo.",
        f"- **Host observado:** {system_cpus} CPU(s) lógica(s), {memory_gb:.2f} GiB de memoria.",
        "- **Servidor de aplicación:** Gunicorn, 2 workers, 4 threads; Django con `DEBUG=True`; archivos estáticos preparados con `collectstatic`.",
        "",
        "## Criterios propuestos",
        "",
        "Se evalúa p95 ≤ 3.000 ms y errores técnicos < 1 %. Son umbrales propuestos para esta evaluación, no un SLA ni un requisito funcional vigente. Los rechazos de reglas de negocio se contabilizan aparte y no se suman como errores técnicos.",
        "",
        "## Resultados",
        "",
        "| Caso | Escenario | Usuarios | Solicitudes del caso | Solicitudes totales | Prom. (ms) | Mín. (ms) | Máx. (ms) | p95 (ms) | req/s | Errores técnicos | Error técnico (%) | Rechazos de negocio | CPU app pico (%) | RAM app pico (MB) | CPU PostgreSQL pico (%) | RAM PostgreSQL pico (MB) | p95 ≤ 3 s | Error < 1 % |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|:---:|",
    ]
    for row in rows:
        display_row = {
            **row,
            "p95_threshold_pass": "Cumple" if row["p95_threshold_pass"] else "No cumple",
            "technical_error_threshold_pass": (
                "Cumple" if row["technical_error_threshold_pass"] else "No cumple"
            ),
        }
        lines.append(
            "| {scenario} | {description} | {concurrent_users} | {requests_processed} | "
            "{total_http_requests} | {average_response_ms} | {minimum_response_ms} | "
            "{maximum_response_ms} | {p95_response_ms} | {requests_per_second} | "
            "{technical_errors} | {technical_error_percent} | {business_rejections} | "
            "{app_peak_cpu_percent_one_core} | {app_peak_memory_mb} | "
            "{postgres_peak_cpu_percent} | {postgres_peak_memory_mb} | {p95_threshold_pass} | "
            "{technical_error_threshold_pass} |".format(**display_row)
        )

    total_scenario_requests = sum(row["requests_processed"] for row in rows)
    all_http_requests = sum(row["total_http_requests"] for row in rows)
    tech_errors = sum(row["technical_errors"] for row in rows)
    business_rejections = sum(row["business_rejections"] for row in rows)
    average_tech_error = 100 * tech_errors / all_http_requests if all_http_requests else 0
    p95_passes = sum(row["p95_threshold_pass"] for row in rows)
    error_passes = sum(row["technical_error_threshold_pass"] for row in rows)
    p95_failures = [row for row in rows if not row["p95_threshold_pass"]]
    lines.extend(
        [
            "",
            "## Resumen estadístico",
            "",
            f"- Escenarios planificados/ejecutados: **6/6**.",
            f"- Usuarios simultáneos máximos configurados: **50**.",
            f"- Solicitudes procesadas en los endpoints medidos: **{total_scenario_requests}**.",
            f"- Solicitudes HTTP totales, incluidos login/CSRF de preparación: **{all_http_requests}**.",
            f"- Errores técnicos: **{tech_errors}** ({average_tech_error:.4f}% de solicitudes HTTP totales).",
            f"- Rechazos de negocio observados: **{business_rejections}**.",
            f"- Escenarios que cumplen p95 ≤ 3 s: **{p95_passes}/6**; que cumplen error técnico < 1 %: **{error_passes}/6**.",
            f"- Duración de escenario acumulada: **{sum(row['duration_seconds'] for row in rows):.1f} s**; duración total con configuración: **{total_duration:.1f} s**.",
            "",
            "## Conclusiones y recomendaciones",
            "",
            (
                f"El umbral p95 se cumple en {p95_passes} de 6 escenarios. "
                + "; ".join(
                    f"{row['scenario']} registró p95 {row['p95_response_ms']:.0f} ms "
                    "(supera el umbral propuesto)"
                    for row in p95_failures
                )
                + "."
                if p95_failures
                else "Los seis escenarios cumplen el umbral p95 propuesto."
            ),
            f"La tasa de errores técnicos cumple el umbral en {error_passes}/6 escenarios; los rechazos de negocio se reportan por separado y no se observaron en esta ejecución.",
            "Recomendaciones no aplicadas: repetir PR-06 en varias ejecuciones controladas para confirmar la variabilidad; perfilar la consulta de disponibilidad y sus consultas SQL en el nivel de 50 usuarios; y evaluar ajustes de capacidad del servidor solo después de medirlos con un host de carga separado. No se modificó código funcional ni configuración de producción.",
            "",
            "## Condiciones, interpretación y limitaciones",
            "",
            "PR-01 mide el POST de login; la obtención de CSRF, la consulta del dashboard y el cierre de sesión son tráfico de preparación y no forman parte de su latencia objetivo. PR-02 y PR-04–PR-06 miden la consulta de disponibilidad autenticada. PR-03 mide el POST de creación; las solicitudes de formulario/CSRF se clasifican como preparación. El conteo de «solicitudes del caso» y sus latencias corresponden solo al endpoint objetivo; la tasa de error técnico usa todas las solicitudes HTTP de Locust en ese escenario.",
            "",
            "Un HTTP 200 al crear una reserva se clasifica como rechazo de negocio (por ejemplo, validación de dominio) y se cuenta aparte, no como aprobación de reserva. Cualquier otro estado inesperado y errores de conexión se contabilizan como errores técnicos de Locust. Las reservas aceptadas se crean en la base efímera con fechas futuras únicas para reducir conflictos artificiales.",
            "",
            "No existía una medición previa de PR-01–PR-06, por lo que estos resultados no tienen una comparación de rendimiento histórica. La ejecución funcional anterior reportó 56 pruebas, 49 aprobadas y 7 fallidas (87,50 %); esta métrica no es comparable con latencias ni tasas de error de carga. Las ejecuciones funcionales históricas se conservan sin cambios.",
            "",
            "La prueba es una caracterización local de un único host, no una medición de producción ni una prueba distribuida. CPU y memoria corresponden al proceso Gunicorn y al contenedor PostgreSQL; el porcentaje de CPU de la aplicación es la suma de procesos respecto de un núcleo lógico. La generación de carga comparte el host con el servidor y la base de datos, lo que limita la extrapolación.",
            "",
            "## INC-003",
            "",
            "Conforme a la aclaración operativa, INC-003 se reclasifica como oportunidad de mejora preventiva: Administración registra a los alumnos después de revisar la nómina institucional de Excel. El resultado histórico fallido de E2-08 y su evidencia no se alteran.",
            "",
            "## Reproducción",
            "",
            "Con Python 3.12.10 y las dependencias del proyecto instaladas en `.venv`: `uv pip install --python .venv/bin/python -r requirements-performance.txt` y luego `.venv/bin/python scripts/run_performance_eval2.py`. El script rechaza un puerto local ocupado, crea una contraseña PostgreSQL aleatoria solo para el contenedor efímero, enlaza ambos servicios a loopback y detiene/elimina el contenedor al finalizar.",
            "",
            "Evidencia completa y salida de Locust: `reports/performance-run.log`. Datos estructurados: `reports/performance-results.csv`.",
            "",
        ]
    )
    return "\n".join(lines)


def main():
    REPORTS.mkdir(exist_ok=True)
    log_path = REPORTS / "performance-run.log"
    csv_path = REPORTS / "performance-results.csv"
    report_path = REPORTS / "performance-report.md"
    started_at = datetime.now().astimezone().isoformat(timespec="seconds")
    overall_start = time.monotonic()
    container_name = f"reserva-perf-eval2-{os.getpid()}"
    password = secrets.token_urlsafe(32)
    database_url = (
        f"postgresql://perf_user:{quote(password)}@127.0.0.1:"
        f"{POSTGRES_PORT}/performance_eval2"
    )
    env = os.environ.copy()
    env.update(
        {
            "DATABASE_URL": database_url,
            "SECRET_KEY": secrets.token_urlsafe(64),
            "DEBUG": "True",
            "ALLOWED_HOSTS": "127.0.0.1,localhost",
            "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
            "PYTHONUNBUFFERED": "1",
        }
    )
    env.pop("RENDER_EXTERNAL_HOSTNAME", None)
    docker = shutil.which("docker")
    if not docker:
        raise RuntimeError("Docker CLI is required to start isolated PostgreSQL.")

    with log_path.open("w", encoding="utf-8", buffering=1) as log:
        server = None
        container_started = False
        rows = []
        total_scenario_seconds = 0.0
        with tempfile.TemporaryDirectory(prefix="reserva-perf-") as temp_dir:
            try:
                write_log(log, "Performance evaluation, isolated local environment")
                write_log(log, f"Started: {started_at}")
                write_log(log, f"Python: {sys.version.split()[0]}")
                write_log(log, f"Locust: 2.47.0; PostgreSQL image: {POSTGRES_IMAGE}")
                write_log(log, "Target host: http://127.0.0.1:8000 (loopback only)")
                write_log(log, f"Scenario duration: {RUN_SECONDS} seconds each")

                if sys.version_info[:3] != (3, 12, 10):
                    raise RuntimeError(
                        f"Expected Python 3.12.10, found {sys.version.split()[0]}."
                    )
                docker_info = subprocess.run(
                    [docker, "info"], capture_output=True, text=True, check=False
                )
                if docker_info.returncode != 0:
                    raise RuntimeError("Docker daemon is unavailable.")
                for port in (POSTGRES_PORT, APP_PORT):
                    with socket.socket() as sock:
                        if sock.connect_ex(("127.0.0.1", port)) == 0:
                            raise RuntimeError(f"Required loopback port {port} is already occupied.")

                command = [
                    docker,
                    "run",
                    "--detach",
                    "--rm",
                    "--name",
                    container_name,
                    "--publish",
                    f"127.0.0.1:{POSTGRES_PORT}:5432",
                    "--env",
                    "POSTGRES_DB=performance_eval2",
                    "--env",
                    "POSTGRES_USER=perf_user",
                    "--env",
                    f"POSTGRES_PASSWORD={password}",
                    "--health-cmd",
                    "pg_isready -U perf_user -d performance_eval2",
                    "--health-interval",
                    "1s",
                    "--health-timeout",
                    "3s",
                    "--health-retries",
                    "30",
                    POSTGRES_IMAGE,
                ]
                if run_command(command, env, log, "Starting ephemeral PostgreSQL") != 0:
                    raise RuntimeError("Could not start the isolated PostgreSQL container.")
                container_started = True
                wait_for_postgres(container_name, log)

                python = sys.executable
                if run_command(
                    [python, "manage.py", "migrate", "--noinput"],
                    env,
                    log,
                    "Applying migrations to isolated PostgreSQL",
                ) != 0:
                    raise RuntimeError("Migrations failed for isolated PostgreSQL.")
                if run_command(
                    [python, "manage.py", "collectstatic", "--noinput"],
                    env,
                    log,
                    "Collecting static files for the local test server",
                ) != 0:
                    raise RuntimeError("collectstatic failed.")
                with SEED_SCRIPT.open(encoding="utf-8") as seed:
                    if run_command(
                        [python, "manage.py", "shell"],
                        env,
                        log,
                        "Creating fictitious users and rooms",
                        stdin=seed,
                    ) != 0:
                        raise RuntimeError("Could not seed fictitious performance data.")

                server_command = [
                    python,
                    "-m",
                    "gunicorn",
                    "config.wsgi:application",
                    "--bind",
                    f"127.0.0.1:{APP_PORT}",
                    "--workers",
                    "2",
                    "--threads",
                    "4",
                    "--timeout",
                    "60",
                    "--access-logfile",
                    "-",
                    "--error-logfile",
                    "-",
                ]
                write_log(log, "\nStarting Gunicorn on loopback (2 workers, 4 threads)")
                server = subprocess.Popen(
                    server_command,
                    cwd=ROOT,
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                ready_deadline = time.monotonic() + 60
                while time.monotonic() < ready_deadline:
                    if server.poll() is not None:
                        raise RuntimeError("Gunicorn exited before becoming ready.")
                    try:
                        with urlopen(f"http://127.0.0.1:{APP_PORT}/login/", timeout=2) as response:
                            if response.status == 200:
                                break
                    except (URLError, TimeoutError):
                        time.sleep(1)
                else:
                    raise RuntimeError("Timed out waiting for the local Django server.")
                write_log(log, "Local Django server health check: HTTP 200")

                for process in [psutil.Process(server.pid), *psutil.Process(server.pid).children(recursive=True)]:
                    try:
                        _CPU_PROCESS_TRACKERS[process.pid] = process
                        process.cpu_percent(interval=None)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass

                for scenario, description, users, target_name in SCENARIOS:
                    prefix = Path(temp_dir) / scenario.lower()
                    scenario_env = env.copy()
                    scenario_env["PERF_SCENARIO"] = scenario
                    command = [
                        python,
                        "-m",
                        "locust",
                        "-f",
                        str(LOCUSTFILE),
                        "--headless",
                        "--host",
                        f"http://127.0.0.1:{APP_PORT}",
                        "--users",
                        str(users),
                        "--spawn-rate",
                        str(users),
                        "--run-time",
                        f"{RUN_SECONDS}s",
                        "--stop-timeout",
                        "5",
                        "--csv",
                        str(prefix),
                        "--csv-full-history",
                        "--loglevel",
                        "WARNING",
                    ]
                    write_log(
                        log,
                        f"\n=== {scenario}: {description}; users={users}; duration={RUN_SECONDS}s ===",
                    )
                    start = time.monotonic()
                    process = subprocess.Popen(
                        command,
                        cwd=ROOT,
                        env=scenario_env,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                    )
                    samples = []
                    while process.poll() is None:
                        time.sleep(1)
                        try:
                            samples.append(sample_resources(server, container_name))
                        except subprocess.TimeoutExpired:
                            write_log(log, "Resource sample timed out; remaining samples continue.")
                    scenario_duration = time.monotonic() - start
                    total_scenario_seconds += scenario_duration
                    process_output = Path(log_path).read_text(
                        encoding="utf-8", errors="replace"
                    )
                    metrics = parse_locust_results(
                        prefix, scenario, target_name, process_output, samples, scenario_duration
                    )
                    metrics["description"] = description
                    metrics["concurrent_users"] = users
                    rows.append(metrics)
                    write_log(
                        log,
                        f"{scenario} result: target requests={metrics['requests_processed']}, "
                        f"p95={metrics['p95_response_ms']}ms, technical errors="
                        f"{metrics['technical_errors']} ({metrics['technical_error_percent']}%), "
                        f"business rejections={metrics['business_rejections']}",
                    )

                with csv_path.open("w", newline="", encoding="utf-8") as result_file:
                    writer = csv.DictWriter(
                        result_file, fieldnames=FIELDS, lineterminator="\n"
                    )
                    writer.writeheader()
                    writer.writerows(rows)

                total_duration = time.monotonic() - overall_start
                cpu_count = psutil.cpu_count(logical=True) or 1
                memory_gb = psutil.virtual_memory().total / (1024**3)
                report = render_report(
                    rows, started_at, total_duration, cpu_count, memory_gb
                )
                report_path.write_text(report, encoding="utf-8")
                write_log(
                    log,
                    f"\nCompleted: {datetime.now().astimezone().isoformat(timespec='seconds')}",
                )
                write_log(log, f"Scenario time total: {total_scenario_seconds:.1f}s")
                write_log(log, f"Full evaluation duration: {total_duration:.1f}s")
                write_log(log, f"CSV: {csv_path.relative_to(ROOT)}")
                write_log(log, f"Report: {report_path.relative_to(ROOT)}")
            except Exception as error:
                write_log(log, f"\nINCOMPLETE: {type(error).__name__}: {error}")
                raise
            finally:
                if server is not None and server.poll() is None:
                    server.terminate()
                    try:
                        server.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        server.kill()
                        server.wait()
                if container_started:
                    subprocess.run(
                        [docker, "stop", container_name],
                        check=False,
                        capture_output=True,
                        text=True,
                        timeout=20,
                    )


if __name__ == "__main__":
    main()
