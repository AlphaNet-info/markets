"""
Central configuration for the AlphaNet-clone backend.

Primary data source is Hyperliquid's public `/info` REST API + public
websocket feed (no API key required — see `app/services/hyperliquid_client.py`).
This matches the real site's own "HYPERLIQUID MARKET METRICS" panel
labeling. A deterministic synthetic generator (`app/core/generator.py`)
is kept only as a last-resort fallback for when Hyperliquid is
unreachable, so the app never shows a blank page — but it is clearly
labeled as such via the `source` field on every response.
"""
from __future__ import annotations

from typing import Dict, TypedDict


class SymbolConfig(TypedDict):
    name: str
    # Fallback-only values, used exclusively when Hyperliquid is
    # completely unreachable (both the background poller AND the
    # on-demand retry fail). Real current/historical prices, open
    # interest, volume, funding and max leverage all come from
    # Hyperliquid at runtime and are NOT read from here in the normal
    # (live) path.
    fallback_start_price: float
    fallback_current_price: float
    fallback_volatility: float
    fallback_open_interest: float
    fallback_volume_24h: float
    fallback_max_leverage: int


# Tradable / selectable symbols (shown in the coin picker). These must be
# valid Hyperliquid perp tickers (see hyperliquid_client.py) — plain
# symbols like "BTC", not "BTC-PERP" or "BTC-USD".
SYMBOLS: Dict[str, SymbolConfig] = {
    "BTC": {
        "name": "Bitcoin",
        "fallback_start_price": 26_010.0,
        "fallback_current_price": 118_420.0,
        "fallback_volatility": 0.020,
        "fallback_open_interest": 1_240_000_000,
        "fallback_volume_24h": 482_600_000,
        "fallback_max_leverage": 25,
    },
    "ETH": {
        "name": "Ethereum",
        "fallback_start_price": 1_650.0,
        "fallback_current_price": 4_260.0,
        "fallback_volatility": 0.024,
        "fallback_open_interest": 612_000_000,
        "fallback_volume_24h": 305_400_000,
        "fallback_max_leverage": 20,
    },
    "SOL": {
        "name": "Solana",
        "fallback_start_price": 24.0,
        "fallback_current_price": 172.0,
        "fallback_volatility": 0.030,
        "fallback_open_interest": 198_000_000,
        "fallback_volume_24h": 141_200_000,
        "fallback_max_leverage": 15,
    },
    "DOGE": {
        "name": "Dogecoin",
        "fallback_start_price": 0.062,
        "fallback_current_price": 0.21,
        "fallback_volatility": 0.033,
        "fallback_open_interest": 54_000_000,
        "fallback_volume_24h": 61_500_000,
        "fallback_max_leverage": 10,
    },
}

# Fallback anchors for SPX/XAU ONLY used if the live stooq fetch in
# macro_client.py fails entirely. Approximate, illustrative — not a
# substitute for a real feed; the API labels these `source: "synthetic"`
# whenever this path is used.
MACRO_FALLBACK: Dict[str, SymbolConfig] = {
    "SPX": {
        "name": "S&P 500",
        "fallback_start_price": 4_450.0,
        "fallback_current_price": 5_950.0,
        "fallback_volatility": 0.009,
    },
    "XAU": {
        "name": "Gold",
        "fallback_start_price": 1_930.0,
        "fallback_current_price": 2_650.0,
        "fallback_volatility": 0.007,
    },
}

# Full candidate list for the correlation panel: tradable symbols plus a
# couple of macro reference assets (mirrors the SPX / XAU rows on the
# real site's correlation widget). The base symbol is excluded from its
# own panel; the remaining top 5 (by config order) are shown. BTC/ETH/SOL/
# DOGE correlations are computed from real Hyperliquid candle history;
# SPX/XAU come from a best-effort macro data fetch (see macro_client.py)
# and fall back to a synthetic estimate (clearly labeled) if unavailable.
CORRELATION_REFERENCE_ASSETS = ["BTC", "ETH", "SOL", "DOGE", "SPX", "XAU"]

# Target correlation coefficients vs. the base symbol, used ONLY to seed
# the synthetic fallback correlation model (i.e. when real candle history
# isn't available for one/both sides). Approximate/symmetric.
BASE_CORRELATION_TARGETS: Dict[str, float] = {
    "BTC": 0.84,
    "ETH": 0.84,
    "SOL": 0.79,
    "DOGE": 0.71,
    "SPX": 0.31,
    "XAU": 0.12,
}

RANGE_DAYS = {
    "1M": 30,
    "3M": 90,
    "1Y": 365,
    "ALL": 365 * 3,
}

