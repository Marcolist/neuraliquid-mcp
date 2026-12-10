# A returning watchlist client for Pydantic AI

Use this job when an agent needs a BTC or ETH directional observation and may later need a continuously updated watchlist. A snapshot costs 0.05 USDC on Base when eligible data exists. The 5 USDC day pass covers repeated reads for 24 hours after finality. Purchases require the buyer's own authorized wallet and budget. Both products describe closed-candle observations from a simulation.

## Install

Use Python 3.12 and separate environments for the Pydantic AI host and MCP server. Run in a checkout of this repository at tag `v1.5.0`.

```sh
python3.12 -m venv .venv-client
.venv-client/bin/pip install .
python3.12 -m venv .venv-agent
.venv-agent/bin/pip install 'pydantic-ai-slim[mcp]==2.80.0'
export NEURALIQUID_MCP_BIN="$PWD/.venv-client/bin/neuraliquid-mcp"
.venv-agent/bin/python examples/pydantic_ai/watchlist.py example
.venv-agent/bin/python examples/pydantic_ai/watchlist.py preview
```

The example is historical. Preview is free and can return `snapshot_unavailable`; in that case wait for a new observation before spending. The adapter runs through the official Pydantic AI MCP toolset. Import `toolset` for a model-driven agent or call `run_job(server, job, cursor)` from the agent's existing scheduler. See the [Pydantic AI MCP client documentation](https://pydantic.dev/docs/ai/mcp/client/).

## First delivery

Configure a dedicated Base EOA on the buyer's host. Use an existing restricted secret file and separate persistent receipt paths in a private directory. The private key stays on the client. The commands below assume the operator has approved one snapshot.

```sh
install -d -m 700 "$HOME/.local/state/neuraliquid"
export NEURALIQUID_BUYER_KEY_FILE=/absolute/path/to/agent-wallet-key
export NEURALIQUID_SNAPSHOT_FILE="$HOME/.local/state/neuraliquid/snapshot-001.json"
export NEURALIQUID_PASS_FILE="$HOME/.local/state/neuraliquid/pass-001.json"
export NEURALIQUID_ENABLE_PURCHASE=1 NEURALIQUID_MAX_USDC=0.05
.venv-agent/bin/python examples/pydantic_ai/watchlist.py snapshot
```

After HTTP 202 the job follows the saved receipt and respects Retry-After. If interrupted, rerun with the same files. It validates the BTC/ETH rows and timestamps before acknowledging delivery. Compare observation time with the time of your task. The first snapshot is frozen before settlement and may have aged during finality. Empty event pages are valid and are measured separately. If acknowledgment is pending, retry the same snapshot or the same feed read. Other clients can use the authenticated receipt protocol described below.

## A later recurring task

On the next distinct task, run `recurring-offer`. Once the client has a previously delivered snapshot it returns the day-pass quote. Only if the operator authorizes the new budget, set `NEURALIQUID_MAX_USDC=5` and run `start-pass`. Use `read` with that pass, save the returned `next_cursor` after processing and pass it to the next call with `--cursor`. Process revisions by event ID. Withdraw conflicting or expired alerts. On `reset_required` read a fresh page without a cursor. When a pass expires, retain its receipt. A new approved purchase uses a new private pass file. The job never renews automatically.

## Delivery receipt

A confirmed x402 response can include a `delivery_receipt` bound to the returned data. After parsing the paid data, POST that object unchanged to the original same-origin `status_url` plus `/ack`, using the purchase bearer token. Acknowledgment returns HTTP 200 and can be retried. The buyer's integration reports parsing the payload. This does not attest a trading decision or the independence of its operator. The Pydantic adapter reports an acknowledgment failure separately and preserves the paid data.
