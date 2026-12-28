# -*- coding: utf-8 -*-
"""Свежие новости эмитентов для страницы /news.

Сервер сам загружает открытые RSS-ленты деловых СМИ, сопоставляет публикации с эмитентами
Мосбиржи (индекс static/news_index.json), оценивает тональность по словарю и кэширует
результат в памяти процесса. По запросу конкретного эмитента дополнительно опрашивается
Bing News RSS по названию эмитента.
"""

from __future__ import annotations

import html as html_lib
import json
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0 Safari/537.36"
)

FEEDS = [
    {"id": "rbc", "name": "РБК", "url": "https://rssexport.rbc.ru/rbcnews/news/30/full.rss"},
    {"id": "tass", "name": "ТАСС", "url": "https://tass.ru/rss/v2.xml"},
    {"id": "interfax", "name": "Интерфакс", "url": "https://www.interfax.ru/rss.asp"},
    {"id": "finam", "name": "Финам", "url": "https://www.finam.ru/analysis/conews/rsspoint"},
    {"id": "lenta", "name": "Лента.ру", "url": "https://lenta.ru/rss/news"},
    {"id": "vedomosti", "name": "Ведомости", "url": "https://www.vedomosti.ru/rss/news"},
    {"id": "kommersant", "name": "Коммерсантъ", "url": "https://www.kommersant.ru/RSS/news.xml"},
    {"id": "smartlab", "name": "Smart-Lab", "url": "https://smart-lab.ru/news/rss/"},
    {"id": "iz", "name": "Известия", "url": "https://iz.ru/xml/rss/all.xml"},
    {"id": "gazeta", "name": "Газета.Ru", "url": "https://www.gazeta.ru/export/rss/business.xml"},
]

MAX_AGE_DAYS = 21          # свежими считаем публикации не старше 3 недель
FEED_TTL = 600             # кэш общих лент, секунд
ISSUER_TTL = 600           # кэш Bing-выдачи по эмитенту, секунд
MIN_FORCE_GAP = 15         # принудительное обновление — не чаще раза в 15 секунд
PER_ISSUER_LIMIT = 80
DESC_LIMIT = 420

# --- тональность (словарь терминов, как при сборке снимка) -------------------