# --- Hyperliquid public API (no key required) ---
# Verified against https://hyperliquid.gitbook.io/hyperliquid-docs (2026-08).
HYPERLIQUID_INFO_URL = "https://api.hyperliquid.xyz/info"
HYPERLIQUID_WS_URL = "wss://api.hyperliquid.xyz/ws"

# --- Macro reference data (SPX / XAU), best-effort, no key required ---
# stooq.com's CSV download endpoint (used for years by pandas-datareader's
# StooqDailyReader). Unauthenticated and free, but not an SLA'd API —
# macro_client.py treats any failure/malformed response as "unavailable"
# and falls back to MACRO_FALLBACK above rather than erroring.
STOOQ_CSV_URL = "https://stooq.com/q/d/l/"
STOOQ_TICKERS = {"SPX": "^spx", "XAU": "xauusd"}

# How often the background loops refresh each piece of state. Kept well
# under Hyperliquid's published rate limit (1200 weight/min per IP;
# metaAndAssetCtxs costs 20 — polling every 8s is ~7.5 calls/min, trivial
# headroom even with several instances sharing an IP).
ASSET_CTX_POLL_INTERVAL_S = 8
CANDLE_REFRESH_INTERVAL_S = 5 * 60
MACRO_REFRESH_INTERVAL_S = 6 * 60 * 60
WS_RECONNECT_MIN_BACKOFF_S = 1
WS_RECONNECT_MAX_BACKOFF_S = 30

# A price/asset-ctx snapshot older than this is considered stale and the
# API will report source="synthetic" rather than serve possibly-outdated
# "live" data silently.
STALE_AFTER_S = 60

# Cache TTL for the on-demand candle fetch fallback path (cold cache / a
# symbol not yet warmed by the background refresh loop).
PRICE_HISTORY_TTL = 60 * 5

# --- "About {symbol}" editorial copy ---------------------------------
# Static, hand-written reference content (not a live/synthetic market
# data field — there's no upstream API for this on the real site either;
# it's maintained copy, same as alphanet.global's own about blurbs).
# Kept in the backend (not hardcoded in the frontend) so it's still
# centrally editable and consistently served through the same
# {code,msg,data} envelope as everything else.
ABOUT_CONTENT: Dict[str, dict] = {
    "BTC": {
        "paragraphs": [
            "Bitcoin is a fixed-supply, proof-of-work digital commodity and the most liquid crypto asset by a wide margin. Its price is driven by macro liquidity, ETF and treasury flows, and the four-year issuance cycle rather than by cash flows, which makes it behave like a high-beta duration asset with no coupon.",
            "For a systematic trader BTC is the easiest market in crypto to size in and the hardest to beat. Spreads are tight enough that models can trade frequently, but the trend is well covered by every participant, so edge comes from timing exposure rather than from direction alone.",
        ],
        "factors": [
            {
                "title": "Macro liquidity and real rates",
                "description": "The dominant driver since the ETF complex opened Bitcoin to allocators.",
            },
            {
                "title": "ETF and treasury flows",
                "description": "Persistent, price-insensitive bid or offer that shows up in basis.",
            },
            {
                "title": "Perp funding and leverage",
                "description": "Crowded positioning produces the liquidation cascades models trade.",
            },
            {
                "title": "Halving and issuance cycle",
                "description": "Slow-moving, but sets the multi-year regime models train against.",
            },
        ],
    },
    "ETH": {
        "paragraphs": [
            "Ethereum is the largest smart-contract platform and the base settlement layer for most of DeFi, stablecoins, and tokenized assets. Its price reflects both a Bitcoin-correlated risk-asset beta and idiosyncratic drivers tied to network usage, staking yield, and the supply burned by transaction fees.",
            "For a systematic trader ETH offers deeper derivatives liquidity than any coin except BTC, with a more volatile, more mean-reverting profile — the staking yield and burn mechanics give it a genuine carry component that BTC lacks, which shows up in richer funding-rate dynamics.",
        ],
        "factors": [
            {
                "title": "BTC beta and risk-on flows",
                "description": "ETH still trades as a leveraged read on broader crypto risk appetite.",
            },
            {
                "title": "Staking yield and issuance",
                "description": "Post-Merge net issuance is state-dependent, feeding a real carry signal.",
            },
            {
                "title": "L2 and DeFi activity",
                "description": "Gas burn and on-chain usage swing the effective supply growth rate.",
            },
            {
                "title": "ETF and institutional flows",
                "description": "Spot ETF flows are smaller than BTC's but move price on quiet days.",
            },
        ],
    },
    "SOL": {
        "paragraphs": [
            "Solana is a high-throughput layer-1 optimized for low fees and fast finality, positioned as the venue of choice for on-chain trading, consumer apps, and memecoin speculation. Its price carries a higher beta than BTC or ETH and reacts sharply to shifts in retail on-chain activity.",
            "For a systematic trader SOL's liquidity is thinner and its volatility regime shifts faster than the majors, so models size positions more conservatively and lean harder on funding and open-interest signals to catch crowded-trade unwinds before they cascade.",
        ],
        "factors": [
            {
                "title": "On-chain trading and memecoin cycles",
                "description": "Retail speculative activity is the single largest swing factor.",
            },
            {
                "title": "Validator and network reliability",
                "description": "Outage history still gets priced in during stress periods.",
            },
            {
                "title": "Perp funding and leverage",
                "description": "Thinner books mean crowded positioning moves price faster than in BTC/ETH.",
            },
            {
                "title": "Ecosystem token unlocks",
                "description": "Scheduled unlocks across the SOL ecosystem periodically add sell pressure.",
            },
        ],
    },
    "DOGE": {
        "paragraphs": [
            "Dogecoin is the largest memecoin by market cap, with no roadmap-driven fundamental narrative — its price is set almost entirely by social attention, retail flow, and its correlation to BTC during broad risk-on/risk-off moves. Liquidity is meaningful but thinner and choppier than the majors.",
            "For a systematic trader DOGE behaves like a high-beta, high-noise satellite to BTC: trend signals work but need wider stops, and funding-rate extremes are a more reliable tell here than in BTC or ETH because retail leverage dominates the order book.",
        ],
        "factors": [
            {
                "title": "Social attention and retail flow",
                "description": "Sentiment spikes move DOGE faster and further than fundamentals-driven assets.",
            },
            {
                "title": "BTC beta",
                "description": "Correlated to broad crypto risk appetite, amplified in both directions.",
            },
            {
                "title": "Perp funding and leverage",
                "description": "Retail-dominated positioning makes funding extremes a strong contrarian signal.",
            },
            {
                "title": "Exchange listings and access",
                "description": "New venue listings or payment integrations periodically re-rate liquidity.",
            },
        ],
    },
}

