import React, { useState } from 'react';
import { apiFetch } from '../api/client';
import { EmptyState, StatusBadge } from './UiPrimitives';

export function GroundedQueryPanel({
  title,
  defaultQuery = '',
  authToken,
  state,
  onUnauthorized,
  quickSamples = [],
  stacked = false,
  leftTopSlot = null,
}) {
  const [queryText, setQueryText] = useState(defaultQuery);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const runQuery = async (qOverride) => {
    const q = (qOverride !== undefined ? qOverride : queryText).trim();
    if (!q) return;
    if (qOverride !== undefined) setQueryText(qOverride);

    if (!state.corpusAllowed) {
      setResult({ error: 'BLOCKED: Corpus Read permission is revoked.' });
      return;
    }
    if (state.aiPaused) {
      setResult({ error: 'AI PAUSED: Resume AI in top bar to run queries.' });
      return;
    }

    setLoading(true);
    const res = await apiFetch(
      '/api/v1/query',
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: q, top_k: 4 }),
      },
      onUnauthorized
    );
    setLoading(false);
    if (!res.ok || !res.data) {
      setResult({ error: `HTTP ${res.status}: ${(res.data && res.data.detail) || 'Query error'}` });
      return;
    }
    setResult({ data: res.data });
  };

  const d = result && result.data;

  const queryCard = (
    <div className={`panel-card ${stacked ? '' : 'query-card-lg'}`} style={{ height: '100%' }}>
      <div className="panel-head">
        <h2 className="panel-title">{title}</h2>
        <span className="badge badge-ok">LIVE RAG (v1.1.1)</span>
      </div>
      <div className="field" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <label>Intelligence / Policy Query</label>
        <textarea
          rows={stacked ? 4 : 5}
          style={{ flex: 1, minHeight: stacked ? '115px' : '155px' }}
          value={queryText}
          onChange={(e) => setQueryText(e.target.value)}
          placeholder="Ask about policies, channel caps, brand rules..."
        />
      </div>
      <div style={{ marginTop: '10px', display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        <button className="btn-primary btn-sm" onClick={() => runQuery()} disabled={loading}>
          {loading ? 'Querying...' : 'Run Grounded Query'}
        </button>
        {quickSamples.map((s) => (
          <button key={s.label} className="btn-sm" onClick={() => runQuery(s.query)} disabled={loading}>
            {s.label}
          </button>
        ))}
      </div>
      <div className="kv-grid" style={{ marginTop: '12px', marginBottom: 0 }}>
        <div className="kv-box">
          <div className="kv-label">Output Contract</div>
          <div className="kv-value mono">cmo.intelligence_output.v1.1.1</div>
        </div>
        <div className="kv-box">
          <div className="kv-label">Grounding Rule</div>
          <div className="kv-value">Abstains (null) if unbacked</div>
        </div>
      </div>
    </div>
  );

  const outputCard = (
    <div className={`panel-card ${stacked ? 'evidence-output-tall' : 'query-card-lg'}`}>
      <div className="panel-head">
        <h2 className="panel-title">Evidence &amp; Citations Output</h2>
        {d && <StatusBadge status={d.status} />}
      </div>
      {result && result.error && <div className="banner banner-danger show"><span>{result.error}</span></div>}
      {!result && !loading && (
        <EmptyState>Submit a query to inspect verified_facts, citations, risks, and unknowns.</EmptyState>
      )}
      {loading && <EmptyState>Running grounded retrieval against policy corpus...</EmptyState>}
      {d && (
        <div className="scroll-list">
          <div className="item-card">
            <div className="mono" style={{ color: 'var(--text-secondary)', marginBottom: '8px' }}>
              trace_id: {d.trace_id} · schema: {d.schema_version} · confidence:{' '}
              {d.confidence === null || d.confidence === undefined ? 'null' : d.confidence}
            </div>
            <div style={{ marginBottom: '8px' }}>{d.answer || d.summary || ''}</div>
            {Array.isArray(d.verified_facts) && d.verified_facts.length > 0 && (
              <div>
                <strong>Verified Facts:</strong>
                <ul>
                  {d.verified_facts.map((f, i) => (
                    <li key={i}>{typeof f === 'string' ? f : (f.fact || JSON.stringify(f))}</li>
                  ))}
                </ul>
              </div>
            )}
            {Array.isArray(d.citations) && d.citations.length > 0 && (
              <div style={{ marginTop: '6px' }}>
                <strong>Citations:</strong>
                {d.citations.map((c, i) => (
                  <div key={i} className="mono" style={{ marginTop: '4px' }}>
                    [{c.document_id} / {c.chunk_id}] &quot;{c.quote || ''}&quot;
                  </div>
                ))}
              </div>
            )}
            {Array.isArray(d.unknowns) && d.unknowns.length > 0 && (
              <div style={{ marginTop: '6px' }}>
                <strong>Unknowns / Gaps:</strong>
                <ul>{d.unknowns.map((u, i) => <li key={i}>{u}</li>)}</ul>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );

  if (stacked) {
    return (
      <div>
        <div className="grid-2">
          {leftTopSlot}
          {queryCard}
        </div>
        {outputCard}
      </div>
    );
  }

  return (
    <div className="split-query">
      {queryCard}
      {outputCard}
    </div>
  );
}

export function CampaignsCalendarModule({ authToken, campaigns, calendar, portfolioView, onRefresh, onUnauthorized }) {
  const [cp, setCp] = useState({
    title: 'Q1 Enterprise AI Launch',
    objective: 'Generate enterprise pipeline within policy budget caps',
    target_icp: 'Enterprise B2B SaaS',
    channels: 'LinkedIn, Paid Search',
    planned_budget: 12000,
    start_date: '2026-12-20',
    end_date: '2027-01-31',
  });
  const [campMsg, setCampMsg] = useState(null);

  const [cal, setCal] = useState({
    title: 'LinkedIn Executive Webinar',
    channel: 'LinkedIn',
    scheduled_date: '2026-12-28',
    owner: 'Growth Lead',
  });
  const [calMsg, setCalMsg] = useState(null);

  const submitCampaign = async (e) => {
    e.preventDefault();
    const res = await apiFetch(
      '/api/v1/planning/campaigns',
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...cp,
          channels: cp.channels.split(',').map((s) => s.trim()).filter(Boolean),
          planned_budget: Number(cp.planned_budget || 0),
          kpis: ['Pipeline', 'MQLs'],
        }),
      },
      onUnauthorized
    );
    setCampMsg(res.ok ? { ok: true, text: `Created ${res.data.plan_id} (${res.data.status})` } : { ok: false, text: `HTTP ${res.status}` });
    if (res.ok) onRefresh();
  };

  const submitCalendar = async (e) => {
    e.preventDefault();
    const res = await apiFetch(
      '/api/v1/calendar/entries',
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cal),
      },
      onUnauthorized
    );
    setCalMsg(res.ok ? { ok: true, text: `Scheduled ${res.data.entry_id}` } : { ok: false, text: `HTTP ${res.status}` });
    if (res.ok) onRefresh();
  };

  return (
    <div className="grid-2">
      <div className="panel-card ops-card-lg">
        <div className="panel-head"><h2 className="panel-title">Create Grounded Campaign Plan</h2><span className="badge badge-ok">LIVE CRUD</span></div>
        <form onSubmit={submitCampaign}>
          <div className="form-grid">
            <div className="field"><label>Title</label><input required value={cp.title} onChange={(e) => setCp({ ...cp, title: e.target.value })} /></div>
            <div className="field"><label>Objective</label><input required value={cp.objective} onChange={(e) => setCp({ ...cp, objective: e.target.value })} /></div>
            <div className="field"><label>Target ICP</label><input value={cp.target_icp} onChange={(e) => setCp({ ...cp, target_icp: e.target.value })} /></div>
            <div className="field"><label>Channels</label><input required value={cp.channels} onChange={(e) => setCp({ ...cp, channels: e.target.value })} /></div>
            <div className="field"><label>Planned Budget ($)</label><input type="number" required value={cp.planned_budget} onChange={(e) => setCp({ ...cp, planned_budget: e.target.value })} /></div>
            <div className="field"><label>Start Date</label><input type="date" required value={cp.start_date} onChange={(e) => setCp({ ...cp, start_date: e.target.value })} /></div>
            <div className="field"><label>End Date</label><input type="date" required value={cp.end_date} onChange={(e) => setCp({ ...cp, end_date: e.target.value })} /></div>
          </div>
          <div style={{ marginTop: '10px', display: 'flex', gap: '10px', alignItems: 'center' }}>
            <button className="btn-primary" type="submit">Create Plan</button>
            {campMsg && <span className={`badge ${campMsg.ok ? 'badge-ok' : 'badge-danger'}`}>{campMsg.text}</span>}
          </div>
        </form>
        <div className="scroll-list" style={{ marginTop: '14px' }}>
          {campaigns.length === 0 ? (
            <EmptyState>No persisted campaign plans yet. Create one above.</EmptyState>
          ) : (
            campaigns.map((c) => (
              <div key={c.plan_id} className="item-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px' }}>
                  <strong>{c.title}</strong>
                  <StatusBadge status={c.status} />
                </div>
                <div className="mono" style={{ color: 'var(--text-secondary)', marginTop: '3px' }}>
                  {c.plan_id} · {c.trace_id} · ${Number(c.planned_budget || 0).toLocaleString()} · {(c.channels || []).join(', ')}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="panel-card ops-card-lg">
        <div className="panel-head"><h2 className="panel-title">Channel Calendar &amp; Portfolio</h2><span className="badge badge-ok">LIVE CRUD</span></div>
        <form onSubmit={submitCalendar} style={{ marginBottom: '14px' }}>
          <div className="form-grid">
            <div className="field"><label>Slot Title</label><input required value={cal.title} onChange={(e) => setCal({ ...cal, title: e.target.value })} /></div>
            <div className="field"><label>Channel</label><input required value={cal.channel} onChange={(e) => setCal({ ...cal, channel: e.target.value })} /></div>
            <div className="field"><label>Scheduled Date</label><input type="date" required value={cal.scheduled_date} onChange={(e) => setCal({ ...cal, scheduled_date: e.target.value })} /></div>
            <div className="field"><label>Owner</label><input required value={cal.owner} onChange={(e) => setCal({ ...cal, owner: e.target.value })} /></div>
          </div>
          <div style={{ marginTop: '10px', display: 'flex', gap: '10px', alignItems: 'center' }}>
            <button className="btn-primary" type="submit">Add Calendar Slot</button>
            {calMsg && <span className={`badge ${calMsg.ok ? 'badge-ok' : 'badge-danger'}`}>{calMsg.text}</span>}
          </div>
        </form>
        {calendar.length === 0 ? (
          <EmptyState>No channel calendar entries yet.</EmptyState>
        ) : (
          <div className="table-wrap" style={{ marginBottom: '14px' }}>
            <table className="data-table">
              <thead><tr><th>Date</th><th>Title</th><th>Channel</th><th>Owner</th><th>Status</th></tr></thead>
              <tbody>
                {calendar.map((e) => (
                  <tr key={e.entry_id}>
                    <td className="mono">{e.scheduled_date}</td>
                    <td><strong>{e.title}</strong><div className="mono" style={{ color: 'var(--text-muted)' }}>{e.entry_id}</div></td>
                    <td>{e.channel}</td>
                    <td>{e.owner}</td>
                    <td><StatusBadge status={e.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {portfolioView}
      </div>
    </div>
  );
}

export function ContentStudioModule({ authToken, briefs, onRefresh, onUnauthorized }) {
  const [br, setBr] = useState({
    title: 'Enterprise Evidence-Grounded AI Post',
    channel: 'LinkedIn',
    format_type: 'social_post',
    target_audience: 'Enterprise CTOs & CMOs',
    key_message: 'Evidence-grounded AI marketing governance with deterministic human approval gates.',
    cta: 'Request Architecture Brief',
  });
  const [msg, setMsg] = useState(null);

  const submitBrief = async (e) => {
    e.preventDefault();
    const res = await apiFetch(
      '/api/v1/content/briefs',
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...br, cta: br.cta.trim() || null }),
      },
      onUnauthorized
    );
    setMsg(res.ok ? { ok: true, text: `Created ${res.data.brief_id}` } : { ok: false, text: `HTTP ${res.status}` });
    if (res.ok) onRefresh();
  };

  return (
    <div className="grid-2">
      <div className="panel-card ops-card-lg">
        <div className="panel-head"><h2 className="panel-title">Draft Content Brief</h2><span className="badge badge-ok">LIVE CRUD</span></div>
        <form onSubmit={submitBrief}>
          <div className="form-grid">
            <div className="field"><label>Brief Title</label><input required value={br.title} onChange={(e) => setBr({ ...br, title: e.target.value })} /></div>
            <div className="field"><label>Channel</label><input required value={br.channel} onChange={(e) => setBr({ ...br, channel: e.target.value })} /></div>
            <div className="field">
              <label>Format</label>
              <select value={br.format_type} onChange={(e) => setBr({ ...br, format_type: e.target.value })}>
                <option value="social_post">Social Post</option>
                <option value="article">Article</option>
                <option value="email">Email</option>
                <option value="ad_copy">Ad Copy</option>
                <option value="landing_page">Landing Page</option>
              </select>
            </div>
            <div className="field"><label>Target Audience</label><input required value={br.target_audience} onChange={(e) => setBr({ ...br, target_audience: e.target.value })} /></div>
            <div className="field" style={{ gridColumn: '1 / -1' }}>
              <label>Key Message</label>
              <textarea rows={2} required value={br.key_message} onChange={(e) => setBr({ ...br, key_message: e.target.value })} />
            </div>
            <div className="field"><label>CTA (Optional)</label><input value={br.cta} onChange={(e) => setBr({ ...br, cta: e.target.value })} /></div>
          </div>
          <div style={{ marginTop: '10px', display: 'flex', gap: '10px', alignItems: 'center' }}>
            <button className="btn-primary" type="submit">Save Draft Brief</button>
            {msg && <span className={`badge ${msg.ok ? 'badge-ok' : 'badge-danger'}`}>{msg.text}</span>}
          </div>
        </form>
      </div>
      <div className="panel-card ops-card-lg">
        <div className="panel-head"><h2 className="panel-title">Saved Content Briefs</h2><span className="badge badge-info">{briefs.length}</span></div>
        <div className="scroll-list">
          {briefs.length === 0 ? (
            <EmptyState>No content briefs created yet.</EmptyState>
          ) : (
            briefs.map((b) => (
              <div key={b.brief_id} className="item-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px', flexWrap: 'wrap' }}>
                  <strong>{b.title}</strong>
                  <div>
                    <StatusBadge status={b.status} />{' '}
                    {b.requires_legal_review && <span className="badge badge-danger">LEGAL REVIEW</span>}
                  </div>
                </div>
                <div className="mono" style={{ color: 'var(--text-secondary)', marginTop: '3px' }}>
                  {b.brief_id} · {b.channel} · {b.format_type} · Gate: {b.approval_gate}
                </div>
                <div style={{ fontSize: '12px', marginTop: '4px' }}>Audience: {b.target_audience} — {b.key_message}</div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

export function TasksModule({ authToken, tasks, workloadView, onRefresh, onUnauthorized }) {
  const [tk, setTk] = useState({
    title: 'Finalize Q1 Paid Search Keywords',
    owner: 'Performance Lead',
    priority: 'MEDIUM',
    due_date: '2026-12-30',
    description: 'Audit negative keywords and align ad spend to DOC-MKT-002 cap.',
  });
  const [msg, setMsg] = useState(null);

  const submitTask = async (e) => {
    e.preventDefault();
    const res = await apiFetch(
      '/api/v1/tasks',
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...tk, due_date: tk.due_date || null }),
      },
      onUnauthorized
    );
    setMsg(res.ok ? { ok: true, text: `Created ${res.data.task_id}` } : { ok: false, text: `HTTP ${res.status}` });
    if (res.ok) onRefresh();
  };

  const markDone = async (taskId) => {
    await apiFetch(
      `/api/v1/tasks/${encodeURIComponent(taskId)}/status`,
      authToken,
      {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'COMPLETED', notes: 'Updated from CMO Command Center UI' }),
      },
      onUnauthorized
    );
    onRefresh();
  };

  return (
    <div className="grid-2">
      <div className="panel-card ops-card-lg">
        <div className="panel-head"><h2 className="panel-title">Create Internal Marketing Task</h2><span className="badge badge-ok">LIVE CRUD</span></div>
        <form onSubmit={submitTask} style={{ marginBottom: '14px' }}>
          <div className="form-grid">
            <div className="field"><label>Task Title</label><input required value={tk.title} onChange={(e) => setTk({ ...tk, title: e.target.value })} /></div>
            <div className="field"><label>Owner</label><input required value={tk.owner} onChange={(e) => setTk({ ...tk, owner: e.target.value })} /></div>
            <div className="field">
              <label>Priority</label>
              <select value={tk.priority} onChange={(e) => setTk({ ...tk, priority: e.target.value })}>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
                <option value="CRITICAL">CRITICAL</option>
              </select>
            </div>
            <div className="field"><label>Due Date</label><input type="date" value={tk.due_date} onChange={(e) => setTk({ ...tk, due_date: e.target.value })} /></div>
            <div className="field" style={{ gridColumn: '1 / -1' }}><label>Description</label><input required value={tk.description} onChange={(e) => setTk({ ...tk, description: e.target.value })} /></div>
          </div>
          <div style={{ marginTop: '10px', display: 'flex', gap: '10px', alignItems: 'center' }}>
            <button className="btn-primary" type="submit">Create Task</button>
            {msg && <span className={`badge ${msg.ok ? 'badge-ok' : 'badge-danger'}`}>{msg.text}</span>}
          </div>
        </form>
        <div className="scroll-list">
          {tasks.length === 0 ? (
            <EmptyState>No internal team tasks yet.</EmptyState>
          ) : (
            tasks.map((t) => (
              <div key={t.task_id} className="item-card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                <div>
                  <strong>{t.title}</strong>
                  <div className="mono" style={{ color: 'var(--text-secondary)' }}>{t.task_id} · Owner: {t.owner} · Priority: {t.priority}</div>
                </div>
                <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
                  <StatusBadge status={t.status} />
                  {t.status !== 'COMPLETED' && (
                    <button className="btn-sm btn-success" onClick={() => markDone(t.task_id)}>Mark Done</button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
      <div className="panel-card ops-card-lg"><div className="panel-head"><h2 className="panel-title">Team &amp; Agency Capacity</h2><span className="badge badge-warn">SIMULATED</span></div>{workloadView}</div>
    </div>
  );
}

export function CxoAndIntegrationsModule({ authToken, cxoExchanges, integrations, onRefresh, onUnauthorized }) {
  const [cxo, setCxo] = useState({
    counterpart: 'CFO_ARTHA',
    subject: 'Q1 Budget Guardrail Alignment',
    summary: 'Align campaign budget caps with ARTHA read-only ledger policy.',
    action_requested: 'Confirm Q1 marketing spend ceiling',
  });
  const [msg, setMsg] = useState(null);

  const sendCxo = async (e) => {
    e.preventDefault();
    const res = await apiFetch(
      '/api/v1/cxo/exchange',
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(cxo),
      },
      onUnauthorized
    );
    setMsg(
      res.ok
        ? { ok: true, text: `${res.data.request_id} (${res.data.delivery_status || res.data.status})` }
        : { ok: false, text: `HTTP ${res.status}` }
    );
    if (res.ok) onRefresh();
  };

  const d = integrations && integrations.ok ? integrations.data : null;
  const rows = d ? [
    { name: 'TANTRA Auth', status: d.tantra?.strict_rs256 ? 'STRICT_RS256' : 'DEV_SESSION', detail: `jwks_url=${d.tantra?.jwks_url || 'null'}` },
    { name: 'MASTERDB', status: d.masterdb?.status, detail: d.masterdb?.reason },
    { name: 'ARTHA (Read-Only)', status: d.artha?.connection_status, detail: d.artha?.fallback_reason },
    { name: 'PRANA Telemetry', status: d.prana?.configured ? 'CONFIGURED' : 'UNCONFIGURED', detail: d.prana?.ingest_url },
    { name: 'Bucket Store', status: d.bucket?.status, detail: d.bucket?.base_url },
    { name: 'InsightFlow', status: d.insightflow?.status, detail: d.insightflow?.base_url },
    { name: 'VAJRA Governance', status: d.vajra?.status, detail: d.vajra?.base_url },
    { name: 'Niyantran Executor', status: d.workflow_executor_niyantran?.execution_enabled ? 'ENABLED' : 'EXECUTION_DISABLED', detail: d.workflow_executor_niyantran?.base_url },
    { name: 'CXO Suite', status: d.cxo_suite?.status, detail: `destinations=${(d.cxo_suite?.configured_destinations || []).length}` },
  ] : [];

  return (
    <div className="grid-2">
      <div className="panel-card">
        <div className="panel-head"><h2 className="panel-title">Cross-CXO Exchange (cmo.cxo_exchange.v1)</h2><span className="badge badge-info">LIVE DISPATCH</span></div>
        <form onSubmit={sendCxo} style={{ marginBottom: '10px' }}>
          <div className="form-grid">
            <div className="field">
              <label>Counterpart</label>
              <select value={cxo.counterpart} onChange={(e) => setCxo({ ...cxo, counterpart: e.target.value })}>
                <option value="CFO_ARTHA">CFO_ARTHA</option>
                <option value="CEO">CEO</option>
                <option value="CTO">CTO</option>
                <option value="COO">COO</option>
                <option value="CISO_VAJRA">CISO_VAJRA</option>
                <option value="CLO">CLO</option>
              </select>
            </div>
            <div className="field"><label>Subject</label><input required value={cxo.subject} onChange={(e) => setCxo({ ...cxo, subject: e.target.value })} /></div>
            <div className="field"><label>Summary</label><input required value={cxo.summary} onChange={(e) => setCxo({ ...cxo, summary: e.target.value })} /></div>
            <div className="field"><label>Requested Action</label><input required value={cxo.action_requested} onChange={(e) => setCxo({ ...cxo, action_requested: e.target.value })} /></div>
          </div>
          <div style={{ marginTop: '10px', display: 'flex', gap: '10px', alignItems: 'center' }}>
            <button className="btn-primary btn-sm" type="submit">Dispatch CXO Exchange</button>
            {msg && <span className={`badge ${msg.ok ? 'badge-info' : 'badge-danger'}`}>{msg.text}</span>}
          </div>
        </form>
        <div className="scroll-list compact-scroll-sm">
          {cxoExchanges.length === 0 ? (
            <EmptyState>No cross-CXO exchanges recorded yet.</EmptyState>
          ) : (
            cxoExchanges.map((x) => (
              <div key={x.request_id} className="item-card">
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '8px' }}>
                  <strong>{x.counterpart} — {x.subject}</strong>
                  <StatusBadge status={x.delivery_status || x.status} />
                </div>
                <div className="mono" style={{ color: 'var(--text-secondary)', marginTop: '2px' }}>{x.request_id} · {x.trace_id}</div>
              </div>
            ))
          )}
        </div>
      </div>

      <div className="panel-card">
        <div className="panel-head"><h2 className="panel-title">BHIV Ecosystem Runtime Posture</h2><span className="badge badge-info">LIVE STATUS</span></div>
        {!d ? (
          <EmptyState>Ecosystem integration status unavailable.</EmptyState>
        ) : (
          <div className="table-wrap scroll-list compact-scroll">
            <table className="data-table">
              <thead><tr><th>System</th><th>Status</th><th>Runtime Detail</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.name}>
                    <td><strong>{r.name}</strong></td>
                    <td><StatusBadge status={r.status} /></td>
                    <td className="mono">{r.detail || ''}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