POS_LEX = [
    ("рост", 1.0), ("растет", 0.9), ("растёт", 0.9), ("вырос", 1.1), ("выросл", 1.1), ("увеличил", 0.9),
    ("прибыл", 0.9), ("дивиденд", 0.9), ("рекорд", 1.3), ("повысил", 0.9), ("повышен", 0.8), ("превысил", 1.0),
    ("улучшил", 0.9), ("запустил", 0.6), ("выиграл", 0.8), ("одобрил", 0.7), ("рекоменд", 0.6), ("выкуп", 0.7),
    ("байбэк", 0.8), ("buyback", 0.8), ("контракт", 0.6), ("соглашен", 0.5), ("нарастил", 0.8), ("позитив", 0.9),
    ("оптимист", 0.8), ("лучш", 0.9), ("успеш", 0.7), ("лидер", 0.6), ("расшир", 0.5), ("инвестиц", 0.4),
    ("партнёр", 0.5), ("партнер", 0.5), ("привлек", 0.5), ("выполнил", 0.5), ("исполнил", 0.5), ("побед", 0.8),
]
NEG_LEX = [
    ("паден", 1.0), ("падает", 1.0), ("упал", 1.1), ("упала", 1.1), ("снизил", 0.8), ("снижен", 0.8), ("снижает", 0.7),
    ("убыт", 1.4), ("потер", 0.9), ("санкц", 1.3), ("суд", 0.5), ("иск", 0.8), ("штраф", 1.1), ("арест", 1.2),
    ("банкрот", 1.7), ("дефолт", 1.8), ("расследован", 0.8), ("приостанов", 1.0), ("отменил", 0.9), ("отмен", 0.8),
    ("отказал", 0.8), ("допэмисс", 0.9), ("размыт", 1.0), ("риск", 0.5), ("давлен", 0.7), ("слаб", 0.7),
    ("хуже", 0.8), ("понизил", 0.9), ("негатив", 0.9), ("ухудш", 1.0), ("сократил", 0.6), ("задержк", 0.7),
    ("сбой", 0.9), ("авар", 1.1), ("пожар", 1.1), ("утечк", 1.1), ("взрыв", 1.2), ("увольн", 0.8), ("отставк", 0.8),
    ("скандал", 1.1), ("мошенн", 1.3), ("хищен", 1.2), ("проверк", 0.4), ("предписан", 0.7), ("ограничен", 0.6),
    ("запрет", 0.8), ("замороз", 1.0), ("невыплат", 1.1), ("просрочк", 0.9), ("критик", 0.6), ("провал", 1.2),
    ("дешевеет", 0.8), ("снижа", 0.8), ("потерял", 0.9), ("лишил", 0.9), ("пада", 0.9), ("обвал", 1.2),
    ("дорожает", 0.5), ("подорож", 0.6), ("выше", 0.4),
]
TAGS = {
    "dividends": ("дивиденд", "выплат", "акционер", "реестр"),
    "reports": ("отчетн", "отчётн", "прибыл", "выручк", "убыт", "ebitda", "мсфо", "рсбу", "квартал", "финрезультат"),
    "market": ("акци", "цена", "торг", "индекс", "капитализац", "котировк", "рынк", "бумаг"),
    "deals": ("сделк", "покупк", "приобрел", "продаж", "ipo", "spo", "доля", "актив", "консолид", "поглощ", "сделка"),
    "sanctions": ("санкц", "огранич", "запрет", "замороз"),
    "legal": ("суд", "иск", "штраф", "фас", "регулятор", "расследован", "проверк", "антимонопол"),
    "management": ("назначил", "отставк", "уволил", "генеральн", "глава", "совет директоров"),
    "debt": ("долг", "облигац", "купон", "оферт", "кредит", "ставк", "рейтинг", "заём", "займ"),
    "production": ("производств", "выпуск", "добыч", "завод", "мощност", "поставк"),
    "products": ("продукт", "сервис", "приложен", "платформ", "подписк"),
    "analysts": ("аналитик", "оценк", "прогноз", "цель", "рекоменд", "таргет"),
}
_TERM_RX = []
for _p, _w in POS_LEX:
    _TERM_RX.append((re.compile(r"(?<![а-яёa-z])" + _p + r"[а-яё]*", re.I), _w, "pos"))
for _p, _w in NEG_LEX:
    _TERM_RX.append((re.compile(r"(?<![а-яёa-z])" + _p + r"[а-яё]*", re.I), _w, "neg"))
_NEG_PREV = {"не", "без", "нет", "ни"}


def score_text(text):
    if not text:
        return 0.0, 0.0, 0.0, "other"
    low = text.lower().replace("ё", "е")
    pos = neg = 0.0
    for rx, w, kind in _TERM_RX:
        for mm in rx.finditer(low):
            before = low[max(0, mm.start() - 24):mm.start()].split()
            negated = bool(before) and before[-1] in _NEG_PREV
            if negated:
                ww = 0.8 * w
                if kind == "pos":
                    neg += ww
                else:
                    pos += ww
            elif kind == "pos":
                pos += w
            else:
                neg += w
    best_tag, best = "other", 0
    for tg, words in TAGS.items():
        cnt = sum(low.count(w) for w in words)
        if cnt > best:
            best, best_tag = cnt, tg
    return pos, neg, pos - neg, best_tag


def classify(title, desc):
    tp, tn, _, tag_t = score_text(title or "")
    dp, dn, _, tag_d = score_text(desc or "")
    pos = tp + 0.45 * dp
    neg = tn + 0.45 * dn
    net = pos - neg
    if pos >= 0.8 and neg >= 0.8 and abs(net) < 1.2:
        lab = "mix"
    elif net >= 0.8:
        lab = "pos"
    elif net <= -0.8:
        lab = "neg"
    else:
        lab = "neu"
    tag = tag_t if tag_t != "other" else tag_d
    return lab, round(net, 2), tag


