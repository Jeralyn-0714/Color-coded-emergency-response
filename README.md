# IoT Color-Coded Emergency Response System

A Flask web server that receives emergency alerts from ESP32 or LoRa gateways and displays them on a real-time dashboard with a map (Leaflet.js) and live alert feed.

## Features

- **Login & one-time registration**: First user to register becomes the **admin**. After that, registration is closed; the admin adds new users from the Admin page.
- **Admin page**: Add new users (username + password). Only the admin can access `/admin`.
- **REST API**: `POST /api/alert` — accept JSON alerts from IoT devices
- **Dashboard**: Total alerts, active emergencies (24h), devices reporting (login required)
- **Map**: Leaflet map centered on Philippines; markers colored by emergency type
- **Live updates**: Dashboard polls every 5 seconds
- **Mobile responsive**: TailwindCSS, card layout, sticky header
- **Dark mode**: Toggle with persistence
- **Bonus**: Colored badges, loading skeletons, smooth animations

## Project structure

```
emergency-system/
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── dashboard.js
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── login.html
│   ├── register.html
│   └── admin.html
├── app.py
├── models.py
├── database.db      # created on first run
├── requirements.txt
└── README.md
```

## Setup

1. **Create a virtual environment (recommended)**

   ```bash
   cd emergency-system
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux/macOS:
   source venv/bin/activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the server**

   ```bash
   python app.py
   ```

   The app will be at **http://127.0.0.1:5000**. The SQLite database `database.db` is created automatically in the project folder.

4. **First run: create the admin account**

   - Open **http://127.0.0.1:5000**. You will be redirected to **Login**.
   - Click **Register as admin** (only shown when no users exist).
   - Create the first account; that user is the administrator.
   - After that, only the admin can add users via **Admin** (link in the dashboard header).

## Login, register & admin

| Page       | URL        | Who can access                    |
|------------|------------|-----------------------------------|
| Login      | `/login`   | Anyone                            |
| Register   | `/register` | Only when no users exist (one-time) |
| Dashboard  | `/`        | Any logged-in user                |
| Admin      | `/admin`   | Admin only (add users, list users) |
| Logout     | `/logout`  | Logged-in users                   |

## API

### POST /api/alert

Accepts JSON body:

| Field           | Type   | Required | Description                    |
|----------------|--------|----------|--------------------------------|
| emergency_type | string | Yes      | e.g. landslide, medical, fire |
| color          | string | Yes      | green, yellow, red, blue, white|
| latitude       | number | Yes      | WGS84 latitude                 |
| longitude      | number | Yes      | WGS84 longitude               |
| device_id      | string | Yes      | Device identifier              |
| timestamp      | string | No       | Ignored; server uses "now"    |

Example (curl):

```bash
curl -X POST http://127.0.0.1:5000/api/alert \
  -H "Content-Type: application/json" \
  -d '{"emergency_type":"landslide","color":"green","latitude":10.3157,"longitude":123.8854,"device_id":"device_01","timestamp":"auto"}'
```

### GET /api/alerts

Returns latest alerts (for dashboard/map). Query params: `limit` (default 100), `offset` (default 0).

### GET /api/stats

Returns `total_alerts`, `active_emergencies` (last 24h), `devices_reporting`.

## Emergency type colors (map & badges)

| Color  | Example type  |
|--------|----------------|
| Green  | Landslide      |
| Yellow | Medical        |
| Red    | Fire           |
| Blue   | Flood          |
| White  | Assistance     |

## Tech stack

- **Backend**: Python, Flask, SQLite, Flask-SQLAlchemy, Flask-Login
- **Frontend**: HTML5, TailwindCSS (CDN), JavaScript, Leaflet.js, Fetch API

## License

Use and modify as needed for your project.
