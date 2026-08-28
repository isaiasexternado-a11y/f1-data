#!/usr/bin/env python3
"""Carga clima y condiciones de pista de Formula 1 desde OpenF1 hacia Postgres."""
import argparse
import os
import sys
import time

import psycopg2
import psycopg2.extras
import requests
from dotenv import load_dotenv

load_dotenv()

API_BASE = "https://api.openf1.org/v1"
REQUEST_DELAY = 0.15  # segundos entre llamadas, para no saturar la API pública


def db_connect():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "f1_data"),
        user=os.getenv("POSTGRES_USER", "f1"),
        password=os.getenv("POSTGRES_PASSWORD", "f1"),
    )


def api_get(path, **params):
    resp = requests.get(f"{API_BASE}/{path}", params=params, timeout=30)
    resp.raise_for_status()
    time.sleep(REQUEST_DELAY)
    return resp.json()


def upsert_circuit(cur, m):
    cur.execute(
        """
        INSERT INTO circuits (circuit_key, circuit_short_name, location, country_name, country_code, circuit_type)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (circuit_key) DO UPDATE SET
            circuit_short_name = EXCLUDED.circuit_short_name,
            location = EXCLUDED.location,
            country_name = EXCLUDED.country_name,
            country_code = EXCLUDED.country_code,
            circuit_type = EXCLUDED.circuit_type
        """,
        (
            m["circuit_key"],
            m["circuit_short_name"],
            m["location"],
            m["country_name"],
            m["country_code"],
            m.get("circuit_type"),
        ),
    )


def upsert_meeting(cur, m):
    cur.execute(
        """
        INSERT INTO meetings
            (meeting_key, circuit_key, meeting_name, meeting_official_name, year, date_start, date_end, gmt_offset)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (meeting_key) DO UPDATE SET
            circuit_key = EXCLUDED.circuit_key,
            meeting_name = EXCLUDED.meeting_name,
            meeting_official_name = EXCLUDED.meeting_official_name,
            year = EXCLUDED.year,
            date_start = EXCLUDED.date_start,
            date_end = EXCLUDED.date_end,
            gmt_offset = EXCLUDED.gmt_offset
        """,
        (
            m["meeting_key"],
            m["circuit_key"],
            m["meeting_name"],
            m.get("meeting_official_name"),
            m["year"],
            m["date_start"],
            m["date_end"],
            m.get("gmt_offset"),
        ),
    )


def upsert_session(cur, s):
    cur.execute(
        """
        INSERT INTO sessions (session_key, meeting_key, session_type, session_name, date_start, date_end)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (session_key) DO UPDATE SET
            meeting_key = EXCLUDED.meeting_key,
            session_type = EXCLUDED.session_type,
            session_name = EXCLUDED.session_name,
            date_start = EXCLUDED.date_start,
            date_end = EXCLUDED.date_end
        """,
        (
            s["session_key"],
            s["meeting_key"],
            s["session_type"],
            s["session_name"],
            s["date_start"],
            s["date_end"],
        ),
    )


def load_weather(cur, session_key):
    rows = api_get("weather", session_key=session_key)
    cur.execute("DELETE FROM weather_readings WHERE session_key = %s", (session_key,))
    if not rows:
        return 0
    values = [
        (
            session_key,
            r["date"],
            r.get("air_temperature"),
            r.get("track_temperature"),
            r.get("humidity"),
            r.get("pressure"),
            r.get("wind_speed"),
            r.get("wind_direction"),
            bool(r.get("rainfall")),
        )
        for r in rows
    ]
    psycopg2.extras.execute_values(
        cur,
        """
        INSERT INTO weather_readings
            (session_key, recorded_at, air_temperature, track_temperature, humidity, pressure, wind_speed, wind_direction, rainfall)
        VALUES %s
        """,
        values,
    )
    return len(values)


def load_track_conditions(cur, session_key):
    rows = api_get("race_control", session_key=session_key)
    cur.execute("DELETE FROM track_conditions WHERE session_key = %s", (session_key,))
    if not rows:
        return 0
    values = [
        (
            session_key,
            r["date"],
            r["category"],
            r.get("flag"),
            r.get("scope"),
            r.get("sector"),
            r.get("lap_number"),
            r.get("driver_number"),
            r.get("message"),
        )
        for r in rows
    ]
    psycopg2.extras.execute_values(
        cur,
        """
        INSERT INTO track_conditions
            (session_key, recorded_at, category, flag, scope, sector, lap_number, driver_number, message)
        VALUES %s
        """,
        values,
    )
    return len(values)


def process_meeting(cur, conn, m, seen_circuits):
    if m["circuit_key"] not in seen_circuits:
        upsert_circuit(cur, m)
        seen_circuits.add(m["circuit_key"])
    upsert_meeting(cur, m)
    conn.commit()

    sessions = api_get("sessions", meeting_key=m["meeting_key"])
    for s in sessions:
        upsert_session(cur, s)
        conn.commit()

        try:
            n_weather = load_weather(cur, s["session_key"])
            n_track = load_track_conditions(cur, s["session_key"])
            conn.commit()
            print(
                f"  {m['meeting_name']:<30} {s['session_name']:<12} "
                f"weather={n_weather:<4} track_events={n_track}"
            )
        except Exception as exc:
            conn.rollback()
            print(f"  ! error en session {s['session_key']}: {exc}", file=sys.stderr)


def run(years=None, meeting_key=None):
    conn = db_connect()
    conn.autocommit = False
    seen_circuits = set()
    try:
        with conn.cursor() as cur:
            if meeting_key is not None:
                meetings = api_get("meetings", meeting_key=meeting_key)
            else:
                meetings = []
                for year in years:
                    ms = api_get("meetings", year=year)
                    print(f"[{year}] {len(ms)} meetings")
                    meetings.extend(ms)

            for m in meetings:
                process_meeting(cur, conn, m, seen_circuits)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--years",
        type=int,
        nargs="+",
        default=[2023, 2024, 2025, 2026],
        help="Años a cargar (default: 2023 2024 2025 2026)",
    )
    group.add_argument(
        "--meeting-key",
        type=int,
        help="Cargar un único meeting puntual (útil para probar el pipeline)",
    )
    args = parser.parse_args()

    if args.meeting_key is not None:
        run(meeting_key=args.meeting_key)
    else:
        run(years=args.years)


if __name__ == "__main__":
    main()
