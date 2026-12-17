# 🅿 Smart Parking System

Full-stack parking management with **Flask + MySQL + Kruskal's MST algorithm**.

## Project Structure

```
smart_parking/
├── app.py              ← Flask backend (all API routes)
├── config.py           ← MySQL connection config
├── kruskal.py          ← Kruskal's MST + Union-Find algorithm
├── setup_db.sql        ← Database schema + seed data
├── requirements.txt    ← Python dependencies
├── templates/
│   ├── index.html      ← Main parking UI  (identical design)
│   └── admin.html      ← Admin dashboard
└── static/             ← (empty — all CSS/JS is inline)
```

---

## Setup Instructions

### Step 1 — Install Python dependencies

```bash
pip install -r requirements.txt
```

### Step 2 — Configure MySQL password

Edit `config.py`:
```python
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "YOUR_MYSQL_PASSWORD",   # ← Change this
    "database": "smart_parking",
}
```

### Step 3 — Create the database

```bash
mysql -u root -p < setup_db.sql
```

This creates `smart_parking` database with 4 tables and seeds 20 parking slots.

### Step 4 — Run the server

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.
Admin dashboard at **http://127.0.0.1:5000/admin**

---

## How It Works

### Kruskal's MST Algorithm (slot assignment)

1. Build edge list: each gate connects to its zone's slots
   - `entry1` → slots 1–10, edge weights = slot_id (1–10)
   - `entry2` → slots 11–20, edge weights = slot_id−10 (1–10)
   - Cross-zone fallback edges carry +20 penalty
2. Sort all edges by weight ascending (greedy Kruskal step)
3. Union-Find: take the first edge connecting gate → a free slot
   → this is the minimum spanning tree edge = nearest free slot

### Zone-Locked Exit Gates

| Gate     | Zone        | Slots  |
|----------|-------------|--------|
| EXIT 1   | Left side   | 1–10   |
| EXIT 2   | Right side  | 11–20  |

Cars can only exit through the gate matching their zone. Wrong gate → error with correct gate suggestion.

### FASTag Fee

```
fee = max(₹10, duration_minutes × 2)
```

Deducted from FASTag balance. Default balance = ₹500.

---

## API Routes

| Method | Route               | Description                       |
|--------|---------------------|-----------------------------------|
| GET    | `/`                 | Main parking UI                   |
| GET    | `/admin`            | Admin dashboard                   |
| GET    | `/api/slots`        | All slot statuses + vehicle info  |
| GET    | `/api/count`        | Free/occupied counts + revenue    |
| GET    | `/api/vehicles`     | Currently parked vehicles         |
| GET    | `/api/transactions` | Last 50 fee transactions          |
| POST   | `/api/enter`        | Vehicle entry + Kruskal assignment|
| POST   | `/api/exit`         | Vehicle exit + fee deduction      |

### POST /api/enter
```json
{ "gate": "entry1" }
```
Response:
```json
{ "slot_id": 3, "weight": 3, "fastag_id": "FTAG5821", "color_idx": 2, "vehicle_id": 1, "entry_time": "..." }
```

### POST /api/exit
```json
{ "exit_gate": "exit1", "slot_id": 3 }
```
Response:
```json
{ "slot_id": 3, "fastag_id": "FTAG5821", "fee": 10, "new_balance": 490.0, "duration_min": 1, "color_idx": 2 }
```

---

## Database Tables

### parking_slots
| slot_id | zone  | mst_weight | status   |
|---------|-------|------------|----------|
| 1–10    | left  | 1–10       | free/occ |
| 11–20   | right | 1–10       | free/occ |

### vehicles
| id | fastag_id | slot_id | entry_gate | exit_gate | color_idx | entry_time | exit_time | fee |

### fastag_accounts
| fastag_id | balance | created_at | updated_at |

### transactions
| id | fastag_id | amount | type | slot_id | timestamp |
