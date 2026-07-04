import os
import sys
import traceback

from flask import Blueprint, render_template, jsonify, request

# database_connection.py лежит в корне проекта, на уровень выше app/
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from database_connection import get_connection

gfs_bp = Blueprint("gfs", __name__)


@gfs_bp.route("/api/gfs/days")
def api_gfs_days():
    """
    Возвращает список доступных forecast_day с датами для последнего прогона.
    [{"day": 0, "date": "2026-06-26"}, {"day": 1, "date": "2026-06-27"}, ...]
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT t.forecast_day,
                           MIN(t.date_local)::text AS date_local
                    FROM   tci_mo_daily t
                    WHERE  t.run_id = (SELECT MAX(run_id) FROM tci_mo_daily)
                    GROUP  BY t.forecast_day
                    ORDER  BY t.forecast_day
                """)
                rows = cur.fetchall()
        return jsonify([{"day": r[0], "date": r[1]} for r in rows])
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@gfs_bp.route("/api/gfs/tci")
def api_gfs_tci():
    """
    Возвращает TCI по всем МО для последнего прогона и заданного дня.
    ?forecast_day=0

    Ответ:
    {
      "run_id": 8,
      "run_date": "2026-06-26",
      "cycle": 0,
      "forecast_day": 0,
      "data": [{"mo_id": 1, "name": "Аларский", "tci": 94.0, "date_local": "2026-06-26"}, ...]
    }
    """
    forecast_day = request.args.get("forecast_day", 0, type=int)
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT  t.mo_id,
                            m.name,
                            t.tci,
                            t.date_local::text,
                            t.run_id,
                            fr.run_date::text,
                            fr.cycle
                    FROM    tci_mo_daily   t
                    JOIN    mo_boundary    m  ON t.mo_id   = m.id
                    JOIN    forecast_run   fr ON t.run_id  = fr.id
                    WHERE   t.run_id = (SELECT MAX(run_id) FROM tci_mo_daily)
                      AND   t.forecast_day = %s
                    ORDER   BY t.mo_id
                """, (forecast_day,))
                rows = cur.fetchall()

        if not rows:
            return jsonify({
                "run_id": None, "run_date": None, "cycle": None,
                "forecast_day": forecast_day, "data": []
            })

        run_id    = rows[0][4]
        run_date  = rows[0][5]
        cycle     = rows[0][6]

        data = [
            {
                "mo_id":      r[0],
                "name":       r[1],
                "tci":        round(float(r[2]), 1) if r[2] is not None else None,
                "date_local": r[3],
            }
            for r in rows
        ]

        return jsonify({
            "run_id":       run_id,
            "run_date":     run_date,
            "cycle":        cycle,
            "forecast_day": forecast_day,
            "data":         data,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e), "data": []}), 500


@gfs_bp.route("/api/gfs/hci")
def api_gfs_hci():
    """
    Возвращает HCI по всем МО для последнего прогона и заданного дня.
    ?forecast_day=0

    Ответ:
    {
      "run_id": 8,
      "run_date": "2026-06-26",
      "cycle": 0,
      "forecast_day": 0,
      "data": [{"mo_id": 1, "name": "Аларский", "hci": 94.0, "date_local": "2026-06-26"}, ...]
    }
    """
    forecast_day = request.args.get("forecast_day", 0, type=int)
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT  h.mo_id,
                            m.name,
                            h.hci,
                            h.date_local::text,
                            h.run_id,
                            fr.run_date::text,
                            fr.cycle
                    FROM    hci_mo_daily    h
                    JOIN    mo_boundary     m  ON h.mo_id   = m.id
                    JOIN    forecast_run    fr ON h.run_id  = fr.id
                    WHERE   h.run_id = (SELECT MAX(run_id) FROM hci_mo_daily)
                      AND   h.forecast_day = %s
                    ORDER   BY h.mo_id
                """, (forecast_day,))
                rows = cur.fetchall()

        if not rows:
            return jsonify({
                "run_id": None, "run_date": None, "cycle": None,
                "forecast_day": forecast_day, "data": []
            })

        run_id    = rows[0][4]
        run_date  = rows[0][5]
        cycle     = rows[0][6]

        data = [
            {
                "mo_id":      r[0],
                "name":       r[1],
                "hci":        round(float(r[2]), 1) if r[2] is not None else None,
                "date_local": r[3],
            }
            for r in rows
        ]

        return jsonify({
            "run_id":       run_id,
            "run_date":     run_date,
            "cycle":        cycle,
            "forecast_day": forecast_day,
            "data":         data,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e), "data": []}), 500


