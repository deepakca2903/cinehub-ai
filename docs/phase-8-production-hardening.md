# Phase 8: Production readiness and security hardening

## Included

- Security response headers: MIME sniffing protection, clickjacking protection, a restrictive referrer policy, and disabled unused camera/microphone/location access. HSTS is sent only for HTTPS requests.
- Per-IP request limits for login, registration, email OTP, and password reset endpoints. A `429` response includes `Retry-After`.
- Admin-only OTP provider status. It reports configuration state and provider name, never credentials or sender details.
- `/health/ready` reports database and OTP email configuration without returning database host details. It returns `503` when the database is unavailable.
- Provider logs record acceptance/failure and provider status only; they do not log OTP values or recipient addresses.

## Email configuration

For local development, Gmail SMTP can use `SMTP_EMAIL` and a Gmail App Password in `SMTP_APP_PASSWORD`. Spaces pasted from Google's grouped display are removed automatically.

For Railway Free, Trial, and Hobby, use the HTTPS provider path:

```text
RESEND_API_KEY=<private Resend key>
EMAIL_FROM=CineHub AI <sender-on-a-verified-domain>
```

The Resend testing sender is restricted to the Resend account owner's address. Use a verified sending domain to send to other recipients.

## Rate limit scope

Limits are per client IP and held in the application process. They are suitable for a single app instance; a multi-instance deployment should move this counter to shared storage or enforce an equivalent edge limit.
