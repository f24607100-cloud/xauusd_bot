import asyncio
import logging
from backtest.outcome_tracker import check_pending_outcomes

logging.basicConfig(level=logging.INFO)

async def main():
    print("🚀 Triggering Manual Outcome Validation...")
    await check_pending_outcomes()
    print("✅ Validation Cycle Complete.")

if __name__ == "__main__":
    asyncio.run(main())