@gfs_bp.route("/api/gfs/series")
def api_gfs_series():
    """
    Возвращает TCI и HCI (со всеми субиндексами) для ОДНОГО МО
    за все дни прогноза (последний прогон). Для линейного графика.

    Параметр:
        ?mo=<название МО>      (например: ?mo=Аларский)

    Ответ:
    {
      "run_id": 8,
      "run_date": "2026-06-26",
      "cycle": 0,
      "mo_id": 1,
      "name": "Аларский",
      "days": [{"day": 0, "date": "2026-06-26"}, {"day": 1, "date": "2026-06-27"}, ...],
      "series": [
        {
          "forecast_day": 0,
          "date_local": "2026-06-26",
          "tci": 94.0,
          "hci": 88.0,
          "tci_parts": {"cid": 90.0, "cia": 85.0, "r": 100.0, "s": 80.0, "w": 60.0},
          "hci_parts": {"et": 9.0,  "tc": 10.0, "a": 5.0,  "r": 6.0,  "w": 1.0}
        },
        ...
      ]
    }
    """
    mo = request.args.get("mo", type=str)

    empty = {
        "run_id": None, "run_date": None, "cycle": None,
        "mo_id": None, "name": mo, "days": [], "series": []
    }
    if not mo:
        return jsonify(empty)

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT  t.mo_id,
                            m.name,
                            t.forecast_day,
                            t.date_local::text,
                            t.tci,
                            t.cid,
                            t.cia,
                            t.r   AS tci_r,
                            t.s   AS tci_s,
                            t.w   AS tci_w,
                            h.hci,
                            h.et,
                            h.tc,
                            h.a,
                            h.r   AS hci_r,
                            h.w   AS hci_w,
                            t.run_id,
                            fr.run_date::text,
                            fr.cycle
                    FROM    tci_mo_daily   t
                    JOIN    mo_boundary    m  ON t.mo_id = m.id
                    JOIN    forecast_run   fr ON t.run_id = fr.id
                    LEFT JOIN hci_mo_daily h  ON h.run_id       = t.run_id
                                             AND h.mo_id        = t.mo_id
                                             AND h.forecast_day = t.forecast_day
                    WHERE   t.run_id = (SELECT MAX(run_id) FROM tci_mo_daily)
                      AND   m.name = %s
                    ORDER   BY t.forecast_day
                """, (mo,))
                rows = cur.fetchall()

        if not rows:
            return jsonify(empty)

        def rnd(x):
            return round(float(x), 1) if x is not None else None

        # Метаданные прогона + идентификация МО (одинаковы для всех строк)
        mo_id    = rows[0][0]
        name     = rows[0][1]
        run_id   = rows[0][16]
        run_date = rows[0][17]
        cycle    = rows[0][18]

        # Временной ряд по дням
        series = []
        for r in rows:
            (_, _, fday, date_local, tci, cid, cia, tci_r, tci_s, tci_w,
             hci, et, tc, a, hci_r, hci_w, _, _, _) = r

            series.append({
                "forecast_day": fday,
                "date_local":   date_local,
                "tci":          rnd(tci),
                "hci":          rnd(hci),
                "tci_parts": {
                    "cid": rnd(cid),
                    "cia": rnd(cia),
                    "r":   rnd(tci_r),
                    "s":   rnd(tci_s),
                    "w":   rnd(tci_w),
                },
                "hci_parts": {
                    "et": rnd(et),
                    "tc": rnd(tc),
                    "a":  rnd(a),
                    "r":  rnd(hci_r),
                    "w":  rnd(hci_w),
                },
            })

        days = [{"day": s["forecast_day"], "date": s["date_local"]} for s in series]

        return jsonify({
            "run_id":   run_id,
            "run_date": run_date,
            "cycle":    cycle,
            "mo_id":    mo_id,
            "name":     name,
            "days":     days,
            "series":   series,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e), "series": []}), 500



@gfs_bp.route("/api/era5/tci/norm")
def api_era5_tci_norm():
    """
    Среднемноголетняя месячная норма TCI для ОДНОГО МО (ERA5, все годы в
    era5_tci_monthly), взвешенная по площади через mo_grid_weight.
 
    Параметр:
        ?mo=<название МО>        (например: ?mo=Аларский)
 
    Ответ:
    {
      "mo_id": 1,
      "name": "Аларский",
      "norm": {
        "1": {"tci": 12.3, "utci": 18.4},
        "2": {"tci": 15.0, "utci": 20.1},
        ...
      }
    }
    """
    mo = request.args.get("mo", type=str)
 
    empty = {"mo_id": None, "name": mo, "norm": {}}
    if not mo:
        return jsonify(empty)
 
    sql = """
        SELECT b.id                                  AS mo_id,
               b.name                                AS name,
               EXTRACT(MONTH FROM e.month)::int      AS mnum,
               SUM(e.tci * g.weight) / SUM(g.weight) AS tci_norm,
               SUM(e.utci * g.weight) / SUM(g.weight) AS utci_norm
        FROM   era5_tci_monthly e
        JOIN   mo_grid_weight   g ON g.point_id = e.point_id
        JOIN   mo_boundary      b ON b.id       = g.mo_id
        WHERE  b.name = %(mo)s
        GROUP  BY b.id, b.name, mnum
        ORDER  BY mnum;
    """
 
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, {"mo": mo})
                rows = cur.fetchall()
 
        if not rows:
            return jsonify(empty)
 
        mo_id = rows[0][0]
        name = rows[0][1]
        norm = {}
        for r in rows:
            month = str(int(r[2]))
            tci_val = float(r[3]) if r[3] is not None else None
            utci_val = float(r[4]) if r[4] is not None else None
            if tci_val is None and utci_val is None:
                continue

            month_norm = {}
            if tci_val is not None:
                month_norm["tci"] = round(tci_val, 1)
            if utci_val is not None:
                month_norm["utci"] = round(utci_val, 1)

            norm[month] = month_norm
 
        return jsonify({"mo_id": mo_id, "name": name, "norm": norm})
 
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e), "norm": {}}), 500


@gfs_bp.route("/api/gfs/utci")
def api_gfs_utci():
    """
    UTCI (суточный максимум, °C) по всем МО для последнего прогона и заданного дня.

    Параметр:
        ?forecast_day=0

    Ответ:
    {
      "run_id": 8, "run_date": "2026-06-26", "cycle": 0, "forecast_day": 0,
      "data": [{"mo_id": 1, "name": "Аларский", "utci": 24.3, "date_local": "2026-06-26"}, ...]
    }
    """
    forecast_day = request.args.get("forecast_day", 0, type=int)
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT  u.mo_id,
                            m.name,
                            u.utci_max,
                            u.date_local::text,
                            u.run_id,
                            fr.run_date::text,
                            fr.cycle
                    FROM    utci_mo_daily  u
                    JOIN    mo_boundary    m  ON u.mo_id  = m.id
                    JOIN    forecast_run   fr ON u.run_id = fr.id
                    WHERE   u.run_id = (SELECT MAX(run_id) FROM utci_mo_daily)
                      AND   u.forecast_day = %s
                    ORDER   BY u.mo_id
                """, (forecast_day,))
                rows = cur.fetchall()

        if not rows:
            return jsonify({
                "run_id": None, "run_date": None, "cycle": None,
                "forecast_day": forecast_day, "data": []
            })

        run_id   = rows[0][4]
        run_date = rows[0][5]
        cycle    = rows[0][6]

        data = [
            {
                "mo_id":      r[0],
                "name":       r[1],
                "utci":       round(float(r[2]), 1) if r[2] is not None else None,
                "date_local": r[3],
            }
            for r in rows
        ]

        return jsonify({
            "run_id":       run_id,
            "run_date":     run_date,
            "cycle":        cycle,
            "forecast_day": forecast_day,
            "data":         data,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e), "data": []}), 500


