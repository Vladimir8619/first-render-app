(() => {
  'use strict';

  /* ---------- Справочник городов и часовых поясов ---------- */

  const CITIES = [
    // Россия
    { id: 'kaliningrad',   city: 'Калининград',              country: 'Россия',       tz: 'Europe/Kaliningrad',    lat: 54.7104, lon: 20.4522,   group: 'Россия' },
    { id: 'moscow',        city: 'Москва',                   country: 'Россия',       tz: 'Europe/Moscow',         lat: 55.7558, lon: 37.6173,   group: 'Россия' },
    { id: 'samara',        city: 'Самара',                   country: 'Россия',       tz: 'Europe/Samara',         lat: 53.1959, lon: 50.1002,   group: 'Россия' },
    { id: 'yekaterinburg', city: 'Екатеринбург',             country: 'Россия',       tz: 'Asia/Yekaterinburg',    lat: 56.8389, lon: 60.6057,   group: 'Россия' },
    { id: 'omsk',          city: 'Омск',                     country: 'Россия',       tz: 'Asia/Omsk',             lat: 54.9885, lon: 73.3242,   group: 'Россия' },
    { id: 'novosibirsk',   city: 'Новосибирск',              country: 'Россия',       tz: 'Asia/Novosibirsk',      lat: 55.0084, lon: 82.9357,   group: 'Россия' },
    { id: 'krasnoyarsk',   city: 'Красноярск',               country: 'Россия',       tz: 'Asia/Krasnoyarsk',      lat: 56.0153, lon: 92.8932,   group: 'Россия' },
    { id: 'irkutsk',       city: 'Иркутск',                  country: 'Россия',       tz: 'Asia/Irkutsk',          lat: 52.2870, lon: 104.3050,  group: 'Россия' },
    { id: 'yakutsk',       city: 'Якутск',                   country: 'Россия',       tz: 'Asia/Yakutsk',          lat: 62.0355, lon: 129.6755,  group: 'Россия' },
    { id: 'vladivostok',   city: 'Владивосток',              country: 'Россия',       tz: 'Asia/Vladivostok',      lat: 43.1155, lon: 131.8855,  group: 'Россия' },
    { id: 'magadan',       city: 'Магадан',                  country: 'Россия',       tz: 'Asia/Magadan',          lat: 59.5638, lon: 150.8035,  group: 'Россия' },
    { id: 'kamchatka',     city: 'Петропавловск-Камчатский', country: 'Россия',       tz: 'Asia/Kamchatka',        lat: 53.0370, lon: 158.6559,  group: 'Россия' },

    // Мир
    { id: 'minsk',         city: 'Минск',        country: 'Беларусь',        tz: 'Europe/Minsk',        lat: 53.9006, lon: 27.5590,    group: 'Мир' },
    { id: 'almaty',        city: 'Алматы',       country: 'Казахстан',       tz: 'Asia/Almaty',         lat: 43.2220, lon: 76.8512,    group: 'Мир' },
    { id: 'tbilisi',       city: 'Тбилиси',      country: 'Грузия',          tz: 'Asia/Tbilisi',        lat: 41.7151, lon: 44.8271,    group: 'Мир' },
    { id: 'yerevan',       city: 'Ереван',       country: 'Армения',         tz: 'Asia/Yerevan',        lat: 40.1792, lon: 44.4991,    group: 'Мир' },
    { id: 'baku',          city: 'Баку',         country: 'Азербайджан',     tz: 'Asia/Baku',           lat: 40.4093, lon: 49.8671,    group: 'Мир' },
    { id: 'tashkent',      city: 'Ташкент',      country: 'Узбекистан',      tz: 'Asia/Tashkent',       lat: 41.2995, lon: 69.2401,    group: 'Мир' },
    { id: 'london',        city: 'Лондон',       country: 'Великобритания',  tz: 'Europe/London',       lat: 51.5074, lon: -0.1278,    group: 'Мир' },
    { id: 'berlin',        city: 'Берлин',       country: 'Германия',        tz: 'Europe/Berlin',       lat: 52.5200, lon: 13.4050,    group: 'Мир' },
    { id: 'paris',         city: 'Париж',        country: 'Франция',         tz: 'Europe/Paris',        lat: 48.8566, lon: 2.3522,     group: 'Мир' },
    { id: 'rome',          city: 'Рим',          country: 'Италия',          tz: 'Europe/Rome',         lat: 41.9028, lon: 12.4964,    group: 'Мир' },
    { id: 'madrid',        city: 'Мадрид',       country: 'Испания',         tz: 'Europe/Madrid',       lat: 40.4168, lon: -3.7038,    group: 'Мир' },
    { id: 'istanbul',      city: 'Стамбул',      country: 'Турция',          tz: 'Europe/Istanbul',     lat: 41.0082, lon: 28.9784,    group: 'Мир' },
    { id: 'cairo',         city: 'Каир',         country: 'Египет',          tz: 'Africa/Cairo',        lat: 30.0444, lon: 31.2357,    group: 'Мир' },
    { id: 'lagos',         city: 'Лагос',        country: 'Нигерия',         tz: 'Africa/Lagos',        lat: 6.5244,  lon: 3.3792,     group: 'Мир' },
    { id: 'johannesburg',  city: 'Йоханнесбург', country: 'ЮАР',             tz: 'Africa/Johannesburg', lat: -26.2041, lon: 28.0473,   group: 'Мир' },
    { id: 'dubai',         city: 'Дубай',        country: 'ОАЭ',             tz: 'Asia/Dubai',          lat: 25.2048, lon: 55.2708,    group: 'Мир' },
    { id: 'delhi',         city: 'Дели',         country: 'Индия',           tz: 'Asia/Kolkata',        lat: 28.6139, lon: 77.2090,    group: 'Мир' },
    { id: 'bangkok',       city: 'Бангкок',      country: 'Таиланд',         tz: 'Asia/Bangkok',        lat: 13.7563, lon: 100.5018,   group: 'Мир' },
    { id: 'singapore',     city: 'Сингапур',     country: 'Сингапур',        tz: 'Asia/Singapore',      lat: 1.3521,  lon: 103.8198,   group: 'Мир' },
    { id: 'hongkong',      city: 'Гонконг',      country: 'Китай',           tz: 'Asia/Hong_Kong',      lat: 22.3193, lon: 114.1694,   group: 'Мир' },
    { id: 'beijing',       city: 'Пекин',        country: 'Китай',           tz: 'Asia/Shanghai',       lat: 39.9042, lon: 116.4074,   group: 'Мир' },
    { id: 'tokyo',         city: 'Токио',        country: 'Япония',          tz: 'Asia/Tokyo',          lat: 35.6762, lon: 139.6503,   group: 'Мир' },
    { id: 'seoul',         city: 'Сеул',         country: 'Южная Корея',     tz: 'Asia/Seoul',          lat: 37.5665, lon: 126.9780,   group: 'Мир' },
    { id: 'sydney',        city: 'Сидней',       country: 'Австралия',       tz: 'Australia/Sydney',    lat: -33.8688, lon: 151.2093,  group: 'Мир' },
    { id: 'newyork',       city: 'Нью-Йорк',     country: 'США',             tz: 'America/New_York',    lat: 40.7128, lon: -74.0060,   group: 'Мир' },
    { id: 'chicago',       city: 'Чикаго',       country: 'США',             tz: 'America/Chicago',     lat: 41.8781, lon: -87.6298,   group: 'Мир' },
    { id: 'denver',        city: 'Денвер',       country: 'США',             tz: 'America/Denver',      lat: 39.7392, lon: -104.9903,  group: 'Мир' },
    { id: 'losangeles',    city: 'Лос-Анджелес', country: 'США',             tz: 'America/Los_Angeles', lat: 34.0522, lon: -118.2437,  group: 'Мир' },
    { id: 'mexico',        city: 'Мехико',       country: 'Мексика',         tz: 'America/Mexico_City', lat: 19.4326, lon: -99.1332,   group: 'Мир' },
    { id: 'saopaulo',      city: 'Сан-Паулу',    country: 'Бразилия',        tz: 'America/Sao_Paulo',   lat: -23.5505, lon: -46.6333,  group: 'Мир' },
  ];

  const STORAGE_KEY = 'day-panel-city';
  const AUTO_REFRESH_MS = 120000;
  const OZ_GRAMS = 31.1034768;

  const $ = (id) => document.getElementById(id);

  const nf0 = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 0 });
  const nf1 = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const nf2 = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const nf4 = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 4 });

  const state = {
    city: null,
    weather: null,
    weatherSeq: 0,
    rates: null,
    crypto: null,
    metals: null,
  };

  /* ---------- Форматирование ---------- */

  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function fmtTemp(v) {
    if (v == null) return '—';
    const r = Math.round(v);
    return (r > 0 ? '+' : '') + r;
  }

  function fmt1(v) {
    return v == null ? '—' : nf1.format(v);
  }

  function fmtMoney(v, digits) {
    const f = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: digits, maximumFractionDigits: digits });
    return f.format(v);
  }

  function fmtUsd(v) {
    if (v == null) return '—';
    if (v >= 1000) return '$' + nf0.format(v);
    if (v >= 1) return '$' + nf2.format(v);
    return '$' + nf4.format(v);
  }

  function fmtRub(v) {
    if (v == null) return '—';
    const digits = v >= 100 ? 0 : 2;
    return fmtMoney(v, digits) + ' ₽';
  }

  function fmtPct(v) {
    return nf2.format(v) + '%';
  }

  function chgClass(v) {
    if (v == null) return 'flat';
    return v > 0.0001 ? 'up' : v < -0.0001 ? 'down' : 'flat';
  }

  function chgText(v) {
    if (v == null) return '';
    return (v > 0 ? '+' : v < 0 ? '−' : '') + fmtPct(Math.abs(v));
  }

  function formatRateDate(s) {
    if (!s) return '';
    const m = String(s).match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m) return `${m[3]}.${m[2]}.${m[1]}`;
    const d = new Date(s);
    return isNaN(d) ? String(s) : d.toLocaleDateString('ru-RU');
  }

  function hhmm(value) {
    if (!value) return '—';
    const m = String(value).match(/(\d{2}):(\d{2})/);
    return m ? m[0] : '—';
  }

  function weatherTimeLabel(t) {
    if (!t) return '—';
    if (/Z$|[+-]\d{2}:\d{2}$/.test(String(t))) {
      const d = new Date(t);
      if (!isNaN(d)) {
        try {
          return new Intl.DateTimeFormat('ru-RU', {
            timeZone: state.city.tz, hour: '2-digit', minute: '2-digit', hour12: false,
          }).format(d);
        } catch (e) { /* ignore */ }
      }
    }
    return hhmm(t);
  }

  function isNightNow(w) {
    const rise = String(w.sunrise || '').match(/(\d{2}):(\d{2})/);
    const set = String(w.sunset || '').match(/(\d{2}):(\d{2})/);
    if (!rise || !set) return false;
    try {
      const parts = {};
      for (const p of new Intl.DateTimeFormat('en-GB', {
        timeZone: state.city.tz, hour: '2-digit', minute: '2-digit', hour12: false,
      }).formatToParts(new Date())) parts[p.type] = p.value;
      const mins = (+parts.hour) * 60 + (+parts.minute);
      const r = (+rise[1]) * 60 + (+rise[2]);
      const s = (+set[1]) * 60 + (+set[2]);
      return mins < r || mins >= s;
    } catch (e) {
      return false;
    }
  }

  function timeNow() {
    return new Date().toLocaleTimeString('ru-RU');
  }

  /* ---------- Часовые пояса ---------- */

  function getOffsetMinutes(tz, date) {
    date = date || new Date();
    try {
      const parts = new Intl.DateTimeFormat('en-US', { timeZone: tz, timeZoneName: 'shortOffset' }).formatToParts(date);
      const name = (parts.find((p) => p.type === 'timeZoneName') || {}).value || '';
      const m = name.match(/GMT([+\-−]?)(\d{1,2})(?::(\d{2}))?/);
      if (m) {
        const sign = (m[1] === '-' || m[1] === '−') ? -1 : 1;
        return sign * (parseInt(m[2], 10) * 60 + parseInt(m[3] || '0', 10));
      }
      if (name === 'GMT' || name === 'UTC') return 0;
    } catch (e) { /* старый браузер — считаем вручную */ }

    const dtf = new Intl.DateTimeFormat('en-US', {
      timeZone: tz, hour12: false,
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
    });
    const p = {};
    for (const part of dtf.formatToParts(date)) p[part.type] = part.value;
    const asUTC = Date.UTC(+p.year, +p.month - 1, +p.day, (+p.hour) % 24, +p.minute, +p.second);
    return Math.round((asUTC - date.getTime()) / 60000);
  }

  function formatOffset(mins) {
    const sign = mins < 0 ? '-' : '+';
    const a = Math.abs(mins);
    const h = String(Math.floor(a / 60)).padStart(2, '0');
    const m = String(a % 60).padStart(2, '0');
    return `UTC${sign}${h}:${m}`;
  }

  function offsetLabel(tz) {
    return formatOffset(getOffsetMinutes(tz));
  }

  /* ---------- Выбор города ---------- */

  function loadSavedCityId() {
    try { return localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }

  function saveCityId(id) {
    try { localStorage.setItem(STORAGE_KEY, id); } catch (e) { /* приватный режим */ }
  }

  function initialCity() {
    const saved = loadSavedCityId();
    if (saved) {
      const c = CITIES.find((x) => x.id === saved);
      if (c) return c;
    }
    let tz = '';
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { /* ignore */ }
    return CITIES.find((x) => x.tz === tz) || CITIES.find((x) => x.id === 'moscow') || CITIES[0];
  }

  function buildSelect() {
    const sel = $('tz-select');
    const groups = [];
    for (const c of CITIES) if (!groups.includes(c.group)) groups.push(c.group);
    for (const g of groups) {
      const og = document.createElement('optgroup');
      og.label = g;
      for (const c of CITIES.filter((x) => x.group === g)) {
        const opt = document.createElement('option');
        opt.value = c.id;
        opt.textContent = `${c.city} — ${offsetLabel(c.tz)}`;
        og.appendChild(opt);
      }
      sel.appendChild(og);
    }
  }

  /* ---------- Часы ---------- */

  function tickClock() {
    const city = state.city;
    if (!city) return;
    const now = new Date();
    $('hero-city').textContent = city.city;
    $('hero-country').textContent = city.country;
    $('hero-tz').textContent = city.tz;
    $('clock-time').textContent = new Intl.DateTimeFormat('ru-RU', {
      timeZone: city.tz, hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
    }).format(now);
    $('clock-date').textContent = new Intl.DateTimeFormat('ru-RU', {
      timeZone: city.tz, weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
    }).format(now);
    $('hero-offset').textContent = formatOffset(getOffsetMinutes(city.tz, now));
  }

  /* ---------- Погода: коды и иконки ---------- */

  const WMO = {
    0: ['Ясно', 'clear'],
    1: ['Преимущественно ясно', 'clear'],
    2: ['Переменная облачность', 'partly'],
    3: ['Пасмурно', 'cloud'],
    45: ['Туман', 'fog'],
    48: ['Туман с изморозью', 'fog'],
    51: ['Слабая морось', 'rain'],
    53: ['Морось', 'rain'],
    55: ['Сильная морось', 'rain'],
    56: ['Ледяная морось', 'rain'],
    57: ['Сильная ледяная морось', 'rain'],
    61: ['Небольшой дождь', 'rain'],
    63: ['Дождь', 'rain'],
    65: ['Сильный дождь', 'rain'],
    66: ['Ледяной дождь', 'rain'],
    67: ['Сильный ледяной дождь', 'rain'],
    71: ['Небольшой снег', 'snow'],
    73: ['Снег', 'snow'],
    75: ['Сильный снег', 'snow'],
    77: ['Снежные зёрна', 'snow'],
    80: ['Небольшой ливень', 'rain'],
    81: ['Ливень', 'rain'],
    82: ['Сильный ливень', 'rain'],
    85: ['Небольшой снегопад', 'snow'],
    86: ['Сильный снегопад', 'snow'],
    95: ['Гроза', 'storm'],
    96: ['Гроза с градом', 'storm'],
    99: ['Сильная гроза с градом', 'storm'],
  };

  function weatherIcon(kind, isDay) {
    const cloud = '<g fill="currentColor"><circle cx="7.8" cy="14.8" r="3"/><circle cx="11.4" cy="11.6" r="4.2"/><circle cx="15.8" cy="13.4" r="3.6"/><circle cx="18" cy="15.6" r="2.6"/><rect x="7.8" y="14.8" width="10.2" height="3.2" rx="1.6"/></g>';
    const drop = '<g stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><line x1="9.2" y1="19.6" x2="8.4" y2="21.9"/><line x1="12.8" y1="19.6" x2="12" y2="21.9"/><line x1="16.4" y1="19.6" x2="15.6" y2="21.9"/></g>';
    const snow = '<g fill="currentColor"><circle cx="9.4" cy="20.9" r="1.05"/><circle cx="12.4" cy="21.9" r="1.05"/><circle cx="15.6" cy="20.7" r="1.05"/></g>';
    const bolt = '<path d="M12.8 18.4l-2.4 3.1h1.8l-.8 2.3 3-3.3h-1.8z" fill="currentColor"/>';
    const sun = '<circle cx="12" cy="12" r="4" fill="currentColor"/><g stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><line x1="12" y1="2.6" x2="12" y2="4.9"/><line x1="12" y1="19.1" x2="12" y2="21.4"/><line x1="2.6" y1="12" x2="4.9" y2="12"/><line x1="19.1" y1="12" x2="21.4" y2="12"/><line x1="5.3" y1="5.3" x2="7" y2="7"/><line x1="17" y1="17" x2="18.7" y2="18.7"/><line x1="18.7" y1="5.3" x2="17" y2="7"/><line x1="7" y1="17" x2="5.3" y2="18.7"/></g>';
    const moon = '<path d="M20.4 14.3A8.6 8.6 0 0 1 9.7 3.6a8.6 8.6 0 1 0 10.7 10.7z" fill="currentColor"/>';
    const sunSmall = '<circle cx="7.6" cy="7.4" r="2.6" fill="currentColor"/><g stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><line x1="7.6" y1="1.8" x2="7.6" y2="3.1"/><line x1="2" y1="7.4" x2="3.3" y2="7.4"/><line x1="3.6" y1="3.4" x2="4.6" y2="4.4"/><line x1="11.6" y1="3.4" x2="10.6" y2="4.4"/></g>';

    let inner;
    switch (kind) {
      case 'clear':  inner = isDay ? sun : moon; break;
      case 'partly': inner = sunSmall + cloud; break;
      case 'fog':    inner = cloud + '<g stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><line x1="7" y1="20.4" x2="17" y2="20.4"/><line x1="9" y1="22.2" x2="15" y2="22.2"/></g>'; break;
      case 'rain':   inner = cloud + drop; break;
      case 'snow':   inner = cloud + snow; break;
      case 'storm':  inner = cloud + bolt; break;
      default:       inner = cloud;
    }
    return `<svg viewBox="0 0 24 24" class="wsvg" aria-hidden="true">${inner}</svg>`;
  }

  /* ---------- Загрузка данных ---------- */

  async function fetchJSON(url) {
    const res = await fetch(url, { headers: { Accept: 'application/json' }, cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json();
  }

  async function loadWeather(force) {
    const city = state.city;
    const seq = ++state.weatherSeq;
    $('w-desc').textContent = 'Загрузка погоды…';
    try {
      const data = await fetchJSON(`/api/weather?lat=${city.lat}&lon=${city.lon}${force ? '&force=1' : ''}`);
      if (seq !== state.weatherSeq) return;
      state.weather = data;
      renderWeather();
    } catch (err) {
      if (seq !== state.weatherSeq) return;
      renderWeatherError();
    }
  }

  function renderWeather() {
    const w = state.weather;
    if (!w) return;
    const fallback = WMO[w.code] || ['Погода', 'cloud'];
    const desc = w.desc || fallback[0];
    const kind = w.kind || fallback[1];
    const night = w.is_day === 0 || (w.is_day == null && isNightNow(w));
    $('w-temp').textContent = fmtTemp(w.temp);
    $('w-desc').textContent = desc + (night ? ' · ночь' : '');
    $('w-icon').innerHTML = weatherIcon(kind, !night);
    $('w-feels').textContent = w.feels == null ? '—' : fmtTemp(w.feels) + ' °C';
    $('w-humidity').textContent = w.humidity == null ? '—' : Math.round(w.humidity) + '%';
    $('w-wind').textContent = fmt1(w.wind) + ' км/ч';
    $('w-precip').textContent = w.precip == null ? '—' : fmt1(w.precip) + ' мм';
    $('w-sunrise').textContent = hhmm(w.sunrise);
    $('w-sunset').textContent = hhmm(w.sunset);
    $('w-updated').textContent = weatherTimeLabel(w.time);
  }

  function renderWeatherError() {
    $('w-temp').textContent = '—';
    $('w-desc').textContent = 'Погода временно недоступна — попробуйте обновить';
    $('w-icon').innerHTML = '';
    for (const id of ['w-feels', 'w-humidity', 'w-wind', 'w-precip', 'w-sunrise', 'w-sunset', 'w-updated']) $(id).textContent = '—';
  }

  async function loadRates(force) {
    try {
      const data = await fetchJSON('/api/rates' + (force ? '?force=1' : ''));
      state.rates = data;
      renderRates();
      $('rates-updated').textContent = timeNow();
    } catch (err) {
      if (!state.rates) showError('rates-list', 'Не удалось получить курсы валют. Нажмите «Обновить».');
    }
  }

  function showError(listId, text) {
    $(listId).innerHTML = `<li class="row-msg">${esc(text)}</li>`;
  }

  function renderRates() {
    const data = state.rates;
    if (!data || !data.items) return;
    const dateTxt = formatRateDate(data.date);
    $('rates-note').textContent = dateTxt ? `Официальные курсы ЦБ РФ на ${dateTxt}` : 'Официальные курсы ЦБ РФ';

    const parts = [];
    for (const it of data.items) {
      const pct = it.prev && it.prev > 0 ? ((it.value - it.prev) / it.prev) * 100 : null;
      const chg = pct == null ? '' : `<span class="chg ${chgClass(pct)}">${chgText(pct)}</span>`;
      const nominal = it.nominal > 1 ? `<small>за ${it.nominal} ${esc(it.code)}</small>` : '';
      parts.push(
        `<li class="row">` +
          `<span class="row-badge">${esc(it.code)}</span>` +
          `<span class="row-name">${esc(it.name)}${nominal}</span>` +
          `<span class="row-right"><span class="row-val">${fmtMoney(it.value, 2)} ₽</span>${chg}</span>` +
        `</li>`
      );
    }
    $('rates-list').innerHTML = parts.join('');
  }

  async function loadCrypto(force) {
    try {
      const data = await fetchJSON('/api/crypto' + (force ? '?force=1' : ''));
      state.crypto = data;
      renderCrypto();
      $('crypto-updated').textContent = timeNow();
    } catch (err) {
      if (!state.crypto) showError('crypto-list', 'Не удалось получить курсы криптовалют. Нажмите «Обновить».');
    }
  }

  function renderCrypto() {
    const data = state.crypto;
    if (!data || !data.items) return;
    const parts = [];
    for (const it of data.items) {
      let rub = it.rub;
      if (rub == null && it.usd != null) rub = it.usd * usdRub();
      const chg = typeof it.change24h === 'number'
        ? `<span class="chg ${chgClass(it.change24h)}">${chgText(it.change24h)}</span>`
        : '';
      parts.push(
        `<li class="row">` +
          `<span class="row-badge">${esc(it.symbol)}</span>` +
          `<span class="row-name">${esc(it.name)}</span>` +
          `<span class="row-right">` +
            `<span class="row-val">${rub != null ? fmtRub(rub) : '—'}</span>` +
            `<span class="row-sub">${fmtUsd(it.usd)} ${chg}</span>` +
          `</span>` +
        `</li>`
      );
    }
    $('crypto-list').innerHTML = parts.join('');
  }

  async function loadMetals(force) {
    try {
      const data = await fetchJSON('/api/metals' + (force ? '?force=1' : ''));
      state.metals = data;
      renderMetals();
      $('metals-updated').textContent = timeNow();
    } catch (err) {
      if (!state.metals) showError('metals-list', 'Не удалось получить котировки металлов. Нажмите «Обновить».');
    }
  }

  function usdRub() {
    if (state.metals && state.metals.usd_rub) return state.metals.usd_rub;
    if (state.rates && state.rates.items) {
      const u = state.rates.items.find((x) => x.code === 'USD');
      if (u) return u.value / u.nominal;
    }
    return null;
  }

  function renderMetals() {
    const data = state.metals;
    if (!data || !data.items) return;
    const rate = usdRub();
    const parts = [];
    for (const it of data.items) {
      const rubPerGram = rate ? (it.usd_per_oz * rate) / OZ_GRAMS : null;
      parts.push(
        `<li class="row">` +
          `<span class="row-badge">${esc(it.symbol)}</span>` +
          `<span class="row-name">${esc(it.name)}</span>` +
          `<span class="row-right">` +
            `<span class="row-val">${rubPerGram != null ? fmtRub(rubPerGram) + '/г' : '—'}</span>` +
            `<span class="row-sub">$${fmtMoney(it.usd_per_oz, 2)} / унц.</span>` +
          `</span>` +
        `</li>`
      );
    }
    $('metals-list').innerHTML = parts.join('');
  }

  /* ---------- Обновление ---------- */

  async function refreshAll(force) {
    const btn = $('refresh-btn');
    btn.classList.add('is-loading');
    btn.disabled = true;
    try {
      await Promise.allSettled([
        loadWeather(force),
        loadRates(force),
        loadCrypto(force),
        loadMetals(force),
      ]);
    } finally {
      btn.classList.remove('is-loading');
      btn.disabled = false;
    }
  }

  function onCityChange() {
    const c = CITIES.find((x) => x.id === $('tz-select').value);
    if (!c) return;
    state.city = c;
    saveCityId(c.id);
    tickClock();
    loadWeather(true);          // погода для выбранного города
    loadRates(false);           // остальные данные тоже обновляются
    loadCrypto(false);
    loadMetals(false);
  }

  /* ---------- Старт ---------- */

  function init() {
    state.city = initialCity();
    buildSelect();
    $('tz-select').value = state.city.id;
    $('tz-select').addEventListener('change', onCityChange);
    $('refresh-btn').addEventListener('click', () => refreshAll(true));

    tickClock();
    setInterval(tickClock, 1000);

    refreshAll(false).then(() => {
      // после загрузки курсов пересчитаем металлы и крипту, если они пришли раньше
      if (state.metals) renderMetals();
      if (state.crypto) renderCrypto();
    });

    setInterval(() => refreshAll(false), AUTO_REFRESH_MS);

    let lastVisible = Date.now();
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden && Date.now() - lastVisible > 60000) refreshAll(false);
      if (!document.hidden) lastVisible = Date.now();
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
