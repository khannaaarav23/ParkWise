
import datetime
import random
import traceback

from flask import Flask, render_template, request, jsonify, make_response

from config import get_db
from kruskal import kruskal_best_slot

app = Flask(__name__)

# ── Global error handlers — always return JSON ───────────────────
@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "not_found", "message": str(e)}), 404

@app.errorhandler(405)
def method_not_allowed(e):
    return jsonify({"error": "method_not_allowed", "message": str(e)}), 405

@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "server_error", "message": str(e)}), 500

# ── CORS headers on every response ──────────────────────────────
@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

@app.route("/api/<path:p>", methods=["OPTIONS"])
def options_handler(p):
    return make_response("", 204)

# ── Car color index ──────────────────────────────────────────────

_COLOR_IDX = 0

def next_color_idx():
    global _COLOR_IDX
    idx = _COLOR_IDX % 10
    _COLOR_IDX += 1
    return idx


# ════════════════════════════════════════════════════════════════
#  PAGE ROUTES
# ════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/admin")
def admin():
    db, cur = get_db()
    try:
        cur.execute("SELECT * FROM parking_slots ORDER BY slot_id")
        slots = cur.fetchall()

        cur.execute("""
            SELECT v.id, v.fastag_id, v.slot_id, v.entry_gate,
                   v.color_idx, v.entry_time, fa.balance
            FROM vehicles v
            LEFT JOIN fastag_accounts fa ON v.fastag_id = fa.fastag_id
            WHERE v.exit_time IS NULL
            ORDER BY v.entry_time
        """)
        vehicles = cur.fetchall()

        cur.execute("""
            SELECT t.id, t.fastag_id, t.amount, t.type,
                   t.slot_id, t.timestamp,
                   fa.balance AS current_balance
            FROM transactions t
            LEFT JOIN fastag_accounts fa ON t.fastag_id = fa.fastag_id
            ORDER BY t.timestamp DESC LIMIT 50
        """)
        txs = cur.fetchall()

        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS today_rev
            FROM transactions
            WHERE DATE(timestamp) = CURDATE()
        """)
        row = cur.fetchone()
        today_rev = float(row["today_rev"]) if row else 0.0

    except Exception as e:
        cur.close(); db.close()
        return "<h2 style='color:red'>DB Error: %s</h2>" % str(e), 500
    finally:
        cur.close()
        db.close()

    return render_template("admin.html",
                           slots=slots,
                           vehicles=vehicles,
                           transactions=txs,
                           today_rev=today_rev)


# ════════════════════════════════════════════════════════════════
#  API — READ ENDPOINTS
# ════════════════════════════════════════════════════════════════

@app.route("/api/slots")
def api_slots():
    db, cur = get_db()
    try:
        cur.execute("""
            SELECT
                s.slot_id, s.zone, s.mst_weight, s.status,
                v.fastag_id, v.color_idx, v.entry_gate,
                v.entry_time
            FROM parking_slots s
            LEFT JOIN vehicles v
                ON s.slot_id = v.slot_id
               AND v.exit_time IS NULL
            ORDER BY s.slot_id
        """)
        rows = cur.fetchall()
    except Exception as e:
        cur.close(); db.close()
        return jsonify({"error": "db_error", "message": str(e)}), 500
    finally:
        cur.close()
        db.close()

    result = []
    for r in rows:
        result.append({
            "slot_id":    r["slot_id"],
            "zone":       r["zone"],
            "mst_weight": r["mst_weight"],
            "status":     r["status"],
            "fastag_id":  r["fastag_id"],
            "color_idx":  r["color_idx"] if r["color_idx"] is not None else 0,
            "entry_gate": r["entry_gate"],
            "entry_time": str(r["entry_time"]) if r["entry_time"] else None,
        })
    return jsonify(result)


@app.route("/api/count")
def api_count():
    db, cur = get_db()
    try:
        cur.execute("""
            SELECT status, COUNT(*) AS n
            FROM parking_slots
            GROUP BY status
        """)
        counts = {r["status"]: r["n"] for r in cur.fetchall()}

        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS rev
            FROM transactions
            WHERE DATE(timestamp) = CURDATE()
        """)
        row = cur.fetchone()
        rev = float(row["rev"]) if row and row["rev"] else 0.0
    except Exception as e:
        cur.close(); db.close()
        return jsonify({"error": "db_error", "message": str(e)}), 500
    finally:
        cur.close()
        db.close()

    return jsonify({
        "free":     counts.get("free",     0),
        "occupied": counts.get("occupied", 0),
        "total":    20,
        "revenue":  rev,
    })


