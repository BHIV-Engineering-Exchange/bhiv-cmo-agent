import React, { useState, useEffect } from 'react';

export function StatusBadge({ status }) {
  const s = String(status || 'UNKNOWN').toUpperCase();
  let cls = 'badge badge-info';
  if (['VERIFIED_RESPONSE', 'VERIFIED LIVE', 'ARTHA_CONNECTED', 'OK', 'READY', 'APPROVED', 'COMPLETED', 'ON_TRACK', 'DELIVERED', 'ANSWERED'].includes(s)) {
    cls = 'badge badge-ok';
  } else if (['SIMULATED', 'AWAITING_APPROVAL', 'IN_PROGRESS', 'DRAFT_AWAITING_APPROVAL', 'PLANNED_AWAITING_APPROVAL', 'MEDIUM', 'OPEN'].includes(s)) {
    cls = 'badge badge-warn';
  } else if (['BLOCKED', 'BLOCKED_NOT_CONFIGURED', 'REJECTED', 'HIGH', 'CRITICAL', 'ARTHA_UNCONNECTED', 'EXECUTION_DISABLED', 'CONFLICT_DETECTED', 'INSUFFICIENT_EVIDENCE', 'ERROR'].includes(s)) {
    cls = 'badge badge-danger';
  }
  return <span className={cls}>{s}</span>;
}

export function ProgressBar({ label, value, pct, variant = '' }) {
  const widthPct = Math.max(0, Math.min(100, Number(pct || 0)));
  return (
    <div className="progress-row">
      <div className="progress-meta">
        <span>{label}</span>
        <span className="mono">{value ?? `${widthPct}%`}</span>
      </div>
      <div className="progress-track">
        <div className={`progress-fill ${variant}`} style={{ width: `${widthPct}%` }} />
      </div>
    </div>
  );
}

export function EmptyState({ children }) {
  return <div className="empty-state">{children}</div>;
}

export function AuthModal({ open, initialToken, onClose, onSave }) {
  const [tokenInput, setTokenInput] = useState(initialToken || '');
  useEffect(() => {
    if (open) setTokenInput(initialToken || '');
  }, [open, initialToken]);

  if (!open) return null;
  return (
    <div className="modal-backdrop open" role="dialog" aria-modal="true">
      <div className="modal-dialog">
        <div className="panel-head">
          <h2 className="panel-title">API Bearer Authentication</h2>
          <button className="btn-quiet btn-sm" onClick={onClose}>Close</button>
        </div>
        <p style={{ fontSize: '12.5px', color: 'var(--text-secondary)' }}>
          Provide a valid TANTRA EdDSA/RS256 JWT or development session Bearer token.
        </p>
        <div className="field">
          <label htmlFor="authTokenInput">Bearer Token</label>
          <textarea
            id="authTokenInput"
            rows={3}
            placeholder="Paste JWT Bearer token..."
            value={tokenInput}
            onChange={(e) => setTokenInput(e.target.value)}
          />
        </div>
        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '12px' }}>
          <button onClick={onClose}>Cancel</button>
          <button className="btn-primary" onClick={() => onSave(tokenInput.trim())}>Save &amp; Reconnect</button>
        </div>
      </div>
    </div>
  );
}

export function SignOffModal({ item, errorMsg, onClose, onSubmit }) {
  const [signerIdentity, setSignerIdentity] = useState('');
  const [signerRole, setSignerRole] = useState('Chief Marketing Officer');
  const [notes, setNotes] = useState('');
  const [localErr, setLocalErr] = useState('');

  useEffect(() => {
    if (item) {
      setLocalErr('');
      setNotes('');
    }
  }, [item]);

  if (!item) return null;
  const err = localErr || errorMsg;

  const handleAction = (action) => {
    if (signerIdentity.trim().length < 3 || signerRole.trim().length < 2) {
      setLocalErr('Enter a valid corporate signer identity and role.');
      return;
    }
    setLocalErr('');
    onSubmit(item.decision_id, action, {
      signer_identity: signerIdentity.trim(),
      signer_role: signerRole.trim(),
      notes: notes.trim(),
    });
  };

  return (
    <div className="modal-backdrop open" role="dialog" aria-modal="true">
      <div className="modal-dialog">
        <div className="panel-head">
          <h2 className="panel-title">{item.decision_id} — {item.title} ({item.gate})</h2>
          <button className="btn-quiet btn-sm" onClick={onClose}>Close</button>
        </div>
        {err && <div className="banner banner-danger show"><span>{err}</span></div>}
        <div className="form-grid">
          <div className="field">
            <label htmlFor="soSignerIdentity">Signer Identity</label>
            <input
              id="soSignerIdentity"
              type="text"
              placeholder=""
              value={signerIdentity}
              onChange={(e) => setSignerIdentity(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="soSignerRole">Signer Role</label>
            <input
              id="soSignerRole"
              type="text"
              value={signerRole}
              onChange={(e) => setSignerRole(e.target.value)}
            />
          </div>
          <div className="field" style={{ gridColumn: '1 / -1' }}>
            <label htmlFor="soNotes">Audit Notes</label>
            <textarea
              id="soNotes"
              rows={2}
              placeholder="Approval or rejection justification..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>
        </div>
        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end', marginTop: '14px' }}>
          <button className="btn-danger" onClick={() => handleAction('REJECTED')}>Reject</button>
          <button className="btn-success" onClick={() => handleAction('APPROVED')}>Approve &amp; Sign Off</button>
        </div>
      </div>
    </div>
  );
}
