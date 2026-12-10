"""Wallet-backed watchlist job for Pydantic AI. Preview is free."""
import argparse
import asyncio
from datetime import datetime
import json
import os

from fastmcp.client.transports import StdioTransport
from pydantic_ai.mcp import MCPToolset

ORIGIN = "https://futurecast.ml85.xyz"
SOURCE = "/quickstart?utm_source=pydantic-ai"
SETTINGS = ("NEURALIQUID_BUYER_KEY_FILE", "NEURALIQUID_PASS_FILE", "NEURALIQUID_SNAPSHOT_FILE",
            "NEURALIQUID_MAX_USDC", "NEURALIQUID_ENABLE_PURCHASE", "NEURALIQUID_ACCESS_TOKEN")


def toolset():
    env = {key: os.environ[key] for key in SETTINGS if key in os.environ}
    return MCPToolset(StdioTransport(command=os.getenv("NEURALIQUID_MCP_BIN", "neuraliquid-mcp"),
                                     args=[], env=env), id="neuraliquid", read_timeout=90)


def validate_page(page, product):
    if product == "snapshot":
        rows = page["signals"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("Missing BTC/ETH observations.")
        for row in rows:
            if row["token"] not in ("BTC", "ETH") or row["direction"] not in ("long", "short"):
                raise ValueError("Invalid snapshot row.")
            if datetime.fromisoformat(row["time"]).tzinfo is None:
                raise ValueError("Missing observation timezone.")
    else:
        if page["schema_version"] != 2 or not isinstance(page["next_cursor"], str) or not isinstance(page["events"], list):
            raise ValueError("Invalid event page.")
        for row in page["events"]:
            if not row["event_id"] or row["direction_status"] not in ("long", "short", "conflict"):
                raise ValueError("Invalid event.")
            for key in ("observed_at", "expires_at"):
                if datetime.fromisoformat(row[key]).tzinfo is None:
                    raise ValueError("Missing event timezone.")


async def call(server, name, args):
    result = await server.direct_call_tool(name, args)
    if isinstance(result, list) and len(result) == 1:
        result = result[0]
    if isinstance(result, str):
        result = json.loads(result)
    if not isinstance(result, dict):
        raise ValueError("Expected a JSON tool result.")
    return result


async def run_job(server, job, cursor=None):
    tags = {"handoff_url": ORIGIN + SOURCE}
    if job == "preview":
        return await call(server, "inspect_btc_eth_snapshot", tags)
    if job == "example":
        return await call(server, "inspect_event_example", {})
    if job in ("recurring-offer", "start-pass"):
        offer = await call(server, "inspect_recurring_watchlist", tags)
        if job == "recurring-offer" or offer["status"] != "recurring_offer":
            return offer
    if job in ("snapshot", "start-pass"):
        tool = "buy_or_resume_btc_eth_snapshot" if job == "snapshot" else "buy_or_resume_pass"
        while True:
            result = await call(server, tool, tags)
            if result["status"] != "pending":
                break
            await asyncio.sleep(max(1, result.get("retry_after_seconds", 15)))
        if result["status"] not in ("confirmed", "existing_pass_configured"):
            return result
    product = "snapshot" if job == "snapshot" else "pass"
    if product == "pass":
        result = await call(server, "read_agent_events", {"cursor": cursor} if cursor else {})
        if "events" not in result:
            return result
    validate_page(result, product)
    digest = result.pop("delivery_digest", None)
    if digest:
        try:
            ack = await call(server, "acknowledge_observations", {"product": product, "delivery_digest": digest})
            result["merchant_receipt"] = ack["status"]
        except Exception:
            # Delivery already succeeded. Preserve the data if its receipt cannot be posted.
            result["merchant_receipt"] = "ack_pending"
    else:
        result["merchant_receipt"] = "unavailable"
    return result


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", choices=("example", "preview", "snapshot", "recurring-offer", "start-pass", "read"))
    parser.add_argument("--cursor", help="Last successfully processed events-v2 cursor")
    args = parser.parse_args()
    async with toolset() as server:
        print(json.dumps(await run_job(server, args.job, args.cursor), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
