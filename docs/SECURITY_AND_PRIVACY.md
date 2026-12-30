# Security and Privacy

## 1. Synthetic Patient Data Policy
This academic prototype uses **only synthetic/sample patient data** (`DR-SMP-xxxx`). No real Aadhaar numbers, phone numbers, addresses, or real patient medical records should ever be entered.

## 2. Password & Authentication Security
- Passwords are never stored in plain text; they are hashed with **salted bcrypt** via `pwdlib`.
- Authentication uses signed **HS256 JWT** access tokens with expiration (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- Role-based access control (`require_admin`) restricts user management and model registry endpoints to `admin` accounts.

## 3. Secrets & Configuration
- All secrets (`JWT_SECRET_KEY`, `DB_PASSWORD`) live in `.env`, which is excluded from Git via `.gitignore`.
- Database connection URLs percent-encode passwords via `urllib.parse.quote_plus`.

## 4. Upload & File Storage Safety
- Only `.jpg`, `.jpeg`, and `.png` extensions up to `10 MB` are accepted.
- Bytes are decoded with OpenCV before processing; corrupted or blank files are rejected (`400` / `422`).
- Uploaded files are saved under generated **UUID filenames** inside `storage/`, preventing path-traversal attacks.
- Saved retinal images and PDF reports are served only through **JWT-authenticated FastAPI endpoints**, not public static directories.
