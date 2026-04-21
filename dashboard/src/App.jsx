import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import SignalDetail from './pages/SignalDetail';
import Backtest from './pages/Backtest';
import './index.css';

export default function App() {
  return (
    <BrowserRouter>
      <div className="app-layout">
        {/* Header */}
        <header className="app-header">
          <div className="app-header__brand">
            <div className="app-header__brand-icon">⚡</div>
            <span>XAU Intelligence</span>
          </div>

          <nav className="app-header__nav">
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                `app-header__nav-link ${isActive ? 'active' : ''}`
              }
            >
              Dashboard
            </NavLink>
            <NavLink
              to="/backtest"
              className={({ isActive }) =>
                `app-header__nav-link ${isActive ? 'active' : ''}`
              }
            >
              Backtest
            </NavLink>
          </nav>

          <div className="app-header__status">
            <div className="status-dot status-dot--online" />
            <span>Pipeline Online</span>
          </div>
        </header>

        {/* Main content */}
        <main className="app-main">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/signals/:id" element={<SignalDetail />} />
            <Route path="/backtest" element={<Backtest />} />
          </Routes>
        </main>

        {/* Footer */}
        <footer style={{
          textAlign: 'center',
          padding: '16px 24px',
          borderTop: '1px solid var(--border-subtle)',
          fontSize: '0.75rem',
          color: 'var(--text-muted)',
        }}>
          XAU Intelligence v1.0 — Multi-Agent LLM Trading System
        </footer>
      </div>
    </BrowserRouter>
  );
}
