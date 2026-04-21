import React, { useEffect, useRef } from 'react';
import { createChart, CandlestickSeries } from 'lightweight-charts';

const MarketChart = () => {
    const chartContainerRef = useRef();

    useEffect(() => {
        if (!chartContainerRef.current) return;

        let chart;
        try {
            chart = createChart(chartContainerRef.current, {
                layout: {
                    background: { color: 'transparent' },
                    textColor: '#d1d4dc',
                },
                width: chartContainerRef.current.clientWidth,
                height: 400,
            });

            const candlestickSeries = chart.addSeries(CandlestickSeries, {
                upColor: '#26a69a', downColor: '#ef5350',
                borderVisible: false, wickUpColor: '#26a69a', wickDownColor: '#ef5350',
            });

            fetch('http://localhost:8000/api/v1/market/candles')
                .then(res => res.json())
                .then(data => {
                    if (!Array.isArray(data)) return;
                    
                    const formattedData = data.map(d => {
                        try {
                            const timeStr = String(d.time || '').replace(' ', 'T');
                            const timestamp = Math.floor(new Date(timeStr).getTime() / 1000);
                            return {
                                time: isNaN(timestamp) ? Math.floor(Date.now() / 1000) : timestamp,
                                open: Number(d.open),
                                high: Number(d.high),
                                low: Number(d.low),
                                close: Number(d.close)
                            };
                        } catch (e) {
                            return null;
                        }
                    }).filter(d => d !== null).sort((a, b) => a.time - b.time);

                    if (formattedData.length > 0) {
                        candlestickSeries.setData(formattedData);
                    }
                })
                .catch(err => console.error("Chart data fetch error:", err));

            const handleResize = () => {
                chart.applyOptions({ width: chartContainerRef.current.clientWidth });
            };

            window.addEventListener('resize', handleResize);

            return () => {
                window.removeEventListener('resize', handleResize);
                chart.remove();
            };
        } catch (e) {
            console.error("Chart initialization error:", e);
        }
    }, []);

    return <div ref={chartContainerRef} style={{ marginBottom: '24px' }} />;
};

export default MarketChart;
