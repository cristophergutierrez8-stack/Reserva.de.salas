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

## Client IP and reverse proxies

Axes resolves the request address from `REMOTE_ADDR` only, through `AXES_IPWARE_META_PRECEDENCE_ORDER = ('REMOTE_ADDR',)`. Client-provided `X-Forwarded-For` and similar headers are not trusted as lockout identifiers. SEG-15 verifies that changing such a header does not change the stored address or evade the pair lockout.

This test environment cannot verify the public deployment's reverse-proxy behavior. Before deployment, confirm that the trusted proxy provides the intended client address in the server's `REMOTE_ADDR`, and that the application cannot be reached through an alternate path that bypasses that proxy. Do not start trusting a forwarded header unless the trusted proxy chain and overwrite/append behavior have been verified and direct client spoofing is excluded.

## Residual risk

The pair policy allows an attacker to distribute guesses across different source IPs for one account. It deliberately avoids network-wide lockouts that could deny service to an institution sharing a public address. Future defenses to assess include MFA, breached-password screening, alerting, progressive account-level throttling, and adaptive challenges. Any additional control must avoid locking out unrelated users on a shared institutional IP.

The formal requirement change and preserved prior wording are recorded in `reports/requirements-change-log.md`; individual outcomes are in `reports/test-report-v5.md`.
