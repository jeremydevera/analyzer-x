import type { Metadata } from "next";
import AutoTradeV3 from "@/components/trade-v3/AutoTradeV3";

export const metadata: Metadata = {
  title: "Auto trade v3 | TradingAgents",
  description: "A practice room for Backtest v3's trend strategies, switched on and off by written rules",
};

// AUTO TRADE V3 (operator, Dec 14, 2026: "create a new tab called Auto trade v3"). Practice only;
// every number is the server's (/api/v3/room*, tradingagents/v3_room.py).
export default function AutoTradeV3Page() {
  return <AutoTradeV3 />;
}
