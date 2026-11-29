#!/usr/bin/env python3
"""Create a Markdown summary from Django's verbose test-run output."""

import argparse
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


CASE_START = re.compile(r"^(test_[^\s(]+)\s+\(([^)]+)\)")
CASE_STATUS = re.compile(
    r"(?:\.\.\.\s*)?(ok|FAIL|ERROR|skipped(?:\s+.+)?)\s*$"
)
RESULT_SECTION = re.compile(r"^(ERROR|FAIL):\s+.+?\s+\(([^)]+)\)$")
SUMMARY = re.compile(r"^Ran (\d+) tests? in ([\d.]+)s$")
EXCEPTION = re.compile(r"^[\w.]+(?:Error|Exception|Failure):\s*.+$")


def parse_log(log_text):
    cases = {}
    current_case = None
    for line in log_text.splitlines():
        start = CASE_START.match(line)
        if start:
            current_case = start.group(2)
            cases[current_case] = {"status": None, "detail": ""}
        if current_case is None:
            continue
        status_match = CASE_STATUS.search(line)
        if status_match:
            raw_status = status_match.group(1)
            if raw_status.startswith("skipped"):
                status = "skipped"
                detail = raw_status[len("skipped"):].strip().strip("()'\" ")
            else:
                status = {"ok": "passed", "FAIL": "failed", "ERROR": "error"}[
                    raw_status
                ]
                detail = ""
            cases[current_case]["status"] = status
            cases[current_case]["detail"] = detail
            current_case = None

    lines = log_text.splitlines()
    errors = {}
    for index, line in enumerate(lines):
        section = RESULT_SECTION.match(line)
        if not section:
            continue
        end = next(
            (i for i in range(index + 1, len(lines)) if re.fullmatch(r"={10,}", lines[i])),
            len(lines),
        )
        exception = next(
            (entry.strip() for entry in reversed(lines[index + 1:end])
             if EXCEPTION.match(entry.strip())),
            "No exception detail found in the traceback.",
        )
        errors[section.group(2)] = exception

    for test_name, detail in errors.items():
        if test_name in cases:
            cases[test_name]["detail"] = detail

    summary = next((SUMMARY.match(line) for line in lines if SUMMARY.match(line)), None)
    if summary is None:
        raise ValueError("The log does not contain Django's test-count summary.")
    reported_total = int(summary.group(1))
    if len(cases) != reported_total:
        raise ValueError(
            f"Found {len(cases)} individual test results, but the log reports "
            f"{reported_total} tests."
        )
    incomplete = [name for name, result in cases.items() if result["status"] is None]
    if incomplete:
        raise ValueError(f"Missing status for tests: {', '.join(incomplete)}")
    return cases, summary.group(2)


def markdown_cell(value):
    return value.replace("|", r"\|").replace("\n", " ")


def report_summary(report_path):
    text = report_path.read_text(encoding="utf-8")
    result = re.search(
        r"\*\*Resultado de aprobación:\*\* (\d+)/(\d+) \(([\d.]+)%\)", text
    )
    counts = {
        key: re.search(rf"\*\*{label}:\*\* (\d+)", text)
        for key, label in (
            ("passed", "Aprobadas"),
            ("failed", "Fallidas"),
            ("skipped", "Omitidas"),
            ("error", "Errores"),
        )
    }
    if result is None or any(value is None for value in counts.values()):
        raise ValueError(f"Could not read test totals from {report_path}.")
    return {
        "passed": int(result.group(1)),
        "total": int(result.group(2)),
        "percentage": float(result.group(3)),
        **{key: int(value.group(1)) for key, value in counts.items()},
    }


