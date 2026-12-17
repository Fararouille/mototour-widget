# IONOS Mototour Widget

A self-hosted motorcycle tour booking widget that works exactly like the Nile Aviation widget, but fully customizable with an admin panel. Built with FastAPI + SQLite.

## Quick Start

### 1. Run the API

```
cd api
run.bat
```

Or manually:
```
cd api
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

The API will start at **http://localhost:8000**

### 2. Access the Admin Panel

Open **http://localhost:8000/admin-panel** in your browser.

**Default login:**
- Username: `admin`
- Password: `admin123`

**IMPORTANT:** Change these in `api/.env` before going to production!

### 3. Add Your Content

From the admin panel you can:

| Section | What it does |
|---------|-------------|
| **Programs** | Create tour programs (e.g. "Marocco Desert Tour", "Alps Adventure"). Each has a slug (URL id), duration, base price. |
| **Motorcycles** | Add motorcycles per program (brand, model, cc, price/day, availability) |
| **Hotels** | Add hotels per program (name, stars, location, price/night) |
| **Activities** | Add activities per program (included in price, or extra cost) |
| **Dates** | Set available departure dates with spot limits and optional price overrides |
| **Bookings** | View and manage incoming customer booking requests |

### 4. Embed the Widget on IONOS

**Option A — iframe snippet:**

Copy this into an IONOS HTML Embed block:
```html
<iframe src="https://mototour-api.nileaviation.workers.dev/embed/widget?program_slug=atlas-morocco"
        width="100%" height="1200" style="border:none;border-radius:16px;display:block;background:#f8fafc;"
        allow="payment"></iframe>
```

> **IMPORTANT:** Do NOT add `loading="lazy"` to the iframe. Lazy iframes get
> unloaded when they scroll out of view and reloaded when they come back,
> which looks like the widget "refreshing" on every scroll and wipes the
> visitor's selections. Keep it out.

Replace `atlas-morocco` with the slug of the program you want to show.

**Option B — the loadable snippet (see `IONOS_EMBED_SNIPPET.html`):**

Each **program page** on your site gets its own widget by just changing the `data-program-slug` attribute:
```html
<div id="ionos-mototour-embed"></div>
<script data-api-url="https://your-api.com" data-program-slug="alps-adventure">
  // (script from IONOS_EMBED_SNIPPET.html)
</script>
```

So the same widget works on every program page — each one shows its own dates, bikes, hotels, and activities. Customers pick a date, a motorcycle, a hotel, and see a live price breakdown, then submit a booking.

---

## API Endpoints

### Public (widget-facing, no auth)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/widget/programs` | List all active programs |
| GET | `/widget/programs/{slug}` | Full program detail (dates, bikes, hotels, activities) |
| POST | `/widget/bookings` | Submit a booking |
| GET | `/embed/widget?program_slug=X` | Self-contained HTML widget page for iframe |

### Admin (JWT auth required)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/admin/login` | Get JWT token |
| GET/POST | `/admin/programs` | List / create programs |
| GET/PUT/DELETE | `/admin/programs/{id}` | Get / update / delete program |
| GET/POST | `/admin/motorcycles` | List / create motorcycles |
| PUT/DELETE | `/admin/motorcycles/{id}` | Update / delete motorcycle |
| GET/POST | `/admin/hotels` | List / create hotels |
| PUT/DELETE | `/admin/hotels/{id}` | Update / delete hotel |
| GET/POST | `/admin/activities` | List / create activities |
| PUT/DELETE | `/admin/activities/{id}` | Update / delete activity |
| GET/POST | `/admin/dates` | List / create dates |
| PUT/DELETE | `/admin/dates/{id}` | Update / delete date |
| GET | `/admin/bookings` | List bookings |
| PUT | `/admin/bookings/{id}/status` | Change booking status |

---

## Deploying to IONOS / Cloud

The recommended approach (same as Nile Aviation) is:

1. **Deploy the FastAPI app** to a hosting provider (Fly.io, Render, or any service that can run a Python/FastAPI app) — or run it behind the IONOS Cloudflare tunnel.
2. **Set the CORS origins** in the `.env` to include your IONOS domain.
3. **Use the iframe or script snippet** on your IONOS site pointing at the deployed API.

See the Nile project's `HOW_TO_DEPLOY_TO_IONOS.md` for the cloudflare-tunnel deployment pattern that this project mirrors.

---

## Configuration (`api/.env`)

```
SQLITE_PATH=./mototour.db      # SQLite file location
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=...               # Comma-separated allowed origins
ADMIN_USERNAME=admin           # CHANGE THIS
ADMIN_PASSWORD=admin123        # CHANGE THIS
JWT_SECRET=your-secret-key     # CHANGE THIS
```

---

## Project Structure

```
widget mototour/
├── api/
│   ├── main.py              # FastAPI app entry
│   ├── admin.html           # Admin panel UI
│   ├── IONOS_EMBED_SNIPPET.html  # Copy-paste embed snippet
│   ├── run.bat              # One-click start
│   ├── .env / .env.example
│   └── app/
│       ├── config.py        # Settings
│       ├── database.py      # SQLite layer + schema
│       ├── auth.py          # Admin auth + JWT
│       ├── models.py        # Pydantic models
│       └── routes/
│           ├── admin.py     # Admin CRUD API
│           ├── widget.py    # Public widget API
│           └── embed_widget.py  # Embed HTML page
```

**Note:** This is a brand-new project with its own database, schema, code, and admin panel. Nothing in the original `C:\Users\hp\Desktop\Nile aviation project` was touched or modified.
