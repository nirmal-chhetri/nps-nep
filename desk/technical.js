'use strict';

// Historical observations only. No order, account, quote or ranking inputs.
const Technical = (() => {
  const finite = Number.isFinite;
  const positive = v => finite(v) && v > 0;
  const valid = b => b && Number.isInteger(b.day) && b.day >= 0 &&
    [b.o, b.h, b.l, b.c].every(positive) && b.h >= Math.max(b.o, b.c) &&
    b.l <= Math.min(b.o, b.c) && finite(b.v) && b.v >= 0;
  const blank = (day, n, broken, quality) => ({
    day, n, broken, quality,
    adx: null, plusDI: null, minusDI: null, k: null, d: null, obv: null,
    vwap20: null, rs20: null, vol20: null, drawdown20: null,
    beta20: null, corr20: null, gap: null, volumeRatio: null,
    high20: null, low20: null, cmf20: null, signedVolume20: null,
    volumeTrend: null, rangeRatio: null, pivots: []
  });

  // Seed smoothed movement and true range from 14 complete changes.
  function directional(z, b, prev, state) {
    const up = b.h - prev.h, down = prev.l - b.l;
    // Equal outside expansions have zero directional movement. Differencing
    // decimal prices in binary can turn that tie into a spurious direction.
    const tol = 8 * Number.EPSILON * Math.max(b.h, prev.h);
    const tr = Math.max(b.h, prev.c) - Math.min(b.l, prev.c);
    const decay = z.n <= 15 ? 1 : 13 / 14;
    state.tr = decay * state.tr + tr;
    state.pos = decay * state.pos + (up > 0 && up - down > tol ? up : 0);
    state.neg = decay * state.neg + (down > 0 && down - up > tol ? down : 0);
    if (z.n < 15) return;
    z.plusDI = state.tr ? 100 * state.pos / state.tr : 0;
    z.minusDI = state.tr ? 100 * state.neg / state.tr : 0;
    const total = state.pos + state.neg;
    const dx = total ? 100 * Math.abs(state.pos - state.neg) / total : 0;
    state.adx = z.n <= 28 ? state.adx + dx / 14 : (13 * state.adx + dx) / 14;
    if (z.n >= 28) z.adx = Math.min(100, state.adx);
  }

  // One-sided windows. Exclude the current bar from prior volume and range.
  function windows(z, rows, series, i) {
    const b = rows[i];
    if (z.n >= 14) {
      let top = b.h, bottom = b.l;
      for (let j = i - 13; j < i; ++j) {
        top = Math.max(top, rows[j].h);
        bottom = Math.min(bottom, rows[j].l);
      }
      if (top > bottom) z.k = 100 * (b.c - bottom) / (top - bottom);
      if (z.n >= 16 && finite(z.k) && finite(series[i-1].k) && finite(series[i-2].k))
        z.d = (z.k + series[i-1].k + series[i-2].k) / 3;
    }
    if (z.n < 20) return;
    let peak = b.c, pv = 0, volume = 0, flow = 0, recentVolume = 0;
    for (let j = i - 19; j <= i; ++j) {
      const r = rows[j];
      peak = Math.max(peak, r.c);
      volume += r.v;
      if (j > i - 5) recentVolume += r.v;
      if (r.h > r.l) flow += r.v * (2 * r.c - r.h - r.l) / (r.h - r.l);
      pv += ((r.h + r.l + r.c) / 3) * r.v;
    }
    if (volume > 0) {
      z.vwap20 = pv / volume;
      z.cmf20 = flow / volume;
    }
    if (volume > recentVolume) z.volumeTrend = 3 * recentVolume / (volume - recentVolume);
    z.drawdown20 = 100 * (b.c / peak - 1);
    if (z.n < 21) return;
    let priorVolume = 0, high = -Infinity, low = Infinity, range = 0, recentRange = 0;
    for (let j = i - 20; j < i; ++j) {
      priorVolume += rows[j].v;
      high = Math.max(high, rows[j].h);
      low = Math.min(low, rows[j].l);
      const next = rows[j+1];
      const tr = Math.max(next.h, rows[j].c) - Math.min(next.l, rows[j].c);
      range += tr;
      if (j >= i - 5) recentRange += tr;
    }
    z.high20 = high;
    z.low20 = low;
    if (priorVolume > 0) z.volumeRatio = b.v / (priorVolume / 20);
    if (volume > 0) z.signedVolume20 = (z.obv - series[i-20].obv) / volume;
    if (range > 0) z.rangeRatio = 4 * recentRange / range;
  }

  function risk(z, rows, index, i) {
    // 20 simple daily returns take 21 closes. Center cross products online.
    let mx = 0, my = 0, xx = 0, yy = 0, xy = 0, paired = true;
    for (let j = i - 19, k = 1; j <= i; ++j, ++k) {
      const cur = rows[j], prev = rows[j-1];
      const x = 100 * (cur.c / prev.c - 1), dx = x - mx;
      mx += dx / k;
      xx += dx * (x - mx);
      const a = index[prev.day], b = index[cur.day];
      if (!positive(a) || !positive(b)) paired = false;
      if (!paired) continue;
      const y = 100 * (b / a - 1), dy = y - my;
      my += dy / k;
      yy += dy * (y - my);
      xy += dx * (y - my);
    }
    // Squared percentage points, below roundoff for constant compounded paths.
    z.vol20 = xx > 1e-20 ? Math.sqrt(xx / 19) : 0;
    if (!paired) return;
    const now = rows[i], then = rows[i-20];
    z.rs20 = 100 * ((now.c / then.c) / (index[now.day] / index[then.day]) - 1);
    if (yy <= 1e-20) return;
    z.beta20 = z.vol20 === 0 ? 0 : xy / yy;
    if (z.vol20 > 0) z.corr20 = Math.max(-1, Math.min(1, xy / Math.sqrt(xx * yy)));
  }

  // A local extremum is known only at the second subsequent close. Never
  // write it back into an earlier point. Highs and lows use distinct series.
  function extrema(z, rows, i, state) {
    const mid = rows[i-2];
    for (const field of ['h', 'l']) {
      const sign = field === 'h' ? 1 : -1;
      let strict = true;
      for (let j = i-4; j <= i; j++) {
        if (j !== i-2 && sign * (mid[field] - rows[j][field]) <= 0) strict = false;
      }
      if (!strict) continue;
      const old = state[field];
      const rsi = z.n >= 17 && finite(mid.rsi) ? mid.rsi : null;
      z.pivots.push({
        kind: field === 'h' ? 'high' : 'low',
        day: mid.day, confirmed: z.day, value: mid[field], rsi,
        priorDay: old ? old.day : null,
        priceChangePct: old ? 100 * (mid[field] / old.value - 1) : null,
        rsiChange: old && finite(rsi) && finite(old.rsi) ? rsi - old.rsi : null
      });
      state[field] = { day: mid.day, value: mid[field], rsi };
    }
  }

  function analyze(x, tape) {
    const rows = x?.bars ?? [], index = tape?.index ?? [], series = [];
    let state = null;
    for (let i = 0; i < rows.length; ++i) {
      const b = rows[i], prev = rows[i-1];
      if (!valid(b)) {
        state = null;
        series.push(blank(b?.day ?? null, 0, true, 'Invalid daily data'));
        continue;
      }
      const skipped = i > 0 && prev?.day + 1 !== b.day;
      const broken = !!b.broken || skipped || (!state && i > 0);
      if (broken || !state) state = { n: 0, tr: 0, pos: 0, neg: 0, adx: 0, obv: 0 };
      const n = ++state.n;
      const status = [];
      if (skipped) status.push('Nonconsecutive sessions');
      else if (broken) status.push('History restarted');
      if (b.v === 0) status.push('Zero volume');
      if (!positive(index[b.day])) status.push('Missing index close');
      const z = blank(b.day, n, broken, '');
      if (n > 1) {
        z.gap = 100 * (b.o / prev.c - 1);
        state.obv += Math.sign(b.c - prev.c) * b.v;
        directional(z, b, prev, state);
      }
      z.obv = state.obv;
      windows(z, rows, series, i);
      if (n >= 21) {
        risk(z, rows, index, i);
        if (z.rs20 === null && positive(index[b.day])) status.push('Incomplete index history');
      }
      if (n >= 5) extrema(z, rows, i, state);
      z.quality = status.join(' · ') || 'Continuous';
      series.push(z);
    }
    return { series, summary: series.at(-1) ?? null };
  }
  return { analyze };
})();
if (typeof module !== 'undefined') module.exports = Technical;
