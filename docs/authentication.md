# Authentication and lockout policy

## Current policy

The project pins Django Axes 8.3.1 in `requirements.txt`. Axes 8.3.1 accepts grouped `AXES_LOCKOUT_PARAMETERS`, where an inner list combines identifiers with AND semantics. The active settings are:

- `AXES_FAILURE_LIMIT = 3`
- `AXES_COOLOFF_TIME = timedelta(minutes=60)`
- `AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]`
- `AXES_RESET_ON_SUCCESS = True`
- `AXES_ENABLE_ACCESS_FAILURE_LOG = True`

Consequently, only the matching username/IP pair is locked. Other usernames sharing the address and the same username using a different address are not blocked by that pair. The third failed attempt activates the lockout; a correct password does not bypass an active lockout. After 60 minutes the pair can authenticate again. Successful authentication before lockout clears the attempt counter.

The user-facing lockout response uses `templates/users/lockout.html`. Axes records failures and lockouts through its database handler and application logs. Password inputs are masked in stored request data; the failure-log model stores attempt metadata, not password fields. SEG-14 checks the persisted records.

## Administrative account creation

When an administrator creates a user, `UserAdminForm` requires a confirmation value and compares it with the password on the server. Django's configured password validators remain authoritative, and the view stores the password with `set_password()`. The confirmation is an extra form field, not a `User` model field, so it is never persisted. Frontend feedback and independent visibility controls supplement, but do not replace, backend validation.

## Client IP and reverse proxies

Axes resolves the request address from `REMOTE_ADDR` only, through `AXES_IPWARE_META_PRECEDENCE_ORDER = ('REMOTE_ADDR',)`. Client-provided `X-Forwarded-For` and similar headers are not trusted as lockout identifiers. SEG-15 verifies that changing such a header does not change the stored address or evade the pair lockout.

Render documents that inbound web-service requests are forwarded to the service port and that the service is not directly reachable over the public internet ([Render web services](https://render.com/docs/web-services)). The Django production setting also trusts `X-Forwarded-Proto` to determine HTTPS, so that header must remain controlled by Render's proxy.

The documentation available for this review does not establish whether Render overwrites or appends client-supplied `X-Forwarded-For`, nor whether the resulting socket peer in `REMOTE_ADDR` is the original client or Render's proxy. Therefore, the current Axes setting safely ignores spoofable forwarding headers but cannot be claimed to distinguish actual client IPs on Render. Verify the header behavior using Render's documented proxy behavior or a controlled staging deployment before changing the setting; never trust the leftmost forwarded value without establishing the trusted-proxy chain and parsing rules.

## Residual risk

The pair policy allows an attacker to distribute guesses across different source IPs for one account. It deliberately avoids network-wide lockouts that could deny service to an institution sharing a public address. Future defenses to assess include MFA, breached-password screening, alerting, progressive account-level throttling, and adaptive challenges. Any additional control must avoid locking out unrelated users on a shared institutional IP.

The formal requirement change and preserved prior wording are recorded in `reports/requirements-change-log.md`; individual outcomes are in `reports/test-report-v5.md`.
