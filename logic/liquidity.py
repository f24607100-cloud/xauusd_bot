import numpy as np
from typing import List, Dict, Optional

def find_pivots(highs: List[float], lows: List[float], window: int = 3) -> Dict[str, List[int]]:
    """Find local highs and lows (pivots)."""
    pivot_highs = []
    pivot_lows = []
    
    for i in range(window, len(highs) - window):
        if highs[i] == max(highs[i-window : i+window+1]):
            pivot_highs.append(i)
        if lows[i] == min(lows[i-window : i+window+1]):
            pivot_lows.append(i)
            
    return {"highs": pivot_highs, "lows": pivot_lows}

def detect_liquidity_levels(candles: List[Dict], threshold: float = 0.5) -> Dict[str, List[float]]:
    """Identify Equal Highs (EQH) and Equal Lows (EQL)."""
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]
    pivots = find_pivots(highs, lows)
    
    eqh = []
    eql = []
    
    # Check for Equal Highs
    p_highs = [highs[i] for i in pivots["highs"]]
    for i in range(len(p_highs)):
        for j in range(i + 1, len(p_highs)):
            if abs(p_highs[i] - p_highs[j]) <= threshold:
                eqh.append(max(p_highs[i], p_highs[j]))
                
    # Check for Equal Lows
    p_lows = [lows[i] for i in pivots["lows"]]
    for i in range(len(p_lows)):
        for j in range(i + 1, len(p_lows)):
            if abs(p_lows[i] - p_lows[j]) <= threshold:
                eql.append(min(p_lows[i], p_lows[j]))
                
    return {"eqh": list(set(eqh)), "eql": list(set(eql))}

def detect_sweep(candles: List[Dict], levels: Dict[str, List[float]]) -> Dict[str, bool]:
    """Detect if the last candle swept any liquidity levels."""
    if not candles:
        return {"sweep_high": False, "sweep_low": False}
        
    last_candle = candles[-1]
    sweep_high = False
    sweep_low = False
    
    # A sweep happens if the wick goes through a level but the close is back inside
    for level in levels["eqh"]:
        if last_candle["high"] > level and last_candle["close"] < level:
            sweep_high = True
            break
            
    for level in levels["eql"]:
        if last_candle["low"] < level and last_candle["close"] > level:
            sweep_low = True
            break
            
    return {"sweep_high": sweep_high, "sweep_low": sweep_low}
