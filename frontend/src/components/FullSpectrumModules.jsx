import React from 'react';
import { EmptyState, StatusBadge } from './UiPrimitives';
import { ForecastChart, Sparkline } from './Charts';
import { CxoAndIntegrationsModule, GroundedQueryPanel } from './OpsModules';

export function GrowthPipelineModule({ kpiData, authToken, guardrailState, onUnauthorized }) {
  const pipe = kpiData?.metrics?.qualified_pipeline;
  const rev = kpiData?.metrics?.marketing_contribution_revenue;
  const cac = kpiData?.metrics?.cac;

  return (
    <section>
      <div className="page-header">
        <div>
          <h1 className="page-title">6. Growth &amp; Revenue Pipeline</h1>
          <p className="page-sub">Pipeline attribution, funnel conversion posture, and grounded growth policy retrieval.</p>
        </div>
        <StatusBadge status={kpiData ? 'SIMULATED' : 'UNKNOWN'} />
      </div>

      <div className="summary-strip">
        {[
          {
            label: 'Qualified Pipeline',
            val: pipe?.formatted || 'UNKNOWN',
            delta: pipe ? `+${pipe.change_pct}% QoQ (Fixture)` : 'Live CRM not connected',
            accent: 'accent-cyan',
            color: '#22d3ee',
            badge: pipe ? 'SIMULATED' : 'UNKNOWN',
            pts: [15, 19, 22, 23, 27, 29, 34],
          },
          {
            label: 'Marketing Revenue',
            val: rev?.formatted || 'UNKNOWN',
            delta: rev ? `+${rev.change_qoq_pct}% QoQ (Fixture)` : 'Source unavailable',
            accent: 'accent-blue',
            color: '#5794f2',
            badge: rev ? 'SIMULATED' : 'UNKNOWN',
            pts: [18, 21, 20, 24, 26, 28, 31],
          },
          {
            label: 'CAC (Acquisition Cost)',
            val: cac?.formatted || 'UNKNOWN',
            delta: cac ? `${cac.change_pct}% QoQ (Fixture)` : 'Source unavailable',
            accent: 'accent-green',
            color: '#73bf69',
            badge: cac ? 'SIMULATED' : 'UNKNOWN',
            pts: [30, 28, 27, 25, 23, 21, 19],
          },
          {
            label: 'Live CRM Funnel Sync',
            val: 'UNKNOWN',
            delta: 'External CRM connector not wired',
            accent: 'accent-purple',
            color: '#b877d9',
            badge: 'UNKNOWN',
            pts: [0, 0, 0, 0, 0, 0, 0],
          },
        ].map((c) => (
          <div key={c.label} className={`kpi-card ${c.accent}`}>
            <div className="kpi-label"><span>{c.label}</span><StatusBadge status={c.badge} /></div>
            <div className="kpi-val">{c.val}</div>
            <div className="kpi-delta" style={{ color: c.color }}>{c.delta}</div>
            <Sparkline color={c.color} points={c.pts} />
          </div>
        ))}
      </div>

      <GroundedQueryPanel
        title="Grounded Growth & Pipeline Policy Check"
        defaultQuery="What are our target growth pipeline metrics and channel efficiency rules?"
        authToken={authToken}
        state={guardrailState}
        onUnauthorized={onUnauthorized}
        quickSamples={[
          { label: 'Sample: Pipeline Rules', query: 'What are our target growth pipeline metrics and channel efficiency rules?' },
          { label: 'Sample: Unsupported Funnel', query: 'What is our live Q4 HubSpot MQL-to-SQL conversion rate?' },
        ]}
      />
    </section>
  );
}