# --- разбор RSS/Atom ----------------------------------------------------------

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def _clean(text, limit):
    if not text:
        return ""
    s = html_lib.unescape(str(text))
    s = _TAG_RE.sub(" ", s)
    s = html_lib.unescape(s).replace("\xa0", " ")
    s = _WS_RE.sub(" ", s).strip()
    if len(s) > limit:
        s = s[: limit - 1].rstrip() + "…"
    return s


def _ln(tag):
    return tag.rsplit("}", 1)[-1].lower()


def _parse_date(s):
    if not s:
        return None
    s = str(s).strip()
    try:
        d = parsedate_to_datetime(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    except Exception:
        pass
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc)
    except Exception:
        return None


def _clean_link(u):
    if not u:
        return ""
    u = str(u).strip()
    if "bing.com/news/apiclick" in u:
        qs = urllib.parse.parse_qs(urllib.parse.urlsplit(u).query)
        if qs.get("url"):
            u = qs["url"][0]
    if u.startswith("//"):
        u = "https:" + u
    return u if re.match(r"^https?://", u) else ""


def parse_feed(raw, feed_name):
    root = ET.fromstring(raw)
    out = []
    for el in root.iter():
        if _ln(el.tag) not in ("item", "entry"):
            continue
        fields = {}
        for ch in el:
            fields.setdefault(_ln(ch.tag), ch)

        def txt(*names):
            for n in names:
                x = fields.get(n)
                if x is not None:
                    if x.text and x.text.strip():
                        return x.text.strip()
                    h = x.attrib.get("href")
                    if h:
                        return h
            return ""

        title = _clean(txt("title"), 220)
        if not title:
            continue
        desc = _clean(txt("description", "summary", "content", "encoded"), DESC_LIMIT)
        link = _clean_link(txt("link", "guid", "id"))
        if not link:
            continue
        pub = _parse_date(txt("pubdate", "published", "updated", "date"))
        src = _clean(txt("source"), 60) or feed_name
        out.append({"title": title, "desc": desc, "url": link, "dt": pub, "source": src})
    return out


