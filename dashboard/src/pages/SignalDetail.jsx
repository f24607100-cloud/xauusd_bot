import { useParams, Link } from 'react-router-dom';
import { useSignalDetail } from '../hooks/useSignals';
import { useState } from 'react';

/**
 * SignalDetail — full signal info with expandable per-agent debate trace.
 */
export default function SignalDetail() {
  const { id } = useParams();
  const { signal, loading, error } = useSignalDetail(id);

  if (loading) return (
    <div className="empty-state">
      <div className="empty-state__icon">⏳</div>
      <div className="empty-state__title">Loading signal...</div>
    </div>
  );

  if (error || !signal) return (
    <div className="empty-state">
      <div className="empty-state__icon">❌</div>
      <div className="empty-state__title">Signal not found</div>
      <div className="empty-state__text">{error}</div>
    </div>
  );

  const direction = signal.direction || 'no_trade';
  const confidencePct = Math.round((signal.confidence_score || 0) * 100);
  const formatPrice = (p) => p?.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '—';
  const formatTime = (ts) => ts ? new Date(ts).toLocaleString() : '—';

  return (
    <div className="signal-detail">
      <div className="signal-detail__header">
        <Link to="/" className="signal-detail__back">← Back to Dashboard</Link>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: 8 }}>
          {direction === 'long' ? '🟢' : direction === 'short' ? '🔴' : '⚪'}{' '}
          XAU/USD {direction.toUpperCase().replace('_', ' ')}
        </h1>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
          Signal ID: <code style={{ fontFamily: 'var(--font-mono)', fontSize: '0.8rem' }}>{signal.id}</code>
          &nbsp;&nbsp;•&nbsp;&nbsp;{formatTime(signal.created_at)}
        </p>
      </div>

      {/* Signal Data */}
      <div className={`signal-card signal-card--${direction}`} style={{ marginBottom: 24 }}>
        <div className="signal-card__body" style={{ gridTemplateColumns: 'repeat(3, 1fr)' }}>
          <div className="signal-card__field">
            <span className="signal-card__field-label">📍 Entry</span>
            <span className="signal-card__field-value">{formatPrice(signal.entry)}</span>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">🛡 Stop Loss</span>
            <span className="signal-card__field-value" style={{ color: 'var(--red-400)' }}>
              {formatPrice(signal.stop_loss)}
            </span>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">🎯 Take Profit</span>
            <span className="signal-card__field-value" style={{ color: 'var(--green-400)' }}>
              {formatPrice(signal.take_profit)}
            </span>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">📊 Confidence</span>
            <span className="signal-card__field-value">{confidencePct}%</span>
            <div className="confidence-bar">
              <div
                className={`confidence-bar__fill confidence-bar__fill--${
                  confidencePct >= 70 ? 'high' : confidencePct >= 60 ? 'medium' : 'low'
                }`}
                style={{ width: `${confidencePct}%` }}
              />
            </div>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">⚖️ R:R Ratio</span>
            <span className="signal-card__field-value">{(signal.rr_ratio || 0).toFixed(1)}</span>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">📋 Outcome</span>
            <span className={`signal-card__outcome signal-card__outcome--${signal.outcome || 'pending'}`}>
              {signal.outcome || 'pending'}
            </span>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">🌍 Macro Bias</span>
            <span className="signal-card__field-value" style={{ fontSize: '0.95rem' }}>
              {signal.macro_bias || '—'}
            </span>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">⚡ SMC Setup</span>
            <span className="signal-card__field-value" style={{ fontSize: '0.95rem' }}>
              {signal.smc_setup || '—'}
            </span>
          </div>
          <div className="signal-card__field">
            <span className="signal-card__field-label">🛡 Risk Verdict</span>
            <span className="signal-card__field-value" style={{ fontSize: '0.95rem' }}>
              {signal.risk_verdict || '—'}
            </span>
          </div>
        </div>
      </div>

      {/* Debate Trace */}
      {signal.debate_log && <FullDebateTrace debateLog={signal.debate_log} />}
    </div>
  );
}


function FullDebateTrace({ debateLog }) {
  const agents = [
    { key: 'macro', label: '🌍 Macro Analyst', color: 'var(--blue-400)' },
    { key: 'smc', label: '⚡ SMC Technician', color: 'var(--gold-400)' },
    { key: 'risk', label: '🛡 Risk Manager', color: 'var(--red-400)' },
    { key: 'publisher', label: '📢 Signal Publisher', color: 'var(--green-400)' },
  ];

  return (
    <div>
      <h2 style={{ fontSize: '1.1rem', fontWeight: 600, marginBottom: 16 }}>
        🤖 Full Debate Trace
      </h2>
      {agents.map(({ key, label, color }) => {
        const data = debateLog[key];
        if (!data) return null;
        return <AgentSection key={key} label={label} color={color} data={data} />;
      })}

      {debateLog.abort_reason && (
        <div style={{
          marginTop: 16,
          padding: '16px 20px',
          borderRadius: 'var(--radius-md)',
          background: 'rgba(239, 68, 68, 0.08)',
          border: '1px solid rgba(239, 68, 68, 0.2)',
        }}>
          <div style={{ fontWeight: 600, color: 'var(--red-400)', marginBottom: 8 }}>
            ⛔ Abort Reason
          </div>
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            {debateLog.abort_reason}
          </div>
        </div>
      )}
    </div>
  );
}


function AgentSection({ label, color, data }) {
  const [open, setOpen] = useState(true);

  // Extract human-readable fields
  const reasoning = data.reasoning || data.summary || data.debate_note || '';
  const entries = Object.entries(data).filter(
    ([k]) => !['reasoning', 'summary'].includes(k)
  );

  return (
    <div className="debate-trace__section" style={{ marginBottom: 12 }}>
      <div
        className="debate-trace__section-header"
        onClick={() => setOpen(!open)}
        style={{ borderLeft: `3px solid ${color}` }}
      >
        <span>{label}</span>
        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          {open ? '▲' : '▼'}
        </span>
      </div>
      {open && (
        <div style={{ padding: '16px 20px', background: 'var(--surface-1)' }}>
          {/* Key-value pairs */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
            gap: '12px',
            marginBottom: reasoning ? 12 : 0,
          }}>
            {entries.map(([key, value]) => (
              <div key={key}>
                <div style={{
                  fontSize: '0.7rem',
                  fontWeight: 500,
                  textTransform: 'uppercase',
                  color: 'var(--text-muted)',
                  marginBottom: 2,
                  letterSpacing: '0.05em',
                }}>
                  {key.replace(/_/g, ' ')}
                </div>
                <div style={{
                  fontSize: '0.85rem',
                  color: 'var(--text-secondary)',
                  fontFamily: typeof value === 'number' ? 'var(--font-mono)' : 'inherit',
                }}>
                  {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                </div>
              </div>
            ))}
          </div>

          {/* Reasoning */}
          {reasoning && (
            <div style={{
              padding: '12px 16px',
              borderRadius: 'var(--radius-sm)',
              background: 'var(--surface-3)',
              fontSize: '0.85rem',
              color: 'var(--text-secondary)',
              lineHeight: 1.7,
              borderLeft: `2px solid ${color}`,
            }}>
              {reasoning}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
