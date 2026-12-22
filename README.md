# StudyMate 3.0 — Full-stack Student Planner

## Included
- Student registration and login with hashed passwords
- Flask REST API with session authentication
- MySQL persistence (students and planner items)
- Student-owned schedules, exams, assignments, notes and goals
- Admin dashboard showing users and item counts
- JSON API synchronization: data is stored on the server and fetched after login on another device
- Capacitor Android project configuration and Local Notifications plugin integration
- Vite build setup for the Android web bundle

## A. Run locally on Windows

### 1. Install prerequisites
Install Python 3.10+ and MySQL Server / MySQL Workbench. Install Node.js LTS for Android packaging.

### 2. Create the database
Open MySQL Workbench and run `schema.sql`. This creates the `studymate` database.

### 3. Configure Python
Open PowerShell in this project folder:

```powershell
py -m venv venv
.\venv\Scripts\activate.bat
py -m pip install -r requirements.txt
copy .env.example .env
```

Edit `.env`: set your MySQL password and a long random `SECRET_KEY`. Do not share or commit `.env`.

### 4. Start Flask
```powershell
py app.py
```
Open `http://127.0.0.1:5000`.

On first start, Flask creates its tables. Student registration is open from the app.

### 5. Create the administrator
Stop Flask with Ctrl+C, set `ADMIN_NAME`, `ADMIN_EMAIL`, and a unique `ADMIN_PASSWORD` in `.env`, then run:

```powershell
flask --app app create-admin
py app.py
```
Log in with the admin email/password. Admin role is never selectable in public registration.

## B. Cloud synchronization / deployment
The frontend sends planner changes to Flask APIs; MySQL is the shared source of truth. Deploy Flask to a Python host and use a managed MySQL database. Set `DATABASE_URL` to a provider connection string if available, plus `SECRET_KEY` and `COOKIE_SECURE=true`.

For production:
- Serve frontend and API from the same origin (recommended), or configure CORS and cookie domains carefully.
- Use HTTPS. Session cookies require secure transport.
- Restrict database network access and use a least-privilege database user.
- Back up the MySQL database.
- Add CSRF protection and rate limiting before public production use.
- Do not use Flask's development server in production; use Gunicorn (example: `gunicorn app:app`).

Cloud sync means the data is saved on the backend and reloaded when a student signs in from another device. This project does not include real-time websocket sync.

## C. Build the Android app

The Android app uses the same web frontend bundle and calls the Flask backend. The API must be deployed to a public HTTPS URL before using it outside your development computer. Set `window.STUDYMATE_API_BASE` in `www/config.js` to your deployed Flask HTTPS origin before building the Android bundle; configure CORS and cookie credentials appropriately. For robust mobile authentication, token-based auth is usually preferable to cross-site session cookies.

Install dependencies:
```powershell
npm install
npm run build
npx cap add android
npm install @capacitor/local-notifications
npx cap sync android
npx cap open android
```
If `android` already exists, skip `npx cap add android`. Android Studio must be installed with Android SDK and a compatible JDK. In Android Studio, wait for Gradle sync, choose a device/emulator, and run.

The code schedules local Android notifications through `@capacitor/local-notifications` when the plugin is available. Review Android notification permission prompts and exact-alarm behavior for your target Android version. Test on a real phone. The student must open the app and grant notification permission; the app needs the server-synced planner items on that device before it can schedule them.

## D. Generate an APK
In Android Studio:
1. Wait for Gradle sync to finish.
2. Select **Build → Build Bundle(s) / APK(s) → Build APK(s)** for a test APK.
3. Use **Build → Generate Signed Bundle / APK** for a release APK. Create and safely back up your signing keystore.
4. Test the release build on a real device before distribution.

Typical debug APK output:
`android/app/build/outputs/apk/debug/app-debug.apk`

This source package is not itself a compiled APK. APK compilation requires Android Studio/SDK/JDK on your computer and a release signing key for a distributable release.

## Important project limitations / next production work
- This is a starter full-stack project, not a fully audited production service.
- Admin dashboard currently lists accounts and item counts; it does not expose student passwords.
- Planner CRUD is implemented for create/list/update/delete; admin can inspect aggregate user activity.
- Android local reminders are scheduled from the items currently loaded when the user taps Enable Android reminders. Changes should be re-scheduled by tapping the button again.
- Android background alarms and exact timing are subject to OS permission and battery policies.
- Cloud data sync requires a deployed Flask API and reachable MySQL database; localhost is only for development.
- Before public launch, add CSRF protection, rate limiting, email verification, password reset, privacy policy, backup/restore, audit logging and automated tests.
