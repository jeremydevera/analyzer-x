# Analyzer-X

A research platform for crypto and stock-token futures. It backtests thousands of trading
strategies every night with real exchange costs, then follows the best ones in practice
accounts on live prices.

- **Back end:** Python, FastAPI (`tradingagents/api.py`)
- **Front end:** Next.js 16, React 19, Tailwind 4, ApexCharts (`webapp/`)
- **Compute:** GitHub Actions: 18 workflows on 60 runners across three accounts
- **Tests:** about 500 pytest files (`tests/`)

> Practice only. The app trades in simulated accounts ("rooms"). Real-money trading is built
> but switched off, and nothing here is financial advice.

## What it does

| Area | What you get |
|---|---|
| **Candles** | A 1-minute candle store for every coin, with download, update, gap and completeness checks. |
| **Backtest (v2)** | 130 entry signals x 110 stop-loss / take-profit pairs = 14,960 combinations per coin and timeframe, over five timeframes (15m, 30m, 1h, 4h, 1d). Every trade pays the real costs: the 0.075% fee each way, the bid-ask spread of its own minute (from recorded order books) and funding. Results land in **Stored strategies**, a searchable index of more than 12 million rows with filters, CSV export and each row's trade-by-trade log. |
| **Backtest v3** | Waiting (post-only) orders, equal-dollar risk per trade and four strategy families (trend, breakout, strength, snap), with a forward test on live prices. |
| **Backtest v4** | Strategies written by Claude skills, tested on real prices from recorded order books and refreshed nightly. |
| **Auto Trade** | One runner per practice room: open positions, a strategies grid, trade history, a profit calendar and the runner's live log. A **Smart Watcher** switches strategies on and off by their recent win rate. |
| **Forecast** | Predicts which room rules will do best, and lets you replay a room over past days. |
| **Errors** | Every room's errors and every failed GitHub job, each with its saved log. |

## How it runs

```
Next.js UI  (localhost:8503)
     |  /api/*
FastAPI     (localhost:8787)  ->  room runners, jobs, candle and backtest stores
     |
GitHub Actions (60 runners)  ->  nightly backtests, costs, research jobs
```

The UI forwards every `/api/*` call to the Python API, so you only open one address.

## Run it locally

Needs Python 3.10+ and Node.js.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[api]"
cd webapp && npm install && cd ..

./start.sh                         # Windows: start.cmd
```

Then open http://localhost:8503.

| Command | What it does |
|---|---|
| `./start.sh` | Builds the UI, starts the API on 8787 and the UI on 8503 |
| `./start.sh status` | Shows which ports are held and whether the API answers |
| `./start.sh stop` | Frees both ports |
| `python start.py api` | Restarts only the API and the practice rooms |

Run the tests with `pytest`.

## Documentation

- [`knowledge/app/`](knowledge/app/README.md): every feature and strategy, in nine documents
  (live runner, rooms and watcher, backtest engine and costs, strategy catalog, cloud jobs,
  research, Backtest v3, Backtest v4, web app and API).
- [`CHANGELOG.md`](CHANGELOG.md): changes by release.
- [`CLAUDE.md`](CLAUDE.md): the rules the code follows, and the incident log behind them.

## Credits

This repository started as a fork of [TradingAgents](https://github.com/TauricResearch/TradingAgents)
by Tauric Research, a multi-agent LLM trading framework. Its analysts, CLI and LLM screens were
removed on Oct 02, 2026; the backtests, rooms, forecasts and web app were built here.

```
@misc{xiao2025tradingagentsmultiagentsllmfinancial,
      title={TradingAgents: Multi-Agents LLM Financial Trading Framework},
      author={Yijia Xiao and Edward Sun and Di Luo and Wei Wang},
      year={2025},
      eprint={2412.20138},
      archivePrefix={arXiv},
      primaryClass={q-fin.TR},
      url={https://arxiv.org/abs/2412.20138},
}
```

See [`LICENSE`](LICENSE).
