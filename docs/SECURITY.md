# Security and privacy requirements

## Identity and access

Use existing Django account administration with separate operator and participant permissions. Use server-side Google OpenID Connect authorization code flow and an HTTPS Django session cookie with Secure, HttpOnly and SameSite=Lax. Require CSRF for unsafe app requests. Use short-lived, single-use state and nonce bound to the initiating browser, and PKCE with S256. Validate the ID token signature, issuer, audience, expiry and nonce before account creation or sign-in. Deactivation takes effect on subsequent product requests. Restrict and audit operator deactivation. Rate-limit sign-in attempts and return generic authentication failures. Register exact callback URLs per environment. Keep client secrets server-side and redact authorization codes, tokens and callback query strings from logs.

Check ownership through the parent project before resource reads, mutations and signed URL issuance. Use the same generic 404 for absent and out-of-scope resource IDs. Apply the policy to nested resources, list results, worker credentials and storage keys. Scope worker identities to assigned work and allowed artifact locations.

### Published design links

A guest can view only the published projection and its approved share assets and product sources. Resolve the layout through a share-specific identifier and check its availability on each read. Keep source photos, jobs, owner metadata and private storage URLs outside the projection. After revocation deny new requests for the share. Enforce an active account with a valid app session for copies, edits and checkout. Treat product URLs and seller contact fields as curated external content.

### Checkout demo

Isolate the simulation from payment, fulfillment and supplier integrations. Use fixture pricing and test accounts. Collect no payment credentials or shipping addresses and label the flow and confirmation as simulated.

## Media and provider boundaries

- Validate decoded type, content length, pixel count and decompression limits. Strip unnecessary metadata before provider use. Treat images, meshes and provider outputs as untrusted.
- Enforce supported GLB structure, finite geometry, approved asset budgets and embedded dependencies. Reject unsafe references and URLs outside configured provider or storage allowlists.
- Use TLS, private artifact buckets, least-privilege storage principals and expiring URLs scoped to operation and key. Keep separate staging and published object locations. Restrict storage CORS to the approved web origin.
- For PoC, use authorized fixtures and record permissions for outbound use. For real pilot images, record affirmative consent for an approved provider and disclosed data scope. Recheck authorization before every outbound call, including retries and fallback. If no approved route is available, stop before disclosure and return a safe error.
- Enforce the approved lifecycle for source media, intermediates, consent records, audit logs and exports. OQ-003 gates use of real pilot imagery.

Configure the private S3 endpoints, bucket, signed URL lifetime and storage CORS for the environment. Give the backend principal only the required staging and verified object permissions. Local Celery Beat schedules staging and post-job source cleanup hourly. Use `manage.py cleanup_uploads` for an operator-triggered run and monitor failures for retry. Post-job raw-photo deletion requires the termination record and a protected-reference check. Link revocation stops further share reads and URL issuance. URLs already issued keep their configured lifetime.

Guest reads of project-scoped shells use short-lived application grants and check share revocation on every fetch. Their URLs omit underlying storage keys. Gunicorn omits raw paths and Django masks share paths. Set the same rules on any hosted proxy, CDN and telemetry collector. If a link appeared in logs, revoke it and publish a replacement through the owner API.

Verified uploads with no job expire after 24 hours. Source download grants end by the logical deadline even if physical cleanup is pending. Content validation failures are recorded for the upload session. Start a fresh session after a terminal validation failure. Missing objects and temporary storage errors can retry the existing session.

## Secrets, abuse controls and audit

Load secrets from managed runtime configuration. Keep credentials, signed URLs, real images and raw provider responses out of logs. Rate-limit sign-in, uploads and job submission by appropriate account or network boundary. Bound media, request, worker and provider usage. Limit provider access to approved destinations. Record operator actions, consent, provider dispatch outcome, job lifecycle and private URL issuance using actor/resource IDs, timestamps, outcome and correlation ID. Restrict audit access and review access-control, CSRF, file-validation, credential-handling and egress risks using OWASP principles.

Verify access denials with two independent accounts. Also test session expiry, logout, deactivated accounts, applicable CSRF checks, expiry and scope of signed URLs, file validation, provider consent denial, retention and log redaction. Exercise the guest link, revocation, copy permissions and mock checkout isolation. See [test plan](../plans/TEST-PLAN.md).
