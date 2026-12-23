import React, { useState } from 'react';
import { apiFetch } from '../api/client';
import { EmptyState, StatusBadge } from './UiPrimitives';

const GOAL_PRESETS = {
  linkedin: {
    title: 'Q4 Enterprise LinkedIn Outreach',
    channel: 'LinkedIn',
    budget: 15000,
    text: 'Launch enterprise brand positioning and LinkedIn outreach within approved Q4 marketing caps.',
    desc: 'Target enterprise decision-makers with policy-aligned LinkedIn demand generation.',
  },
  search: {
    title: 'Q4 Google Search Demand Gen',
    channel: 'Paid Search (Google Ads)',
    budget: 18000,
    text: 'Capture high-intent enterprise AI search demand within policy limits.',
    desc: 'Capture high-intent search queries within DOC-MKT-002 daily/campaign spend ceilings.',
  },
  content: {
    title: 'Enterprise Thought Leadership',
    channel: 'Content Marketing',
    budget: 7000,
    text: 'Publish grounded whitepapers and customer case studies.',
    desc: 'Produce grounded whitepapers and case studies compliant with brand claim rules.',
  },
};

export function formatCitationTag(cite) {
  if (!cite) return '';
  if (typeof cite === 'string') return cite;
  const doc = cite.document_id || 'DOC';
  const chunk = cite.chunk_id || '';
  const quote = cite.quote ? ` — "${cite.quote}"` : '';
  return `[${doc}${chunk ? '/' + chunk : ''}]${quote}`;
}

