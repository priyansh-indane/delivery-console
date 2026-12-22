# Delivery Management Console

<img src="docs/dashboard.png" alt="Delivery Console dashboard" width="700">

A full-stack delivery operations dashboard for managing orders, stores, riders,
and live delivery movement. Administrators can create and track orders, while
riders can view their assigned work and current position.

## Features

- Role-based authentication for administrators and riders
- Kanban-style order board with placed, accepted, assigned, picked-up,
  delivered, and cancelled states
- Automatic order acceptance deadline and rider assignment
- Nearest-free-rider assignment with a maximum of two active orders per rider
- Background rider movement simulation through stores and customer locations
- Live admin map for stores, riders, routes, and delivery destinations
- Rider dashboard with active orders and delivery history
- Automatic API data refresh for near-real-time updates

## Tech Stack

**Backend**

- Python and FastAPI
- PostgreSQL
- SQLAlchemy 2
- Pydantic settings
- JWT authentication and bcrypt passwords
- Uvicorn

**Frontend**

- React 19
- Vite
- React Router
- React Leaflet and Leaflet
- OpenStreetMap tiles

## Project Structure

```text
delivery-console/
├── backend/
│   ├── app/
│   │   ├── routers/       # Authentication, orders, riders, and stores APIs
│   │   ├── services/      # Assignment, movement, and order transitions
│   │   ├── config.py      # Environment configuration
│   │   ├── db.py          # SQLAlchemy database setup
│   │   ├── models.py      # Database models
│   │   ├── schemas.py     # API request and response models
│   │   └── worker.py      # Background processing loop
│   ├── .env.example
│   ├── requirements.txt
│   └── seed.py
└── frontend/
    ├── src/
    │   ├── Admin.jsx
    │   ├── Rider.jsx
    │   └── api.js
    ├── package.json
    └── vercel.json
```

## Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer
- npm
- PostgreSQL

## Backend Setup

From the project directory:

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS/Linux
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a PostgreSQL database named `delivery`, or replace the database URL with
the connection string for an existing database.

```sql
CREATE DATABASE delivery;
```

Copy the example environment file and update it for your machine:

```bash
cp .env.example .env
```

The supported environment variables are:

```dotenv
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/delivery
JWT_SECRET=replace-with-a-long-random-secret
JWT_EXPIRE_MINUTES=720
CORS_ORIGINS=http://localhost:5173
RUN_WORKER=true
TICK_SECONDS=1.0
RIDER_SPEED_MPS=50.0
AUTO_CANCEL_SECONDS=120
```

`postgres://` and `postgresql://` database URLs are converted to the
`postgresql+psycopg://` SQLAlchemy driver automatically.

Seed demo users, stores, riders, and orders:

```bash
python seed.py
```

> **Warning:** The seed script removes existing order records and recreates
> 200 demo orders. It also adds demo users, stores, and riders if they do not
> already exist.

Start the API:

```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.

- Interactive API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

## Frontend Setup

Open a second terminal in the project directory:

```bash
cd frontend
npm install
```

The default API URL is `http://localhost:8000`. To use another API, create or
update `frontend/.env`:

```dotenv
VITE_API_URL=http://localhost:8000
```

Start the development server:

```bash
npm run dev
```

Open `http://localhost:5173` in a browser.

Other frontend commands:

```bash
npm run build   # Create a production build
npm run lint    # Run ESLint
npm run preview # Preview the production build locally
```

## Demo Accounts

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@example.com` | `Admin@123` |
| Rider | `rider1@example.com` | `Rider@123` |

Additional demo riders are available as `rider2@example.com` through
`rider10@example.com`, all using `Rider@123`.

## How It Works

1. An admin creates an order for a store and customer location.
2. If the order is not accepted within `AUTO_CANCEL_SECONDS`, the background
   worker cancels it.
3. The admin accepts the order. The assignment service finds the nearest rider
   with fewer than two active orders.
4. The rider moves toward the store. On arrival, the order becomes
   `picked_up`.
5. The rider then moves toward the customer. On arrival, the order becomes
   `delivered`.
6. Accepted orders with no available rider remain waiting and are retried by
   the worker.

The background worker runs inside the FastAPI process by default. Set
`RUN_WORKER=false` to disable automatic cancellation, reassignment, and rider
movement.

## API Summary

| Area | Main endpoints |
| --- | --- |
| Authentication | `POST /auth/login`, `GET /auth/me` |
| Stores | `GET /stores`, `POST /stores` |
| Orders | `GET /orders`, `POST /orders`, `POST /orders/{id}/accept`, `POST /orders/{id}/cancel` |
| Riders | `GET /riders`, `GET /riders/me` |
| Health | `GET /health` |

JWT bearer authentication is required for protected endpoints.

## Production Deployment

### Backend

Set all backend configuration as environment variables. Use a strong unique
`JWT_SECRET`, a hosted PostgreSQL `DATABASE_URL`, and include the deployed
frontend origin in `CORS_ORIGINS`.

Example process command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Frontend

Set `VITE_API_URL` to the public backend URL before building. A Vercel
configuration is included to rewrite application routes to `index.html`.

```bash
npm run build
```
