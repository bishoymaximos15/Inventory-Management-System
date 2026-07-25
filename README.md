# Dockline WMS

Inventory and warehouse operations for a regional industrial distributor (Cairo DC + Alexandria branch).

## Stack

- Django 6
- PostgreSQL 16 (Docker Compose maps host port **5433**)
- Server-rendered templates

## Setup

```bash
docker compose up -d
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

App: http://127.0.0.1:8000/

After `seed_demo`, local users are printed in the console (dev only).

## What it covers

- Product catalog with reorder levels
- Multi-warehouse stock balances and movement log
- Stock adjustments and transfers
- Purchase orders and goods receipts
- Sales orders and shipments
- Suppliers / customers
- Staff sign in, sign up, sign out

## Admin

`/admin/` for staff with admin rights.