export function ProposalWorkflow({ authToken, state, onUnauthorized }) {
  const [step, setStep] = useState(1);
  const [goal, setGoal] = useState('linkedin');
  const [title, setTitle] = useState(GOAL_PRESETS.linkedin.title);
  const [channel, setChannel] = useState(GOAL_PRESETS.linkedin.channel);
  const [budget, setBudget] = useState(GOAL_PRESETS.linkedin.budget);
  const [audience, setAudience] = useState('Enterprise CIOs & VP Marketing');
  const [goalText, setGoalText] = useState(GOAL_PRESETS.linkedin.text);

  const [currentProposalId, setCurrentProposalId] = useState('REQ-MKT-2026-LI-01');
  const [evalRecord, setEvalRecord] = useState(null);
  const [evalError, setEvalError] = useState('');
  const [evaluating, setEvaluating] = useState(false);
  const [gateConfig, setGateConfig] = useState({ enabled: false, message: '', disableApprove: false });

  const [reviewer, setReviewer] = useState('');
  const [notes, setNotes] = useState('');
  const [auditResult, setAuditResult] = useState(null);

  const selectGoal = (goalKey) => {
    setGoal(goalKey);
    const p = GOAL_PRESETS[goalKey] || GOAL_PRESETS.linkedin;
    setTitle(p.title);
    setChannel(p.channel);
    setBudget(p.budget);
    setGoalText(p.text);
    setStep(2);
  };

  const undoStep3 = () => {
    const p = GOAL_PRESETS[goal] || GOAL_PRESETS.linkedin;
    setTitle(p.title);
    setChannel(p.channel);
    setBudget(p.budget);
    setGoalText(p.text);
    setStep(3);
  };

  const evaluateProposal = async () => {
    if (!state.corpusAllowed) {
      setGateConfig({
        enabled: false,
        message: 'Corpus read permission is revoked. Restore access and re-evaluate before recording a decision.',
        disableApprove: true,
      });
      setStep(4);
      return;
    }
    if (state.aiPaused) {
      setEvalError('AI is paused. Resume AI to evaluate proposals.');
      setStep(4);
      return;
    }

    setEvaluating(true);
    setEvalError('');
    setAuditResult(null);
    const reqId = 'REQ-UI-' + Date.now().toString(36).toUpperCase();
    setCurrentProposalId(reqId);

    const res = await apiFetch(
      '/api/v1/proposals/evaluate',
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          proposal_id: reqId,
          title: title.trim(),
          channel: channel.trim(),
          requested_budget: Number(budget || 0),
          proposal_text: goalText.trim(),
          metadata: { target_audience: audience.trim() },
        }),
      },
      onUnauthorized
    );
    setEvaluating(false);

    if (!res.ok || !res.data) {
      const msg = (res.data && res.data.detail) || `HTTP ${res.status} evaluation error`;
      setEvalError(msg);
      setGateConfig({ enabled: false, message: `Evaluation failed with HTTP ${res.status}: ${msg}`, disableApprove: true });
      setStep(4);
      return;
    }

    const record = res.data;
    setEvalRecord(record);
    const wfStatus = record.status || 'AWAITING_APPROVAL';
    if (wfStatus === 'CONFLICT_DETECTED') {
      setGateConfig({
        enabled: true,
        message: 'Proposal halted at CONFLICT_DETECTED: Standard approval is blocked until the policy contradiction is resolved, though an authorized reviewer may record a rejection.',
        disableApprove: true,
      });
    } else if (wfStatus === 'INSUFFICIENT_EVIDENCE') {
      setGateConfig({
        enabled: false,
        message: 'Proposal abstained with INSUFFICIENT_EVIDENCE. Neither approval nor rejection is permitted on zero-evidence proposals.',
        disableApprove: true,
      });
    } else if (wfStatus === 'AWAITING_APPROVAL') {
      setGateConfig({ enabled: true, message: '', disableApprove: false });
    } else {
      setGateConfig({
        enabled: false,
        message: `Proposal is in state ${wfStatus} and cannot proceed to human sign-off.`,
        disableApprove: true,
      });
    }
    setStep(4);
  };

  const submitDecision = async (route) => {
    const res = await apiFetch(
      `/api/v1/proposals/${encodeURIComponent(currentProposalId)}/${route}`,
      authToken,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reviewer_identity: reviewer.trim(), decision_notes: notes.trim() }),
      },
      onUnauthorized
    );
    setAuditResult({ ok: res.ok, status: res.status, data: res.data });
  };

  const rec = (evalRecord && evalRecord.recommendation) || {};

  return (
    <div>
      <nav className="gtm-stepper" aria-label="Progress steps">
        {[
          [1, 'Goal & Objective'],
          [2, 'Action Plan'],
          [3, 'Campaign Proposal'],
          [4, 'Evidence & Verdict'],
          [5, 'Human Approval'],
        ].map(([num, label]) => (
          <button
            key={num}
            className={`gtm-step-btn ${step === num ? 'active' : step > num ? 'done' : ''}`}
            onClick={() => setStep(num)}
          >
            <span className="gtm-step-num">{num}</span>
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="gtm-grid">
        <div className="gtm-main-col">
          <section className={`panel panel-card gtm-card-lg ${step === 1 ? 'active' : ''}`} id="screen-1">
            <div className="panel-head">
              <div>
                <h2 className="panel-title">Step 1 — Select Marketing Objective</h2>
                <p style={{ margin: '3px 0 0', fontSize: '12.5px', color: 'var(--text-secondary)' }}>
                  Choose a policy-aligned campaign objective or draft a custom proposal.
                </p>
              </div>
              <button className="btn-quiet btn-sm" id="ctrlMuteBtn" onClick={state.toggleMuteTips}>
                {state.tipsMuted ? 'Show Tips' : 'Mute Tips'}
              </button>
            </div>
            <div className="helper-tip">Select a GTM or growth objective to pre-fill a grounded proposal evaluated against corporate policy.</div>

            <div className="goal-grid">
              {Object.entries(GOAL_PRESETS).map(([key, p]) => (
                <button
                  key={key}
                  className={`goal-card ${goal === key ? 'selected' : ''}`}
                  onClick={() => selectGoal(key)}
                >
                  <div className="goal-card-top">
                    <strong>{p.title}</strong>
                    <span className="badge badge-info">${p.budget.toLocaleString()}</span>
                  </div>
                  <div className="goal-card-meta">{p.channel}</div>
                  <div className="goal-card-desc">{p.desc}</div>
                </button>
              ))}
              <button className="goal-card" onClick={() => setStep(3)}>
                <div className="goal-card-top">
                  <strong>Custom GTM Proposal</strong>
                  <span className="badge badge-purple">Manual</span>
                </div>
                <div className="goal-card-meta">Any Channel &amp; Budget</div>
                <div className="goal-card-desc">Author custom campaign parameters directly in the Step 3 proposal form.</div>
              </button>
            </div>

            <div className="mono" style={{ color: 'var(--text-muted)', marginTop: 'auto', paddingTop: '14px' }}>
              Connected endpoint: POST /api/v1/proposals/evaluate
            </div>
          </section>

          <section className={`panel panel-card gtm-card-lg ${step === 2 ? 'active' : ''}`} id="screen-2">
            <div className="panel-head">
              <h2 className="panel-title">Step 2 — Recommended Action Plan</h2>
              <span className="badge badge-cyan">{channel}</span>
            </div>
            <div className="kv-grid" style={{ marginBottom: '14px' }}>
              <div className="kv-box"><div className="kv-label">Proposal Title</div><div className="kv-value">{title}</div></div>
              <div className="kv-box"><div className="kv-label">Channel</div><div className="kv-value">{channel}</div></div>
              <div className="kv-box"><div className="kv-label">Requested Budget</div><div className="kv-value">${Number(budget || 0).toLocaleString()}</div></div>
              <div className="kv-box"><div className="kv-label">Target Audience</div><div className="kv-value">{audience || 'Not specified'}</div></div>
            </div>
            <div className="item-card" style={{ marginBottom: '16px' }}>
              <div style={{ fontSize: '12px', fontWeight: 600, marginBottom: '4px' }}>Draft Policy Justification</div>
              <div style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>{goalText}</div>
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: 'auto' }}>
              <button onClick={() => setStep(1)}>Back to Objectives</button>
              <button className="btn-primary" onClick={() => setStep(3)}>Continue to Proposal Form</button>
            </div>
          </section>

          <section className={`panel panel-card gtm-card-lg ${step === 3 ? 'active' : ''}`} id="screen-3">
            <div className="panel-head">
              <h2 className="panel-title">Step 3 — Guided Campaign Proposal</h2>
              <span className="badge badge-info">POLICY CHECK</span>
            </div>
            <div className="helper-tip">Proposals exceeding channel policy caps trigger APPROVE_WITH_CONDITIONS or CONFLICT_DETECTED.</div>
            <div className="form-grid">
              <div className="field">
                <label htmlFor="inpTitle">Proposal Title</label>
                <input id="inpTitle" type="text" value={title} onChange={(e) => setTitle(e.target.value)} />
              </div>
              <div className="field">
                <label htmlFor="inpChannel">Channel</label>
                <input id="inpChannel" type="text" value={channel} onChange={(e) => setChannel(e.target.value)} />
              </div>
              <div className="field">
                <label htmlFor="inpBudget">Requested Budget (USD)</label>
                <input id="inpBudget" type="number" value={budget} onChange={(e) => setBudget(e.target.value)} />
              </div>
              <div className="field">
                <label htmlFor="inpAudience">Target Audience (Optional)</label>
                <input id="inpAudience" type="text" value={audience} onChange={(e) => setAudience(e.target.value)} />
              </div>
              <div className="field" style={{ gridColumn: '1 / -1' }}>
                <label htmlFor="inpGoalText">Proposal Details / Policy Justification</label>
                <textarea id="inpGoalText" rows={4} value={goalText} onChange={(e) => setGoalText(e.target.value)} />
              </div>
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: 'auto', paddingTop: '14px', flexWrap: 'wrap' }}>
              <button id="btnUndoStep3" onClick={undoStep3}>Undo Changes</button>
              <button className="btn-primary" onClick={evaluateProposal} disabled={evaluating}>
                {evaluating ? 'Evaluating Proposal...' : 'Evaluate Proposal (/api/v1/proposals/evaluate)'}
              </button>
            </div>
          </section>

          <section className={`panel panel-card gtm-card-lg ${step === 4 ? 'active' : ''}`} id="screen-4">
            <div className="panel-head">
              <h2 className="panel-title">Step 4 — Evidence, Citations &amp; Verdict</h2>
              <StatusBadge status={(evalRecord && evalRecord.status) || 'AWAITING_EVALUATION'} />
            </div>
            {evalError && <div className="banner banner-danger show"><span>{evalError}</span></div>}
            {!evalRecord && !evalError && (
              <EmptyState>Evaluate a proposal in Step 3 to inspect verified facts, inferences, unknowns, and risk assessment.</EmptyState>
            )}
            {evalRecord && (
              <div className="scroll-list" style={{ flex: 1 }}>
                <div className="item-card">
                  <div className="mono" style={{ marginBottom: '8px', color: 'var(--text-secondary)' }}>
                    Proposal: {evalRecord.request_id} · Trace: {evalRecord.trace_id}
                  </div>
                  <div><strong>Recommended Action:</strong> {rec.recommended_action || 'PENDING'}</div>
                  <div style={{ marginTop: '4px' }}><strong>Risk Assessment:</strong> {rec.risk_assessment || 'None reported'}</div>
                  {Array.isArray(rec.verified_facts) && rec.verified_facts.length > 0 && (
                    <div style={{ marginTop: '8px' }}>
                      <strong>Verified Facts:</strong>
                      <ul>
                        {rec.verified_facts.map((f, idx) => {
                          const text = typeof f === 'string' ? f : (f.statement || f.fact || JSON.stringify(f));
                          const cites = Array.isArray(f.citations) ? f.citations.map(formatCitationTag).join(' ') : '';
                          return (
                            <li key={idx}>
                              {text} <span className="mono" style={{ color: 'var(--accent-cyan)' }}>{cites}</span>
                            </li>
                          );
                        })}
                      </ul>
                    </div>
                  )}
                  {Array.isArray(rec.inferences) && rec.inferences.length > 0 && (
                    <div style={{ marginTop: '6px' }}>
                      <strong>Inferences:</strong>
                      <ul>{rec.inferences.map((inf, idx) => <li key={idx}>{inf}</li>)}</ul>
                    </div>
                  )}
                  {Array.isArray(rec.unknowns) && rec.unknowns.length > 0 && (
                    <div style={{ marginTop: '6px' }}>
                      <strong>Unknowns:</strong>
                      <ul>{rec.unknowns.map((unk, idx) => <li key={idx}>{unk}</li>)}</ul>
                    </div>
                  )}
                </div>
              </div>
            )}
            <div style={{ display: 'flex', gap: '10px', marginTop: 'auto', paddingTop: '14px' }}>
              <button onClick={() => setStep(3)}>Back to Edit</button>
              <button className="btn-primary" onClick={() => setStep(5)}>Proceed to Human Approval</button>
            </div>
          </section>

          <section className={`panel panel-card gtm-card-lg ${step === 5 ? 'active' : ''}`} id="screen-5">
            <div className="panel-head">
              <h2 className="panel-title">Step 5 — Human Authority Approval &amp; Audit</h2>
              <StatusBadge status={gateConfig.enabled ? (gateConfig.disableApprove ? 'CONFLICT_DETECTED' : 'AWAITING_APPROVAL') : 'GATED'} />
            </div>
            {gateConfig.message && <div className="banner banner-warn show"><span>{gateConfig.message}</span></div>}
            <div className="form-grid">
              <div className="field" style={{ gridColumn: '1 / -1' }}>
                <label htmlFor="inpReviewer">Reviewer Identity (must match JWT sub in strict mode)</label>
                <input
                  id="inpReviewer"
                  value={reviewer}
                  onChange={(e) => setReviewer(e.target.value)}
                  type="text"
                  placeholder=""
                />
              </div>
              <div className="field" style={{ gridColumn: '1 / -1' }}>
                <label htmlFor="inpNotes">Audit Notes</label>
                <textarea
                  id="inpNotes"
                  rows={3}
                  placeholder="Enter explicit approval or rejection rationale..."
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: '14px', flexWrap: 'wrap' }}>
              <button
                className="btn-success"
                disabled={!gateConfig.enabled || gateConfig.disableApprove}
                onClick={() => submitDecision('approve')}
              >
                Approve Proposal
              </button>
              <button
                className="btn-danger"
                disabled={!gateConfig.enabled}
                onClick={() => submitDecision('reject')}
              >
                Reject Proposal
              </button>
            </div>
            {auditResult && (
              <div style={{ marginTop: '14px' }}>
                {auditResult.ok ? (
                  <div className="item-card">
                    <StatusBadge status={auditResult.data.status} />{' '}
                    <span className="mono">Decision recorded for {auditResult.data.request_id}</span>
                  </div>
                ) : (
                  <div className="banner banner-danger show">
                    <span>HTTP {auditResult.status}: {(auditResult.data && auditResult.data.detail) || 'Sign-off failed'}</span>
                  </div>
                )}
              </div>
            )}
          </section>
        </div>

        <aside className="panel-card gtm-card-lg">
          <div className="panel-head">
            <h2 className="panel-title">Proposal Governance Summary</h2>
            <StatusBadge status={(evalRecord && evalRecord.status) || 'READY'} />
          </div>
          <div className="kv-grid">
            <div className="kv-box">
              <div className="kv-label">Active Proposal</div>
              <div className="kv-value mono">{currentProposalId}</div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Trace ID</div>
              <div className="kv-value mono">{(evalRecord && evalRecord.trace_id) || 'Pending Evaluation'}</div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Channel &amp; Budget</div>
              <div className="kv-value">{channel} · ${Number(budget || 0).toLocaleString()}</div>
            </div>
            <div className="kv-box">
              <div className="kv-label">Target Audience</div>
              <div className="kv-value">{audience || 'Not specified'}</div>
            </div>
          </div>

          <div className="item-card" style={{ marginTop: '4px' }}>
            <div style={{ fontSize: '12px', fontWeight: 700, marginBottom: '8px' }}>Policy &amp; Authority Readiness</div>
            <div className="gtm-check-row">
              <span>Corpus Grounding</span>
              <StatusBadge status={state.corpusAllowed ? 'READY' : 'BLOCKED'} />
            </div>
            <div className="gtm-check-row">
              <span>AI Policy Evaluation</span>
              <StatusBadge status={state.aiPaused ? 'PAUSED' : 'OK'} />
            </div>
            <div className="gtm-check-row">
              <span>Human Authority Gate</span>
              <StatusBadge status={gateConfig.enabled ? (gateConfig.disableApprove ? 'CONFLICT_DETECTED' : 'AWAITING_APPROVAL') : 'GATED'} />
            </div>
          </div>

          <div className="item-card" style={{ marginTop: 'auto' }}>
            <div style={{ fontSize: '12px', fontWeight: 700, marginBottom: '4px' }}>Deterministic Governance Rules</div>
            <div style={{ fontSize: '12px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              All proposals halt strictly at human sign-off. Policy contradictions (<span className="mono">CONFLICT_DETECTED</span>) block approval; zero-evidence proposals (<span className="mono">INSUFFICIENT_EVIDENCE</span>) abstain without approval or rejection.
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