def _fetch(url, timeout=10.0):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _fetch_retry(url, timeout=8.0, attempts=2):
    last = None
    for n in range(attempts):
        try:
            return _fetch(url, timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            last = exc
            if n + 1 < attempts:
                time.sleep(0.4)
    raise last


def _now_utc():
    return datetime.now(timezone.utc)


def _url_key(u):
    s = str(u or "").strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = re.sub(r"^www\.", "", s)
    s = s.split("#")[0].split("?")[0].rstrip("/")
    return s


def _guess_source(url):
    u = str(url or "").lower()
    for dom, name in _SRC_BY_DOMAIN:
        if dom in u:
            return name
    try:
        host = urllib.parse.urlsplit(u).netloc
        host = re.sub(r"^www\.", "", host)
        return host or ""
    except Exception:
        return ""


_SRC_BY_DOMAIN = [
    ("rbc.ru", "РБК"), ("rbc", "РБК"), ("tass.ru", "ТАСС"), ("tass.com", "ТАСС"),
    ("interfax.ru", "Интерфакс"), ("finam.ru", "Финам"), ("lenta.ru", "Лента.ру"),
    ("vedomosti.ru", "Ведомости"), ("kommersant.ru", "Коммерсантъ"), ("smart-lab.ru", "Smart-Lab"),
    ("iz.ru", "Известия"), ("gazeta.ru", "Газета.Ru"), ("1prime.ru", "ПРАЙМ"), ("prime.ru", "ПРАЙМ"),
    ("ria.ru", "РИА Новости"), ("bcs-express.ru", "БКС Экспресс"), ("finmarket.ru", "Финмаркет"),
    ("bfm.ru", "BFM.ru"), ("forbes.ru", "Forbes"), ("banki.ru", "Банки.ру"), ("life.ru", "Life"),
    ("kp.ru", "КП"), ("mk.ru", "МК"), ("aif.ru", "АиФ"), ("ng.ru", "Независимая газета"),
    ("moex.com", "Мосбиржа"), ("disclosure.ru", "e-disclosure"),
]


# --- индекс эмитентов и сопоставление ---------------------------------------

_STOP_ALIASES = {
    "банк", "банка", "банки", "группа", "группы", "россия", "россии", "мир", "дом", "центр", "система",
    "системы", "энергия", "энерго", "сеть", "сети", "сервис", "бизнес", "капитал", "фонд", "фонды",
    "альянс", "стандарт", "прогресс", "импульс", "гарант", "кредит", "лизинг", "компания", "актив",
    "активы", "регион", "регионы", "область", "республика", "город", "завод", "порт", "мост", "транс",
    "логистик", "инвест", "финанс", "пром", "строй", "трейд", "пао", "оао", "мкпао", "рос", "рус",
    "самолет", "эталон",
}
_STOP_PHRASES = {"российская федерация", "совет федерации"}

_MATCH = None
_LOCK = threading.RLock()


def _norm_text(s):
    s = str(s or "").lower().replace("ё", "е")
    s = re.sub(r"[^a-zа-я0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _load_index():
    global _MATCH
    if _MATCH is not None:
        return _MATCH
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "news_index.json")
    raw = json.load(open(path, encoding="utf-8"))
    issuers = {}
    word_map = defaultdict(set)
    phrase_by_first = defaultdict(list)
    n_alias = 0
    for rec in raw:
        iid, kind, q, al = rec[0], rec[1], rec[2], rec[3]
        issuers[iid] = {"q": str(q or "").strip(), "kind": kind}
        seen = set()
        for a in al:
            canon = _norm_text(a)
            if not canon or len(canon) < 4 or canon in seen or canon in _STOP_ALIASES or canon in _STOP_PHRASES:
                continue
            seen.add(canon)
            n_alias += 1
            if " " in canon:
                rx = re.compile(r"(?<![a-zа-я0-9])" + re.escape(canon))
                phrase_by_first[canon.split(" ", 1)[0]].append((rx, iid))
            else:
                word_map[canon].add(iid)
    sdir = os.path.dirname(path)
    try:
        links = json.load(open(os.path.join(sdir, "news_links.json"), encoding="utf-8"))
    except Exception:
        links = {}
    try:
        archive = json.load(open(os.path.join(sdir, "news_archive.json"), encoding="utf-8"))
    except Exception:
        archive = {}
    _MATCH = {
        "issuers": issuers,
        "word_map": {k: tuple(v) for k, v in word_map.items()},
        "phrase_by_first": {k: tuple(v) for k, v in phrase_by_first.items()},
        "n_alias": n_alias,
        "tick": links.get("t") or {},
        "isin": links.get("b") or {},
        "archive": archive or {},
    }
    return _MATCH


def match_ids(normtxt):
    """По нормализованному тексту (нижний регистр, ё→е, без пунктуации) вернуть id эмитентов."""
    m = _MATCH
    wm = m["word_map"]
    pbf = m["phrase_by_first"]
    ids = set()
    toks = normtxt.split()
    for tk in toks:
        L = len(tk)
        hi = min(L, 48)
        for k in range(4, hi + 1):
            e = wm.get(tk[:k])
            if e and L - k <= 2:
                ids.update(e)
        grp = pbf.get(tk)
        if grp:
            for rx, iid in grp:
                if rx.search(normtxt):
                    ids.add(iid)
    return ids


# --- загрузка лент и кэш ------------------------------------------------------

_LOCK_STATE = {"ts": 0.0, "news": {}, "feeds": [], "fetchedAt": None, "checkedAt": None,
               "total": 0, "building": False, "started": 0.0, "token": None, "nextTry": 0.0}
_ISS_CACHE = {}
FEEDS_DEADLINE = 9.0       # максимум ждём ленты при сборке
STALE_BUILD_SEC = 18.0     # зависшую сборку считаем брошенной и разрешаем новую


def _fetch_feed(feed):
    try:
        raw = _fetch(feed["url"], timeout=5)
        items = parse_feed(raw, feed["name"])
        return {"id": feed["id"], "name": feed["name"], "ok": True, "n": len(items), "items": items}
    except Exception as exc:  # noqa: BLE001
        return {"id": feed["id"], "name": feed["name"], "ok": False, "n": 0, "err": str(exc)[:140], "items": []}


def _gather_feeds():
    """Параллельно читает ленты в фоновых потоках-демонах и ждёт не дольше FEEDS_DEADLINE."""
    results = [None] * len(FEEDS)

    def job(i, feed):
        results[i] = _fetch_feed(feed)

    threads = []
    for i, f in enumerate(FEEDS):
        t = threading.Thread(target=job, args=(i, f), daemon=True)
        t.start()
        threads.append(t)
    deadline = time.time() + FEEDS_DEADLINE
    for t in threads:
        t.join(max(0.0, deadline - time.time()))
    out = []
    for i, f in enumerate(FEEDS):
        r = results[i]
        if r is None:
            out.append({"id": f["id"], "name": f["name"], "ok": False, "n": 0, "err": "timeout", "items": []})
        else:
            out.append(r)
    return out


def _build_general():
    res = _gather_feeds()
    now = _now_utc()
    cutoff = now - timedelta(days=MAX_AGE_DAYS)
    feeds_stat = []
    news = defaultdict(list)
    seen = set()
    for r in res:
        st = {"id": r["id"], "name": r["name"], "ok": r["ok"], "n": r["n"]}
        if not r["ok"]:
            st["err"] = r.get("err", "")
        feeds_stat.append(st)
        if not r["ok"]:
            continue
        for it in r["items"]:
            dt = it["dt"] or now
            if dt < cutoff:
                continue
            uk = _url_key(it["url"])
            if not uk or uk in seen:
                continue
            seen.add(uk)
            ids = match_ids(_norm_text(it["title"] + " " + it["desc"]))
            if not ids:
                continue
            lab, sc, tag = classify(it["title"], it["desc"])
            entry = [it["title"], it["desc"], it["source"], dt.strftime("%Y-%m-%dT%H:%M:%SZ"), it["url"], lab, sc, tag]
            for iid in ids:
                news[iid].append(entry)
    out = {}
    for iid, arr in news.items():
        arr.sort(key=lambda x: x[3], reverse=True)
        out[iid] = arr[:PER_ISSUER_LIMIT]
    total = sum(len(v) for v in out.values())
    ok_count = sum(1 for f in feeds_stat if f["ok"])
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    with _LOCK:
        _LOCK_STATE["checkedAt"] = stamp
        _LOCK_STATE["feeds"] = feeds_stat
        if ok_count > 0:
            _LOCK_STATE.update({"ts": time.time(), "news": out, "fetchedAt": stamp,
                                "total": total, "nextTry": 0.0})
        else:
            # все ленты недоступны — повторная фоновая попытка не раньше чем через 30 секунд
            _LOCK_STATE["nextTry"] = time.time() + 30


def _refresh_general(tok):
    try:
        _build_general()
    except Exception:  # noqa: BLE001
        with _LOCK:
            _LOCK_STATE["checkedAt"] = _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")
            _LOCK_STATE["nextTry"] = time.time() + 15
    finally:
        with _LOCK:
            if _LOCK_STATE.get("token") == tok:
                _LOCK_STATE["building"] = False


def _bing_url(query):
    return "https://www.bing.com/news/search?" + urllib.parse.urlencode(
        {"q": query, "format": "RSS", "setlang": "ru", "cc": "ru"}
    )


def _bing_items(iid):
    rec = _MATCH["issuers"].get(iid)
    if not rec:
        return {"ok": False, "n": 0, "err": "unknown issuer", "items": []}
    q = re.sub(r"^[+\-\s]+", "", rec["q"] or "").strip() or iid
    try:
        raw = _fetch(_bing_url(q), timeout=6)
        items = parse_feed(raw, "Bing News")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "n": 0, "err": str(exc)[:140], "items": []}
    now = _now_utc()
    cutoff = now - timedelta(days=MAX_AGE_DAYS)
    out = []
    seen = set()
    for it in items:
        dt = it["dt"] or now
        if dt < cutoff or len(it["title"]) < 12:
            continue
        uk = _url_key(it["url"])
        if not uk or uk in seen:
            continue
        ids = match_ids(_norm_text(it["title"] + " " + it["desc"]))
        if iid not in ids:
            continue
        seen.add(uk)
        src = it["source"]
        if not src or src.lower() in ("bing news", "bing"):
            src = _guess_source(it["url"]) or "Bing News"
        lab, sc, tag = classify(it["title"], it["desc"])
        out.append([it["title"], it["desc"], src, dt.strftime("%Y-%m-%dT%H:%M:%SZ"), it["url"], lab, sc, tag])
    out.sort(key=lambda x: x[3], reverse=True)
    return {"ok": True, "n": len(out), "items": out[:PER_ISSUER_LIMIT]}