export function PerformanceExperimentsModule({ fcData, campaigns, authToken, guardrailState, onUnauthorized }) {
  return (
    <section>
      <div className="page-header">
        <div>
          <h1 className="page-title">12. Performance &amp; Experiments</h1>
          <p className="page-sub">Forecast trajectories, experiment telemetry posture, and grounded attribution checks.</p>
        </div>
        <StatusBadge status="SIMULATED" />
      </div>

      <div className="grid-2">
        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Revenue &amp; Pipeline Forecast</h2>
            <StatusBadge status="SIMULATED" />
          </div>
          {fcData?.monthly_forecast ? (
            <ForecastChart series={fcData.monthly_forecast} />
          ) : (
            <EmptyState>Forecast series unavailable. Missing metrics remain UNKNOWN.</EmptyState>
          )}
        </div>

        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Active Campaigns &amp; Experiment Readiness</h2>
            <StatusBadge status={campaigns.length > 0 ? 'VERIFIED NON-PRODUCTION' : 'UNKNOWN'} />
          </div>
          {campaigns.length === 0 ? (
            <EmptyState>No persisted campaign experiments recorded yet. Live ad-platform telemetry is UNKNOWN.</EmptyState>
          ) : (
            <div className="scroll-list compact-scroll">
              {campaigns.map((c) => (
                <div key={c.plan_id} className="item-card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                    <strong>{c.name}</strong>
                    <StatusBadge status={c.status} />
                  </div>
                  <div className="mono" style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>
                    {c.plan_id} · {c.channel} · Outcome telemetry: UNKNOWN (non-causal)
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <GroundedQueryPanel
        title="Grounded Experiment & Attribution Policy Check"
        defaultQuery="What attribution caveats and experiment benchmarks apply to Q4 campaigns?"
        authToken={authToken}
        state={guardrailState}
        onUnauthorized={onUnauthorized}
        quickSamples={[
          { label: 'Sample: Benchmarks', query: 'What attribution caveats and experiment benchmarks apply to Q4 campaigns?' },
          { label: 'Sample: Linear TV (Abstain)', query: 'What is our Linear TV experiment ROAS?' },
        ]}
      />
    </section>
  );
}

export function ExecutiveReportingModule({
  kpiData,
  fcData,
  risksBlock,
  cxoExchanges,
  integrations,
  authToken,
  onRefresh,
  onUnauthorized,
}) {
  return (
    <section>
      <div className="page-header">
        <div>
          <h1 className="page-title">13. Executive / Board Reporting</h1>
          <p className="page-sub">Board-ready summary, Niyantran Kendra executive linkage, risk watchlist, and Cross-CXO dispatches.</p>
        </div>
        <StatusBadge status={kpiData ? 'SIMULATED' : 'UNKNOWN'} />
      </div>

      <div className="grid-2">
        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Executive &amp; Niyantran Kendra Summary</h2>
            <StatusBadge status="SIMULATED" />
          </div>
          <div className="kv-grid">
            <div className="kv-box">
              <div className="kv-label">Marketing ROI</div>
              <div className="kv-value">{kpiData?.metrics?.marketing_roi ? `${kpiData.metrics.marketing_roi.multiple}x (SIMULATED)` : 'UNKNOWN'}</div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Customer NPS</div>
              <div className="kv-value">{kpiData?.metrics?.customer_nps ? `+${kpiData.metrics.customer_nps.score} (SIMULATED)` : 'UNKNOWN'}</div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Niyantran Kendra Linkage</div>
              <div className="kv-value"><StatusBadge status={integrations?.services?.niyantran ? 'VERIFIED LIVE' : 'BLOCKED'} /></div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Monitored Risks</div>
              <div className="kv-value">{fcData?.risks?.length ?? 'UNKNOWN'}</div>
            </div>
          </div>
          <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '8px' }}>
            All fixture-backed board figures are explicitly labelled SIMULATED; unconnected live metrics remain UNKNOWN.
          </p>
        </div>

        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Board Risk Watchlist</h2>
            <StatusBadge status={fcData?.data_status || 'SIMULATED'} />
          </div>
          <div className="scroll-list compact-scroll">{risksBlock}</div>
        </div>
      </div>

      <CxoAndIntegrationsModule
        authToken={authToken}
        cxoExchanges={cxoExchanges}
        integrations={integrations}
        onRefresh={onRefresh}
        onUnauthorized={onUnauthorized}
      />
    </section>
  );
}

export function DecisionApprovalCenterModule({
  queueData,
  queueFilter,
  setQueueFilter,
  queueBlock,
  execStatus,
}) {
  const execEnabled = Boolean(execStatus?.ok && execStatus.data?.execution_enabled);
  const approvalStates = ['DRAFT', 'IN_REVIEW', 'AWAITING_APPROVAL', 'APPROVED', 'REJECTED', 'EXPIRED', 'CANCELLED'];

  return (
    <section>
      <div className="page-header">
        <div>
          <h1 className="page-title">14. Decision &amp; Approval Center</h1>
          <p className="page-sub">5-Gate human authority queue, 7-state approval lifecycle, and Workflow Executor hard-stop.</p>
        </div>
        <StatusBadge status={execEnabled ? 'ENABLED' : 'EXECUTION_DISABLED'} />
      </div>

      <div className="summary-strip">
        {[
          { label: 'Pending Gates', val: String(queueData?.pending_count ?? 0), delta: '5-Gate Authority Queue', accent: 'accent-blue', color: '#5794f2', badge: queueData?.data_status || 'SIMULATED', pts: [2, 3, 3, 4, 4, 4, Number(queueData?.pending_count ?? 0)] },
          { label: 'Execution Gate', val: execEnabled ? 'ENABLED' : 'DISABLED', delta: 'Workflow Executor Only', accent: 'accent-green', color: execEnabled ? '#fade2a' : '#73bf69', badge: execEnabled ? 'ENABLED' : 'EXECUTION_DISABLED', pts: [1, 1, 1, 1, 1, 1, 1] },
          { label: 'Reviewer Rule', val: 'NAMED HUMAN', delta: 'Rejects blank/placeholder (400)', accent: 'accent-purple', color: '#b877d9', badge: 'APPROVED', pts: [1, 1, 1, 1, 1, 1, 1] },
          { label: 'Replay Guard', val: 'HTTP 409', delta: 'Finalized decisions immutable', accent: 'accent-cyan', color: '#22d3ee', badge: 'APPROVED', pts: [1, 1, 1, 1, 1, 1, 1] },
        ].map((c) => (
          <div key={c.label} className={`kpi-card ${c.accent}`}>
            <div className="kpi-label"><span>{c.label}</span><StatusBadge status={c.badge} /></div>
            <div className="kpi-val">{c.val}</div>
            <div className="kpi-delta" style={{ color: c.color }}>{c.delta}</div>
            <Sparkline color={c.color} points={c.pts} />
          </div>
        ))}
      </div>

      <div className="panel-card" style={{ marginBottom: '16px' }}>
        <div className="panel-head">
          <h2 className="panel-title">5-Gate Decision Queue</h2>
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
        <div className="scroll-list">{queueBlock}</div>
      </div>

      <div className="panel-card">
        <div className="panel-head">
          <h2 className="panel-title">Enforced 7-State Approval Lifecycle</h2>
          <StatusBadge status="APPROVED" />
        </div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          {approvalStates.map((st) => (
            <StatusBadge key={st} status={st} />
          ))}
        </div>
      </div>
    </section>
  );
}

export function OperatingPlanModule({ period, strategyBlock, calendar, tasks }) {
  return (
    <section>
      <div className="page-header">
        <div>
          <h1 className="page-title">15. CMO Operating Plan &amp; Calendar</h1>
          <p className="page-sub">Operating cadence ({period}), strategic initiatives, scheduled milestones, and internal tasks.</p>
        </div>
        <StatusBadge status={calendar.length > 0 || tasks.length > 0 ? 'VERIFIED NON-PRODUCTION' : 'SIMULATED'} />
      </div>

      <div className="grid-2">
        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Quarterly Operating Priorities ({period})</h2>
            <StatusBadge status="SIMULATED" />
          </div>
          {strategyBlock}
        </div>

        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Operating Calendar &amp; Milestones</h2>
            <StatusBadge status={calendar.length > 0 ? 'VERIFIED NON-PRODUCTION' : 'UNKNOWN'} />
          </div>
          {calendar.length === 0 ? (
            <EmptyState>No operating calendar entries persisted yet. Add entries in Campaigns &amp; Calendar.</EmptyState>
          ) : (
            <div className="scroll-list compact-scroll">
              {calendar.map((entry) => (
                <div key={entry.entry_id} className="item-card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                    <strong>{entry.title}</strong>
                    <StatusBadge status={entry.status} />
                  </div>
                  <div className="mono" style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>
                    {entry.scheduled_date} · {entry.channel} · {entry.entry_id}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}

export function SettingsGovernanceModule({
  authToken,
  isLiveApi,
  integrations,
  execStatus,
  onOpenAuthModal,
}) {
  const intData = integrations?.ok ? integrations.data : null;
  const services = intData?.services || {};

  return (
    <section>
      <div className="page-header">
        <div>
          <h1 className="page-title">16. Settings, Governance &amp; Audit</h1>
          <p className="page-sub">TANTRA authentication posture, ecosystem integration contracts, VAJRA/MDU/Pravah gates, and authority boundaries.</p>
        </div>
        <button className="btn-primary btn-sm" onClick={onOpenAuthModal}>
          {authToken ? 'Update Bearer Token' : 'Configure TANTRA Token'}
        </button>
      </div>

      <div className="grid-2">
        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Security &amp; Authority Gates (P0)</h2>
            <StatusBadge status={authToken ? 'VERIFIED NON-PRODUCTION' : 'BLOCKED'} />
          </div>
          <div className="kv-grid">
            <div className="kv-box">
              <div className="kv-label">Public Dev Token</div>
              <div className="kv-value">REVOKED / DISABLED</div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Caller Bearer Token</div>
              <div className="kv-value">{authToken ? 'Configured' : 'Missing (401 Fail-Closed)'}</div>
            </div>
            <div className="kv-box">
              <div className="kv-label">API Health</div>
              <div className="kv-value"><StatusBadge status={isLiveApi ? 'OK' : 'ERROR'} /></div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Workflow Executor</div>
              <div className="kv-value"><StatusBadge status={execStatus?.data?.execution_enabled ? 'ENABLED' : 'EXECUTION_DISABLED'} /></div>
            </div>
          </div>
        </div>

        <div className="panel-card">
          <div className="panel-head">
            <h2 className="panel-title">Ecosystem Integration Posture</h2>
            <StatusBadge status={intData ? 'OK' : 'UNKNOWN'} />
          </div>
          {!intData ? (
            <EmptyState>Integration status unavailable (/api/v1/integrations/status).</EmptyState>
          ) : (
            <div className="scroll-list compact-scroll">
              {Object.entries(services).map(([name, info]) => (
                <div key={name} className="item-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px' }}>
                  <div>
                    <strong style={{ textTransform: 'uppercase' }}>{name}</strong>
                    <div className="mono" style={{ color: 'var(--text-secondary)', fontSize: '11px' }}>
                      {info?.detail || info?.endpoint || info?.mode || 'Contract registered'}
                    </div>
                  </div>
                  <StatusBadge status={info?.status || 'UNKNOWN'} />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
