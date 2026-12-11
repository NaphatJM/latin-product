# Authentication

## Overview and business objective

Give PoC participants controlled access to editing and simulated shopping while guests can open published designs. The requirements are FR-001, NFR-001. See [SPEC.md](../SPEC.md).

## Actors, permissions and preconditions

A provisioned active user signs in with an operator-issued account. Operator administration is restricted to designated staff. Private resources remain owner-scoped. Guest access is limited to the published view defined in [sharing](sharing.md). An operator has authorized a participant and provisioned a unique account.

## Main workflow

The operator provisions the account and delivers credentials through the approved internal channel. The client obtains a CSRF cookie. The user signs in and the browser loads account identity. Signing out invalidates the session.

## Alternative workflows

Operator deactivates an account through Django administration. The next protected request is denied. Credential recovery is operator-assisted during the PoC.

## Inputs, outputs and validation

Username and password are strings. Return public user ID and username. Operator record uses the existing User model. Validate credentials and CSRF, throttle attempts and redact secrets.

## Business logic, errors and edge cases

A generic error covers incorrect credentials and inactive users. An expired session prompts sign-in. Foreign IDs return the same response as missing IDs. Apply the relevant invariants in [BUSINESS-LOGIC.md](../docs/BUSINESS-LOGIC.md).

## Data and API dependencies

Use the entity definitions in [DATABASE.md](../docs/DATABASE.md) and the Auth and private resource rules section of [API.md](../docs/API.md).

## Acceptance criteria

Two users can sign in independently. User A cannot list, access or obtain a URL for B's resources. Sign-out and deactivation invalidate further application access. Guest access to published links requires no account. Copying, editing, cart and checkout require an active session. See T-01, T-13 and T-14 in [TEST-PLAN.md](../plans/TEST-PLAN.md).

## Related specifications

- [Projects and uploads](projects-and-uploads.md)
- [Security](../docs/SECURITY.md)
