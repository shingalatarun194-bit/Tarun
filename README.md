# Farm Intel

Farming assistance website: crops, fertilizers, government schemes, market prices, and nearby agro services.

## Stack

- **Frontend:** HTML, CSS, Bootstrap 5, JavaScript (responsive, farmer-friendly UI)
- **Backend:** Python Flask (REST APIs, session auth, role-based access)
- **Database:** MySQL (normalized schema with PKs, FKs, one-to-many and many-to-many)

## Setup

### 1. MySQL

Create the database and tables:

```bash
mysql -u root -p < schema.sql
```

Or run the contents of `schema.sql` in MySQL Workbench / any MySQL client.

### 2. Python

```bash
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

### 3. Environment

Copy `.env.example` to `.env` and set your MySQL credentials and `SECRET_KEY`:

```
SECRET_KEY=your-secret-key
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your-password
MYSQL_DB=farm_intel
MYSQL_PORT=3306
```

### 4. Run

```bash
python app.py
```

Open http://127.0.0.1:5000

## Pages

| Page | URL | Description |
|------|-----|-------------|
| Home | `/` | Landing and quick links |
| About | `/about` | About Farm Intel |
| Contact | `/contact` | Contact form |
| Search | `/search` | Search crops, fertilizers, schemes, prices, agro services |
| Login | `/login` | Farmer/Admin login |
| Register | `/register` | Register as farmer or admin |
| Dashboard | `/dashboard` | Farmer dashboard or Admin dashboard (by role) |

## Roles

- **Farmer:** Dashboard with crop info, fertilizer guidance, schemes, market prices, nearby agro services (filter by district).
- **Admin:** Dashboard with CRUD for crops, fertilizers, schemes, market prices, agro services, and admin logs.

## API (examples)

- `POST /api/register` — Register (body: name, email, password, role, phone)
- `POST /api/login` — Login (body: email, password)
- `GET /api/me` — Current user (requires login)
- `GET/POST /api/crops`, `GET/PUT/DELETE /api/crops/<id>`
- `GET/POST /api/fertilizers`, `GET/PUT/DELETE /api/fertilizers/<id>`
- `GET/POST /api/schemes`, `GET/PUT/DELETE /api/schemes/<id>`
- `GET/POST /api/market-prices`, `GET/PUT/DELETE /api/market-prices/<id>`
- `GET/POST /api/agro-services`, `GET/PUT/DELETE /api/agro-services/<id>`
- `GET /api/admin/logs` — Admin logs (admin only)

Frontend uses `fetch()` with `credentials: 'include'` for session cookies.

## Database (summary)

- **users** — id, email, password_hash, name, role (farmer/admin), phone
- **crops** — id, name, description, season, growing_period_days, water_requirements
- **fertilizers** — id, name, type, npk_ratio, usage_instructions
- **crop_fertilizer** — crop_id, fertilizer_id (many-to-many)
- **schemes** — id, name, description, eligibility, benefits, deadline, link
- **market_prices** — id, crop_id (FK), market_name, price_per_kg, record_date, source
- **agro_services** — id, name, type, contact_person, phone, address, district
- **admin_logs** — id, admin_id (FK), action, entity_type, entity_id, details, created_at