# --- "Strategies on {symbol}" ----------------------------------------
# Genuinely real: this is AlphaNet's own live strategy-performance API —
# the same one the production alphanet.global site itself reads (its
# design mockup's BTC figures, e.g. Hackworth Prime's +200.4% ROI /
# 2.87 Sharpe / 10.57% drawdown / 303 trades, match this endpoint
# exactly). No API key required; a public unauthenticated GET.
#
# Response shape: {"code":200,"msg":"success","data":[{...}, ...]}, each
# item keyed by "symbol" (Orderly-style, e.g. "PERP_BTC_USDC") and
# "strategy" (e.g. "Hackworth Prime"), with totalReturn/sharpeRatio/
# maxDrawDown/winRate/totalTrades/maxCapacity/actualCapacity/tag/
# marketProfile/dailyStatList (a cumulative-return time series used for
# the equity-curve sparkline). See app/services/strategy_service.py for
# the parser.
PHOENIX_RECENT_STAT_URL = "https://alphanet.phoenix.global/api/orderly/trade/recentStat"
PHOENIX_RECENT_STAT_WINDOW_DAYS = 30  # the API's own `t` query param
STRATEGIES_REFRESH_INTERVAL_S = 10 * 60
STRATEGIES_TOP_N = 4  # "top 4 by 30D ROI" among the strategies trading the selected symbol, per the user's instruction — currently returns 3 for every symbol since that's all that exists live, and will return up to 4 automatically once more do

# The live API doesn't include a prose description field (only a short
# "marketProfile" label) — these are matched onto whichever named
# strategies come back, live or fallback, purely as copy. Not
# market/performance data, so this doesn't affect real-vs-synthetic
# tagging either way.
STRATEGY_DESCRIPTIONS: Dict[str, str] = {
    "Hackworth Prime": "The balanced flagship. Relatively equal weighting across all alphas with ~25% directional exposure. Designed to weather all market conditions while capturing fat-tail moves. Best for general deployment.",
    "Hackworth Trend": "Long-bias variant optimized for directional markets. Maximizes returns in uptrends with reduced but maintained short exposure. Deploy when macro trend signals align.",
    "Hackworth OptimaShort": "The most risk-averse variant. Heavy weighting on mean-reversion and short-bias alphas. Delivers lower but steadier returns with smaller drawdowns. Excels in choppy, range-bound conditions.",
    "Archimedes Premium": "A higher-frequency strategy that trades far more often and holds for shorter periods. The result is a noticeably smoother equity curve with shallower drawdowns.",
}
STRATEGY_DESCRIPTION_FALLBACK = "Live multi-alpha strategy track record — see the equity curve and stats alongside it for performance detail."

