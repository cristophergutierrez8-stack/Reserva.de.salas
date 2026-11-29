import os
import re
import threading
from datetime import date, timedelta
from urllib.parse import urlparse

from locust import HttpUser, between, events, task
from locust.exception import StopUser


SCENARIO = os.environ.get("PERF_SCENARIO", "PR02").upper()
if SCENARIO not in {"PR01", "PR02", "PR03", "PR04", "PR05", "PR06"}:
    raise ValueError(f"Unknown performance scenario: {SCENARIO}")

USER_COUNT = 100
PASSWORD = "PerfEvalOnly2026!"
_user_counter = 0
_user_counter_lock = threading.Lock()
_business_rejections = 0
_business_rejections_lock = threading.Lock()
_CSRF_PATTERN = re.compile(
    r'name=["\']csrfmiddlewaretoken["\']\s+value=["\']([^"\']+)["\']'
)


def _next_user_index():
    global _user_counter
    with _user_counter_lock:
        index = _user_counter % USER_COUNT
        _user_counter += 1
        return index


def _csrf_token(response):
    match = _CSRF_PATTERN.search(response.text)
    return match.group(1) if match else None


def _path(response):
    return urlparse(response.headers.get("Location", "")).path


class ReservationPerformanceUser(HttpUser):
    wait_time = between(0.25, 0.75)

    def on_start(self):
        index = _next_user_index()
        self.username = f"perf_user_{index:03d}"
        self.room_id = index + 1
        self.booking_index = 0
        if SCENARIO != "PR01":
            self._login(f"{SCENARIO} setup login")

    def _login(self, request_name):
        with self.client.get(
            "/login/", name=f"{SCENARIO} setup login form", catch_response=True
        ) as form_response:
            token = _csrf_token(form_response)
            if form_response.status_code != 200 or not token:
                form_response.failure("Login form or CSRF token unavailable")
                raise StopUser()
            form_response.success()

        with self.client.post(
            "/login/",
            data={
                "username": self.username,
                "password": PASSWORD,
                "csrfmiddlewaretoken": token,
            },
            headers={"Referer": f"{self.host}/login/"},
            name=request_name,
            catch_response=True,
            allow_redirects=False,
        ) as login_response:
            if login_response.status_code == 302 and _path(login_response) == "/dashboard/":
                login_response.success()
                return
            login_response.failure(
                f"Login did not redirect to dashboard (HTTP {login_response.status_code})"
            )
            raise StopUser()

    @task
    def run_scenario(self):
        if SCENARIO == "PR01":
            self._measure_login()
        elif SCENARIO == "PR03":
            self._create_reservation()
        else:
            self._availability()

    def _measure_login(self):
        with self.client.get(
            "/login/", name="PR-01 login form", catch_response=True
        ) as form_response:
            token = _csrf_token(form_response)
            if form_response.status_code != 200 or not token:
                form_response.failure("Login form or CSRF token unavailable")
                return
            form_response.success()

        with self.client.post(
            "/login/",
            data={
                "username": self.username,
                "password": PASSWORD,
                "csrfmiddlewaretoken": token,
            },
            headers={"Referer": f"{self.host}/login/"},
            name="PR-01 login",
            catch_response=True,
            allow_redirects=False,
        ) as login_response:
            if login_response.status_code != 302 or _path(login_response) != "/dashboard/":
                login_response.failure(
                    f"Login did not redirect to dashboard (HTTP {login_response.status_code})"
                )
                return
            login_response.success()

        with self.client.get(
            "/dashboard/", name="PR-01 setup dashboard", catch_response=True
        ) as dashboard_response:
            token = _csrf_token(dashboard_response)
            if dashboard_response.status_code != 200 or not token:
                dashboard_response.failure("Dashboard or logout CSRF token unavailable")
                return
            dashboard_response.success()

        self.client.post(
            "/logout/",
            data={"csrfmiddlewaretoken": token},
            headers={"Referer": f"{self.host}/dashboard/"},
            name="PR-01 setup logout",
            allow_redirects=False,
        )

    def _availability(self):
        with self.client.get(
            "/disponibilidad/",
            name=f"{SCENARIO} availability",
            catch_response=True,
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Availability returned HTTP {response.status_code}")

    def _create_reservation(self):
        global _business_rejections
        reservation_date = date.today() + timedelta(
            days=2 + self.booking_index // 2
        )
        start_time = "10:00" if self.booking_index % 2 == 0 else "12:00"
        end_time = "11:00" if self.booking_index % 2 == 0 else "13:00"
        self.booking_index += 1

        with self.client.get(
            "/reservas/nueva/",
            name="PR-03 setup reservation form",
            catch_response=True,
        ) as form_response:
            token = _csrf_token(form_response)
            if form_response.status_code != 200 or not token:
                form_response.failure("Reservation form or CSRF token unavailable")
                return
            form_response.success()

        with self.client.post(
            "/reservas/nueva/",
            data={
                "room": self.room_id,
                "date": reservation_date.isoformat(),
                "start_time": start_time,
                "end_time": end_time,
                "attendees_count": 1,
                "csrfmiddlewaretoken": token,
            },
            headers={"Referer": f"{self.host}/reservas/nueva/"},
            name="PR-03 create reservation",
            catch_response=True,
            allow_redirects=False,
        ) as response:
            if response.status_code == 302 and _path(response) == "/reservas/mis-reservas/":
                response.success()
            elif response.status_code == 200:
                with _business_rejections_lock:
                    _business_rejections += 1
                response.success()
            else:
                response.failure(
                    f"Unexpected response to reservation (HTTP {response.status_code})"
                )


@events.test_stop.add_listener
def report_business_rejections(environment, **_kwargs):
    print(f"BUSINESS_REJECTIONS={_business_rejections}")
