# Password recovery email setup

Karigar sends password reset links through SMTP. The site owner must configure these environment variables before starting the server:

- `KARIGAR_SMTP_HOST`: SMTP server host
- `KARIGAR_SMTP_PORT`: SMTP port (defaults to `587`)
- `KARIGAR_SMTP_USER`: SMTP login name, if required
- `KARIGAR_SMTP_PASSWORD`: SMTP app password or credential, if required
- `KARIGAR_SMTP_FROM`: sender address (defaults to `KARIGAR_SMTP_USER`)
- `KARIGAR_SMTP_SSL`: set to `true` when the provider requires implicit TLS; otherwise STARTTLS is used
- `KARIGAR_PUBLIC_URL`: public base URL used in reset links (defaults to `http://127.0.0.1:8000`)

Keep SMTP credentials in the server environment. Do not put them in frontend files or commit them to the project. Reset links expire after 30 minutes and can only be used once. Changing a password signs that account out of all active sessions.
