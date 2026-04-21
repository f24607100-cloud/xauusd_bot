import { useState, useEffect, useRef, useCallback } from 'react';

const API_BASE = 'http://localhost:8000/api/v1';
const WS_URL = 'ws://localhost:8000/ws/signals';

/**
 * Hook: fetch signals from API + subscribe to WebSocket for real-time updates.
 */
export function useSignals() {
  const [signals, setSignals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);

  // Fetch initial signals
  const fetchSignals = useCallback(async () => {
    try {
      setLoading(true);
      const resp = await fetch(`${API_BASE}/signals?limit=50`);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      setSignals(data);
      setError(null);
    } catch (err) {
      console.error('Failed to fetch signals:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  // WebSocket connection
  useEffect(() => {
    fetchSignals();

    const connect = () => {
      const ws = new WebSocket(WS_URL);

      ws.onopen = () => {
        console.log('WebSocket connected');
        setConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const newSignal = JSON.parse(event.data);
          setSignals((prev) => [newSignal, ...prev]);
        } catch (err) {
          console.warn('Invalid WS message:', event.data);
        }
      };

      ws.onclose = () => {
        console.log('WebSocket disconnected — reconnecting in 3s');
        setConnected(false);
        setTimeout(connect, 3000);
      };

      ws.onerror = (err) => {
        console.warn('WebSocket error:', err);
        setConnected(false);
      };

      wsRef.current = ws;
    };

    connect();

    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, [fetchSignals]);

  return { signals, loading, error, connected, refetch: fetchSignals };
}

/**
 * Hook: fetch backtest summary from API.
 */
export function useBacktest() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchSummary = async () => {
      try {
        const resp = await fetch(`${API_BASE}/backtest/summary`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        setSummary(data);
      } catch (err) {
        console.error('Failed to fetch backtest summary:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchSummary();
  }, []);

  return { summary, loading, error };
}

/**
 * Hook: fetch a single signal by ID.
 */
export function useSignalDetail(id) {
  const [signal, setSignal] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!id) return;
    const fetchSignal = async () => {
      try {
        const resp = await fetch(`${API_BASE}/signals/${id}`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        setSignal(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchSignal();
  }, [id]);

  return { signal, loading, error };
}