@app.route("/api/vehicles")
def api_vehicles():
    db, cur = get_db()
    try:
        cur.execute("""
            SELECT v.id, v.fastag_id, v.slot_id,
                   v.entry_gate, v.color_idx, v.entry_time,
                   COALESCE(fa.balance, 500.00) AS balance
            FROM vehicles v
            LEFT JOIN fastag_accounts fa ON v.fastag_id = fa.fastag_id
            WHERE v.exit_time IS NULL
            ORDER BY v.entry_time
        """)
        rows = cur.fetchall()
    except Exception as e:
        cur.close(); db.close()
        return jsonify({"error": "db_error", "message": str(e)}), 500
    finally:
        cur.close()
        db.close()

    return jsonify([{
        "id":         r["id"],
        "fastag_id":  r["fastag_id"],
        "slot_id":    r["slot_id"],
        "entry_gate": r["entry_gate"],
        "color_idx":  r["color_idx"] if r["color_idx"] is not None else 0,
        "entry_time": str(r["entry_time"]),
        "balance":    float(r["balance"]),
    } for r in rows])


@app.route("/api/transactions")
def api_transactions():
    db, cur = get_db()
    try:
        cur.execute("""
            SELECT t.id, t.fastag_id, t.amount, t.type,
                   t.slot_id, t.timestamp,
                   COALESCE(fa.balance, 0) AS current_balance
            FROM transactions t
            LEFT JOIN fastag_accounts fa ON t.fastag_id = fa.fastag_id
            ORDER BY t.timestamp DESC
            LIMIT 50
        """)
        rows = cur.fetchall()
    except Exception as e:
        cur.close(); db.close()
        return jsonify({"error": "db_error", "message": str(e)}), 500
    finally:
        cur.close()
        db.close()

    return jsonify([{
        "id":              r["id"],
        "fastag_id":       r["fastag_id"],
        "amount":          float(r["amount"]),
        "type":            r["type"],
        "slot_id":         r["slot_id"],
        "timestamp":       str(r["timestamp"]),
        "current_balance": float(r["current_balance"]),
    } for r in rows])


# ════════════════════════════════════════════════════════════════
#  API — ENTER
# ════════════════════════════════════════════════════════════════

