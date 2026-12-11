# TASK-03 completion design

Status: proposed implementation design. Thresholds are initial local and PoC values to validate under OQ-004 before public release. Existing access and release decisions remain authoritative.

## Sign-in abuse controls

Apply independent limits, using atomic Redis counters with expiry shared by all web processes. Use separate keys for each dimension; never rely on a combined IP-and-account key alone. Return HTTP 429 with `Retry-After` on `/auth/google/start/` and a generic fixed error redirect on callback throttling. Do not include identifiers in responses.

| Boundary | Proposed starting limit | Purpose |
| --- | --- | --- |
| Browser session, start | 10 requests per 10 minutes | Bound repeated starts from one browser. |
| Client IP, start | 120 requests per 10 minutes | Coarse protection while allowing people on a shared network. |
| Client IP, callback | 120 requests per 10 minutes | Bound token exchange and invalid callback traffic. |
| Verified Google issuer and subject, successful callback | 20 per 10 minutes | Bound repeated session creation for one verified identity. |

The app does not know the Google identity at start or on a failed token exchange. Enforce the identity limit only after signature, issuer, audience, expiry and nonce validation and before creating a user or session. Key it with a server-secret HMAC over canonical issuer and subject. Never trust a browser-supplied email, subject, login hint or unverified token as an account identity. Avoid long account lockouts. Google handles credential authentication and its own protections. IP limits remain coarse, so unusually busy shared networks can still reach them. Measure aggregate rejections and tune against representative shared-network traffic.

For direct connections use `REMOTE_ADDR`. For a deployed reverse proxy, accept forwarded client IP only from explicitly configured trusted proxy addresses, with the proxy replacing untrusted forwarded headers. Document and test the exact proxy chain before enabling public traffic. Never trust arbitrary client-supplied forwarding headers. The deployment topology remains under OQ-005.

Redis limiter failure returns a generic temporary-unavailable response and does not start a new exchange or create a session. Use short connection timeouts and record an aggregate failure metric. Provide a local-only development configuration with the same behavior. Set expirations atomically, avoid storing raw IPs or Google subjects in limiter keys, and do not log state, codes, tokens, verifier or callback query strings at the proxy, app server or application layer.

## Callback and session

- Keep server-side authorization code exchange, PKCE S256, state and nonce. Bind each attempt to a live initiating session and consume it atomically before exchange. Reject expired, replayed or concurrent callbacks. A failed exchange consumes the attempt and requires a new start.
- Verify Google ID tokens through the maintained Google library, using bounded network timeouts and cache-aware certificate retrieval. Validate canonical issuer, configured audience, expiry, nonce and subject before account lookup. Treat issuer aliases as one canonical issuer. Persist neither Google tokens nor raw provider responses.
- In one transaction create a first-login user with an unusable password and unique issuer/subject identity. Resolve concurrent first logins to one user. Never link by email. Reject inactive users before issuing a session.
- Rotate the session on successful sign-in. Logout invalidates the session and pending attempts tied to it. Expired and deactivated sessions lose private access on the next request. Configure session lifetime and secure cookies for the deployment before release.
- Configure fixed same-origin success and failure destinations. Implement the destinations with the browser app when available, including generic error and retry affordances. Validate configuration at startup and reject user-controlled redirect destinations. Until the browser routes exist, TASK-03 end-to-end UI acceptance remains pending.

## Verification and completion

1. Run automated tests with controlled Google responses for first and returning sign-in, distinct subjects, issuer aliases, denied or invalid callbacks, nonce/state mismatch, expiry, replay, token verification failure, provider timeout, inactive user, session rotation and expiry, authenticated logout and CSRF enforcement. Verify no user is created on failure and no password is usable.
2. On PostgreSQL, race callback deliveries and first-login creation for the same identity. Assert at most one accepted attempt, one identity and one user. Exercise logout and expiry with an outstanding attempt. Verify failure and retry leave consistent state.
3. On Redis, race requests against every limit, verify expiry and `Retry-After`, simulate unavailability, and exercise multiple browsers and Google accounts sharing one IP. Test direct traffic, trusted proxy chains and spoofed forwarding headers. Check that values and counters do not leak identifiers.
4. Inspect web, proxy and application logs with controlled marker values for code, state and tokens. Verify they are absent for success, denial and errors. Exercise TLS cookie flags in the deployment environment.
5. Run a configured Google OAuth web client with authorized test accounts against the exact callback URI. Record build, environment and results for first login, return, denial, logout and deactivation. Keep credentials out of evidence. This requires configured credentials and a reachable environment.
6. Test cross-account project and asset access when those resources exist in TASK-04. Record the dependency and keep the cross-account portion of T-01 pending until then. Record session expiry, rate thresholds and trusted proxies in deployment acceptance under TASK-10.

References: [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect), [Google ID token validation](https://developers.google.com/identity/gsi/web/guides/verify-google-id-token), [OWASP authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html), [OWASP bot management](https://cheatsheetseries.owasp.org/cheatsheets/Bot_Management_and_Anti-Automation_Cheat_Sheet.html), [OAuth 2.0 Security Best Current Practice](https://www.rfc-editor.org/rfc/rfc9700.html).