@gfs_bp.route("/api/gfs/utci/series")
def api_gfs_utci_series():
    """
    Ряд UTCI (суточный максимум, °C) со значениями Ta, MRT, RH, V в момент пика
    для ОДНОГО МО за все дни прогноза. Для линейного графика и панели значений.

    Параметр:
        ?mo=<название МО>      (например: ?mo=Аларский)

    Ответ:
    {
      "run_id": 8, "run_date": "2026-06-26", "cycle": 0,
      "mo_id": 1, "name": "Аларский",
      "days": [{"day": 0, "date": "2026-06-26"}, ...],
      "series": [
        {"forecast_day": 0, "date_local": "2026-06-26", "utci": 24.3,
         "utci_parts": {"ta": 22.1, "mrt": 41.0, "rh": 55.0, "v": 2.1}},
        ...
      ]
    }
    """
    mo = request.args.get("mo", type=str)

    empty = {
        "run_id": None, "run_date": None, "cycle": None,
        "mo_id": None, "name": mo, "days": [], "series": []
    }
    if not mo:
        return jsonify(empty)

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT  u.mo_id,
                            m.name,
                            u.forecast_day,
                            u.date_local::text,
                            u.utci_max,
                            u.tdb_max,
                            u.tr_max,
                            u.rh_max,
                            u.v_max,
                            u.run_id,
                            fr.run_date::text,
                            fr.cycle
                    FROM    utci_mo_daily  u
                    JOIN    mo_boundary    m  ON u.mo_id  = m.id
                    JOIN    forecast_run   fr ON u.run_id = fr.id
                    WHERE   u.run_id = (SELECT MAX(run_id) FROM utci_mo_daily)
                      AND   m.name = %s
                    ORDER   BY u.forecast_day
                """, (mo,))
                rows = cur.fetchall()

        if not rows:
            return jsonify(empty)

        def rnd(x):
            return round(float(x), 1) if x is not None else None

        mo_id    = rows[0][0]
        name     = rows[0][1]
        run_id   = rows[0][9]
        run_date = rows[0][10]
        cycle    = rows[0][11]

        series = []
        for r in rows:
            series.append({
                "forecast_day": r[2],
                "date_local":   r[3],
                "utci":         rnd(r[4]),
                "utci_parts": {
                    "ta":  rnd(r[5]),
                    "mrt": rnd(r[6]),
                    "rh":  rnd(r[7]),
                    "v":   rnd(r[8]),
                },
            })

        days = [{"day": s["forecast_day"], "date": s["date_local"]} for s in series]

        return jsonify({
            "run_id":   run_id,
            "run_date": run_date,
            "cycle":    cycle,
            "mo_id":    mo_id,
            "name":     name,
            "days":     days,
            "series":   series,
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e), "series": []}), 500
