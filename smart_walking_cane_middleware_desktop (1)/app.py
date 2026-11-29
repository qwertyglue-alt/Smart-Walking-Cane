from flask import Flask, request, jsonify, render_template, g, Response
from datetime import datetime
import sqlite3, os, io, csv, random
BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "cane_readings.db")
app = Flask(__name__)

def dbconn():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_e):
    conn = g.pop("db", None)
    if conn: conn.close()

def init_db():
    with sqlite3.connect(DB) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS readings(
          id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT NOT NULL,
          distance_cm REAL NOT NULL, sensor TEXT NOT NULL, alert_level TEXT NOT NULL,
          buzzer_on INTEGER NOT NULL DEFAULT 0, vibration_on INTEGER NOT NULL DEFAULT 0,
          led_on INTEGER NOT NULL DEFAULT 0, raw_json TEXT)""")
        c.commit()

def parse_payload(p):
    try: distance = float(p.get("distance_cm", p.get("distance")))
    except (TypeError, ValueError): return None
    if distance < 0 or distance > 10000: return None
    alert = p.get("alert_level", p.get("alert"))
    if not alert:
        alert = ("No Alert" if distance > 100 else "Slow Beep" if distance > 50
                 else "Medium Alert" if distance > 30 else "Fast Beep" if distance > 15 else "Danger")
    return distance, str(p.get("sensor", "HC-SR04"))[:40], str(alert)[:40], int(bool(p.get("buzzer_on", p.get("buzzer", False)))), int(bool(p.get("vibration_on", p.get("vibration", False)))), int(bool(p.get("led_on", p.get("led", False))))

def insert_reading(distance, sensor, alert, buzzer=0, vibration=0, led=0, raw=""):
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    c = dbconn()
    cur = c.execute("INSERT INTO readings(timestamp,distance_cm,sensor,alert_level,buzzer_on,vibration_on,led_on,raw_json) VALUES(?,?,?,?,?,?,?,?)",
      (stamp,distance,sensor,alert,buzzer,vibration,led,raw))
    c.commit()
    return {"ok": True, "id": cur.lastrowid, "timestamp": stamp, "distance_cm": distance, "alert_level": alert}

@app.get("/")
def index(): return render_template("index.html")

@app.get("/api/health")
def health(): return jsonify({"ok": True, "service": "Smart Walking Cane Middleware", "database": "SQLite"})

@app.post("/api/readings")
def add_reading():
    p = request.get_json(silent=True)
    if not isinstance(p, dict): return jsonify({"ok":False,"error":"Expected JSON object"}),400
    values = parse_payload(p)
    if values is None: return jsonify({"ok":False,"error":"Provide a valid distance_cm (or distance)"}),400
    result = insert_reading(*values, raw=request.get_data(as_text=True))
    return jsonify(result),201

@app.get("/api/readings")
def readings():
    try: limit = min(1000,max(1,int(request.args.get("limit",100))))
    except ValueError: limit=100
    rows = dbconn().execute("SELECT id,timestamp,distance_cm,sensor,alert_level,buzzer_on,vibration_on,led_on FROM readings ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.get("/api/stats")
def stats():
    c=dbconn()
    latest=c.execute("SELECT * FROM readings ORDER BY id DESC LIMIT 1").fetchone()
    total=c.execute("SELECT COUNT(*) n FROM readings").fetchone()["n"]
    return jsonify({"latest":dict(latest) if latest else None,"total_readings":total})

@app.get("/api/readings.csv")
def export_csv():
    rows=dbconn().execute("SELECT id,timestamp,distance_cm,sensor,alert_level,buzzer_on,vibration_on,led_on FROM readings ORDER BY id DESC").fetchall()
    out=io.StringIO(); w=csv.writer(out)
    w.writerow(["id","timestamp","distance_cm","sensor","alert_level","buzzer_on","vibration_on","led_on"])
    w.writerows([tuple(r) for r in rows])
    return Response(out.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=cane_readings.csv"})

@app.post("/api/demo")
def demo():
    d=random.choice([12,24,38,67,89,113,133])
    a="No Alert" if d>100 else "Slow Beep" if d>50 else "Medium Alert" if d>30 else "Fast Beep" if d>15 else "Danger"
    return jsonify(insert_reading(d,"DEMO",a,int(d<=100),int(d<=50),0,'{"demo":true}')),201

if __name__=="__main__":
    init_db()
    app.run(host="0.0.0.0",port=8765,debug=False)
