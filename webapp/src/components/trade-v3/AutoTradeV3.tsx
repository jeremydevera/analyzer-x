"use client";
/** AUTO TRADE V3 (operator, Dec 14, 2026: "create a new tab called Auto trade v3"). A PRACTICE
 * room for Backtest v3's trend strategies: a daily pass switches strategies on and off by written
 * rules, and the room follows the ones that are on with the research's own engine
 * (tradingagents/v3_room.py) - every hour, and at once when the live price touches a stop or a
 * candle closes (tradingagents/v3_room_live.py). It places no order and uses no real money. Every figure, rule and
 * sentence below comes from the server; the trades and the decisions are paged and filtered there.
 * The risk box rescales every dollar from the $5 a trade the room measures.
 */
import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import { API_BASE, fmtWhenMs } from "@/lib/api";
import PageButtons from "@/components/common/PageButtons";
import { Table, TableBody, TableCell, TableHeader, TableRow } from "@/components/ui/table";
import V3RoomVersions from "@/components/trade-v3/V3RoomVersions";

const MEASURED_RISK = 5;
type Row = { id: string; coin: string; family: string; tf: string; setting: string; filter: string;
  target: string; stop: string; leverage: number | null; profit: number; wins: number;
  losses: number; trades: number; win_rate: number | null; worst_run_usd: number;
  worst_run_trades: number; open: number; since_ms: number; off_ms: number | null;
  until_ms: number | null; why: string; figures?: string | null; state: "on" | "off";
  stale: boolean; followed: boolean };
type Room = { ready: boolean; enabled: boolean | null; why?: string; error?: string; last_error?: string | null;
  rules: string[];
  status?: { day: string | null; day_ms: number | null; ticked_s: number | null; on: number; off: number;
    candidates: number; scored_this_week: number; empty_words: string;
    errors: { text: string; at_ms: number }[]; failed: { text: string }[] };
  on: Row[]; off: Row[];
  summary?: { trades: number; wins: number; losses: number; profit: number;
    worst_run_usd: number; worst_run_trades: number; open: number; carried?: number } };
type LiveRow = { strategy: string; coin: string; tf: string; side: string; entry: number; entry_ms: number;
  leverage: number; notional: number; price: number | null; price_s: number | null; stop: number | null;
  liq_px: number | null; to_stop_pct: number | null; to_liq_pct: number | null; pnl_now: number | null;
  touched: string | null };
type Live = { running: boolean; connected: boolean; why?: string; age_s?: number; followed_s?: number | null;
  rows: LiveRow[] };

const px = (v: number | null) => (v === null ? "—" : Number(v.toPrecision(6)).toString());
const pct = (v: number | null) => (v === null ? "—" : `${v.toFixed(2)}%`);

/** The room's open trades on the LIVE price (operator, Dec 15, 2026: "i want a live websocket
 * instead refreshing every hour, i might get liquidated"). Read every 2 seconds from the
 * back end's own socket; a down feed is said and shows no price. When the follower books
 * something new (a stop touched, a candle closed) the page reloads at once. */
