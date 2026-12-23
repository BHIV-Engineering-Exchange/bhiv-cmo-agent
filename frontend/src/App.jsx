import React, { useEffect, useState, useCallback } from 'react';
import { apiFetch } from './api/client';
import { Sidebar } from './components/Sidebar';
import { AuthModal, EmptyState, ProgressBar, SignOffModal, StatusBadge } from './components/UiPrimitives';
import { ForecastChart, PortfolioDonut, Sparkline } from './components/Charts';
import { ProposalWorkflow } from './components/ProposalWorkflow';
import {
  CampaignsCalendarModule,
  ContentStudioModule,
  CxoAndIntegrationsModule,
  GroundedQueryPanel,
  TasksModule,
} from './components/OpsModules';

export default function App() {
  const [activeModule, setActiveModule] = useState('command-center');
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [period, setPeriod] = useState('Q4-FY26');
  const [queueFilter, setQueueFilter] = useState('ALL');

  const [authToken, setAuthToken] = useState('');
  const [authBannerMsg, setAuthBannerMsg] = useState('');
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [signOffItem, setSignOffItem] = useState(null);
  const [signOffErr, setSignOffErr] = useState('');

  const [isLiveApi, setIsLiveApi] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [tipsMuted, setTipsMuted] = useState(false);
  const [aiPaused] = useState(false);
  const [corpusAllowed] = useState(true);

  const [data, setData] = useState({
    kpis: null,
    strategy: null,
    portfolio: null,
    budget: null,
    forecast: null,
    recommendations: null,
    queue: null,
    arthaStatus: null,
    arthaEcon: null,
    execStatus: null,
    integrations: null,
    campaigns: [],
    briefs: [],
    calendar: [],
    tasks: [],
    cxoExchanges: [],
  });

  const handleUnauthorized = useCallback((msg) => {
    setAuthBannerMsg(msg || 'Valid Bearer token required.');
  }, []);

  const refreshAll = useCallback(async (tokenOverride, periodOverride) => {
    setRefreshing(true);
    const tok = tokenOverride !== undefined ? tokenOverride : authToken;
    const per = encodeURIComponent(periodOverride || period);
    const [
      kpis, strategy, portfolio, budget, forecast, recs, queue,
      arthaStatus, arthaEcon, execStatus, integrations,
      camps, briefs, cal, tasks, cxo,
    ] = await Promise.all([
      apiFetch(`/api/v1/dashboard/kpis?period=${per}`, tok, {}, handleUnauthorized),
      apiFetch('/api/v1/dashboard/strategy-progress', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/dashboard/campaign-portfolio', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/dashboard/budget-summary', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/dashboard/forecast-and-risks', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/governance/recommendations', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/governance/decision-queue', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/artha/status', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/artha/economics', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/execution/status', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/integrations/status', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/planning/campaigns', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/content/briefs', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/calendar/entries', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/tasks', tok, {}, handleUnauthorized),
      apiFetch('/api/v1/cxo/exchanges', tok, {}, handleUnauthorized),
    ]);

    setData({
      kpis,
      strategy,
      portfolio,
      budget,
      forecast,
      recommendations: recs,
      queue,
      arthaStatus,
      arthaEcon,
      execStatus,
      integrations,
      campaigns: camps.ok && Array.isArray(camps.data) ? camps.data : [],
      briefs: briefs.ok && Array.isArray(briefs.data) ? briefs.data : [],
      calendar: cal.ok && Array.isArray(cal.data) ? cal.data : [],
      tasks: tasks.ok && Array.isArray(tasks.data) ? tasks.data : [],
      cxoExchanges: cxo.ok && Array.isArray(cxo.data) ? cxo.data : [],
    });
    setRefreshing(false);
  }, [authToken, period, handleUnauthorized]);

  useEffect(() => {
    let mounted = true;
    (async () => {
      let initialTok = '';
      try {
        const h = await fetch('/api/v1/health');
        if (mounted) setIsLiveApi(h.ok);
        const s = await fetch('/api/v1/auth/session');
        if (s.ok) {
          const sess = await s.json();
          if (sess && sess.token) initialTok = sess.token;
        }
      } catch {
        if (mounted) setIsLiveApi(false);
      }
      if (mounted) {
        setAuthToken(initialTok);
        await refreshAll(initialTok, period);
      }
    })();
    return () => { mounted = false; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const toggleMuteTips = () => {
    const next = !tipsMuted;
    setTipsMuted(next);
    document.body.classList.toggle('tips-muted', next);
  };

  const submitGateSignOff = async (decisionId, action, payload) => {
    const res = await apiFetch(
      `/api/v1/governance/decisions/${encodeURIComponent(decisionId)}/sign-off`,
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action, ...payload }),
      },
      handleUnauthorized
    );
    if (!res.ok) {
      setSignOffErr((res.data && res.data.detail) || `Sign-off failed (HTTP ${res.status})`);
      return;
    }
    setSignOffErr('');
    setSignOffItem(null);
    await refreshAll();
  };

  const kpiData = data.kpis?.ok ? data.kpis.data : null;
  const stratData = data.strategy?.ok ? data.strategy.data : null;
  const portData = data.portfolio?.ok ? data.portfolio.data : null;
  const budData = data.budget?.ok ? data.budget.data : null;
  const fcData = data.forecast?.ok ? data.forecast.data : null;
  const recData = data.recommendations?.ok ? data.recommendations.data : null;
  const queueData = data.queue?.ok ? data.queue.data : null;
  const arthaStatus = data.arthaStatus?.data || null;
  const arthaEcon = data.arthaEcon?.ok ? data.arthaEcon.data : null;
  const execEnabled = Boolean(data.execStatus?.ok && data.execStatus.data?.execution_enabled);

  const strategyBlock = stratData ? (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' }}>
        <div>
          <div style={{ fontSize: '22px', fontWeight: 800, lineHeight: 1.1, color: 'var(--accent-cyan)' }}>{stratData.overall_progress_pct}%</div>
          <div style={{ fontSize: '11.5px', color: 'var(--text-secondary)' }}>Overall OKR Progress</div>
        </div>
        <StatusBadge status={stratData.status} />
      </div>
      {(stratData.initiatives || []).map((init) => (
        <ProgressBar
          key={init.name}
          label={init.name}
          value={`${init.status} · ${init.progress_pct}%`}
          pct={init.progress_pct}
          variant={init.progress_pct >= 80 ? 'green' : ''}
        />
      ))}
    </div>
  ) : <EmptyState>Strategy progress unavailable.</EmptyState>;

  const portfolioBlock = portData ? (
    <div>
      <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginBottom: '10px' }}>
        Total Active Campaigns: <strong style={{ color: 'var(--text-primary)' }}>{portData.active_campaigns_total}</strong>{' '}
        <StatusBadge status="SIMULATED" />
      </div>
      <PortfolioDonut distribution={portData.distribution} />
    </div>
  ) : <EmptyState>Campaign portfolio unavailable.</EmptyState>;

  const budgetBlock = budData ? (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
        <span>Total Budget: <strong>{budData.formatted_total}</strong></span>
        <span className="badge badge-cyan">Forecast ROI: {budData.forecast_roi}</span>
      </div>
      <ProgressBar label="Committed" pct={budData.committed_pct} variant="purple" />
      <ProgressBar label="Spent" pct={budData.spent_pct} />
      <div style={{ marginTop: '12px', paddingTop: '10px', borderTop: '1px solid var(--border)', fontSize: '12px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px' }}>
          <span><strong>Live ARTHA (Read-Only):</strong></span>
          <StatusBadge status={arthaStatus ? arthaStatus.connection_status : 'UNAVAILABLE'} />
        </div>
        {arthaStatus?.fallback_reason && (
          <div style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{arthaStatus.fallback_reason}</div>
        )}
      </div>
    </div>
  ) : <EmptyState>Budget summary unavailable.</EmptyState>;

  const risksBlock = fcData ? (
    (fcData.risks || []).map((r) => (
      <div key={r.id} className="item-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
        <div>
          <div style={{ fontWeight: 600, fontSize: '12.5px' }}>{r.risk}</div>
          <div className="mono" style={{ color: 'var(--text-muted)' }}>{r.id}</div>
        </div>
        <StatusBadge status={r.severity} />
      </div>
    ))
  ) : <EmptyState>Risk watchlist unavailable.</EmptyState>;

  const workloadBlock = fcData?.team_capacity ? (
    <div>
      <ProgressBar label="Capacity Utilization" pct={fcData.team_capacity.capacity_pct} variant="purple" />
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '8px', marginTop: '10px', textAlign: 'center' }}>
        <div className="item-card"><div className="mono" style={{ fontSize: '16px', fontWeight: 700 }}>{fcData.team_capacity.team_count}</div><div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Team</div></div>
        <div className="item-card"><div className="mono" style={{ fontSize: '16px', fontWeight: 700 }}>{fcData.team_capacity.agencies_count}</div><div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Agencies</div></div>
        <div className="item-card"><div className="mono" style={{ fontSize: '16px', fontWeight: 700 }}>{fcData.team_capacity.active_projects}</div><div style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>Projects</div></div>
      </div>
    </div>
  ) : <EmptyState>Team workload unavailable.</EmptyState>;

  const filteredQueue = (queueData?.queue || []).filter((item) =>
    queueFilter === 'ALL' ? true : item.status === queueFilter
  );

  const queueBlock = !queueData ? (
    <EmptyState>Decision queue unavailable.</EmptyState>
  ) : filteredQueue.length === 0 ? (
    <EmptyState>No decisions match filter &quot;{queueFilter}&quot;.</EmptyState>
  ) : (
    filteredQueue.map((item) => (
      <div key={item.decision_id} className="item-card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '8px', flexWrap: 'wrap' }}>
          <div>
            <div style={{ fontWeight: 700, fontSize: '13px' }}>{item.title}</div>
            <div className="mono" style={{ color: 'var(--text-secondary)', marginTop: '2px' }}>
              {item.decision_id} · {item.gate} · Requested by {item.requested_by}
              {item.amount ? ` · ₹${Number(item.amount).toLocaleString('en-IN')}` : ''}
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <StatusBadge status={item.status} />
            {item.status === 'AWAITING_APPROVAL' && (
              <button className="btn-primary btn-sm" onClick={() => setSignOffItem(item)}>Review &amp; Sign Off</button>
            )}
          </div>
        </div>
      </div>
    ))
  );

  const guardrailState = { corpusAllowed, aiPaused, tipsMuted, toggleMuteTips };

  return (
    <div className="app-shell">
      <Sidebar
        activeModule={activeModule}
        pendingCount={queueData?.pending_count ?? 0}
        open={sidebarOpen}
        onSelect={(m) => {
          setActiveModule(m);
          setSidebarOpen(false);
        }}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="main-wrap">
        <header className="topbar">
          <div className="topbar-left">
            <button className="mobile-menu-btn" onClick={() => setSidebarOpen(!sidebarOpen)} aria-label="Open Navigation Menu">Menu</button>
            <span className="topbar-context">BIQOS · CMO Executive Suite</span>
          </div>
        </header>

        <main className="workspace">
          {authBannerMsg && (
            <div className="banner banner-danger show" role="alert">
              <span><strong>Authentication Required:</strong> {authBannerMsg}</span>
              <button className="btn-sm" onClick={() => setAuthModalOpen(true)}>Configure Token</button>
            </div>
          )}

          {activeModule === 'command-center' && (
            <section>
              <div className="page-header">
                <div>
                  <h1 className="page-title">CMO Agent — Executive Command Center</h1>
                  <p className="page-sub">Governed marketing command, live evidence intelligence, and 5-gate human approvals.</p>
                </div>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
                  <select
                    value={period}
                    onChange={(e) => {
                      const next = e.target.value;
                      setPeriod(next);
                      refreshAll(authToken, next);
                    }}
                    style={{ background: 'var(--bg-input)', color: 'var(--text-primary)', border: '1px solid var(--border)', borderRadius: '6px', padding: '6px 10px' }}
                  >
                    <option value="Q4-FY26">Q4 FY26 (Current)</option>
                    <option value="FY26">FY26 Full Year</option>
                    <option value="MTD">Month to Date</option>
                  </select>
                  <button className="btn-primary btn-sm" onClick={() => refreshAll()} disabled={refreshing}>
                    {refreshing ? 'Refreshing...' : 'Refresh Data'}
                  </button>
                </div>
              </div>

              <div className="kpi-grid">
                {!kpiData ? (
                  <div style={{ gridColumn: '1 / -1' }}>
                    <EmptyState>KPI Summary unavailable ({data.kpis?.status ? `HTTP ${data.kpis.status}` : 'Backend unreachable'}). No fallback numbers displayed.</EmptyState>
                  </div>
                ) : (
                  [
                    { label: 'Marketing Contribution', val: kpiData.metrics?.marketing_contribution_revenue?.formatted, delta: `+${kpiData.metrics?.marketing_contribution_revenue?.change_qoq_pct}% QoQ`, accent: 'accent-blue', color: '#5794f2', pts: [18, 21, 20, 24, 26, 28, 31] },
                    { label: 'Qualified Pipeline', val: kpiData.metrics?.qualified_pipeline?.formatted, delta: `+${kpiData.metrics?.qualified_pipeline?.change_pct}% QoQ`, accent: 'accent-cyan', color: '#22d3ee', pts: [15, 19, 22, 23, 27, 29, 34] },
                    { label: 'Brand Health Index', val: `${kpiData.metrics?.brand_health_index?.score} / ${kpiData.metrics?.brand_health_index?.max_score}`, delta: `+${kpiData.metrics?.brand_health_index?.change_pts} pts`, accent: 'accent-purple', color: '#b877d9', pts: [72, 74, 76, 78, 79, 81, 82] },
                    { label: 'CAC (Acquisition Cost)', val: kpiData.metrics?.cac?.formatted, delta: `${kpiData.metrics?.cac?.change_pct}% QoQ`, accent: 'accent-green', color: '#73bf69', pts: [30, 28, 27, 25, 23, 21, 19] },
                    { label: 'Marketing ROI', val: `${kpiData.metrics?.marketing_roi?.multiple}x`, delta: `+${kpiData.metrics?.marketing_roi?.change_pts}x`, accent: 'accent-blue', color: '#5794f2', pts: [3.2, 3.6, 3.9, 4.1, 4.3, 4.6, 4.8] },
                    { label: 'Customer NPS', val: `+${kpiData.metrics?.customer_nps?.score}`, delta: `+${kpiData.metrics?.customer_nps?.change_pts} pts`, accent: 'accent-cyan', color: '#22d3ee', pts: [42, 45, 47, 49, 52, 54, 56] },
                  ].map((c) => (
                    <div key={c.label} className={`kpi-card ${c.accent}`}>
                      <div className="kpi-label"><span>{c.label}</span><StatusBadge status="SIMULATED" /></div>
                      <div className="kpi-val">{c.val || 'Unavailable'}</div>
                      <div className="kpi-delta" style={{ color: c.color }}>{c.delta}</div>
                      <Sparkline color={c.color} points={c.pts} />
                    </div>
                  ))
                )}
              </div>

              <div className="grid-3">
                <div className="panel-card"><div className="panel-head"><h2 className="panel-title">Marketing Strategy Progress</h2><StatusBadge status="SIMULATED" /></div>{strategyBlock}</div>
                <div className="panel-card"><div className="panel-head"><h2 className="panel-title">Campaign Portfolio</h2><StatusBadge status="SIMULATED" /></div>{portfolioBlock}</div>
                <div className="panel-card"><div className="panel-head"><h2 className="panel-title">Budget Allocation &amp; ARTHA</h2><span className="badge badge-info">HYBRID</span></div>{budgetBlock}</div>
              </div>

              <div className="grid-3-weighted">
                <div className="panel-card">
                  <div className="panel-head"><h2 className="panel-title">Revenue &amp; Pipeline Forecast</h2><StatusBadge status="SIMULATED" /></div>
                  <ForecastChart series={fcData?.monthly_forecast} />
                </div>
                <div className="panel-card"><div className="panel-head"><h2 className="panel-title">Risks &amp; Watchlist</h2></div>{risksBlock}</div>
                <div className="panel-card"><div className="panel-head"><h2 className="panel-title">Team Workload</h2></div>{workloadBlock}</div>
              </div>

              <div className="grid-2" style={{ marginBottom: 0 }}>
                <div className="panel-card">
                  <div className="panel-head"><h2 className="panel-title">CMO AI — Prioritised Recommendations</h2><span className="badge badge-purple">RANKED</span></div>
                  <div className="scroll-list compact-scroll">
                    {!recData ? (
                      <EmptyState>AI recommendations unavailable.</EmptyState>
                    ) : (
                      (recData.recommendations || []).map((r) => (
                        <div key={r.id} className="item-card">
                          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                            <strong>#{r.priority} {r.title}</strong>
                            <span className="badge badge-purple">{r.confidence_level} ({Math.round(Number(r.confidence_score || 0) * 100)}%)</span>
                          </div>
                          <div style={{ fontSize: '12px', color: 'var(--accent-cyan)', marginTop: '4px' }}>{r.impact}</div>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div className="panel-card">
                  <div className="panel-head">
                    <h2 className="panel-title">Decision Queue (5 Authority Gates)</h2>
                    <div className="tab-bar">
                      {[
                        ['ALL', 'All'],
                        ['AWAITING_APPROVAL', 'Pending'],
                        ['APPROVED', 'Approved'],
                        ['REJECTED', 'Rejected'],
                      ].map(([val, lbl]) => (
                        <button
                          key={val}
                          className={`tab-btn ${queueFilter === val ? 'active' : ''}`}
                          onClick={() => setQueueFilter(val)}
                        >
                          {lbl}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="scroll-list compact-scroll">{queueBlock}</div>
                </div>
              </div>
            </section>
          )}

          {activeModule === 'strategy-okrs' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Strategy &amp; Objectives (OKRs)</h1><p className="page-sub">OKR tracking (cmo_store.py fixture) paired with grounded strategy policy retrieval.</p></div></div>
              <GroundedQueryPanel
                title="Grounded Strategy Policy Check"
                defaultQuery="What are our core marketing strategy objectives and budget policies?"
                authToken={authToken}
                state={guardrailState}
                onUnauthorized={handleUnauthorized}
                stacked
                leftTopSlot={
                  <div className="panel-card" style={{ height: '100%' }}>
                    <div className="panel-head">
                      <h2 className="panel-title">Strategic Initiatives</h2>
                      <StatusBadge status="SIMULATED" />
                    </div>
                    {strategyBlock}
                  </div>
                }
              />
            </section>
          )}

          {activeModule === 'market-intel' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Market Intelligence Console</h1><p className="page-sub">Live grounded retrieval enforcing canonical contract cmo.intelligence_output.v1.1.1.</p></div></div>
              <GroundedQueryPanel
                title="Intelligence Output (v1.1.1)"
                authToken={authToken}
                state={guardrailState}
                onUnauthorized={handleUnauthorized}
                quickSamples={[
                  { label: 'Sample: Channel Caps', query: 'What is the maximum daily spend limit for Google Ads and LinkedIn?' },
                  { label: 'Sample: Abstention Test', query: 'What is our Q4 2027 semiconductor budget in Osaka?' },
                ]}
              />
            </section>
          )}

          {activeModule === 'brand-positioning' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Brand &amp; Positioning</h1><p className="page-sub">Grounded brand compliance checks. Unsupported sentiment metrics are hidden.</p></div></div>
              <GroundedQueryPanel
                title="Brand Compliance & Positioning Retrieval"
                defaultQuery="What are the brand positioning and compliance guidelines for public claims?"
                authToken={authToken}
                state={guardrailState}
                onUnauthorized={handleUnauthorized}
                quickSamples={[
                  { label: 'Sample: Brand Claims', query: 'What are the brand positioning and compliance guidelines for public claims?' },
                  { label: 'Sample: Messaging Rules', query: 'What compliance approvals are required for external PR or brand messaging?' },
                ]}
              />
            </section>
          )}

          {activeModule === 'gtm-launch' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">GTM &amp; Proposal Evaluation Workflow</h1><p className="page-sub">End-to-end evidence-grounded campaign proposal intake, conflict detection, and human authority sign-off.</p></div></div>
              <ProposalWorkflow authToken={authToken} state={guardrailState} onUnauthorized={handleUnauthorized} />
            </section>
          )}

          {activeModule === 'customer-cx' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Customer Experience &amp; Voice</h1><p className="page-sub">Grounded CX retrieval. Live CRM retention/expansion cohorts are not connected.</p></div></div>
              <GroundedQueryPanel
                title="CX Intelligence Retrieval"
                defaultQuery="What customer insights or feedback policies are documented?"
                authToken={authToken}
                state={guardrailState}
                onUnauthorized={handleUnauthorized}
                quickSamples={[
                  { label: 'Sample: Customer Policy', query: 'What customer insights or feedback policies are documented?' },
                  { label: 'Sample: Data Privacy', query: 'What customer data privacy or GDPR restrictions apply to campaigns?' },
                ]}
              />
            </section>
          )}

          {activeModule === 'campaigns-calendar' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Campaigns &amp; Channel Calendar</h1><p className="page-sub">Live persisted planning &amp; scheduling (/api/v1/planning/campaigns &amp; /api/v1/calendar/entries).</p></div></div>
              <CampaignsCalendarModule
                authToken={authToken}
                campaigns={data.campaigns}
                calendar={data.calendar}
                portfolioView={portfolioBlock}
                onRefresh={() => refreshAll()}
                onUnauthorized={handleUnauthorized}
              />
            </section>
          )}

          {activeModule === 'budget-roi' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Budget, ROI &amp; ARTHA Financial Guardrails</h1><p className="page-sub">Read-only live ARTHA verification (AGT-PI-04 / ARTHA Economics) paired with budget allocation overview.</p></div></div>
              {budData && (
                <div className="summary-strip">
                  {[
                    { label: 'Total Budget', val: budData.formatted_total, delta: 'Annual / Q4 Pool', accent: 'accent-blue', color: '#5794f2', pts: [4.5, 4.8, 5.2, 5.5, 5.8, 6.0, 6.0] },
                    { label: 'Committed Capital', val: `${budData.committed_pct}%`, delta: `₹${(Number(budData.committed || 0) / 10000000).toFixed(1)} Cr committed`, accent: 'accent-purple', color: '#b877d9', pts: [38, 45, 52, 58, 63, 68, 70] },
                    { label: 'Actual Spent', val: `${budData.spent_pct}%`, delta: `₹${(Number(budData.spent || 0) / 10000000).toFixed(1)} Cr deployed`, accent: 'accent-cyan', color: '#22d3ee', pts: [18, 24, 29, 34, 39, 43, 47] },
                    { label: 'Forecast ROI', val: budData.forecast_roi, delta: `₹${(Number(budData.remaining || 0) / 10000000).toFixed(1)} Cr uncommitted`, accent: 'accent-green', color: '#73bf69', pts: [3.4, 3.8, 4.1, 4.5, 4.7, 4.9, 5.1] },
                  ].map((c) => (
                    <div key={c.label} className={`kpi-card ${c.accent}`}>
                      <div className="kpi-label"><span>{c.label}</span><StatusBadge status="SIMULATED" /></div>
                      <div className="kpi-val">{c.val}</div>
                      <div className="kpi-delta" style={{ color: c.color }}>{c.delta}</div>
                      <Sparkline color={c.color} points={c.pts} />
                    </div>
                  ))}
                </div>
              )}
              <div className="grid-2">
                <div className="panel-card budget-panel-lg"><div className="panel-head"><h2 className="panel-title">Budget Allocation Summary</h2><StatusBadge status="SIMULATED" /></div>{budgetBlock}</div>
                <div className="panel-card budget-panel-lg">
                  <div className="panel-head"><h2 className="panel-title">Live ARTHA Economics (Read-Only)</h2><span className="badge badge-info">LIVE ADAPTER</span></div>
                  {!arthaEcon ? (
                    <EmptyState>ARTHA economics endpoint unavailable.</EmptyState>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', flex: 1 }}>
                      <div className="kv-grid">
                        <div className="kv-box"><div className="kv-label">Contract</div><div className="kv-value mono">{arthaEcon.contract_name}</div></div>
                        <div className="kv-box"><div className="kv-label">Connection</div><div className="kv-value"><StatusBadge status={arthaEcon.connection_status} /></div></div>
                        <div className="kv-box"><div className="kv-label">Read-Only Mode</div><div className="kv-value">{String(arthaEcon.read_only)}</div></div>
                        <div className="kv-box"><div className="kv-label">Balance Status</div><div className="kv-value mono">{arthaEcon.live_balance_status}</div></div>
                      </div>
                      <div className="item-card" style={{ marginTop: 'auto' }}>
                        <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '4px' }}>Policy &amp; Ledger Reference</div>
                        <div style={{ fontSize: '12.5px', color: 'var(--text-secondary)' }}>{arthaEcon.policy_cap_reference}</div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </section>
          )}

          {activeModule === 'team-agencies' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Team, Agencies &amp; Internal Tasks</h1><p className="page-sub">Live internal task tracking (/api/v1/tasks) and capacity overview.</p></div></div>
              <TasksModule
                authToken={authToken}
                tasks={data.tasks}
                workloadView={workloadBlock}
                onRefresh={() => refreshAll()}
                onUnauthorized={handleUnauthorized}
              />
            </section>
          )}

          {activeModule === 'content-studio' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Content &amp; Creative Studio</h1><p className="page-sub">Grounded content brief creation (/api/v1/content/briefs) held at DRAFT_AWAITING_APPROVAL.</p></div></div>
              <ContentStudioModule
                authToken={authToken}
                briefs={data.briefs}
                onRefresh={() => refreshAll()}
                onUnauthorized={handleUnauthorized}
              />
            </section>
          )}

          {activeModule === 'analytics-approvals' && (
            <section>
              <div className="page-header"><div><h1 className="page-title">Executive Reports, Cross-CXO Exchange &amp; Approvals</h1><p className="page-sub">5-Gate Decision Queue, Risk Watchlist, Cross-CXO Envelope Dispatch, and Live BHIV Ecosystem Posture.</p></div></div>
              <div className="summary-strip">
                {[
                  { label: 'Pending Gates', val: String(queueData?.pending_count ?? 0), delta: '5-Gate Authority Queue', accent: 'accent-blue', color: '#5794f2', badge: queueData?.data_status || 'SIMULATED', pts: [2, 3, 3, 4, 4, 4, Number(queueData?.pending_count ?? 0)] },
                  { label: 'Monitored Risks', val: String(fcData?.risks?.length ?? 0), delta: 'Active Watchlist Items', accent: 'accent-purple', color: '#b877d9', badge: fcData?.data_status || 'SIMULATED', pts: [1, 2, 2, 3, 3, 3, Number(fcData?.risks?.length ?? 0)] },
                  { label: 'CXO Dispatches', val: String(data.cxoExchanges.length), delta: 'cmo.cxo_exchange.v1', accent: 'accent-cyan', color: '#22d3ee', badge: 'LIVE', pts: [0, 0, 1, 1, 2, 2, data.cxoExchanges.length] },
                  { label: 'Execution Gate', val: execEnabled ? 'ENABLED' : 'DISABLED', delta: 'Hard Safety Guardrail', accent: 'accent-green', color: execEnabled ? '#fade2a' : '#73bf69', badge: execEnabled ? 'ENABLED' : 'GUARDED', pts: [1, 1, 1, 1, 1, 1, 1] },
                ].map((c) => (
                  <div key={c.label} className={`kpi-card ${c.accent}`}>
                    <div className="kpi-label"><span>{c.label}</span><StatusBadge status={c.badge} /></div>
                    <div className="kpi-val">{c.val}</div>
                    <div className="kpi-delta" style={{ color: c.color }}>{c.delta}</div>
                    <Sparkline color={c.color} points={c.pts} />
                  </div>
                ))}
              </div>
              <div className="grid-2">
                <div className="panel-card"><div className="panel-head"><h2 className="panel-title">5-Gate Decision Queue</h2><StatusBadge status="SIMULATED" /></div><div className="scroll-list compact-scroll">{queueBlock}</div></div>
                <div className="panel-card"><div className="panel-head"><h2 className="panel-title">Monitored Risk Watchlist</h2><StatusBadge status="SIMULATED" /></div><div className="scroll-list compact-scroll">{risksBlock}</div></div>
              </div>
              <CxoAndIntegrationsModule
                authToken={authToken}
                cxoExchanges={data.cxoExchanges}
                integrations={data.integrations}
                onRefresh={() => refreshAll()}
                onUnauthorized={handleUnauthorized}
              />
            </section>
          )}
        </main>
      </div>

      <AuthModal
        open={authModalOpen}
        initialToken={authToken}
        onClose={() => setAuthModalOpen(false)}
        onSave={async (tok) => {
          setAuthToken(tok);
          setAuthBannerMsg('');
          setAuthModalOpen(false);
          await refreshAll(tok, period);
        }}
      />

      <SignOffModal
        item={signOffItem}
        errorMsg={signOffErr}
        onClose={() => {
          setSignOffErr('');
          setSignOffItem(null);
        }}
        onSubmit={submitGateSignOff}
      />
    </div>
  );
}
