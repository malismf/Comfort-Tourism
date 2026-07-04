import { MapModule } from './map_gfs.js';

let geojsonUtci    = null;
let availDaysUtci  = [];
let currentDayUtci = null;

const RU_MONTHS_UTCI = ['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'];

// Градиентная шкала UTCI (°C) для карты
const UTCI_COLORSCALE = [
  [0.0000, '#00008B'],   // ≤ −40  экстремальный холод
  [0.1625, '#4169E1'],   //   −27  сильный холод
  [0.3375, '#6495ED'],   //   −13  умеренный холод
  [0.5000, '#87CEEB'],   //     0  лёгкий холод
  [0.6125, '#90EE90'],   //     9  комфортно
  [0.7500, '#FF6347'],   //    20  умеренная жара
  [0.8250, '#CD5C5C'],   //    26  сильная жара
  [0.9000, '#8B0000'],   //    32  экстремальная жара
  [1.0000, '#8B0000'],   // ≥  40
];

(async () => {
  if (typeof Plotly === 'undefined') {
    return showErrorUtci('Не удалось загрузить библиотеку Plotly');
  }
  try {
    const [gj, days] = await Promise.all([
      fetch('/api/geojson').then(r => r.json()),
      fetch('/api/gfs/days').then(r => r.json()),
    ]);
    if (gj.error)   return showErrorUtci('Ошибка GeoJSON: ' + gj.error);
    if (days.error) return showErrorUtci('Ошибка дней: ' + days.error);

    geojsonUtci   = gj;
    availDaysUtci = Array.isArray(days) ? days : [];
    renderDaysUtci();

    if (availDaysUtci.length) selectDayUtci(availDaysUtci[0].day);
    else showErrorUtci('В базе нет данных прогноза');
  } catch (e) {
    showErrorUtci('Сетевая ошибка: ' + e.message);
  }
})();

function renderDaysUtci() {
  const track = document.getElementById('track-utci');
  track.innerHTML = '';
  availDaysUtci.forEach(d => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'day';
    btn.dataset.day = d.day;
    btn.innerHTML = `<span class="dn">+${d.day}</span><span class="dd">${d.date ? fmtShortUtci(d.date) : ''}</span>`;
    btn.addEventListener('click', () => selectDayUtci(d.day));
    track.appendChild(btn);
  });
}

function selectDayUtci(day) {
  currentDayUtci = day;
  document.querySelectorAll('#track-utci .day').forEach(b =>
    b.classList.toggle('active', +b.dataset.day === day)
  );
  loadMapUtci(day);
}

async function loadMapUtci(forecastDay) {
  let res;
  try {
    res = await fetch(`/api/gfs/utci?forecast_day=${forecastDay}`).then(r => r.json());
  } catch (e) {
    return showErrorUtci('Сетевая ошибка: ' + e.message);
  }
  if (res.error) return showErrorUtci(res.error);

  updateRunMetaUtci(res);

  if (!res.data || !res.data.length) {
    return showErrorUtci(`Нет данных для дня +${forecastDay}`);
  }
  drawMapUtci(res.data, forecastDay);
}

function drawMapUtci(data, forecastDay) {
  try {
    MapModule.drawChoropleth({
      containerId: 'map-utci',
      geojson: geojsonUtci,
      data: data,
      day: forecastDay,
      valueKey: 'utci',
      labelFn: utciLabel,
      colorscale: UTCI_COLORSCALE,
      zmin: -40,
      zmax: 40,
      colorbarTitle: 'UTCI, °C'
    });
  } catch (e) {
    showErrorUtci(e.message);
  }
}

function updateRunMetaUtci(res) {
  const forecastDate = res.data?.[0]?.date_local;
  const cycle = String(res.cycle ?? 0).padStart(2, '0');
  document.getElementById('run-meta-utci').innerHTML =
    `Прогон <span class="v">№${res.run_id ?? '—'}</span>` +
    `<span class="dot">·</span>запуск <span class="v">${res.run_date ? fmtFullUtci(res.run_date) : '—'}, ${cycle} UTC</span>` +
    `<span class="dot">·</span>прогноз на <span class="v">${forecastDate ? fmtFullUtci(forecastDate) : '—'}</span> (+${res.forecast_day} дн.)`;
}

function showErrorUtci(msg) {
  document.getElementById('map-utci').innerHTML =
    `<div class="placeholder error">${msg}</div>`;
}

function fmtShortUtci(iso) {
  const p = iso.split('-');
  if (p.length < 3) return iso;
  return `${parseInt(p[2], 10)} ${RU_MONTHS_UTCI[parseInt(p[1], 10) - 1]}`;
}

function fmtFullUtci(iso) {
  const p = iso.split('-');
  if (p.length < 3) return iso;
  return `${parseInt(p[2], 10)} ${RU_MONTHS_UTCI[parseInt(p[1], 10) - 1]} ${p[0]}`;
}

function utciLabel(utci) {
  if (utci == null) return 'нет данных';
  if (utci > 32)  return 'экстремальная жара';
  if (utci > 26)  return 'сильная жара';
  if (utci > 20)  return 'умеренная жара';
  if (utci > 9)   return 'комфортно';
  if (utci > 0)   return 'лёгкий холод';
  if (utci > -13) return 'умеренный холод';
  if (utci > -27) return 'сильный холод';
  return 'экстремальный холод';
}ы