def create_report(
    log_path,
    report_path,
    comparison_path=None,
    document_staticfiles_fix=False,
    database_description="SQLite en memoria (`sqlite:///:memory:`)",
):
    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    cases, duration = parse_log(log_text)
    counts = Counter(result["status"] for result in cases.values())
    total = len(cases)
    passed = counts["passed"]
    percentage = passed / total * 100 if total else 0

    lines = [
        "# Informe de pruebas automatizadas",
        "",
        f"- **Generado (UTC):** {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"- **Python:** {sys.version.split()[0]}",
        "- **Comando:** `python manage.py test --verbosity=2`",
        f"- **Base de datos:** {database_description}",
        f"- **Duración:** {duration} s",
        f"- **Resultado de aprobación:** {passed}/{total} ({percentage:.2f}%)",
        f"- **Aprobadas:** {passed}",
        f"- **Fallidas:** {counts['failed']}",
        f"- **Omitidas:** {counts['skipped']}",
        f"- **Errores:** {counts['error']}",
        "",
        "El porcentaje se calcula como pruebas aprobadas dividido por el total "
        "de pruebas ejecutadas.",
        "",
    ]
    if document_staticfiles_fix:
        lines.extend(
            [
                "## Causa raíz y corrección aplicada",
                "",
                "La configuración de Django usa "
                "`whitenoise.storage.CompressedManifestStaticFilesStorage`, que "
                "requiere el manifiesto generado en `STATIC_ROOT`. La primera "
                "ejecución no ejecutó `collectstatic` antes de las pruebas; al "
                "renderizar plantillas, WhiteNoise no encontró la entrada "
                "`portal.css` y lanzó `ValueError: Missing staticfiles manifest "
                "entry for 'portal.css'`.",
                "",
                "Como corrección exclusiva del entorno de pruebas, se ejecutó "
                "`python manage.py collectstatic --noinput` antes de la suite. "
                "No se modificaron la configuración funcional de la aplicación, "
                "las pruebas ni sus aserciones.",
                "",
            ]
        )
    if comparison_path is not None:
        previous = report_summary(comparison_path)
        previous_percentage = previous["passed"] / previous["total"] * 100
        lines.extend(
            [
                "## Comparación con la primera ejecución",
                "",
                f"- **Primera ejecución:** {previous['passed']}/{previous['total']} "
                f"aprobadas ({previous_percentage:.2f}%), "
                f"{previous['failed']} fallidas, {previous['skipped']} omitidas, "
                f"{previous['error']} errores.",
                f"- **Segunda ejecución:** {passed}/{total} aprobadas "
                f"({percentage:.2f}%), {counts['failed']} fallidas, "
                f"{counts['skipped']} omitidas, {counts['error']} errores.",
                f"- **Cambio en aprobación:** {percentage - previous_percentage:+.2f} "
                "puntos porcentuales.",
                "",
            ]
        )
    error_details = Counter(
        result["detail"]
        for result in cases.values()
        if result["status"] in {"failed", "error"}
    )
    if error_details:
        lines.extend(["## Descripción de errores", ""])
        for detail, count in error_details.items():
            lines.append(f"- **{count} prueba(s):** `{markdown_cell(detail)}`")
        lines.append("")
    lines.extend(
        [
            "## Resultado por prueba",
            "",
            "| Prueba | Resultado | Descripción / detalle |",
            "| --- | --- | --- |",
        ]
    )
    labels = {
        "passed": "Aprobada",
        "failed": "Fallida",
        "skipped": "Omitida",
        "error": "Error",
    }
    for test_name, result in cases.items():
        detail = result["detail"] or "—"
        lines.append(
            f"| `{markdown_cell(test_name)}` | {labels[result['status']]} "
            f"| {markdown_cell(detail)} |"
        )

    lines.extend(["", "## Evidencia", "", f"Registro completo: `{log_path.as_posix()}`.", ""])
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("test_log", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--document-staticfiles-fix", action="store_true")
    parser.add_argument(
        "--database-description",
        default="SQLite en memoria (`sqlite:///:memory:`)",
    )
    arguments = parser.parse_args()
    destination = arguments.report or arguments.test_log.with_name("test-report.md")
    create_report(
        arguments.test_log,
        destination,
        comparison_path=arguments.compare,
        document_staticfiles_fix=arguments.document_staticfiles_fix,
        database_description=arguments.database_description,
    )
