import React from 'react';

function NavIcon({ name }) {
  const props = {
    width: 16,
    height: 16,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 2,
    strokeLinecap: 'round',
    strokeLinejoin: 'round',
    className: 'nav-icon',
    'aria-hidden': 'true',
  };
  switch (name) {
    case 'home': return <svg {...props}><rect x="3" y="3" width="7" height="7" /><rect x="14" y="3" width="7" height="7" /><rect x="14" y="14" width="7" height="7" /><rect x="3" y="14" width="7" height="7" /></svg>;
    case 'target': return <svg {...props}><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="4" /><line x1="12" y1="3" x2="12" y2="5" /></svg>;
    case 'search': return <svg {...props}><circle cx="11" cy="11" r="7" /><line x1="21" y1="21" x2="16.65" y2="16.65" /></svg>;
    case 'shield': return <svg {...props}><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" /></svg>;
    case 'rocket': return <svg {...props}><path d="M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z" /><path d="M12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z" /></svg>;
    case 'trending': return <svg {...props}><polyline points="23 6 13.5 15.5 8.5 10.5 1 18" /><polyline points="17 6 23 6 23 12" /></svg>;
    case 'heart': return <svg {...props}><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" /></svg>;
    case 'calendar': return <svg {...props}><rect x="3" y="4" width="18" height="18" rx="2" /><line x1="16" y1="2" x2="16" y2="6" /><line x1="8" y1="2" x2="8" y2="6" /><line x1="3" y1="10" x2="21" y2="10" /></svg>;
    case 'wallet': return <svg {...props}><rect x="2" y="5" width="20" height="14" rx="2" /><line x1="2" y1="10" x2="22" y2="10" /></svg>;
    case 'users': return <svg {...props}><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M23 21v-2a4 4 0 0 0-3-3.87" /><path d="M16 3.13a4 4 0 0 1 0 7.75" /></svg>;
    case 'file': return <svg {...props}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><polyline points="14 2 14 8 20 8" /></svg>;
    case 'bar-chart': return <svg {...props}><line x1="18" y1="20" x2="18" y2="10" /><line x1="12" y1="20" x2="12" y2="4" /><line x1="6" y1="20" x2="6" y2="14" /></svg>;
    case 'board': return <svg {...props}><path d="M3 3h18v14H3z" /><line x1="8" y1="21" x2="16" y2="21" /><line x1="12" y1="17" x2="12" y2="21" /></svg>;
    case 'plan': return <svg {...props}><path d="M8 6h13" /><path d="M8 12h13" /><path d="M8 18h13" /><line x1="3" y1="6" x2="3.01" y2="6" /><line x1="3" y1="12" x2="3.01" y2="12" /><line x1="3" y1="18" x2="3.01" y2="18" /></svg>;
    case 'settings': return <svg {...props}><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" /></svg>;
    default: return <svg {...props}><polyline points="9 11 12 14 22 4" /><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" /></svg>;
  }
}

const EXEC_MODULES = [
  { id: 'command-center', label: '1. Executive Command Center', icon: 'home' },
  { id: 'strategy-okrs', label: '2. Strategy & Objectives', icon: 'target' },
  { id: 'market-intel', label: '3. Market Intelligence', icon: 'search' },
  { id: 'brand-positioning', label: '4. Brand & Reputation', icon: 'shield' },
  { id: 'gtm-launch', label: '5. Product Marketing & GTM', icon: 'rocket' },
  { id: 'growth-pipeline', label: '6. Growth & Revenue Pipeline', icon: 'trending' },
  { id: 'customer-cx', label: '7. Customer Lifecycle & CX', icon: 'heart' },
];

const OPS_MODULES = [
  { id: 'campaigns-calendar', label: '8. Portfolio & Campaign Cal', icon: 'calendar' },
  { id: 'budget-roi', label: '9. Budget, Forecast & ROI', icon: 'wallet' },
  { id: 'team-agencies', label: '10. Team & Agency Room', icon: 'users' },
  { id: 'content-studio', label: '11. Content & Creative Studio', icon: 'file' },
  { id: 'performance-experiments', label: '12. Performance & Experiments', icon: 'bar-chart' },
  { id: 'executive-reporting', label: '13. Executive / Board Reporting', icon: 'board' },
  { id: 'decision-center', label: '14. Decision & Approval Center', icon: 'check' },
  { id: 'operating-plan', label: '15. CMO Operating Plan', icon: 'plan' },
  { id: 'settings-governance', label: '16. Settings, Gov & Audit', icon: 'settings' },
];

export function Sidebar({ activeModule, pendingCount, open, onSelect, onClose }) {
  const renderList = (items) => (
    <ul className="nav-list">
      {items.map((m) => (
        <li key={m.id}>
          <button
            className={`nav-item-btn ${activeModule === m.id ? 'active' : ''}`}
            onClick={() => onSelect(m.id)}
            aria-current={activeModule === m.id ? 'page' : undefined}
          >
            <span className="nav-item-left">
              <NavIcon name={m.icon} />
              <span className="nav-label">{m.label}</span>
            </span>
            {m.id === 'decision-center' && Number(pendingCount) > 0 && (
              <span className="badge badge-warn">{pendingCount}</span>
            )}
          </button>
        </li>
      ))}
    </ul>
  );

  return (
    <>
      <div className={`sidebar-backdrop ${open ? 'open' : ''}`} onClick={onClose} aria-hidden="true" />
      <aside className={`sidebar ${open ? 'open' : ''}`} id="appSidebar" aria-label="CMO Modules Navigation">
        <div className="sidebar-brand">
          <div className="brand-orb">CMO</div>
          <div className="sidebar-brand-text">
            <div className="sidebar-brand-title">CMO Agent</div>
            <div className="sidebar-brand-sub">BIQOS / BHIV Suite (16 Areas)</div>
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="Primary Sidebar">
          <div className="sidebar-section">
            <div className="sidebar-section-label">Executive &amp; Intelligence</div>
            {renderList(EXEC_MODULES)}
          </div>

          <div className="sidebar-section">
            <div className="sidebar-section-label">Operations &amp; Governance</div>
            {renderList(OPS_MODULES)}
          </div>
        </nav>
      </aside>
    </>
  );
}