@app.route("/api/enter", methods=["POST"])
def api_enter():
    try:
        data = request.get_json(force=True, silent=True) or {}
    except Exception:
        data = {}

    gate   = str(data.get("gate", "")).strip()
    fastag = str(data.get("fastag", "")).strip()

    if gate not in ("entry1", "entry2"):
        return jsonify({"error": "bad_gate",
                        "message": "gate must be entry1 or entry2"}), 400

    if not fastag:
        fastag = "FTAG%d" % random.randint(1000, 9999)

    db, cur = get_db()
    try:
        # ── Get free slots ───────────────────────────────────────
        cur.execute("SELECT slot_id FROM parking_slots WHERE status = 'free'")
        free_ids = [r["slot_id"] for r in cur.fetchall()]

        if not free_ids:
            return jsonify({"error": "full",
                            "message": "Parking is full — no free slots"}), 200

        # ── Kruskal MST ──────────────────────────────────────────
        result = kruskal_best_slot(gate, free_ids)
        if not result:
            return jsonify({"error": "no_slot",
                            "message": "No reachable slot found"}), 200

        slot_id   = result["slot_id"]
        weight    = result["weight"]
        color_idx = next_color_idx()
        now       = datetime.datetime.now()

        # ── Ensure FASTag account exists ─────────────────────────
        cur.execute(
            "SELECT fastag_id FROM fastag_accounts WHERE fastag_id = %s",
            (fastag,)
        )
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO fastag_accounts (fastag_id, balance) VALUES (%s, 500.00)",
                (fastag,)
            )

        # ── Mark slot occupied ───────────────────────────────────
        cur.execute(
            "UPDATE parking_slots SET status = 'occupied' WHERE slot_id = %s",
            (slot_id,)
        )

        # ── Insert vehicle record ────────────────────────────────
        cur.execute(
            """INSERT INTO vehicles
               (fastag_id, slot_id, entry_gate, color_idx, entry_time)
               VALUES (%s, %s, %s, %s, %s)""",
            (fastag, slot_id, gate, color_idx, now)
        )
        vehicle_id = cur.lastrowid
        db.commit()

    except Exception as e:
        db.rollback()
        traceback.print_exc()
        return jsonify({"error": "db_error", "message": str(e)}), 500
    finally:
        cur.close()
        db.close()

    return jsonify({
        "slot_id":    slot_id,
        "weight":     weight,
        "fastag_id":  fastag,
        "color_idx":  color_idx,
        "vehicle_id": vehicle_id,
        "entry_time": str(now),
        "gate":       gate,
    })


# ════════════════════════════════════════════════════════════════
#  API — EXIT
# ════════════════════════════════════════════════════════════════

