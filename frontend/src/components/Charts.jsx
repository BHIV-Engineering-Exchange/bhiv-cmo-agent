import React from 'react';
import { EmptyState } from './UiPrimitives';

export function Sparkline({ color = '#5794f2', points = [18, 22, 20, 26, 24, 30, 34] }) {
  const max = Math.max(...points, 1);
  const min = Math.min(...points, 0);
  const span = max - min || 1;
  const coords = points
    .map((p, i) => {
      const x = Math.round((i / (points.length - 1)) * 100);
      const y = Math.round(20 - ((p - min) / span) * 16);
      return `${x},${y}`;
    })
    .join(' ');
  return (
    <svg width="100%" height="22" viewBox="0 0 100 22" preserveAspectRatio="none" aria-hidden="true">
      <polyline
        fill="none"
        stroke={color}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={coords}
      />
    </svg>
  );
}

export function PortfolioDonut({ distribution }) {
  if (!distribution || !distribution.length) {
    return <EmptyState>No portfolio distribution data available.</EmptyState>;
  }
  const colors = ['#5794f2', '#22d3ee', '#b877d9', '#73bf69', '#ff9830', '#687280'];
  const r = 36;
  const circ = 2 * Math.PI * r;
  let cumulative = 0;

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
      <svg width="100" height="100" viewBox="0 0 100 100" style={{ transform: 'rotate(-90deg)', flexShrink: 0 }}>
        <circle cx="50" cy="50" r={r} fill="transparent" stroke="#1f2937" strokeWidth="12" />
        {distribution.map((item, idx) => {
          const pct = Number(item.percentage || 0);
          const dash = (pct / 100) * circ;
          const offset = -(cumulative / 100) * circ;
          cumulative += pct;
          return (
            <circle
              key={item.category}
              cx="50"
              cy="50"
              r={r}
              fill="transparent"
              stroke={colors[idx % colors.length]}
              strokeWidth="12"
              strokeDasharray={`${dash} ${circ}`}
              strokeDashoffset={offset}
            />
          );
        })}
      </svg>
      <div style={{ flex: 1, minWidth: '170px' }}>
        {distribution.map((item, idx) => (
          <div
            key={item.category}
            style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11.5px', marginBottom: '3px' }}
          >
            <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <span style={{ width: '9px', height: '9px', borderRadius: '2px', background: colors[idx % colors.length], display: 'inline-block' }} />
              {item.category}
            </span>
            <span className="mono">{item.percentage}% ({item.count})</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ForecastChart({ series }) {
  if (!series || !series.length) {
    return <EmptyState>No forecast series returned by backend.</EmptyState>;
  }
  const maxVal = Math.max(
    ...series.map((s) => Math.max(Number(s.revenue_target_cr || 0), Number(s.pipeline_weighted_cr || 0))),
    1
  );
  const w = 560;
  const h = 115;
  const padX = 28;
  const padY = 12;
  const plotW = w - padX * 2;
  const plotH = h - padY * 2 - 12;
  const toPt = (val, i) => {
    const x = padX + (series.length === 1 ? plotW / 2 : (i / (series.length - 1)) * plotW);
    const y = padY + plotH - (Number(val || 0) / maxVal) * plotH;
    return [x.toFixed(1), y.toFixed(1)];
  };

  const revPts = series.map((s, i) => toPt(s.revenue_target_cr, i).join(',')).join(' ');
  const pipePts = series.map((s, i) => toPt(s.pipeline_weighted_cr, i).join(',')).join(' ');

  return (
    <div>
      <div style={{ display: 'flex', gap: '14px', fontSize: '11.5px', marginBottom: '6px', color: 'var(--text-secondary)' }}>
        <span><span style={{ color: '#5794f2' }}>●</span> Revenue Target (₹ Cr)</span>
        <span><span style={{ color: '#22d3ee' }}>●</span> Weighted Pipeline (₹ Cr)</span>
      </div>
      <svg width="100%" viewBox={`0 0 ${w} ${h}`} style={{ display: 'block', overflow: 'visible' }}>
        <line x1={padX} y1={padY + plotH} x2={w - padX} y2={padY + plotH} stroke="#242d3f" strokeWidth="1" />
        <polyline fill="none" stroke="#5794f2" strokeWidth="2.5" points={revPts} />
        <polyline fill="none" stroke="#22d3ee" strokeWidth="2.5" points={pipePts} />
        {series.map((s, i) => {
          const [rx, ry] = toPt(s.revenue_target_cr, i);
          const [px, py] = toPt(s.pipeline_weighted_cr, i);
          return (
            <g key={s.month}>
              <circle cx={rx} cy={ry} r="3.5" fill="#5794f2" />
              <circle cx={px} cy={py} r="3.5" fill="#22d3ee" />
              <text x={rx} y={h - 4} fill="#9aa7bd" fontSize="10" textAnchor="middle">{s.month}</text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