# Last-resort fallback ONLY — used when alphanet.phoenix.global itself is
# unreachable (outage, firewall, no egress). The live recentStat endpoint
# has no fourth "Archimedes Premium" entry (confirmed by inspection: all
# 15 real markets have exactly 3 strategy records, never 4) — that 4th
# card is unique to the source design mockup. Since this whole roster is
# ALWAYS tagged `source: "synthetic"` and surfaced as clearly-labeled
# example data (never presented as real results), there's no harm in
# matching the mockup's 4-strategy layout here even though live data
# only ever has 3 — it keeps the fallback visually consistent with the
# real design instead of only showing 3 cards when this path is hit.
# Deterministically varied per symbol in strategy_service.py.
STRATEGY_DEFS: list[dict] = [
    {
        "key": "hackworth-prime",
        "name": "Hackworth Prime",
        "badges": ["POPULAR", "HIGH SHARPE"],
        "tagline": "NEUTRAL",
        "type": "Multi-Alpha",
        "version": "V1",
        "liveSince": "2Y 7M",
        "trades": 303,
        "base_roi": 2.004,
        "base_sharpe": 2.87,
        "base_max_drawdown": 0.1057,
        "base_win_rate": 0.518,
        "base_capacity_pct": 0.54,
    },
    {
        "key": "hackworth-trend",
        "name": "Hackworth Trend",
        "badges": ["POPULAR"],
        "tagline": "LONG BIAS, FAT-TAIL HEAVY",
        "type": "Multi-Alpha",
        "version": "V1",
        "liveSince": "2Y 7M",
        "trades": 469,
        "base_roi": 1.542,
        "base_sharpe": 2.21,
        "base_max_drawdown": 0.1640,
        "base_win_rate": 0.449,
        "base_capacity_pct": 0.38,
    },
    {
        "key": "hackworth-optimashort",
        "name": "Hackworth OptimaShort",
        "badges": ["HIGH SHARPE"],
        "tagline": "NEUTRAL WITH INCREASED SHORT-BIAS",
        "type": "Multi-Alpha",
        "version": "V1",
        "liveSince": "2Y 7M",
        "trades": 469,
        "base_roi": 0.418,
        "base_sharpe": 3.52,
        "base_max_drawdown": 0.0820,
        "base_win_rate": 0.583,
        "base_capacity_pct": 0.12,
    },
    {
        "key": "archimedes-premium",
        "name": "Archimedes Premium",
        "badges": ["HIGH SHARPE"],
        "tagline": "HIGHER FREQUENCY & SMOOTHER CURVE",
        "type": "Multi-Alpha",
        "version": "V3",
        "liveSince": "2Y 2M",
        "trades": 6410,
        "base_roi": 0.643,
        "base_sharpe": 3.11,
        "base_max_drawdown": 0.0390,
        "base_win_rate": 0.726,
        "base_capacity_pct": 0.74,
    },
]

# --- Recent news --------------------------------------------------------
# Real headlines pulled from public RSS feeds (no API key required) —
# genuinely live data, not fabricated. Filtered per-symbol by keyword
# match against title/description; falls back to the general top-of-feed
# items if a symbol has too few dedicated hits. If every feed is
# unreachable the endpoint returns an empty list tagged "unavailable"
# rather than inventing headlines — fabricating fake news text would be
# a much worse failure mode than fabricating a placeholder price.
RSS_FEEDS: list[dict] = [
    {"name": "CoinDesk", "url": "https://www.coindesk.com/arc/outboundfeeds/rss/"},
    {"name": "CoinTelegraph", "url": "https://cointelegraph.com/rss"},
    {"name": "Decrypt", "url": "https://decrypt.co/feed"},
]

NEWS_KEYWORDS: Dict[str, list[str]] = {
    "BTC": ["bitcoin", "btc"],
    "ETH": ["ethereum", "eth", "ether"],
    "SOL": ["solana", "sol"],
    "DOGE": ["dogecoin", "doge"],
}

NEWS_REFRESH_INTERVAL_S = 10 * 60  # RSS feeds don't need second-by-second polling
NEWS_MAX_ITEMS_PER_FEED = 30  # how many raw items to keep per feed after parsing
NEWS_ITEMS_PER_SYMBOL = 6  # how many items the API returns per symbol

# --- Volatility panel ---------------------------------------------------
VOL_WINDOW_DAYS = 30  # rolling realized-vol window
VOL_LOOKBACK_DAYS = 365  # how much of the rolling series to return (trailing 12mo)
