"""Run with the Pydantic AI environment and NEURALIQUID_MCP_BIN in a separate MCP environment."""
import asyncio
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from watchlist import run_job, toolset


class IntegrationTest(unittest.IsolatedAsyncioTestCase):
    async def test_parsed_snapshot_acknowledged_after_pending(self):
        interpreter = Path(os.environ["NEURALIQUID_MCP_BIN"]).parent / "python"
        fixture = Path(__file__).resolve().parents[2] / "test_snapshot_restart.py"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            key = root / "synthetic-key"
            key.touch(mode=0o600)
            subprocess.run([str(interpreter), "-c",
                            "from eth_account import Account; import sys; "
                            "open(sys.argv[1], 'w').write(Account.create().key.hex())", str(key)], check=True)
            server = root / "fixture-server"
            server.write_text("#!/bin/sh\nexport FIXTURE_DIR=" + shlex.quote(directory) +
                              " FIXTURE_SECONDS=2 FIXTURE_RETRY=1\nexec " +
                              shlex.join([str(interpreter), str(fixture), "fixture"]) + "\n")
            server.chmod(0o700)
            env = dict(NEURALIQUID_MCP_BIN=str(server), NEURALIQUID_BUYER_KEY_FILE=str(key),
                       NEURALIQUID_ENABLE_PURCHASE="1", NEURALIQUID_MAX_USDC="0.05",
                       NEURALIQUID_SNAPSHOT_FILE=str(root / "state.json"))
            with patch.dict(os.environ, env):
                async with toolset() as tools:
                    first = await run_job(tools, "recurring-offer")
                    self.assertEqual(first["status"], "snapshot_first")
                    received = await asyncio.wait_for(run_job(tools, "snapshot"), timeout=60)
                    self.assertEqual(received["merchant_receipt"], "acknowledged")
                    self.assertEqual(received["signals"][0]["token"], "BTC")
                    self.assertNotIn("access_token", received)
            audit = [json.loads(line) for line in (root / "audit").read_text().splitlines()]
            self.assertEqual([r[0] for r in audit if r[0] != "poll"], ["quote", "signed", "ack"])
            self.assertIn(202, [r[1] for r in audit])
            self.assertTrue(any(r[:2] == ["poll", 200] for r in audit))


if __name__ == "__main__":
    unittest.main()