def _merge(a, b):
    seen = set()
    out = []
    for it in list(a) + list(b):
        uk = _url_key(it[4])
        if uk and uk in seen:
            continue
        if uk:
            seen.add(uk)
        out.append(it)
    out.sort(key=lambda x: x[3], reverse=True)
    return out[:PER_ISSUER_LIMIT]


def _refresh_issuer(iid, tok):
    try:
        b = _bing_items(iid)
    except Exception as exc:  # noqa: BLE001
        b = {"ok": False, "n": 0, "err": str(exc)[:140], "items": []}
    with _LOCK:
        rec = _ISS_CACHE.get(iid)
        if not rec or rec.get("token") != tok:
            return
        rec["ts"] = time.time()
        rec["items"] = b["items"]
        rec["bing"] = {"ok": b["ok"], "n": b["n"], **({"err": b["err"]} if not b["ok"] else {})}
        rec["building"] = False


def _ensure_general(now, force=False):
    """При необходимости запускает фоновое обновление общих лент; возвращает текущее состояние."""
    start_general = None
    with _LOCK:
        st = _LOCK_STATE
        building = bool(st["building"]) and (now - st["started"] < STALE_BUILD_SEC)
        if st["building"] and not building:
            st["building"] = False
        gts = st["ts"]
        fresh = bool(gts) and (now - gts < FEED_TTL)
        blocked = now < st.get("nextTry", 0.0)
        gap_ok = (now - st["started"]) >= MIN_FORCE_GAP
        want = (not gts and not blocked) or (gts and force and gap_ok) or (not fresh and not blocked)
        if not building and want and (not gts or not fresh or force):
            start_general = now
            st["building"] = True
            st["started"] = now
            st["token"] = start_general
            building = True
        base = {
            "ok": True,
            "loading": bool(building),
            "fetchedAt": st["fetchedAt"],
            "checkedAt": st["checkedAt"],
            "feeds": list(st["feeds"]),
            "news": st["news"],
            "total": st["total"],
        }
    if start_general is not None:
        threading.Thread(target=_refresh_general, args=(start_general,), daemon=True).start()
    return base