function LivePanel({ scale, onFollowed }: { scale: number; onFollowed: () => void }) {
  const [live, setLive] = useState<Live | null>(null);
  const [seen, setSeen] = useState<number | null>(null);
  useEffect(() => {
    let on = true;
    const go = async () => {
      try {
        const l = await getJson<Live>("/api/v3/room/live");
        if (on) setLive(l);
      } catch { if (on) setLive(null); }
    };
    go();
    const t = setInterval(go, 2_000);
    return () => { on = false; clearInterval(t); };
  }, []);
  useEffect(() => {
    const f = live?.followed_s ?? null;
    if (f !== null && seen !== null && f !== seen) onFollowed();
    if (f !== null) setSeen(f);
  }, [live?.followed_s, seen, onFollowed]);
  if (!live) return <p className="text-theme-xs text-warning-600">Live prices: the back end did not answer.</p>;
  const state = !live.running ? (live.why ?? "the live watcher is not running")
    : live.connected ? `watching live — the exchange's price, checked every 2 seconds against each trade's stop`
      : "the live price connection is DOWN: no price is shown, and stops are only checked by the hourly pass until it is back";
  return (
    <div className="max-w-5xl rounded border border-gray-200 p-3 dark:border-gray-800">
      <p className={`text-theme-sm font-semibold ${live.running && live.connected ? "text-success-600" : "text-error-600"}`}>
        Live: {state}
      </p>
      {live.rows.length === 0 ? (
        <p className="mt-1 text-theme-xs text-gray-500">No counted trade is open right now, so there is nothing to watch.</p>
      ) : (
        <div className="mt-2 overflow-x-auto">
          <Table>
            <TableHeader className="border-b border-gray-100 dark:border-white/[0.05]">
              <TableRow>
                {["ID", "Coin", "Side", "Entry", "Price now", "Stop now", "To stop", "Liquidation at", "To liquidation", "Leverage", "Profit now (every cost)"].map((h) => (
                  <TableCell key={h} isHeader className={th}>{h}</TableCell>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody className="divide-y divide-gray-100 dark:divide-white/[0.05]">
              {live.rows.map((r) => (
                <TableRow key={`${r.strategy}-${r.entry_ms}`}>
                  <TableCell className={`${td} font-medium`}>#{shortId(r.strategy)}</TableCell>
                  <TableCell className={td}>{coinOf(r.coin)} {r.tf}</TableCell>
                  <TableCell className={td}>{r.side}</TableCell>
                  <TableCell className={td}>{px(r.entry)}</TableCell>
                  <TableCell className={`${td} font-semibold`}>{px(r.price)}</TableCell>
                  <TableCell className={td}>{px(r.stop)}{r.touched ? ` (touched ${r.touched})` : ""}</TableCell>
                  <TableCell className={`${td} ${r.to_stop_pct !== null && r.to_stop_pct < 0.5 ? "text-error-600 font-semibold" : ""}`}>{pct(r.to_stop_pct)}</TableCell>
                  <TableCell className={td}>{r.liq_px === null ? "unknown (rate not read)" : px(r.liq_px)}</TableCell>
                  <TableCell className={`${td} ${r.to_liq_pct !== null && r.to_liq_pct < 2 ? "text-error-600 font-semibold" : ""}`}>{pct(r.to_liq_pct)}</TableCell>
                  <TableCell className={td}>{r.leverage}x</TableCell>
                  <TableCell className={`${td} font-semibold ${r.pnl_now !== null && r.pnl_now < 0 ? "text-error-600" : "text-success-600"}`}>{r.pnl_now === null ? "—" : money(r.pnl_now * scale)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <p className="mt-1 text-theme-xs text-gray-500">
            A tick at or past the stop books the exit within about two minutes (the minute it happened in is read first); the stop always sits inside 80% of the way to liquidation.
          </p>
        </div>
      )}
    </div>
  );
}
type Trade = { strategy: string; coin: string; tf: string; state: string; side: number;
  entry_ms: number; entry: number; exit_ms: number; exit: number; why: string; pnl: number;
  leverage: number; notional: number; open: boolean };
type Trades = { trades: Trade[]; page: number; pages: number; total: number; matched: number; matched_closed: number;
  total_profit: number; open_pnl: number };
type Decisions = { decisions: { at_ms: number; id: string; coin: string; action: string;
  text: string }[]; page: number; pages: number; total: number; error?: string };

const th = "px-3 py-2 text-left text-theme-xs font-medium text-gray-500 dark:text-gray-400";
const td = "whitespace-nowrap px-3 py-2 text-theme-sm tabular-nums text-gray-700 dark:text-gray-300";
const money = (v: number) => `${v >= 0 ? "+" : "−"}$${Math.abs(v).toFixed(2)}`;
const plural = (n: number, w: string) => `${n} ${n === 1 ? w : w.endsWith("y") ? `${w.slice(0, -1)}ies` : `${w}s`}`;
const shortId = (id: string) => id.replace(/^#/, "");
const coinOf = (c: string) => c.replace("_USDT", "");
type Key = "id" | "coin" | "profit" | "trades" | "win_rate" | "worst_run_usd";

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path} -> HTTP ${r.status}`);
  return r.json();
}

export default function AutoTradeV3() {
  const [room, setRoom] = useState<Room | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [risk, setRisk] = useState("5");
  const [find, setFind] = useState("");
  const [pick, setPick] = useState<string | null>(null);
  const [tPage, setTPage] = useState(1);
  const [dPage, setDPage] = useState(1);
  const [trades, setTrades] = useState<Trades | null>(null);
  const [decisions, setDecisions] = useState<Decisions | null>(null);
  const [sort, setSort] = useState<{ key: Key; dir: 1 | -1 }>({ key: "profit", dir: -1 });
  const [busy, setBusy] = useState(false);

  const strategyId = pick ?? (find.trim() ? shortId(find.trim().toUpperCase()) : "");
  const load = useCallback(async () => {
    try {
      const q = new URLSearchParams({ page: String(tPage) });
      if (strategyId) q.set("strategy", strategyId);
      const [r, t, d] = await Promise.all([
        getJson<Room>("/api/v3/room"),
        getJson<Trades>(`/api/v3/room/trades?${q}`),
        getJson<Decisions>(`/api/v3/room/decisions?page=${dPage}`),
      ]);
      setRoom(r); setTrades(t); setDecisions(d); setErr(null);
    } catch (e) { setErr(String((e as Error).message ?? e)); }
  }, [tPage, dPage, strategyId]);
  useEffect(() => {
    load();
    const t = setInterval(load, 60_000);
    return () => clearInterval(t);
  }, [load]);

  const riskNum = Number(risk);
  const riskOk = Number.isFinite(riskNum) && riskNum > 0;
  const scale = riskOk ? riskNum / MEASURED_RISK : 1;
  const rows = useMemo(() => {
    const all = [...(room?.on ?? []), ...(room?.off ?? [])];
    const needle = find.trim().toUpperCase().replace(/^#/, "");
    const keep = needle ? all.filter((r) => shortId(r.id).toUpperCase().includes(needle)) : all;
    const val = (r: Row) => (r[sort.key] ?? -1) as number | string;
    return keep.sort((a, b) => {
      if (a.state !== b.state) return a.state === "on" ? -1 : 1;
      const x = val(a), y = val(b);
      return typeof x === "number" && typeof y === "number" ? (x - y) * sort.dir : String(x).localeCompare(String(y)) * sort.dir;
    });
  }, [room, find, sort]);

  const switchRoom = async (enabled: boolean) => {
    setBusy(true);
    try {
      const r = await fetch(`${API_BASE}/api/v3/room/switch`, { method: "POST",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ enabled }) });
      if (!r.ok) throw new Error(`switch -> HTTP ${r.status}: ${await r.text()}`);
      await load();
    } catch (e) { setErr(String((e as Error).message ?? e)); }
    setBusy(false);
  };
  const sortBy = (key: Key) => setSort((o) => ({ key, dir: o.key === key ? (o.dir === 1 ? -1 : 1) : -1 }));
  const head = (key: Key, label: string) => (
    <TableCell isHeader className={`${th} cursor-pointer select-none`} onClick={() => sortBy(key)} title="Click to sort">
      {label}{sort.key === key ? (sort.dir === 1 ? " ▲" : " ▼") : ""}
    </TableCell>
  );
  const heading = <h2 className="text-lg font-semibold text-gray-800 dark:text-white/90">Auto trade v3</h2>;

  if (err && !room) return <div className="p-4">{heading}<p className="mt-1 text-theme-sm text-error-600">Could not read it: {err}</p></div>;
  if (!room) return <div className="p-4">{heading}</div>;
  const st = room.status;
  const s = room.summary;
  return (
    <div className="space-y-4 p-4">
      <div>
        {heading}
        <p className="mt-1 max-w-3xl text-theme-sm text-gray-600 dark:text-gray-300">
          A practice room for Backtest v3&apos;s trend strategies. Practice only — no order is placed and no real money is used.
        </p>
        <ul className="mt-2 max-w-3xl list-disc pl-5 text-theme-xs text-gray-500 dark:text-gray-400">
          {room.rules.map((w, i) => <li key={i}>{w}</li>)}
        </ul>
      </div>
      {room.error && <p className="text-theme-sm text-error-600">{room.error}</p>}
      {room.last_error && <p className="text-theme-sm text-error-600">The last pass failed and will be tried again: {room.last_error}</p>}
      {err && <p className="text-theme-xs text-warning-600">Last refresh failed: {err}</p>}
      {room.ready && st && (
        <>
          <p className="max-w-3xl text-theme-sm text-gray-700 dark:text-gray-300">
            {plural(st.on, "strategy")} on, {st.off} switched off. Judged for {st.day_ms ? fmtWhenMs(st.day_ms).replace(/ 12:00am$/, "") : "no day yet"}
            {st.ticked_s ? `; last follower pass ${fmtWhenMs(st.ticked_s * 1000)}` : "; the follower has not run yet"}.
            This week {st.scored_this_week} of {st.candidates} candidates were scored.
          </p>
          <label className="flex items-center gap-2 text-theme-sm text-gray-700 dark:text-gray-300">
            <input type="checkbox" checked={room.enabled === true} disabled={busy || room.enabled === null}
              onChange={(e) => switchRoom(e.target.checked)} />
            Daily pass on (switched off: nothing new is switched on or off; open trades are still followed)
          </label>
          {s && (
            <p className="max-w-3xl text-theme-sm text-gray-700 dark:text-gray-300">
              <b>Closed since each was switched on: {plural(s.trades, "trade")}, {s.wins} won / {s.losses} lost,{" "}
                <span className={s.profit >= 0 ? "text-success-600" : "text-error-600"}>{money(s.profit * scale)}</span></b>
              {s.trades > 0 && `; worst losing run ${s.worst_run_trades ? `${money(s.worst_run_usd * scale)} over ${plural(s.worst_run_trades, "trade")}` : "none"}`}
              ; {s.open} open now.
              {(s.carried ?? 0) > 0 && (
                <span className="font-normal"> {plural(s.carried ?? 0, "strategy")} {s.carried === 1 ? "was" : "were"} already in a trade when switched on: that trade is not counted, and {s.carried === 1 ? "it takes" : "they take"} no new one until it ends.</span>
              )}
            </p>
          )}
          <LivePanel scale={scale} onFollowed={load} />
          {(st.failed.length > 0 || st.errors.length > 0) && (
            <p className="max-w-3xl text-theme-xs text-warning-600 dark:text-warning-400">
              Not read: {[...st.failed.map((e) => e.text), ...st.errors.map((e) => `${e.text} (${fmtWhenMs(e.at_ms)})`)].join("; ")}
            </p>
          )}
          {st.on === 0 && <p className="max-w-3xl text-theme-sm text-gray-700 dark:text-gray-300">{st.empty_words}</p>}
        </>
      )}
      {!room.ready && !room.error && <p className="text-theme-sm text-gray-500">{room.why}</p>}

      <div className="flex flex-wrap items-end gap-4">
        <label className="text-theme-xs text-gray-500">risk a trade $ (measured at ${MEASURED_RISK}; every dollar below scales)
          <input className="ml-2 w-20 rounded border border-gray-300 px-2 py-1 text-theme-sm dark:border-gray-700 dark:bg-transparent"
            value={risk} onChange={(e) => setRisk(e.target.value)} inputMode="decimal" />
        </label>
        {!riskOk && <span className="text-theme-xs text-warning-600">Not a risk above zero: every dollar below stays at the ${MEASURED_RISK} measured.</span>}
        <label className="text-theme-xs text-gray-500">find by ID
          <input className="ml-2 w-32 rounded border border-gray-300 px-2 py-1 text-theme-sm dark:border-gray-700 dark:bg-transparent"
            value={find} placeholder="#ABC12345" onChange={(e) => { setFind(e.target.value); setPick(null); setTPage(1); }} />
        </label>
        {strategyId && (
          <button className="rounded border border-gray-300 px-2 py-1 text-theme-xs dark:border-gray-700" onClick={() => { setPick(null); setFind(""); setTPage(1); }}>
            show every strategy&apos;s trades
          </button>
        )}
      </div>

      <div className="overflow-x-auto">
        <Table>
          <TableHeader className="border-b border-gray-100 dark:border-white/[0.05]">
            <TableRow>
              {head("id", "ID")}{head("coin", "Coin")}
              <TableCell isHeader className={th}>Timeframe</TableCell><TableCell isHeader className={th}>Idea</TableCell>
              <TableCell isHeader className={th}>State</TableCell>
              {head("profit", "PROFIT / TOTAL $")}
              <TableCell isHeader className={th}>TP (target rule)</TableCell><TableCell isHeader className={th}>SL (stop rule)</TableCell>
              <TableCell isHeader className={th}>Leverage</TableCell>
              {head("trades", "Trades")}<TableCell isHeader className={th}>Wins / losses</TableCell>{head("win_rate", "Win rate")}
              {head("worst_run_usd", "Worst losing run")}<TableCell isHeader className={th}>Open</TableCell>
              <TableCell isHeader className={th}>Since</TableCell>
            </TableRow>
          </TableHeader>
          <TableBody className="divide-y divide-gray-100 dark:divide-white/[0.05]">
            {rows.map((r) => (
              <Fragment key={`${r.id}-${r.since_ms}`}>
                <TableRow className={`cursor-pointer hover:bg-gray-50 dark:hover:bg-white/[0.03] ${pick === r.id ? "bg-gray-50 dark:bg-white/[0.03]" : ""}`}
                  onClick={() => { setPick(pick === r.id ? null : r.id); setTPage(1); }}>
                  <TableCell className={`${td} font-medium`}>#{shortId(r.id)}{r.stale ? " (last pass)" : ""}</TableCell>
                  <TableCell className={td}>{coinOf(r.coin)}</TableCell>
                  <TableCell className={td}>{r.tf}</TableCell>
                  <TableCell className={td}>{r.family.replace("v3_", "")} {r.setting} · {r.filter}</TableCell>
                  <TableCell className={td}>{r.state === "on" ? "ON" : `OFF since ${r.off_ms ? fmtWhenMs(r.off_ms) : "?"}`}</TableCell>
                  <TableCell className={`${td} font-semibold`}>{r.trades ? money(r.profit * scale) : r.followed ? "no trade yet" : "not followed yet"}</TableCell>
                  <TableCell className={`${td} whitespace-normal min-w-48`}>{r.target}</TableCell>
                  <TableCell className={`${td} whitespace-normal min-w-48`}>{r.stop}</TableCell>
                  <TableCell className={td}>{r.leverage ? `${r.leverage}x` : "—"}</TableCell>
                  <TableCell className={td}>{r.trades}</TableCell>
                  <TableCell className={td}>{r.wins} / {r.losses}</TableCell>
                  <TableCell className={td}>{r.win_rate === null ? "—" : `${(r.win_rate * 100).toFixed(1)}%`}</TableCell>
                  <TableCell className={td}>{!r.trades ? "—" : r.worst_run_trades ? `${money(r.worst_run_usd * scale)} over ${plural(r.worst_run_trades, "trade")}` : "no losses"}</TableCell>
                  <TableCell className={td}>{r.open}</TableCell>
                  <TableCell className={td}>{fmtWhenMs(r.since_ms)}</TableCell>
                </TableRow>
                <TableRow>
                  <TableCell colSpan={15} className="px-3 py-1 text-theme-xs text-gray-500 dark:text-gray-400">
                    {r.state === "on" ? "Switched on: " : "Switched off: "}{r.why}{r.state === "on" && r.figures ? ` — last judged: ${r.figures}` : ""}
                    {r.state === "off" && r.until_ms ? ` — can come back from ${fmtWhenMs(r.until_ms)}` : ""}
                  </TableCell>
                </TableRow>
              </Fragment>
            ))}
          </TableBody>
        </Table>
        {rows.length === 0 && <p className="mt-2 text-theme-sm text-gray-500">{find.trim() ? `No strategy here has an id containing ${find.trim()}.` : "No strategy is switched on or off yet."}</p>}
      </div>

      <div>
        <h3 className="text-theme-sm font-semibold text-gray-800 dark:text-white/90">
          Trades{strategyId ? ` of #${shortId(strategyId)}` : " of every strategy"}
        </h3>
        {trades && (
          <>
            <p className="mt-1 text-theme-sm font-semibold text-gray-700 dark:text-gray-300">
              TOTAL PROFIT (the {plural(trades.matched_closed, "closed trade")} of the {trades.matched} matched): {money(trades.total_profit * scale)}
              {trades.open_pnl !== 0 && <span className="font-normal"> · open now {money(trades.open_pnl * scale)} if closed at the last price (not counted)</span>}
              <span className="font-normal text-theme-xs text-gray-500"> · {trades.matched} of {trades.total} trades</span>
            </p>
            <div className="mt-1 overflow-x-auto">
              <Table>
                <TableHeader className="border-b border-gray-100 dark:border-white/[0.05]">
                  <TableRow>
                    {["Strategy", "Coin", "Side", "Opened", "At", "Closed", "At", "Why", "Leverage", "Profit"].map((h) => <TableCell key={h} isHeader className={th}>{h}</TableCell>)}
                  </TableRow>
                </TableHeader>
                <TableBody className="divide-y divide-gray-100 dark:divide-white/[0.05]">
                  {trades.trades.map((t, i) => (
                    <TableRow key={`${t.strategy}-${t.entry_ms}-${i}`}>
                      <TableCell className={td}>#{shortId(t.strategy)}</TableCell>
                      <TableCell className={td}>{coinOf(t.coin)} {t.tf}</TableCell>
                      <TableCell className={td}>{t.side > 0 ? "long" : "short"}</TableCell>
                      <TableCell className={td}>{fmtWhenMs(t.entry_ms)}</TableCell>
                      <TableCell className={td}>{t.entry}</TableCell>
                      <TableCell className={td}>{t.open ? "still open" : fmtWhenMs(t.exit_ms)}</TableCell>
                      <TableCell className={td}>{t.exit}</TableCell>
                      <TableCell className={td}>{t.open ? "open" : t.why}</TableCell>
                      <TableCell className={td}>{t.leverage}x</TableCell>
                      <TableCell className={td}>{money(t.pnl * scale)}{t.open ? " (open)" : ""}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            {trades.matched === 0 && <p className="mt-1 text-theme-sm text-gray-500">{trades.total === 0 ? "No trade has been followed yet." : "No trade matches this strategy."}</p>}
            <PageButtons cur={trades.page} pages={trades.pages} goto={setTPage} what="Trades" />
          </>
        )}
      </div>

      <div>
        <h3 className="text-theme-sm font-semibold text-gray-800 dark:text-white/90">Switched on and off</h3>
        {decisions && (
          <>
            <ul className="mt-1 text-theme-xs text-gray-600 dark:text-gray-300">
              {decisions.decisions.map((d, i) => (
                <li key={i} className="tabular-nums">{fmtWhenMs(d.at_ms)} — #{shortId(d.id)} {coinOf(d.coin)}: {d.action === "on" ? "switched ON" : "switched OFF"} — {d.text}</li>
              ))}
            </ul>
            {decisions.error && <p className="text-theme-sm text-error-600">{decisions.error}</p>}
            {decisions.total === 0 && !decisions.error && <p className="text-theme-sm text-gray-500">Nothing has been switched on or off yet.</p>}
            <PageButtons cur={decisions.page} pages={decisions.pages} goto={setDPage} what="Decisions" />
          </>
        )}
      </div>

      <V3RoomVersions />
    </div>
  );
}
