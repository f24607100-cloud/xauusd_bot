import { useState, useEffect } from 'react';

export function usePortfolio() {
    const [portfolio, setPortfolio] = useState({
        active_trades: 0,
        total_pnl: 0,
        starting_balance: 10000,
        current_balance: 10000
    });
    const [trades, setTrades] = useState([]);
    const [loading, setLoading] = useState(true);

    const fetchPortfolio = async () => {
        try {
            const [summaryRes, activeRes] = await Promise.all([
                fetch('http://localhost:8000/api/v1/portfolio/summary'),
                fetch('http://localhost:8000/api/v1/portfolio/active')
            ]);
            
            if (summaryRes.ok && activeRes.ok) {
                const summary = await summaryRes.json();
                const active = await activeRes.json();
                setPortfolio(summary);
                setTrades(active);
            }
        } catch (err) {
            console.error("Failed to fetch portfolio:", err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchPortfolio();
        const interval = setInterval(fetchPortfolio, 10000); // Update every 10s
        return () => clearInterval(interval);
    }, []);

    return { portfolio, trades, loading, refresh: fetchPortfolio };
}