def _ensure_issuer(iid, now, force=False):
    """При необходимости запускает фоновую загрузку Bing News по эмитенту."""
    start_iss = None
    with _LOCK:
        rec = _ISS_CACHE.get(iid)
        ibuilding = bool(rec and rec.get("building")) and (now - rec.get("bstart", 0.0) < STALE_BUILD_SEC)
        if rec and rec.get("building") and not ibuilding:
            rec["building"] = False
        ok_prev = bool(rec and rec.get("bing", {}).get("ok"))
        ttl = ISSUER_TTL if ok_prev else 60
        last_ts = rec.get("ts", 0.0) if rec else 0.0
        if not ibuilding and ((not rec) or (force and now - last_ts >= MIN_FORCE_GAP) or (now - last_ts >= ttl)):
            if rec is None:
                rec = {"ts": 0.0, "items": [], "bing": {"ok": False, "n": 0}}
                _ISS_CACHE[iid] = rec
            start_iss = now
            rec["building"] = True
            rec["bstart"] = now
            rec["token"] = start_iss
            ibuilding = True
        items = rec["items"] if rec else []
        bing = rec["bing"] if rec else {"ok": False, "n": 0}
    if start_iss is not None:
        threading.Thread(target=_refresh_issuer, args=(iid, start_iss), daemon=True).start()
    return ibuilding, items, bing


