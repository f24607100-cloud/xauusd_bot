"""
Send beautiful Discord embeds via Webhooks.
"""

import logging
import httpx
from config.settings import settings

logger = logging.getLogger(__name__)

async def send_discord_signal(signal_data: dict) -> bool:
    """
    Format and send a signal card to the configured Discord webhook.
    """
    if not settings.DISCORD_WEBHOOK_URL:
        logger.warning("Discord Webhook URL not set — skipping send")
        return False

    direction = signal_data.get("direction", "no_trade").upper()
    
    # Define color (Green for LONG, Red for SHORT)
    color = 0x2ECC71 if direction == "LONG" else 0xE74C3C
    if direction == "NO_TRADE":
        color = 0x95A5A6

    # Build fields
    fields = [
        {"name": "📍 Entry", "value": f"**{signal_data.get('entry', 0.0):,.2f}**", "inline": True},
        {"name": "🛡️ Stop Loss", "value": f"**{signal_data.get('stop_loss', 0.0):,.2f}**", "inline": True},
        {"name": "🎯 Take Profit", "value": f"**{signal_data.get('take_profit', 0.0):,.2f}**", "inline": True},
        {"name": "📊 Confidence", "value": f"{int(signal_data.get('confidence_score', 0.0) * 100)}%", "inline": True},
        {"name": "⚖️ Risk/Reward", "value": f"{signal_data.get('rr_ratio', 0.0):.1f}R", "inline": True},
        {"name": "⚡ Setup", "value": signal_data.get("key_levels", {}).get("smc_setup", "N/A"), "inline": True},
    ]

    payload = {
        "embeds": [
            {
                "title": f"🏆 GOLD {direction} SIGNAL",
                "description": signal_data.get("risk_verdict", "Execution criteria met. Manage risk accordingly."),
                "color": color,
                "fields": fields,
                "footer": {"text": "🤖 XAU Intelligence • Multi-Agent consensus • Powered by GPT-4o"},
                "thumbnail": {"url": "https://cdn-icons-png.flaticon.com/512/2859/2859871.png"} # Gold icon
            }
        ]
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(settings.DISCORD_WEBHOOK_URL, json=payload)
            if response.status_code == 204:
                logger.info("Signal sent to Discord successfully")
                return True
            else:
                logger.error("Failed to send to Discord: %s - %s", response.status_code, response.text)
                return False
    except Exception as e:
        logger.error("Error sending Discord webhook: %s", e)
        return False
