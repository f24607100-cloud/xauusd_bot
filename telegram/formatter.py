"""
Format signal data into Telegram MarkdownV2 message cards.
"""

import re


def _escape_md(text: str) -> str:
    """Escape special MarkdownV2 characters."""
    special = r"_*[]()~`>#+-=|{}.!"
    return re.sub(f"([{re.escape(special)}])", r"\\\1", str(text))


def _format_price(price: float) -> str:
    """Format price with comma separator and MarkdownV2 escaping."""
    return _escape_md(f"{price:,.2f}")


def format_signal_card(signal: dict) -> str:
    """
    Format a signal into a Telegram MarkdownV2 message card.

    Args:
        signal: Signal output dict from the publisher agent.

    Returns:
        MarkdownV2 formatted string.
    """
    direction = signal.get("direction", "no_trade")

    if direction == "no_trade":
        return _format_no_trade(signal)

    # Direction badge
    if direction == "long":
        emoji = "🟢"
        dir_text = "LONG"
    else:
        emoji = "🔴"
        dir_text = "SHORT"

    entry = _format_price(signal.get("entry", 0))
    sl = _format_price(signal.get("stop_loss", 0))
    tp = _format_price(signal.get("take_profit", 0))
    rr = _escape_md(f"{signal.get('rr_ratio', 0):.1f}")
    confidence = int(signal.get("confidence_score", 0) * 100)
    setup = _escape_md(signal.get("key_levels", {}).get("smc_setup", "N/A"))
    macro = _escape_md(signal.get("key_levels", {}).get("macro_factor", "N/A"))
    risk_note = _escape_md(signal.get("key_levels", {}).get("risk_note", "N/A"))

    headline = _escape_md(signal.get("telegram_headline", f"GOLD {dir_text}"))
    separator = _escape_md("─────────────────────────────")

    return (
        f"{emoji} *XAU/USD {_escape_md(dir_text)}* \\| {_escape_md(setup)} \\| {rr}R\n"
        f"{separator}\n"
        f"📍 Entry:      {entry}\n"
        f"🛡 Stop Loss:  {sl}\n"
        f"🎯 Take Profit: {tp}\n"
        f"{separator}\n"
        f"📊 Confidence: {_escape_md(str(confidence))}%\n"
        f"🌍 Macro:      {macro}\n"
        f"⚡ Setup:      {setup}\n"
        f"⚠️ Risk note:  {risk_note}\n"
        f"{separator}\n"
        f"🤖 _Multi\\-agent consensus signal_"
    )


def _format_no_trade(signal: dict) -> str:
    """Format a no-trade signal card."""
    confidence = int(signal.get("confidence_score", 0) * 100)
    summary = _escape_md(signal.get("summary", "Insufficient confluence"))

    return (
        f"⚪ *XAU/USD — NO TRADE*\n"
        f"Agents voted: insufficient confluence \\({_escape_md(str(confidence))}%\\)\n"
        f"{summary}"
    )
