import { useBacktest } from '../hooks/useSignals';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

/**
 * Backtest — per-agent accuracy chart and summary table.
 */
export default function Backtest() {
  const { summary, loading, error } = useBacktest();

  if (loading) return (
    <div className="empty-state">
      <div className="empty-state__icon">⏳</div>
      <div className="empty-state__title">Loading backtest data...</div>
    </div>
  );

  if (error) return (
    <div className="empty-state">
      <div className="empty-state__icon">⚠️</div>
      <div className="empty-state__title">Failed to load backtest data</div>
      <div className="empty-state__text">{error}</div>
    </div>
  );

  if (!summary || !summary.agents || Object.keys(summary.agents).length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state__icon">📊</div>
        <div className="empty-state__title">No backtest data yet</div>
        <div className="empty-state__text">
          Outcome data will appear here once signals are resolved (win/loss/breakeven)
          after the configured check interval.
        </div>
      </div>
    );
  }

  // Prepare chart data
  const chartData = Object.entries(summary.agents).map(([name, data]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    accuracy: Math.round((data.accuracy || 0) * 100),
    total: data.total || 0,
    isBest: name === summary.best_agent,
    isWorst: name === summary.worst_agent,
  }));

  const agentColors = {
    Macro: '#60a5fa',
    Smc: '#fbbf24',
    Risk: '#f87171',
    Publisher: '#4ade80',
  };

  const overallWinRate = Math.round((summary.overall_winrate || 0) * 100);

  return (
    <div className="backtest-page">
      {/* Summary cards */}
      <div className="stats-row">
        <div className="stat-card">
          <div className="stat-card__label">Overall Win Rate</div>
          <div className="stat-card__value" style={{ color: 'var(--green-400)' }}>
            {overallWinRate}%
          </div>
          <div className="stat-card__sub">{summary.total_signals_resolved || 0} resolved signals</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">Best Agent</div>
          <div className="stat-card__value" style={{ color: 'var(--gold-400)', fontSize: '1.3rem' }}>
            {summary.best_agent ? summary.best_agent.charAt(0).toUpperCase() + summary.best_agent.slice(1) : '—'}
          </div>
          <div className="stat-card__sub">Highest accuracy</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">Needs Improvement</div>
          <div className="stat-card__value" style={{ color: 'var(--red-400)', fontSize: '1.3rem' }}>
            {summary.worst_agent ? summary.worst_agent.charAt(0).toUpperCase() + summary.worst_agent.slice(1) : '—'}
          </div>
          <div className="stat-card__sub">Lowest accuracy</div>
        </div>
      </div>

      {/* Bar Chart */}
      <div className="chart-container">
        <div className="chart-container__title">📊 Per-Agent Accuracy</div>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
            <XAxis
              dataKey="name"
              tick={{ fill: '#a1a1aa', fontSize: 13 }}
              axisLine={{ stroke: 'rgba(255,255,255,0.1)' }}
            />
            <YAxis
              domain={[0, 100]}
              tick={{ fill: '#a1a1aa', fontSize: 12 }}
              axisLine={{ stroke: 'rgba(255,255,255,0.1)' }}
              tickFormatter={(v) => `${v}%`}
            />
            <Tooltip
              contentStyle={{
                background: '#18181b',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '8px',
                fontSize: '0.85rem',
              }}
              formatter={(value) => [`${value}%`, 'Accuracy']}
            />
            <Bar dataKey="accuracy" radius={[6, 6, 0, 0]} maxBarSize={60}>
              {chartData.map((entry, index) => (
                <Cell key={index} fill={agentColors[entry.name] || '#fbbf24'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Agent table */}
      <div className="chart-container">
        <div className="chart-container__title">🤖 Agent Performance Table</div>
        <table className="agent-table">
          <thead>
            <tr>
              <th>Agent</th>
              <th>Accuracy</th>
              <th>Signals Evaluated</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {chartData.map((agent) => (
              <tr key={agent.name}>
                <td>
                  <span className="agent-badge">{agent.name}</span>
                </td>
                <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                  {agent.accuracy}%
                </td>
                <td style={{ fontFamily: 'var(--font-mono)' }}>{agent.total}</td>
                <td>
                  {agent.isBest && <span className="agent-badge best-agent">🏆 Best</span>}
                  {agent.isWorst && <span className="agent-badge worst-agent">⚠️ Needs Work</span>}
                  {!agent.isBest && !agent.isWorst && <span style={{ color: 'var(--text-muted)' }}>—</span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
