"""Панель дня: часы по часовым поясам, погода, курсы валют, криптовалюты и металлы.

Flask-приложение для бесплатного веб-сервиса Render.
Все внешние запросы выполняются с сервера и кэшируются в памяти процесса.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="static", static_url_path="")

USER_AGENT = (
    "Mozilla/5.0 (compatible; DayPanel/1.0; "
    "+https://github.com/Vladimir8619/first-render-app)"
)
TROY_OUNCE_GRAMS = 31.1034768

RATE_CODES = ["USD", "EUR", "CNY", "GBP", "CHF", "JPY", "TRY", "KZT", "AED", "BYN"]

CRYPTO = [
    ("bitcoin", "BTC", "Биткоин", "btc-bitcoin"),
    ("ethereum", "ETH", "Эфириум", "eth-ethereum"),
    ("the-open-network", "TON", "Toncoin", "toncoin-the-open-network"),
    ("solana", "SOL", "Solana", "sol-solana"),
    ("ripple", "XRP", "XRP", "xrp-xrp"),
    ("binancecoin", "BNB", "BNB", "bnb-binance-coin"),
    ("litecoin", "LTC", "Litecoin", "ltc-litecoin"),
    ("dogecoin", "DOGE", "Dogecoin", "doge-dogecoin"),
]

METALS = [
    ("XAU", "Au", "Золото"),
    ("XAG", "Ag", "Серебро"),
    ("XPT", "Pt", "Платина"),
    ("XPD", "Pd", "Палладий"),
]

_cache: dict[str, tuple[float, object]] = {}
_cache_lock = threading.Lock()


class UpstreamError(Exception):
    """Внешний источник недоступен или вернул неожиданный ответ."""


def http_get(url: str, timeout: float = 12.0) -> bytes:
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpstreamError(str(exc)) from exc


def http_json(url: str, timeout: float = 12.0):
    raw = http_get(url, timeout)
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpstreamError(f"bad json: {exc}") from exc


def cached_get(key: str, ttl: float, loader, force: bool = False):
    """Кэш в памяти процесса; при ошибке источника отдаём прошлое значение."""
    now = time.time()
    with _cache_lock:
        item = _cache.get(key)
        if item and not force and now - item[0] < ttl:
            return item[1]
    try:
        value = loader()
    except Exception:
        with _cache_lock:
            item = _cache.get(key)
        if item:
            return item[1]
        raise
    with _cache_lock:
        _cache[key] = (time.time(), value)
    return value


# --- Курсы валют ЦБ РФ ------------------------------------------------------

def _load_rates():
    try:
        data = http_json("https://www.cbr-xml-daily.ru/daily_json.js")
        valute = data.get("Valute", {})
        items = []
        for code in RATE_CODES:
            v = valute.get(code)
            if not v:
                continue
            prev = v.get("Previous")
            items.append(
                {
                    "code": code,
                    "name": v.get("Name", code),
                    "nominal": int(v.get("Nominal") or 1),
                    "value": float(v["Value"]),
                    "prev": float(prev) if prev is not None else None,
                }
            )
        if items:
            return {"date": data.get("Date"), "items": items, "source": "ЦБ РФ"}
    except Exception:
        pass

    # Резерв: открытый API курсов (без «предыдущего» значения)
    data = http_json("https://open.er-api.com/v6/latest/RUB")
    rates = data.get("rates", {})
    items = []
    for code in RATE_CODES:
        rate = rates.get(code)
        if not rate:
            continue
        items.append(
            {
                "code": code,
                "name": code,
                "nominal": 1,
                "value": round(1.0 / float(rate), 4),
                "prev": None,
            }
        )
    if not items:
        raise UpstreamError("rates unavailable")
    return {
        "date": data.get("time_last_update_utc"),
        "items": items,
        "source": "open.er-api.com",
    }


def _usd_rub():
    try:
        rates = cached_get("rates", 1800, _load_rates)
    except Exception:
        return None
    for it in rates.get("items", []):
        if it["code"] == "USD":
            return it["value"] / it["nominal"]
    return None


# --- Криптовалюты -----------------------------------------------------------

def _load_crypto():
    ids = ",".join(c[0] for c in CRYPTO)
    url = "https://api.coingecko.com/api/v3/simple/price?" + urllib.parse.urlencode(
        {"ids": ids, "vs_currencies": "usd,rub", "include_24hr_change": "true"}
    )
    data = http_json(url, timeout=15)
    items = []
    for cid, sym, name, _ in CRYPTO:
        q = data.get(cid)
        if not q:
            continue
        items.append(
            {
                "id": cid,
                "symbol": sym,
                "name": name,
                "usd": q.get("usd"),
                "rub": q.get("rub"),
                "change24h": q.get("usd_24h_change"),
            }
        )
    if items:
        return {"items": items, "source": "CoinGecko"}

    # Резерв: Coinpaprika
    usd_rub = _usd_rub()
    items = []
    for cid, sym, name, pap_id in CRYPTO:
        try:
            d = http_json(
                f"https://api.coinpaprika.com/v1/tickers/{pap_id}", timeout=10
            )
            q = (d.get("quotes") or {}).get("USD") or {}
            usd = q.get("price")
            if usd is None:
                continue
            items.append(
                {
                    "id": cid,
                    "symbol": sym,
                    "name": name,
                    "usd": float(usd),
                    "rub": round(float(usd) * usd_rub, 4) if usd_rub else None,
                    "change24h": q.get("percent_change_24h"),
                }
            )
        except Exception:
            continue
    if items:
        return {"items": items, "source": "Coinpaprika"}
    raise UpstreamError("crypto unavailable")


# --- Драгоценные металлы ----------------------------------------------------

def _load_metals():
    items = []
    for code, symbol, name in METALS:
        d = http_json(f"https://api.gold-api.com/price/{code}", timeout=10)
        price = d.get("price")
        if price is None:
            raise UpstreamError(f"no price for {code}")
        items.append(
            {
                "code": code,
                "symbol": symbol,
                "name": name,
                "usd_per_oz": float(price),
                "updated_at": d.get("updatedAt"),
            }
        )
    return {"items": items, "source": "gold-api.com", "gram_in_oz": TROY_OUNCE_GRAMS}


# --- Погода -----------------------------------------------------------------

def _load_weather(lat: float, lon: float):
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(
        {
            "latitude": f"{lat:.4f}",
            "longitude": f"{lon:.4f}",
            "current": (
                "temperature_2m,relative_humidity_2m,apparent_temperature,"
                "weather_code,wind_speed_10m,is_day,precipitation"
            ),
            "daily": "sunrise,sunset",
            "timezone": "auto",
            "forecast_days": 1,
        }
    )
    data = http_json(url, timeout=12)
    cur = data.get("current") or {}
    daily = data.get("daily") or {}
    return {
        "temp": cur.get("temperature_2m"),
        "feels": cur.get("apparent_temperature"),
        "humidity": cur.get("relative_humidity_2m"),
        "wind": cur.get("wind_speed_10m"),
        "code": cur.get("weather_code"),
        "is_day": cur.get("is_day"),
        "precip": cur.get("precipitation"),
        "time": cur.get("time"),
        "sunrise": (daily.get("sunrise") or [None])[0],
        "sunset": (daily.get("sunset") or [None])[0],
        "tz": data.get("timezone"),
    }


# --- Маршруты ---------------------------------------------------------------

@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/health")
def api_health():
    return jsonify({"ok": True})


@app.get("/api/rates")
def api_rates():
    force = request.args.get("force") == "1"
    try:
        data = cached_get("rates", 1800, _load_rates, force)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502
    return jsonify(data)


@app.get("/api/crypto")
def api_crypto():
    force = request.args.get("force") == "1"
    try:
        data = cached_get("crypto", 120, _load_crypto, force)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502
    return jsonify(data)


@app.get("/api/metals")
def api_metals():
    force = request.args.get("force") == "1"
    try:
        data = cached_get("metals", 300, _load_metals, force)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502
    out = dict(data)
    out["usd_rub"] = _usd_rub()
    return jsonify(out)


@app.get("/api/weather")
def api_weather():
    try:
        lat = float(request.args.get("lat", ""))
        lon = float(request.args.get("lon", ""))
    except ValueError:
        return jsonify({"error": "lat and lon are required"}), 400
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return jsonify({"error": "bad coordinates"}), 400
    force = request.args.get("force") == "1"
    key = f"weather:{lat:.2f}:{lon:.2f}"
    try:
        data = cached_get(key, 600, lambda: _load_weather(lat, lon), force)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 502
    return jsonify(data)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
