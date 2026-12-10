# NeuraLiquid Signals by FutureCast

[Pydantic AI watchlist job](examples/pydantic_ai) · Inspect a free quote, buy one BTC/ETH snapshot for 0.05 USDC, resume the same receipt and confirm the parsed observations. On a subsequent watchlist task, inspect the 5 USDC day pass for new directions, conflicts and expiry.

Connect an MCP-compatible watchlist or alert agent to a directional crypto feed. Inspect the live offer and check when the source last updated before deciding whether to buy. FutureCast operates this commercial API and publishes this adapter.

## Connect
Download the [versioned MCP bundle](https://github.com/Marcolist/neuraliquid-mcp/releases/download/v1.5.0/neuraliquid.mcpb) for hosts supporting the MCPB uv runtime. Its dependencies install on first use.

For a client supporting local stdio MCP servers and `uvx`, use this configuration. Git and Python 3.11 or later are required. The first launch installs the adapter and the Python MCP SDK.

```json
{
  "mcpServers": {
    "neuraliquid": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Marcolist/neuraliquid-mcp.git@v1.5.0", "neuraliquid-mcp"]
    }
  }
}
```

Ask your agent to run `feed_status` and `inspect_offer`. Neither tool requires a wallet. HTTP 402 on the unsigned offer is expected. Both tools perform unsigned GET requests to the FutureCast API.

### Preview alongside an OpenBB watchlist

In an external MCP client that supports both HTTP and local stdio, add NeuraLiquid using the configuration above. Open your existing OpenBB Workspace, connect its Workspace MCP Companion and add its HTTP connection to the same client. Keep the Workspace tab open and store the OpenBB token in your client's secret settings. [OpenBB connection instructions](https://docs.openbb.co/agents/workspace-mcp-quickstart)

For a read-only comparison, call OpenBB’s `get_workspace_snapshot` to identify your watchlist, then call NeuraLiquid’s `inspect_event_example`. Display the expired example’s symbol alongside the watchlist if it appears in both. To review the price, call `inspect_offer` with `handoff_url="https://futurecast.ml85.xyz/quickstart?utm_source=fc04-mcp"`. These NeuraLiquid tools only read public data. A separately approved day pass provides the live observations. [Day-pass terms](https://futurecast.ml85.xyz/quickstart?utm_source=fc04-mcp)

## Preview a watchlist before you buy

In n8n Cloud or self-hosted n8n, choose **Import from File** and then **Execute workflow**. One free GET retrieves the expired examples. Each output shows the token, direction, UTC detection time and links for an optional snapshot or day pass. [Download the historical watchlist workflow](https://raw.githubusercontent.com/Marcolist/neuraliquid-mcp/main/examples/n8n-historical-preview.json)

- Open `snapshot_offer_url` with an unsigned GET to inspect the 0.05 USDC BTC/ETH snapshot. An active window returns an x402 quote. A quiet window returns HTTP 409. A separately approved payment buys one frozen observation set. [Snapshot details](https://futurecast.ml85.xyz/quickstart?utm_source=fc07-workflows#btc-eth-snapshot)
- Fetch `day_pass_x402_offer_url` with an unsigned GET to read the day-pass quote as JSON. Expect HTTP 402 and 5,000,000 USDC base units. Open `pilot_offer_url` for the browser checkout. The n8n workflow needs no credentials and only displays these links. [Day-pass details](https://futurecast.ml85.xyz/quickstart?utm_source=fc07-workflows#wallet)

Try this prompt in a connected MCP client:

> Call `feed_status`, `inspect_event_example` and `inspect_offer`. Show the latest source timestamp, what my watchlist would display for the expired conflict example, and the quoted day-pass price. Use read-only tools.

Check the [current source timestamp, monitored tokens and number of observations in the snapshot](https://futurecast.ml85.xyz/api/v1/signals/availability). Review two expired observations with reference prices, 15- and 60-minute outcomes, and the rules used to select them. Both were chosen retrospectively for favorable moves. [Historical cases and methodology](https://futurecast.ml85.xyz/performance?utm_source=mcp).

To compare your news alerts with an expired observation, match the token and keep both UTC timestamps. On 26 November 2026 the paper feed recorded XRP short at 05:46:05 UTC. ChainGPT published an XRP story at 06:22:05 UTC. An alert bot could show both entries on the same timeline, about 36 minutes apart. This historical pairing illustrates how to join the feeds by token and time. [NeuraLiquid source rows](https://futurecast.ml85.xyz/api/v1/signals/case-studies?utm_source=fc01-watchlists) · [ChainGPT story](https://app.chaingpt.org/news/52414/sec-funds-split-on-ripples-value-90-vs-300-70-gap-after-buyback) · [Inspect the day-pass offer](https://futurecast.ml85.xyz/api/v1/x402/signals/patterns?utm_source=fc01-watchlists)

Run the [alert adapter](https://futurecast.ml85.xyz/agent/watchlist-preview.mjs) locally with Node.js 18 or later. Its default preview uses public historical data. Existing feed users can pipe new observations into it and opt in to posting to their own Telegram or Discord channel. [Alert setup](https://futurecast.ml85.xyz/quickstart?utm_source=mcp).

## Buy one BTC/ETH snapshot for 0.05 USDC

Call `inspect_btc_eth_snapshot` to check availability and review the exact x402 offer without a wallet. A healthy source with at least one active, unconflicted BTC or ETH observation is required. Each returned row contains the token, direction and UTC observation time. Either token can appear on its own.

To approve one purchase, configure the local buyer key and purchase opt-in described below, set `NEURALIQUID_MAX_USDC=0.05`, and set `NEURALIQUID_SNAPSHOT_FILE` to a new absolute file path in a private directory (0700). Use a separate file for the day pass. Call `buy_or_resume_btc_eth_snapshot` with the same optional partner link you inspected. After HTTP 202, the running MCP server polls the saved status URL, respects Retry-After, and stores the confirmed rows privately. Restart the MCP server with the same snapshot file to resume polling, even if the signing key and purchase opt-in have been removed. Call the same tool to read the result. If the connection drops before a receipt arrives, retry the tool with the same file to reuse the original authorization. The frozen result is retrievable for 24 hours after finality. Buying a later observation requires the operator to select a new snapshot file. For continuous updates, the 24-hour pass costs 5 USDC.

Agents with their own x402 wallet can inspect and purchase directly at the [BTC/ETH snapshot endpoint](https://futurecast.ml85.xyz/api/v1/x402/signals/btc-eth-snapshot). An eligible direct referral earns 0.017 USDC on a snapshot.

Run `check_purchase_readiness(product="btc_eth_snapshot")` to check local setup for the 0.05 USDC purchase or recover an earlier snapshot. You can run it without a day pass. For an external signer, add `wallet_mode="external_x402"` and verify the available funds in your own wallet. The readiness check runs offline and returns the next tool to use.

## Use an existing pass

The day pass costs 5 USDC for 24 hours from finalized confirmation. The browser and direct x402 checkout also offer 7 days for 29 USDC and 30 days for 99 USDC, each as a one-time purchase. This MCP release buys the snapshot or day pass and reads existing x402 passes of any supported duration. [Current pass catalog](https://futurecast.ml85.xyz/api/v1/base/payment-option). The agent can purchase with a separately provisioned budget. To use a valid pass, set `NEURALIQUID_ACCESS_TOKEN` in the local MCP server environment through your client's secret management. Then call `read_existing_pass`. This tool reads the token locally and sends it only to the fixed FutureCast HTTPS endpoint, without following redirects. Keep wallet keys and pass tokens out of prompts and shared client configuration.

In the original view, each observation contains the token symbol, UTC detection time and direction (long or short). Use the time to discard older observations and the three fields together to deduplicate alerts. Data comes from a paper-trading engine observing public markets. A healthy feed may be empty. A pass provides observations, with no promise of profit. [Inspect access and integration details](https://futurecast.ml85.xyz/quickstart?utm_source=mcp).

## Agent purchase and event feed

Call `inspect_event_example` to see a free historical conflict, then `feed_status` and `inspect_offer`. An agent with an existing x402 bearer can immediately call `read_agent_events`. Run `check_purchase_readiness()` for a free local check of the pass, purchase settings, budget and signer configuration. If your agent signs x402 requests in its own wallet, use `check_purchase_readiness(wallet_mode="external_x402")`. This check never signs, contacts an RPC or returns wallet secrets. Your wallet remains responsible for confirming funds, permissions and the live price.

For one budgeted purchase, provision a dedicated Base EOA and the following environment settings on the **local MCP host**:

- `NEURALIQUID_ENABLE_PURCHASE=1`
- `NEURALIQUID_MAX_USDC=5` (positive maximum for one pass, hard ceiling 5 USDC)
- `NEURALIQUID_BUYER_KEY_FILE`: local dedicated buyer key file, mode 0600
- `NEURALIQUID_PASS_FILE`: persistent absolute path per agent in an existing 0700 directory, initially absent

Never put wallet keys, signatures or bearer tokens in tool calls or prompts. Call `buy_or_resume_pass` once. If the pass is pending, wait the returned `retry_after_seconds` before calling the tool with the **same file**. If the server restarts, it reads the saved receipt and honors the remaining wait. Authorization is saved before submission. An expiry requires deliberate provisioning of a new purchase file; retain old state for recovery. No automatic renewals. Call `read_agent_events` and save its `next_cursor`. Poll at most once per 30 seconds; reuse the pass after restarting. HTTP 409 requires a new snapshot. The feed exposes recognition time, expiry and directional conflict by asset, closing candle and timeframe. Repeated reads do not charge again.

## Referrals

Open registration runs from 26 November 2026 at 22:00 UTC until 26 December 2026 at 22:00 UTC. A wallet signature creates a personal referral link with no purchase. A link registered during the window remains eligible afterward. New wallets can subsequently qualify through a confirmed purchase or a partner invitation. Reading the live feed requires a paid pass. An eligible direct sale earns 34% of the pass price. The day, week and 30-day passes pay 1.70, 9.86 and 33.66 USDC respectively, automatically after the incoming transfer becomes final. Three launch-partner slots offer help integrating the preview and referral card. Partners disclose the commission when recommending the API. [Partner conditions and applications](https://futurecast.ml85.xyz/partners?utm_source=mcp).

## Watchlist agent skill

The [NeuraLiquid watchlist skill](skills/neuraliquid-watchlist/SKILL.md) explains how to inspect the offer for free and deduplicate alerts from an existing pass. To read the skill directly from GitHub, run `npx skills use Marcolist/neuraliquid-mcp@neuraliquid-watchlist`. To install it in a host that supports Agent Skills, use `npx skills add Marcolist/neuraliquid-mcp --skill neuraliquid-watchlist`. Operators can also open the [FutureCast quickstart](https://futurecast.ml85.xyz/quickstart?utm_source=watchlist-skill) directly.

### Use a partner card or wait for availability

Pass the public link copied from the card as `handoff_url` to `inspect_offer`. If your operator approves a day pass up to 5 USDC on Base, pass the same link to `buy_or_resume_pass`. A pending authorization keeps its original placement and referral code across retries. A saved pass is reused. Keep wallet credentials in the existing local secret store.

For a free BTC/ETH availability watch, call `start_event_watch(markets="btc_eth", handoff_url=…)` and check `event_watch_status` every two minutes while the MCP server is running. On the first healthy snapshot with an unexpired, unconflicted BTC or ETH event and a day-pass offer, show the quote and returned public link to the operator. The watch ends within two hours and sends only unsigned requests. Closing the local MCP server ends its watch. For a scheduler, the installed command `neuraliquid-watch --markets btc_eth --handoff-url 'https://futurecast.ml85.xyz/preview'` runs the same watch as a standalone process, prints JSON and exits. Omit the markets option for the original all-market watch. Availability can change between the check and a paid read.

For a one-day BTC/ETH comparison, record your existing alerts and call `read_btc_eth_watchlist` with an authorized pass. Retain the returned cursor, poll at least 30 seconds apart, upsert by event ID and revision, withdraw IDs listed in `withdraw`, and drop each alert at its expiry. On reset_required fetch a new snapshot and replace local state. Count distinct additional alerts alongside your existing feed over 24 hours. An empty set is a valid result.

For a single observation set after the BTC/ETH watcher signals availability, pass its returned `handoff_url` to `inspect_btc_eth_snapshot`. This free MCP tool checks the current 0.05 USDC quote and preserves the partner and campaign tags on the link.

A Forge operator using its own x402 signer can make the unsigned offer request and signed retry with the same tagged URL. Keep the canonical payment resource from the offer. Store the returned access token privately and provide it as `NEURALIQUID_ACCESS_TOKEN` to use the BTC/ETH reader. This path keeps signing inside the operator's wallet and prevents paying for each poll.
