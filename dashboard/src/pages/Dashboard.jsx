import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSignals } from '../hooks/useSignals';
import { useAnalytics } from '../hooks/useAnalytics';
import SignalCard from '../components/SignalCard';
import MarketChart from '../components/MarketChart';
import { usePortfolio } from '../hooks/usePortfolio';

/**
 * Dashboard — main signals feed with stats row and real-time WebSocket updates.
 */
export default function Dashboard() {
  const [livePrice, setLivePrice] = useState(0);
  const [systemStatus, setSystemStatus] = useState({ status: 'active', reason: 'System Nominal' });
  const { signals, loading: signalsLoading, error: signalsError, connected } = useSignals();
  const { stats, loading: statsLoading, error: statsError } = useAnalytics();
  const { portfolio, trades: activeTrades, loading: portfolioLoading } = usePortfolio();
  const navigate = useNavigate();

  useEffect(() => {
    const fetchPrice = () => {
      fetch('http://localhost:8000/api/v1/market/price')
        .then(res => res.json())
        .then(data => setLivePrice(data.price))
        .catch(err => console.error("Price fetch error:", err));
    };
    
    const fetchStatus = () => {
      fetch('http://localhost:8000/api/v1/market/status')
        .then(res => res.json())
        .then(data => setSystemStatus(data))
        .catch(err => console.error("Status fetch error:", err));
    };

    fetchPrice();
    fetchStatus();
    
    const priceInterval = setInterval(fetchPrice, 30000);
    const statusInterval = setInterval(fetchStatus, 60000); // Check kill-switch every minute
    
    return () => {
      clearInterval(priceInterval);
      clearInterval(statusInterval);
    };
  }, []);

  // Combined stats (Global from API + Local details)
  const totalSignals = stats?.total_signals || signals.length;
  const winRate = stats?.win_rate || '—';
  const totalR = stats?.total_r_profit || 0.0;

  const loading = signalsLoading && statsLoading;
  const error = signalsError || statsError;

  return (
    <div>
      {/* System Status Banner */}
      <div style={{
        padding: '12px 16px',
        marginBottom: '24px',
        borderRadius: 'var(--radius-md)',
        background: systemStatus.status === 'paused' ? 'rgba(239, 68, 68, 0.1)' : 'rgba(16, 185, 129, 0.1)',
        border: `1px solid ${systemStatus.status === 'paused' ? 'rgba(239, 68, 68, 0.3)' : 'rgba(16, 185, 129, 0.3)'}`,
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '1.2rem' }}>{systemStatus.status === 'paused' ? '🔴' : '🟢'}</span>
          <span style={{ fontWeight: '600', color: systemStatus.status === 'paused' ? 'var(--red-400)' : 'var(--green-400)' }}>
            System {systemStatus.status === 'paused' ? 'Paused' : 'Active'}
          </span>
        </div>
        <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
          {systemStatus.reason}
        </div>
      </div>

      {/* Stats Row */}
      <div className="stats-row">
        <div className="stat-card">
          <div className="stat-card__label">XAU/USD Spot</div>
          <div className="stat-card__value" style={{ color: 'var(--amber-400)' }}>
            {livePrice > 0 ? `$${livePrice.toFixed(2)}` : '—'}
          </div>
          <div className="stat-card__sub">Live Market Feed</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">Total Signals</div>
          <div className="stat-card__value">{totalSignals}</div>
          <div className="stat-card__sub">{stats?.closed_signals || 0} resolved</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">Win Rate</div>
          <div className="stat-card__value" style={{ color: 'var(--green-400)' }}>
            {winRate}{winRate !== '—' ? '%' : ''}
          </div>
          <div className="stat-card__sub">Across resolved trades</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">Live Balance</div>
          <div className="stat-card__value" style={{ color: 'var(--gold-400)' }}>
            ${portfolio.current_balance}
          </div>
          <div className="stat-card__sub">Paper Trading Portfolio</div>
        </div>
      </div>

      <MarketChart />

      {/* Active Trades */}
      {activeTrades.length > 0 && (
        <div className="portfolio-section" style={{ marginBottom: '24px' }}>
          <h2 style={{ fontSize: '1.25rem', marginBottom: '16px' }}>Active Positions 📈</h2>
          <div className="active-trades-grid" style={{ display: 'grid', gap: '12px', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))' }}>
            {activeTrades.map(trade => (
               <div key={trade.id} className="trade-card" style={{ 
                  padding: '16px', 
                  borderRadius: '12px', 
                  border: '1px solid var(--border-subtle)',
                  background: 'var(--bg-secondary)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center'
               }}>
                  <div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>{trade.direction} XAU/USD</div>
                    <div style={{ fontWeight: 'bold' }}>Entry: {trade.entry_price}</div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '0.85rem', color: 'var(--green-400)' }}>TP: {trade.take_profit}</div>
                    <div style={{ fontSize: '0.85rem', color: 'var(--red-400)' }}>SL: {trade.stop_loss}</div>
                  </div>
               </div>
            ))}
          </div>
        </div>
      )}

      {/* Connection status */}
      {!connected && (
        <div style={{
          padding: '10px 16px',
          marginBottom: '16px',
          borderRadius: 'var(--radius-md)',
          background: 'rgba(251, 191, 36, 0.08)',
          border: '1px solid rgba(251, 191, 36, 0.2)',
          color: 'var(--amber-400)',
          fontSize: '0.85rem',
        }}>
          ⚠️ Real-time feed disconnected — attempting to reconnect...
        </div>
      )}

      {/* Signal Feed */}
      {loading ? (
        <div className="empty-state">
          <div className="empty-state__icon">⏳</div>
          <div className="empty-state__title">Loading signals...</div>
        </div>
      ) : error ? (
        <div className="empty-state">
          <div className="empty-state__icon">⚠️</div>
          <div className="empty-state__title">Failed to load signals</div>
          <div className="empty-state__text">{error}</div>
        </div>
      ) : signals.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state__icon">📡</div>
          <div className="empty-state__title">No signals yet</div>
          <div className="empty-state__text">
            Waiting for TradingView webhook alerts. The multi-agent pipeline will
            analyse each setup and publish signals here in real-time.
          </div>
        </div>
      ) : (
        <div className="signal-feed">
          {signals.map((signal) => (
            <SignalCard
              key={signal.id}
              signal={signal}
              onClick={(id) => navigate(`/signals/${id}`)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
