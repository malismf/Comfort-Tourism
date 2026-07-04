(function () {
  const RU_MONTHS = ['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'];

  function fmtShort(iso) {
    if (!iso) return '';
    const p = iso.split('-');
    if (p.length < 3) return iso;
    return `${parseInt(p[2], 10)} ${RU_MONTHS[parseInt(p[1], 10) - 1]}`;
  }

  function fmt(x) {
    return (x === null || x === undefined) ? '—' : (+x).toFixed(1);
  }

  const NEUTRAL = '#cbd5e1';

  // Категории теплового комфорта UTCI 
  function utciColor(u) {
    if (u === null || u === undefined) return NEUTRAL;
    if (u > 32)  return '#8B0000';
    if (u > 26)  return '#CD5C5C';
    if (u > 20)  return '#FF6347';
    if (u > 9)   return '#90EE90';
    if (u > 0)   return '#87CEEB';
    if (u > -13) return '#6495ED';
    if (u > -27) return '#4169E1';
    return '#00008B';
  }

  // Значения UTCI в момент суточного пика: [ключ, подпись]
  const UTCI_FIELDS = [
    ['ta',  'Ta, °C'],
    ['mrt', 'MRT, °C'],
    ['rh',  'RH, %'],
    ['v',   'V, м/с'],
  ];

  function buildCells(parts, utciVal) {
    return UTCI_FIELDS.map(([key, label]) => {
      const value = parts ? parts[key] : null;
      return `
        <div class="value-cell">
          <span class="vc-label">${label}</span>
          <span class="vc-value">${fmt(value)}</span>
        </div>`;
    }).join('') + `
      <div class="value-cell value-index">
        <span class="vc-label">UTCI, °C</span>
        <span class="vc-value">${fmt(utciVal)}</span>
        <span class="vc-dot" style="background:${utciColor(utciVal)}"></span>
      </div>`;
  }

  function render(el, moName, entry) {
    el.innerHTML = `
      <div class="values-head">
        <span class="values-label">UTCI</span>
        <span class="values-mo">${moName}</span>
        <span class="values-day">+${entry.forecast_day} · ${fmtShort(entry.date_local)}</span>
      </div>
      <div class="values-grid">
        ${buildCells(entry.utci_parts, entry.utci)}
      </div>`;
  }

  async function selectMoValuesUtci(moName, containerId, day) {
    containerId = containerId || 'values-utci';
    const el = document.getElementById(containerId);
    if (!el) return;

    el.innerHTML = '<div class="values-loading"><span class="values-spin"></span>Загрузка…</div>';

    let res;
    try {
      res = await fetch(`/api/gfs/utci/series?mo=${encodeURIComponent(moName)}`).then(r => r.json());
    } catch (e) {
      el.innerHTML = `<div class="values-error">Сетевая ошибка: ${e.message}</div>`;
      return;
    }
    if (res.error) {
      el.innerHTML = `<div class="values-error">${res.error}</div>`;
      return;
    }
    if (!res.series || !res.series.length) {
      el.innerHTML = `<div class="values-empty">Нет данных для «${moName}»</div>`;
      return;
    }

    const entry = res.series.find(s => s.forecast_day === day) ?? res.series[0];
    render(el, res.name || moName, entry);
  }

  window.selectMoValuesUtci = selectMoValuesUtci;
})();