@app.route("/api/exit", methods=["POST"])
def api_exit():
    try:
        data = request.get_json(force=True, silent=True) or {}
    except Exception:
        data = {}

    exit_gate  = str(data.get("exit_gate", "")).strip()
    slot_id_in = data.get("slot_id")          # explicit slot selection (int or None)
    fastag_in  = str(data.get("fastag_id", "")).strip()

    if exit_gate not in ("exit1", "exit2"):
        return jsonify({"error": "bad_gate",
                        "message": "exit_gate must be exit1 or exit2"}), 400

    is_left  = (exit_gate == "exit1")
    zone_min = 1  if is_left else 11
    zone_max = 10 if is_left else 20
    zone_lbl = "1-10" if is_left else "11-20"
    other_gate = "EXIT GATE 2" if is_left else "EXIT GATE 1"

    db, cur = get_db()
    try:
        slot_id  = None
        fastag   = None
        color_idx = 0

        # ── Resolve which vehicle to exit ─────────────────────────
        if slot_id_in is not None:
            slot_id = int(slot_id_in)
            # Zone check
            if not (zone_min <= slot_id <= zone_max):
                cur.close(); db.close()
                return jsonify({
                    "error":   "wrong_zone",
                    "message": "Slot %d is in zone %s — use %s instead." % (
                                slot_id,
                                "11-20" if is_left else "1-10",
                                other_gate)
                }), 400

            cur.execute(
                """SELECT id, fastag_id, entry_time, color_idx
                   FROM vehicles
                   WHERE slot_id = %s AND exit_time IS NULL
                   LIMIT 1""",
                (slot_id,)
            )
            veh = cur.fetchone()
            if not veh:
                cur.close(); db.close()
                return jsonify({"error": "not_found",
                                "message": "No active vehicle in slot %d" % slot_id}), 404
            fastag    = veh["fastag_id"]
            entry_time = veh["entry_time"]
            vehicle_id = veh["id"]
            color_idx  = veh["color_idx"] if veh["color_idx"] is not None else 0

        elif fastag_in:
            cur.execute(
                """SELECT id, fastag_id, slot_id, entry_time, color_idx
                   FROM vehicles
                   WHERE fastag_id = %s AND exit_time IS NULL
                   LIMIT 1""",
                (fastag_in,)
            )
            veh = cur.fetchone()
            if not veh:
                cur.close(); db.close()
                return jsonify({"error": "not_found",
                                "message": "No active vehicle for FASTag %s" % fastag_in}), 404
            slot_id    = veh["slot_id"]
            fastag     = veh["fastag_id"]
            entry_time = veh["entry_time"]
            vehicle_id = veh["id"]
            color_idx  = veh["color_idx"] if veh["color_idx"] is not None else 0

            if not (zone_min <= slot_id <= zone_max):
                cur.close(); db.close()
                return jsonify({
                    "error":   "wrong_zone",
                    "message": "Slot %d is in zone %s — use %s instead." % (
                                slot_id,
                                "11-20" if is_left else "1-10",
                                other_gate)
                }), 400

        else:
            # Auto-select: nearest occupied slot in zone (lowest slot_id = nearest exit)
            cur.execute(
                """SELECT v.id, v.fastag_id, v.slot_id, v.entry_time, v.color_idx
                   FROM vehicles v
                   WHERE v.exit_time IS NULL
                     AND v.slot_id BETWEEN %s AND %s
                   ORDER BY v.slot_id ASC
                   LIMIT 1""",
                (zone_min, zone_max)
            )
            veh = cur.fetchone()
            if not veh:
                cur.close(); db.close()
                return jsonify({
                    "error":   "empty_zone",
                    "message": "No vehicles parked in zone %s" % zone_lbl
                }), 200

            slot_id    = veh["slot_id"]
            fastag     = veh["fastag_id"]
            entry_time = veh["entry_time"]
            vehicle_id = veh["id"]
            color_idx  = veh["color_idx"] if veh["color_idx"] is not None else 0

        # ── Calculate fee ────────────────────────────────────────
        exit_time    = datetime.datetime.now()
        duration_sec = (exit_time - entry_time).total_seconds()
        duration_min = max(1, int(duration_sec / 60))
        fee          = max(10, duration_min * 2)

        # ── Update vehicle record ────────────────────────────────
        cur.execute(
            """UPDATE vehicles
               SET exit_time = %s, exit_gate = %s, fee = %s
               WHERE id = %s""",
            (exit_time, exit_gate, fee, vehicle_id)
        )

        # ── Free the parking slot ────────────────────────────────
        cur.execute(
            "UPDATE parking_slots SET status = 'free' WHERE slot_id = %s",
            (slot_id,)
        )

        # ── Deduct from FASTag balance ───────────────────────────
        cur.execute(
            "SELECT balance FROM fastag_accounts WHERE fastag_id = %s",
            (fastag,)
        )
        acc = cur.fetchone()
        if acc:
            new_balance = max(0.0, float(acc["balance"]) - fee)
            cur.execute(
                "UPDATE fastag_accounts SET balance = %s WHERE fastag_id = %s",
                (new_balance, fastag)
            )
        else:
            new_balance = max(0.0, 500.0 - fee)
            cur.execute(
                "INSERT INTO fastag_accounts (fastag_id, balance) VALUES (%s, %s)",
                (fastag, new_balance)
            )

        # ── Log transaction ──────────────────────────────────────
        cur.execute(
            """INSERT INTO transactions
               (fastag_id, amount, type, slot_id, timestamp)
               VALUES (%s, %s, 'parking_fee', %s, %s)""",
            (fastag, fee, slot_id, exit_time)
        )

        db.commit()

    except Exception as e:
        db.rollback()
        traceback.print_exc()
        return jsonify({"error": "db_error", "message": str(e)}), 500
    finally:
        cur.close()
        db.close()

    return jsonify({
        "slot_id":      slot_id,
        "fastag_id":    fastag,
        "fee":          fee,
        "new_balance":  new_balance,
        "duration_min": duration_min,
        "exit_gate":    exit_gate,
        "color_idx":    color_idx,
        "exit_time":    str(exit_time),
    })


# ════════════════════════════════════════════════════════════════
#  RUN
# ════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
