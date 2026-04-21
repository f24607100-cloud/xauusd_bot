import { useState } from 'react';

/**
 * SignalCard — renders one signal in the feed.
 */
export default function SignalCard({ signal, onClick }) {
  const [expanded, setExpanded] = useState(false);
  const direction = signal.direction || 'no_trade';
  const confidence = signal.confidence_score || 0;
  const confidencePct = Math.round(confidence * 100);

  const getConfidenceLevel = () => {
    if (confidencePct >= 70) return 'high';
    if (confidencePct >= 60) return 'medium';
    return 'low';
  };

  const formatPrice = (price) =>
    price?.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '—';

  const formatTime = (ts) => {
    if (!ts) return '';
    const d = new Date(ts);
    return d.toLocaleString('en-US', {
      month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit',
      hour12: false,
    });
  };

  const directionEmoji = direction === 'long' ? '🟢' : direction === 'short' ? '🔴' : '⚪';

  const [executing, setExecuting] = useState(false);
  const [executed, setExecuted] = useState(false);

  const handleExecute = async () => {
    if (signal.direction === 'no_trade') return;
    setExecuting(true);
    try {
      const res = await fetch(`http://localhost:8000/api/v1/portfolio/trade/${signal.id}/enter`, {
        method: 'POST'
      });
      if (res.ok) {
        setExecuted(true);
      } else {
        alert("Failed to execute trade or already active.");
      }
    } catch (err) {
      alert("Error executing trade.");
    } finally {
      setExecuting(false);
    }
  };

  return (
    <div className={`signal-card signal-card--${direction}`}>
      {/* Header */}
      <div className="signal-card__header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span className={`signal-card__direction signal-card__direction--${direction}`}>
            {directionEmoji} {direction.replace('_', ' ')}
          </span>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.85rem', fontWeight: 600 }}>
            XAU/USD
          </span>
          {signal.debate_log?.smc?.liquidity_sweep_confirmed && (
            <span style={{ 
               fontSize: '0.65rem', 
               background: 'rgba(52, 211, 153, 0.15)', 
               color: 'var(--green-400)',
               padding: '2px 6px',
               borderRadius: '4px',
               border: '1px solid rgba(52, 211, 153, 0.3)',
               textTransform: 'uppercase',
               letterSpacing: '0.05em'
            }}>
               💧 Sweep Confirmed
            </span>
          )}
        </div>
        <div className="signal-card__meta">
          <span>{formatTime(signal.created_at)}</span>
          {signal.smc_setup && <span>• {signal.smc_setup}</span>}
        </div>
      </div>

      {/* Body */}
      <div className="signal-card__body">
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
              className={`confidence-bar__fill confidence-bar__fill--${getConfidenceLevel()}`}
              style={{ width: `${confidencePct}%` }}
            />
          </div>
        </div>
        <div className="signal-card__field">
          <span className="signal-card__field-label">⚖️ R:R Ratio</span>
          <span className="signal-card__field-value">{(signal.rr_ratio || 0).toFixed(1)}</span>
        </div>
        <div className="signal-card__field">
          <span className="signal-card__field-label">🌍 HTF Trend</span>
          <span className="signal-card__field-value" style={{ fontSize: '0.95rem', textTransform: 'capitalize' }}>
            {signal.macro_bias || '—'}
          </span>
        </div>
      </div>

      {/* Footer */}
      <div className="signal-card__footer" style={{ flexDirection: 'column', gap: '12px', alignItems: 'stretch' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span className={`signal-card__outcome signal-card__outcome--${signal.outcome || 'pending'}`}>
            {signal.outcome || 'pending'}
          </span>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button className="signal-card__expand-btn" onClick={() => setExpanded(!expanded)}>
              {expanded ? '▲ Collapse' : '▼ Debate Trace'}
            </button>
            {onClick && (
              <button className="signal-card__expand-btn" onClick={() => onClick(signal.id)}>
                → Details
              </button>
            )}
          </div>
        </div>
        
        {direction !== 'no_trade' && signal.outcome === 'pending' && (
          <button 
            onClick={handleExecute}
            disabled={executing || executed}
            style={{
              padding: '10px',
              borderRadius: '8px',
              border: 'none',
              background: executed ? 'var(--bg-secondary)' : 'var(--accent)',
              color: executed ? 'var(--text-muted)' : 'var(--bg-card)',
              fontWeight: 600,
              cursor: (executing || executed) ? 'not-allowed' : 'pointer',
              display: 'flex',
              justifyContent: 'center',
              alignItems: 'center',
              gap: '8px',
              transition: 'all 0.2s'
            }}
          >
            {executing ? 'Executing...' : executed ? '✅ Trade Entered' : '⚡ Enter Trade'}
          </button>
        )}
      </div>

      {/* Expandable debate trace */}
      {expanded && signal.debate_log && (
        <DebateTrace debateLog={signal.debate_log} />
      )}
    </div>
  );
}


function DebateTrace({ debateLog }) {
  const [openSection, setOpenSection] = useState(null);
  const agents = ['macro', 'smc', 'risk', 'publisher'];
  const agentLabels = {
    macro: '🌍 Macro Analyst',
    smc: '⚡ SMC Technician',
    risk: '🛡 Risk Manager',
    publisher: '📢 Signal Publisher',
  };

  return (
    <div className="debate-trace">
      {agents.map((agent) => {
        const data = debateLog[agent];
        if (!data) return null;
        const isOpen = openSection === agent;

        return (
          <div key={agent} className="debate-trace__section">
            <div
              className="debate-trace__section-header"
              onClick={() => setOpenSection(isOpen ? null : agent)}
            >
              <span>{agentLabels[agent]}</span>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                {isOpen ? '▲' : '▼'}
              </span>
            </div>
            {isOpen && (
              <div className="debate-trace__section-body">
                {JSON.stringify(data, null, 2)}
              </div>
            )}
          </div>
        );
      })}

      {debateLog.abort_reason && (
        <div className="debate-trace__section" style={{ borderColor: 'rgba(239,68,68,0.3)' }}>
          <div className="debate-trace__section-header" style={{ background: 'rgba(239,68,68,0.1)' }}>
            <span>⛔ Abort Reason</span>
          </div>
          <div className="debate-trace__section-body" style={{ color: 'var(--red-400)' }}>
            {debateLog.abort_reason}
          </div>
        </div>
      )}
    </div>
  );
}
