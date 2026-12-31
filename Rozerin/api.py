"""Kleine webserver op de Pi. De Pico stuurt data hierheen, dit zet het in PostgreSQL."""
import hmac
import os

import psycopg2
from psycopg2 import errors
from flask import Flask, jsonify, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2048

API_KEY = os.environ["API_KEY"]
DSN = dict(host="127.0.0.1", dbname="smartsystem", user="pico_api",
           password=os.environ["DB_PASSWORD"], connect_timeout=5)

# ON CONFLICT: stuurt de Pico iets twee keer (na een storing), dan komt het er maar een keer in.
SQL = {
    "metingen": (
        ("gemeten_op", "temperatuur", "licht", "beweging"),
        "INSERT INTO metingen (gemeten_op, temperatuur, licht, beweging) "
        "VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
    ),
    "activiteit": (
        ("start_tijd", "stop_tijd", "licht_gem", "temp_gem"),
        "INSERT INTO activiteit (start_tijd, stop_tijd, licht_gem, temp_gem) "
        "VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
    ),
}


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/api/<tabel>")
def toevoegen(tabel):
    sleutel = request.headers.get("X-API-Key", "")
    if not hmac.compare_digest(sleutel.encode(), API_KEY.encode()):
        return jsonify(fout="verkeerde sleutel"), 401
    if tabel not in SQL:
        return jsonify(fout="onbekende tabel"), 404

    velden, sql = SQL[tabel]
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or any(data.get(v) is None for v in velden):
        return jsonify(fout="nodig: " + ", ".join(velden)), 400
    if any(isinstance(data[v], (dict, list)) for v in velden):
        return jsonify(fout="ongeldige waarden"), 400

    try:
        conn = psycopg2.connect(**DSN)
    except psycopg2.OperationalError:
        app.logger.exception("database niet bereikbaar")
        return jsonify(fout="database niet bereikbaar"), 503
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, [data[v] for v in velden])
    except (psycopg2.DataError, psycopg2.IntegrityError, errors.DatatypeMismatch):
        app.logger.exception("ongeldige data")
        return jsonify(fout="ongeldige waarden"), 400
    finally:
        conn.close()
    return jsonify(status="opgeslagen"), 201
