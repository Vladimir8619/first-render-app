"""Панель дня: часы по часовым поясам, погода, курсы валют, криптовалюты и металлы.

Flask-приложение для бесплатного веб-сервиса Render.
Все внешние запросы выполняются с сервера и кэшируются в памяти процесса.
У каждого внешнего источника есть резервный вариант на случай лимитов или сбоя.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory

import news_live

app = Flask(__name__, static_folder="static", static_url_path="")

USER_AGENT = (
    "Mozilla/5.0 (compatible; DayPanel/1.0; "
    "+https://github.com/Vladimir8619/first-render-app)"
)
METNO_USER_AGENT = "DayPanel/1.0 https://github.com/Vladimir8619/first-render-app"
TROY_OUNCE_GRAMS = 31.1034768

RATE_CODES = ["USD", "EUR", "CNY", "GBP", "CHF", "JPY", "TRY", "KZT", "AED", "BYN"]

# (id CoinGecko/Coinpaprika, тикер, название, id Coinpaprika)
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

# id CoinLore (последний резерв)
COINLORE_IDS = {
    "bitcoin": 90,
    "ethereum": 80,
    "the-open-network": 54683,
    "solana": 48543,
    "ripple": 58,
    "binancecoin": 2710,
    "litecoin": 1,
    "dogecoin": 2,
}

METALS = [
    ("XAU", "Au", "Золото"),
    ("XAG", "Ag", "Серебро"),
    ("XPT", "Pt", "Платина"),
    ("XPD", "Pd", "Палладий"),
]

# WMO-коды Open-Meteo → (описание, тип иконки)
WMO_INFO = {
    0: ("Ясно", "clear"),
    1: ("Преимущественно ясно", "clear"),
    2: ("Переменная облачность", "partly"),
    3: ("Пасмурно", "cloud"),
    45: ("Туман", "fog"),
    48: ("Туман с изморозью", "fog"),
    51: ("Слабая морось", "rain"),
    53: ("Морось", "rain"),
    55: ("Сильная морось", "rain"),
    56: ("Ледяная морось", "rain"),
    57: ("Сильная ледяная морось", "rain"),
    61: ("Небольшой дождь", "rain"),
    63: ("Дождь", "rain"),
    65: ("Сильный дождь", "rain"),
    66: ("Ледяной дождь", "rain"),
    67: ("Сильный ледяной дождь", "rain"),
    71: ("Небольшой снег", "snow"),
    73: ("Снег", "snow"),
    75: ("Сильный снег", "snow"),
    77: ("Снежные зёрна", "snow"),
    80: ("Небольшой ливень", "rain"),
    81: ("Ливень", "rain"),
    82: ("Сильный ливень", "rain"),
    85: ("Небольшой снегопад", "snow"),
    86: ("Сильный снегопад", "snow"),
    95: ("Гроза", "storm"),
    96: ("Гроза с градом", "storm"),
    99: ("Сильная гроза с градом", "storm"),
}

# WW-коды wttr.in → (описание, тип иконки)
WW_INFO = {
    113: ("Ясно", "clear"),
    116: ("Переменная облачность", "partly"),
    119: ("Облачно", "cloud"),
    122: ("Пасмурно", "cloud"),
    143: ("Дымка", "fog"),
    248: ("Туман", "fog"),
    260: ("Ледяной туман", "fog"),
    176: ("Небольшой дождь", "rain"),
    179: ("Небольшой снег", "snow"),
    182: ("Мокрый снег", "snow"),
    185: ("Ледяная морось", "rain"),
    200: ("Гроза", "storm"),
    227: ("Снег", "snow"),
    230: ("Снегопад", "snow"),
    263: ("Небольшая морось", "rain"),
    266: ("Морось", "rain"),
    281: ("Ледяная морось", "rain"),
    284: ("Сильная ледяная морось", "rain"),
    293: ("Небольшой дождь", "rain"),
    296: ("Дождь", "rain"),
    299: ("Умеренный дождь", "rain"),
    302: ("Умеренный дождь", "rain"),
    305: ("Сильный дождь", "rain"),
    308: ("Сильный дождь", "rain"),
    311: ("Ледяной дождь", "rain"),
    314: ("Ледяной дождь", "rain"),
    317: ("Мокрый снег", "snow"),
    320: ("Мокрый снег", "snow"),
    323: ("Небольшой снег", "snow"),
    326: ("Снег", "snow"),
    329: ("Умеренный снег", "snow"),
    332: ("Умеренный снег", "snow"),
    335: ("Сильный снег", "snow"),
    338: ("Сильный снег", "snow"),
    350: ("Ледяные зёрна", "snow"),
    353: ("Небольшой ливень", "rain"),
    356: ("Сильный ливень", "rain"),
    359: ("Сильный ливень", "rain"),
    362: ("Ливневый снег", "snow"),
    365: ("Ливневый снег", "snow"),
    368: ("Снегопад", "snow"),
    371: ("Сильный снегопад", "snow"),
    374: ("Ледяные зёрна", "snow"),
    377: ("Ледяные зёрна", "snow"),
    386: ("Гроза", "storm"),
    389: ("Сильная гроза", "storm"),
    392: ("Гроза со снегом", "storm"),
    395: ("Сильная гроза со снегом", "storm"),
}

_cache: dict[str, tuple[float, object]] = {}
_cache_lock = threading.Lock()


class UpstreamError(Exception):
    """Внешний источник недоступен или вернул неожиданный ответ."""


def http_get(url: str, timeout: float = 12.0, headers: dict | None = None) -> bytes:
    hdrs = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpstreamError(str(exc)) from exc


def http_json(url: str, timeout: float = 12.0, headers: dict | None = None):
    raw = http_get(url, timeout, headers)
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


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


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

def _crypto_coingecko():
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
    return {"items": items, "source": "CoinGecko"}


def _crypto_coinpaprika():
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
            usd = float(usd)
            items.append(
                {
                    "id": cid,
                    "symbol": sym,
                    "name": name,
                    "usd": usd,
                    "rub": round(usd * usd_rub, 4) if usd_rub else None,
                    "change24h": q.get("percent_change_24h"),
                }
            )
        except Exception:
            continue
    return {"items": items, "source": "Coinpaprika"}


def _crypto_coinlore():
    usd_rub = _usd_rub()
    items = []
    for cid, sym, name, _ in CRYPTO:
        lore_id = COINLORE_IDS.get(cid)
        if lore_id is None:
            continue
        try:
            d = http_json(
                f"https://api.coinlore.net/api/ticker/?id={lore_id}", timeout=10
            )
            q = d[0] if isinstance(d, list) and d else None
            if not q:
                continue
            usd = _num(q.get("price_usd"))
            if usd is None:
                continue
            chg = _num(q.get("percent_change_24h"))
            items.append(
                {
                    "id": cid,
                    "symbol": sym,
                    "name": name,
                    "usd": usd,
                    "rub": round(usd * usd_rub, 4) if usd_rub else None,
                    "change24h": chg,
                }
            )
        except Exception:
            continue
    return {"items": items, "source": "CoinLore"}


def _load_crypto():
    errors = []
    for loader in (_crypto_coingecko, _crypto_coinpaprika, _crypto_coinlore):
        try:
            result = loader()
            if result.get("items"):
                return result
            errors.append(f"{loader.__name__}: empty")
        except Exception as exc:
            errors.append(f"{loader.__name__}: {exc}")
    raise UpstreamError("; ".join(errors) or "crypto unavailable")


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


# --- Погода: Open-Meteo → met.no → wttr.in ----------------------------------

def _wmo_info(code):
    try:
        return WMO_INFO.get(int(code), ("Погода", "cloud"))
    except (TypeError, ValueError):
        return ("Погода", "cloud")


def _weather_open_meteo(lat: float, lon: float):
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
    code = cur.get("weather_code")
    desc, kind = _wmo_info(code)
    return {
        "temp": cur.get("temperature_2m"),
        "feels": cur.get("apparent_temperature"),
        "humidity": cur.get("relative_humidity_2m"),
        "wind": cur.get("wind_speed_10m"),
        "code": code,
        "desc": desc,
        "kind": kind,
        "is_day": cur.get("is_day"),
        "precip": cur.get("precipitation"),
        "time": cur.get("time"),
        "sunrise": (daily.get("sunrise") or [None])[0],
        "sunset": (daily.get("sunset") or [None])[0],
        "tz": data.get("timezone"),
        "source": "Open-Meteo",
    }


def _metno_symbol(code: str):
    is_day = None
    if code.endswith("_night"):
        is_day = 0
    elif code.endswith("_day"):
        is_day = 1
    base = code.replace("_day", "").replace("_night", "").replace("_polartwilight", "")
    if base.startswith("clearsky") or base.startswith("fair"):
        return "Ясно", "clear", is_day
    if base.startswith("partlycloudy"):
        return "Переменная облачность", "partly", is_day
    if base.startswith("cloudy"):
        return "Пасмурно", "cloud", is_day
    if base.startswith("fog"):
        return "Туман", "fog", is_day
    if "thunder" in base:
        return "Гроза", "storm", is_day
    if "sleet" in base:
        return "Мокрый снег", "snow", is_day
    if "snow" in base:
        return "Снег", "snow", is_day
    if "rain" in base or "drizzle" in base:
        return "Дождь", "rain", is_day
    return "Погода", "cloud", is_day


def _weather_metno(lat: float, lon: float):
    url = "https://api.met.no/weatherapi/locationforecast/2.0/compact?" + urllib.parse.urlencode(
        {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}"}
    )
    data = http_json(url, timeout=15, headers={"User-Agent": METNO_USER_AGENT})
    ts = (data.get("properties") or {}).get("timeseries") or []
    if not ts:
        raise UpstreamError("met.no: empty timeseries")
    first = ts[0]
    block = first.get("data") or {}
    details = (block.get("instant") or {}).get("details") or {}
    next1 = block.get("next_1_hours") or {}
    symbol = ((next1.get("summary") or {}).get("symbol_code")) or ""
    desc, kind, is_day = _metno_symbol(symbol)
    wind_ms = details.get("wind_speed")
    return {
        "temp": details.get("air_temperature"),
        "feels": None,
        "humidity": details.get("relative_humidity"),
        "wind": round(float(wind_ms) * 3.6, 1) if wind_ms is not None else None,
        "code": None,
        "desc": desc,
        "kind": kind,
        "is_day": is_day,
        "precip": (next1.get("details") or {}).get("precipitation_amount"),
        "time": first.get("time"),
        "sunrise": None,
        "sunset": None,
        "tz": None,
        "source": "met.no",
    }


def _to_24h(value):
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%I:%M %p").strftime("%H:%M")
    except ValueError:
        return value.strip()


def _weather_wttr(lat: float, lon: float):
    url = f"https://wttr.in/{lat:.4f},{lon:.4f}?format=j1&lang=ru"
    data = http_json(url, timeout=15, headers={"User-Agent": "curl/8.0"})
    cur = (data.get("current_condition") or [{}])[0]
    try:
        code = int(cur.get("weatherCode") or 0)
    except (TypeError, ValueError):
        code = 0
    desc, kind = WW_INFO.get(code, ("Погода", "cloud"))
    astro = {}
    weather = data.get("weather") or []
    if weather and isinstance(weather[0], dict):
        astro_list = weather[0].get("astronomy") or []
        if astro_list:
            astro = astro_list[0]
    return {
        "temp": _num(cur.get("temp_C")),
        "feels": _num(cur.get("FeelsLikeC")),
        "humidity": _num(cur.get("humidity")),
        "wind": _num(cur.get("windspeedKmph")),
        "code": None,
        "desc": desc,
        "kind": kind,
        "is_day": None,
        "precip": _num(cur.get("precipMM")),
        "time": None,
        "sunrise": _to_24h(astro.get("sunrise")),
        "sunset": _to_24h(astro.get("sunset")),
        "tz": None,
        "source": "wttr.in",
    }


def _load_weather(lat: float, lon: float):
    errors = []
    for loader in (_weather_open_meteo, _weather_metno, _weather_wttr):
        try:
            result = loader(lat, lon)
        except Exception as exc:
            errors.append(f"{loader.__name__}: {exc}")
            continue
        if not result or result.get("temp") is None:
            errors.append(f"{loader.__name__}: empty result")
            continue
        # Если источник беднее (met.no без «ощущается» и восхода/заката),
        # дополняем недостающие поля из wttr.in, не меняя основной источник.
        if loader is not _weather_wttr and any(
            result.get(k) is None for k in ("feels", "sunrise", "sunset", "precip")
        ):
            try:
                extra = _weather_wttr(lat, lon)
                for k in ("feels", "sunrise", "sunset", "precip", "humidity", "wind"):
                    if result.get(k) is None and extra.get(k) is not None:
                        result[k] = extra[k]
                if result.get("source") and extra.get("source"):
                    result["source"] = f"{result['source']} + {extra['source']}"
            except Exception:
                pass
        return result
    raise UpstreamError("; ".join(errors) or "weather unavailable")


# --- Маршруты ---------------------------------------------------------------

@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/bonds")
def bonds():
    return send_from_directory(app.static_folder, "bonds.html")


@app.get("/stocks")
def stocks():
    return send_from_directory(app.static_folder, "stocks.html")


@app.get("/placements")
def placements():
    return send_from_directory(app.static_folder, "placements.html")


@app.get("/payments")
def payments():
    return send_from_directory(app.static_folder, "payments.html")


@app.get("/news")
def news():
    return send_from_directory(app.static_folder, "news.html")


@app.get("/api/health")
def api_health():
    return jsonify({"ok": True})


@app.get("/api/news")
def api_news():
    """Свежие новости эмитентов из открытых RSS-лент (кэш в памяти процесса)."""
    force = request.args.get("force") == "1"
    issuer = (request.args.get("issuer") or "").strip() or None
    try:
        data = news_live.get_news(issuer, force)
    except ValueError as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
    except Exception as exc:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(exc)}), 502
    return jsonify(data)


@app.get("/api/mood")
def api_mood():
    """Новостной фон эмитента по тикеру, ISIN или id (для карточек акций и облигаций)."""
    keys = [k.strip() for k in (request.args.get("keys") or "").split(",") if k.strip()]
    if not keys:
        return jsonify({"ok": False, "error": "keys are required"}), 400
    try:
        data = news_live.get_mood(keys, request.args.get("force") == "1")
    except Exception as exc:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(exc)}), 502
    return jsonify(data)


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