def get_news(issuer=None, force=False):
    """Вернуть свежие новости, не блокируя запрос: сборка идёт в фоне, ответ помечен loading."""
    now = time.time()
    _load_index()
    iid = None
    if issuer:
        iid = str(issuer).strip()
        if iid not in _MATCH["issuers"]:
            up = iid.upper()
            if up in _MATCH["issuers"]:
                iid = up
            else:
                raise ValueError("unknown issuer")
    base = _ensure_general(now, force)
    if not iid:
        return base
    ibuilding, items, bing = _ensure_issuer(iid, now, force)
    merged = _merge(base["news"].get(iid, []), items)
    out = dict(base)
    out.update({"loading": bool(ibuilding or base["loading"]), "issuer": iid, "bing": bing,
                "news": {iid: merged}, "total": len(merged)})
    return out


def _mood_of(items):
    """Сводный новостной фон: индекс от −100 до +100, метка и счётчики по тональностям."""
    p = ng = 0.0
    c = {"pos": 0, "neg": 0, "neu": 0, "mix": 0}
    for it in items:
        try:
            s = float(it[6] or 0)
        except (TypeError, ValueError):
            s = 0.0
        if s > 0:
            p += s
        elif s < 0:
            ng += -s
        lb = it[5] if it[5] in c else "neu"
        c[lb] += 1
    den = (p + ng + 0.6 * c["neu"]) or 1.0
    idx = int(100 * (p - ng) / den + (0.5 if p >= ng else -0.5))
    lab = "pos" if idx > 3 else ("neg" if idx < -3 else "neu")
    return idx, lab, c


def get_mood(keys, force=False):
    """Новостной фон по ключам (тикер, ISIN или id эмитента): архив + свежие ленты + Bing News."""
    now = time.time()
    _load_index()
    m = _MATCH
    resolved = []
    for k in (keys or [])[:20]:
        ks = str(k or "").strip()
        if not ks:
            continue
        iid = None
        if ks in m["issuers"]:
            iid = ks
        elif ks.upper() in m["issuers"]:
            iid = ks.upper()
        elif ks in m["tick"]:
            iid = m["tick"][ks]
        elif ks.upper() in m["tick"]:
            iid = m["tick"][ks.upper()]
        else:
            iid = m["isin"].get(ks.upper())
        resolved.append((ks, iid))
    base = _ensure_general(now, False)
    out = {}
    loading = bool(base["loading"])
    cache = {}
    for ks, iid in resolved:
        if not iid:
            out[ks] = {"id": None, "cnt": 0, "lab": "none", "idx": 0, "p": 0, "n": 0, "u": 0, "x": 0,
                       "items": [], "pending": False}
            continue
        if iid not in cache:
            ibuilding, items, bing = _ensure_issuer(iid, now, False)
            seq = m["archive"].get(iid, [])
            live = base["news"].get(iid, [])
            allitems = _merge(_merge(seq, live), items)
            idx, lab, c = _mood_of(allitems)
            top = [[it[0], it[2], it[3], it[4], it[5]] for it in allitems[:3]]
            cache[iid] = {"id": iid, "idx": idx, "lab": lab, "p": c["pos"], "n": c["neg"], "u": c["neu"],
                          "x": c["mix"], "cnt": len(allitems), "items": top, "pending": bool(ibuilding)}
            if ibuilding:
                loading = True
        out[ks] = dict(cache[iid])
    return {"ok": True, "loading": loading, "moods": out}
