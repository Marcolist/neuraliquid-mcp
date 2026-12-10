"""Exercise the actual stdio MCP server against an in-process x402 merchant."""
import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import httpx
from eth_account import Account
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from x402.http.utils import decode_payment_signature_header, encode_payment_required_header
from x402.schemas import PaymentRequired, PaymentRequirements, ResourceInfo

import agent_purchase as pay

ROW = {"token": "BTC", "direction": "long", "time": "2000-01-01T00:00:00Z"}
TOKEN = "b" * 64
STATUS = "/api/v1/x402/payments/synthetic"


def fixture_server():
    import neuraliquid_mcp as app

    root = Path(os.environ["FIXTURE_DIR"])
    duration = int(os.environ["FIXTURE_SECONDS"])
    retry = int(os.environ["FIXTURE_RETRY"])

    def merchant(request):
        assert request.url.host == "futurecast.ml85.xyz"
        if request.url.path == pay.SNAPSHOT and "PAYMENT-SIGNATURE" not in request.headers:
            kind = "quote"
            terms = PaymentRequirements(scheme="exact", network=pay.NETWORK, asset=pay.USDC,
                pay_to=pay.RECIPIENT, amount="50000", max_timeout_seconds=300,
                extra={"name": "USD Coin", "version": "2", "assetTransferMethod": "eip3009"})
            offer = PaymentRequired(resource=ResourceInfo(url=pay.ORIGIN + pay.SNAPSHOT), accepts=[terms])
            response = httpx.Response(402, headers={"PAYMENT-REQUIRED": encode_payment_required_header(offer)})
        elif request.url.path == STATUS + "/ack":
            assert request.headers["Authorization"] == "Bearer " + TOKEN
            assert json.loads(request.content)["digest"] == "d" * 64
            kind, response = "ack", httpx.Response(200, json={"status": "acknowledged"})
        else:
            receipt = {"status_url": STATUS, "access_token": TOKEN}
            if request.url.path == pay.SNAPSHOT:
                kind = "signed"
                auth = decode_payment_signature_header(request.headers["PAYMENT-SIGNATURE"])
                assert int(auth.payload["authorization"]["value"]) == 50000
                with (root / "start").open("x") as f:
                    f.write(str(time.monotonic()))
            else:
                assert request.url.path == STATUS and request.headers["Authorization"] == "Bearer " + TOKEN
                assert "PAYMENT-SIGNATURE" not in request.headers
                kind = "poll"
            if time.monotonic() - float((root / "start").read_text()) < duration:
                response = httpx.Response(202, headers={"Retry-After": str(retry), "Location": STATUS},
                                          json={**receipt, "status": "pending"})
            else:
                response = httpx.Response(200, json={**receipt, "status": "confirmed",
                                                     "expires_in": 86399, "data": {"signals": [ROW]},
                            "delivery_receipt": {"digest": "d" * 64, "rows": 1, "newest": 946684800, "proof": "c" * 64}})
        with (root / "audit").open("a") as f:
            f.write(json.dumps([kind, response.status_code, os.getpid(), time.monotonic()]) + "\n")
        return response

    original = httpx.AsyncClient
    def client(**kwargs):
        return original(**kwargs, transport=httpx.MockTransport(merchant))

    with patch.object(app.httpx, "AsyncClient", client):
        app.main()


@asynccontextmanager
async def session(env):
    params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).resolve()), "fixture"], env=env)
    async with stdio_client(params) as (reader, writer), ClientSession(reader, writer) as client:
        await client.initialize()
        yield client


class RestartTest(unittest.IsolatedAsyncioTestCase):
    async def test_restart_during_finality(self):
        await self.check_recovery(offline_until_final=False)

    async def test_restart_after_offline_wait(self):
        await self.check_recovery(offline_until_final=True)

    async def check_recovery(self, *, offline_until_final):
        duration = int(os.getenv("TEST_SNAPSHOT_WAIT_SECONDS", "3"))
        retry = 15 if duration >= 60 else 1
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            key, snapshot = root / "fixture-key", root / "snapshot"
            key.touch(mode=0o600)
            key.write_text(Account.create().key.hex())
            env = {"FIXTURE_DIR": directory, "FIXTURE_SECONDS": str(duration), "FIXTURE_RETRY": str(retry),
                   "NEURALIQUID_SNAPSHOT_FILE": str(snapshot)}
            funded = {**env, "NEURALIQUID_BUYER_KEY_FILE": str(key), "NEURALIQUID_MAX_USDC": "0.05",
                      "NEURALIQUID_ENABLE_PURCHASE": "1"}
            async with session(funded) as first:
                response = await first.call_tool("buy_or_resume_btc_eth_snapshot", {})
                self.assertFalse(response.isError, response.content)
                self.assertEqual(json.loads(response.content[0].text)["status"], "pending")
            key.unlink()
            self.assertEqual(json.loads(snapshot.read_text())["token"], TOKEN)
            if offline_until_final:
                await asyncio.sleep(duration)
                self.assertEqual(len((root / "audit").read_text().splitlines()), 2)
            async with session(env) as second:
                deadline = time.monotonic() + duration + retry + 15
                while not json.loads(snapshot.read_text()).get("confirmed"):
                    self.assertLess(time.monotonic(), deadline, "restarted MCP did not retrieve the paid data")
                    await asyncio.sleep(0.2 if duration < 60 else 1)
                result = await second.call_tool("buy_or_resume_btc_eth_snapshot", {})
                self.assertFalse(result.isError, result.content)
                self.assertEqual(json.loads(result.content[0].text)["signals"], [ROW])
                self.assertNotIn(TOKEN, result.content[0].text)
            audit = [json.loads(line) for line in (root / "audit").read_text().splitlines()]
            self.assertEqual([r[0] for r in audit if r[0] != "poll"], ["quote", "signed"])
            first_pid = audit[0][2]
            polls = [r for r in audit if r[0] == "poll"]
            self.assertTrue(polls and all(r[2] != first_pid for r in polls))
            self.assertEqual([r[1] for r in polls].count(200), 1)
            self.assertGreaterEqual(polls[-1][3] - audit[1][3], duration - 0.05)
            for a, b in zip(audit[1:], audit[2:]):
                self.assertGreaterEqual(b[3] - a[3], retry - 0.05)
            if duration >= 60:
                print(f"Verified {polls[-1][3] - audit[1][3]:.1f}s, two MCP processes, "
                      f"offline until final: {offline_until_final}, one test signature, "
                      f"{len(polls)} bearer polls, one delivered snapshot.")


if __name__ == "__main__":
    if sys.argv[1:] == ["fixture"]:
        fixture_server()
    else:
        unittest.main()
