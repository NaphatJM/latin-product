# Authentication

Google is the participant sign-in provider for the PoC. Use [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect) over OAuth 2.0 with a server-side authorization code flow. This decision supersedes username/password registration and product-issued JWTs.

## Sign-in and account identity

The browser starts sign-in through Django. Django redirects to Google, exchanges the callback code server-side and validates the ID token before creating an app session. Request only the `openid` scope for the identity baseline. Use the canonical issuer and `sub` as the stable identity. On first successful sign-in, atomically create a local participant with an unusable password and an identity mapping. Returning sign-ins resolve the same `AUTH_USER_MODEL` record. Linking to existing accounts by email is prohibited.

Google tokens are used for the sign-in exchange only. The browser uses an expiring, server-side Django session for product requests. Logout invalidates the local session. The Google account session is independent. Designated staff use controlled Django administration to deactivate accounts. Check the local active flag on every protected request and during Google sign-in.

## API and acceptance

The app session defaults to 30 days from sign-in. Deployments can set `DJANGO_SESSION_COOKIE_AGE` in seconds. Opening the home page or reading the current account does not renew the session.

Follow the routes in [API](../docs/API.md) and the callback, cookie and CSRF rules in [Security](../docs/SECURITY.md). Guests can open published links. Copying, editing, cart and checkout require a valid app session and applicable ownership checks.

Exercise first and repeat sign-in, provider denial, invalid and replayed callbacks, expired sessions, logout, deactivation and cross-account reads or URL issuance in T-01. Use controlled provider responses for automated tests and a configured Google OAuth client for demo acceptance. Public sign-in follows the existing release gate.
