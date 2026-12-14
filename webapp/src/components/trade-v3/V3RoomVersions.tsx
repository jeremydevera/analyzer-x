"use client";
/** EVERY ROOM VERSION IN PRACTICE (operator, Dec 14, 2026: "can you deploy all of them in auto
 * trade v3 so that we can test how much profit will it produce for each of the room strategy?").
 * Every version of the Auto trade v3 room's rules, switched on at one moment and carried forward
 * each night from the strategies it held then (tradingagents/v3_room_forward.py). Only trades
 * OPENED after that moment count; a trade is written once it has closed and never changed. Every
 * figure, filter, sort and page is the server's; the risk box goes to the server too, which
 * scales every dollar and the dollar floors from the $5 a trade measured. Practice only.
 */
import { Fragment, useCallback, useEffect, useState } from "react";
import { API_BASE, fmtWhenMs } from "@/lib/api";
import PageButtons from "@/components/common/PageButtons";
import { Table, TableBody, TableCell, TableHeader, TableRow } from "@/components/ui/table";

type Row = { id: string; words: string; live: boolean; same_as: string[]; trades: number; wins: number;
  losses: number; win_rate: number | null; profit: number; per_trade: number | null; worst_run_usd: number;
  worst_run_trades: number; per_day: number | null; leverage: [number, number] | null; on_now: number;
  strategies: number; open_now: number; open_marked: number };
type Build = { running: boolean; started_s: number | null; ended_s: number | null; ok: boolean | null;
  done: number | null; total: number | null; error: string; forward_error?: string; due: string | null };
type Fwd = { ready: boolean; why?: string; rows: Row[]; page: number; pages: number; matched: number;
  different: number; versions: number; traded: number; filters: string[]; empty_words: string | null;
  window: { lo_ms: number; hi_ms: number; days: number }; since_ms: number; through_ms: number;
  day_ms: number; nights: number; built_s: number; held: string[]; recorded: number; open_total: number;
  tp_rule: string; sl_rule: string; risk_usd: number; base_risk_usd: number; build?: Build;
  live_room: { id: string; same: number; of: number; holds: number } | null };
type Trade = { coin: string; tf: string; setting: string; strategy: string; side: number; entry_ms: number;
  entry: number; exit_ms: number; exit: number; pnl: number; leverage: number };
type Trades = { found: boolean; why?: string; trades: Trade[]; open: Trade[]; page: number; pages: number;
  matched: number; wins: number; total_profit: number };
type Key = "id" | "win_rate" | "trades" | "profit" | "per_trade" | "worst_run" | "open_now";

const th = "px-3 py-2 text-left text-theme-xs font-medium text-gray-500 dark:text-gray-400";
const td = "whitespace-nowrap px-3 py-2 text-theme-sm tabular-nums text-gray-700 dark:text-gray-300";
const box = "ml-1 w-20 rounded border border-gray-300 px-2 py-1 text-theme-sm dark:border-gray-700 dark:bg-transparent";
const money = (v: number) => `${v >= 0 ? "+" : "−"}$${Math.abs(v).toFixed(2)}`;
const plural = (n: number, w: string) => `${n} ${n === 1 ? w : `${w}s`}`;
const pct = (v: number | null) => (v === null ? "—" : `${(v * 100).toFixed(1)}%`);
const EMPTY = { days: "", from: "", to: "", minWin: "", minTrades: "", minProfit: "", made: false,
  maxDip: "", tfs: "", live: false, find: "" };

async function getJson<T>(path: string): Promise<T> {
  const r = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path} -> HTTP ${r.status}: ${await r.text()}`);
  return r.json();
}

// the next 01:00 UTC, when the nightly comparison build (and this record) is due
function nextBuildMs(now: number): number {
  const d = new Date(now);
  const t = Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate(), 1, 0, 0);
  return t > now ? t : t + 86_400_000;
}

export default function V3RoomVersions() {
  const [f, setF] = useState(EMPTY);
  const [risk, setRisk] = useState("5");
  const [sort, setSort] = useState<{ key: Key; desc: boolean }>({ key: "profit", desc: true });
  const [page, setPage] = useState(1);
  const [fwd, setFwd] = useState<Fwd | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [tPage, setTPage] = useState(1);
  const [trades, setTrades] = useState<Trades | null>(null);

  const set = (k: keyof typeof EMPTY, v: string | boolean) => { setF((o) => ({ ...o, [k]: v })); setPage(1); };
  const riskNum = Number(risk);
  const riskOk = Number.isFinite(riskNum) && riskNum > 0;

  const windowQuery = useCallback(() => {
    const q = new URLSearchParams();
    if (f.from || f.to) { if (f.from) q.set("date_from", f.from); if (f.to) q.set("date_to", f.to); }
    else if (f.days.trim()) q.set("days", f.days.trim());
    if (riskOk) q.set("risk", String(riskNum));
    return q;
  }, [f.from, f.to, f.days, riskOk, riskNum]);

  const load = useCallback(async () => {
    const q = windowQuery();
    const put = (k: string, v: string) => { if (v.trim()) q.set(k, v.trim()); };
    put("min_win", f.minWin); put("min_trades", f.minTrades); put("min_profit", f.minProfit);
    put("max_dip", f.maxDip); put("tfs", f.tfs); put("find", f.find);
    if (f.made) q.set("made_money", "true");
    if (f.live) q.set("live_only", "true");
    q.set("sort", sort.key); q.set("desc", String(sort.desc)); q.set("page", String(page));
    try { setFwd(await getJson<Fwd>(`/api/v3/room/versions?${q}`)); setErr(null); }
    catch (e) { setErr(String((e as Error).message ?? e)); }
  }, [windowQuery, f, sort, page]);

  useEffect(() => {
    const t = setTimeout(load, 300);
    const r = setInterval(load, 120_000);
    return () => { clearTimeout(t); clearInterval(r); };
  }, [load]);

  useEffect(() => {
    if (f.find.trim() && fwd?.rows.length === 1 && open !== fwd.rows[0].id) { setOpen(fwd.rows[0].id); setTPage(1); }
  }, [fwd, f.find, open]);

  useEffect(() => {
    if (!open) { setTrades(null); return; }
    const q = windowQuery();
    q.set("room", open); q.set("page", String(tPage));
    getJson<Trades>(`/api/v3/room/versions/trades?${q}`).then(setTrades).catch((e) => setErr(String(e.message ?? e)));
  }, [open, tPage, windowQuery]);

  const sortBy = (key: Key) => { setSort((o) => ({ key, desc: o.key === key ? !o.desc : true })); setPage(1); };
  const head = (key: Key, label: string) => (
    <TableCell isHeader className={`${th} cursor-pointer select-none`} onClick={() => sortBy(key)} title="Click to sort">
      {label}{sort.key === key ? (sort.desc ? " ▼" : " ▲") : ""}
    </TableCell>
  );
  const plain = (label: string) => <TableCell isHeader className={th}>{label}</TableCell>;
  const heading = <h3 className="text-theme-sm font-semibold text-gray-800 dark:text-white/90">Every room version, in practice</h3>;

  if (err && !fwd) return <div>{heading}<p className="mt-1 text-theme-sm text-error-600">Could not read it: {err}</p></div>;
  if (!fwd) return <div>{heading}</div>;
  const b = fwd.build;
  const side = (s: number) => (s > 0 ? "long" : "short");
  const tradeRows = (list: Trade[], openRows: boolean) => list.map((t, i) => (
    <TableRow key={`${t.strategy}-${t.entry_ms}-${i}`}>
      <TableCell className={td}>{t.coin.replace("_USDT", "")}</TableCell>
      <TableCell className={td}>{t.tf}</TableCell>
      <TableCell className={td}>#{t.strategy.replace(/^#/, "")} trend {t.setting}</TableCell>
      <TableCell className={td}>{side(t.side)}</TableCell>
      <TableCell className={td}>{fmtWhenMs(t.entry_ms)}</TableCell>
      <TableCell className={td}>{t.entry}</TableCell>
      <TableCell className={td}>{openRows ? "still open" : fmtWhenMs(t.exit_ms)}</TableCell>
      <TableCell className={td}>{t.exit}{openRows ? " (last candle)" : ""}</TableCell>
      <TableCell className={td}>{t.leverage}x</TableCell>
      <TableCell className={`${td} ${t.pnl >= 0 ? "text-success-600" : "text-error-600"}`}>{money(t.pnl)}{openRows ? " if closed now" : ""}</TableCell>
    </TableRow>
  ));

  return (
    <div className="space-y-3 rounded-2xl border border-gray-200 p-4 dark:border-gray-800">
      <div>
        {heading}
        <p className="mt-1 max-w-4xl text-theme-sm text-gray-600 dark:text-gray-300">
          Every version of this room&apos;s rules, switched on in practice at the same moment, each holding the strategies it had on
          then. Every night after the room comparison is built, each version takes the new midnights by its own rules — switching
          off what they drop and on what they pick, from the trades closed by that midnight — and nothing it decided before is
          decided again. Only trades opened after it was switched on count; a trade is written once it has closed and never
          changed. Practice only — no order is placed.
        </p>
      </div>
      {err && <p className="text-theme-xs text-warning-600">Last refresh failed: {err}</p>}
      {!fwd.ready && <p className="text-theme-sm text-gray-500">{fwd.why}.</p>}
      {b?.forward_error && <p className="text-theme-sm text-error-600">Last night&apos;s practice record was not carried forward and will be tried with the next build: {b.forward_error}</p>}
      {b?.running && <p className="text-theme-sm text-gray-700 dark:text-gray-300">Tonight&apos;s update is running{b.total ? `: ${b.done ?? 0} of ${b.total} strategies read` : ""}.</p>}

      {fwd.ready && (
        <p className="max-w-4xl text-theme-sm text-gray-700 dark:text-gray-300">
          <b>{fwd.versions} room versions switched on {fmtWhenMs(fwd.since_ms)}</b> ({fwd.different} holding different strategies; the rest are twins).
          {fwd.nights === 0
            ? ` No night has been added yet: the first update comes with the next room comparison build, due from ${fmtWhenMs(nextBuildMs(Date.now()))}.`
            : ` Carried through ${plural(fwd.nights, "night")} to ${fmtWhenMs(fwd.day_ms)}; trades read up to ${fmtWhenMs(fwd.through_ms)}.`}
          {` ${fwd.recorded} closed ${fwd.recorded === 1 ? "trade" : "trades"} written, ${fwd.open_total} still open.`}
          {fwd.held.length ? ` Not measured last night, so held as they were (never switched off): ${fwd.held.map((x) => `#${x.replace(/^#/, "")}`).join(", ")}.` : ""}
          {fwd.live_room ? ` The version with the live room's rules, #${fwd.live_room.id}, is this test's own copy, not the room above: it holds ${fwd.live_room.holds} strategies, ${fwd.live_room.same} of them among the ${fwd.live_room.of} the room holds, because this test checks "beats random buys" once a month with 20 runs and judges every strategy every day.` : ""}
          {` $${fwd.base_risk_usd} risked a trade${riskOk && riskNum !== fwd.base_risk_usd ? ` (shown at $${riskNum})` : ""}, leverage up to 20x, the size of each trade set by its stop; every fee, gap and funding paid.`}
        </p>
      )}

      <div className="flex flex-wrap items-end gap-x-4 gap-y-2 text-theme-xs text-gray-500">
        <label>last N days<input className={box} value={f.days} inputMode="numeric" placeholder="all" onChange={(e) => set("days", e.target.value)} /></label>
        <label>or from<input type="date" className={`${box} w-36`} value={f.from} onChange={(e) => set("from", e.target.value)} /></label>
        <label>to<input type="date" className={`${box} w-36`} value={f.to} onChange={(e) => set("to", e.target.value)} /></label>
        <label>min win rate %<input className={box} value={f.minWin} inputMode="decimal" onChange={(e) => set("minWin", e.target.value)} /></label>
        <label>min trades<input className={box} value={f.minTrades} inputMode="numeric" onChange={(e) => set("minTrades", e.target.value)} /></label>
        <label>min profit $<input className={box} value={f.minProfit} inputMode="decimal" onChange={(e) => set("minProfit", e.target.value)} /></label>
        <label>max worst losing run $<input className={box} value={f.maxDip} inputMode="decimal" onChange={(e) => set("maxDip", e.target.value)} /></label>
        <label>timeframes
          <select className={`${box} w-28`} value={f.tfs} onChange={(e) => set("tfs", e.target.value)}>
            <option value="">any</option><option value="both">4h and 1d</option><option value="4h">4h only</option><option value="1d">1d only</option>
          </select>
        </label>
        <label className="flex items-center gap-1"><input type="checkbox" checked={f.made} onChange={(e) => set("made", e.target.checked)} />made money in these days</label>
        <label className="flex items-center gap-1"><input type="checkbox" checked={f.live} onChange={(e) => set("live", e.target.checked)} />the live room&apos;s rules</label>
        <label>find by ID<input className={`${box} w-28`} value={f.find} placeholder="#ABCD2345" onChange={(e) => set("find", e.target.value)} /></label>
        <label>risk a trade $<input className={box} value={risk} inputMode="decimal" onChange={(e) => { setRisk(e.target.value); setPage(1); }} /></label>
        <button className="rounded border border-gray-300 px-2 py-1 dark:border-gray-700" onClick={() => { setF(EMPTY); setPage(1); setOpen(null); }}>clear all</button>
      </div>
      {!riskOk && <p className="text-theme-xs text-warning-600">Not a risk above zero: every dollar stays at the ${fwd.base_risk_usd ?? 5} measured.</p>}

      {fwd.ready && (
        <>
          <p className="text-theme-sm text-gray-700 dark:text-gray-300">
            <b>{fwd.matched} of {fwd.different} room versions</b>{fwd.filters.length ? ` with ${fwd.filters.join(", ")}` : ""} —
            practice trades that closed from {fmtWhenMs(fwd.window.lo_ms)} to {fmtWhenMs(fwd.window.hi_ms)} ({fwd.window.days} days); {fwd.traded} versions closed a trade in them.
            <span className="text-theme-xs text-gray-500"> Max TP % and max SL % cannot cut anything here: every strategy closes by its own trailing stop or average, with no fixed target or stop.</span>
          </p>
          {fwd.empty_words && <p className="text-theme-sm text-gray-700 dark:text-gray-300">{fwd.empty_words}</p>}
          <div className="overflow-x-auto">
            <Table>
              <TableHeader className="border-b border-gray-100 dark:border-white/[0.05]">
                <TableRow>
                  {head("id", "ID")}{head("win_rate", "Win rate")}{plain("Wins / losses")}{head("trades", "Trades")}{plain("A day")}
                  {head("profit", "PROFIT / TOTAL $")}{head("per_trade", "A trade")}{head("worst_run", "Worst losing run")}{head("open_now", "Open now")}
                  {plain("TP")}{plain("SL")}{plain("Leverage")}{plain("Strategies")}{plain("Rules")}
                </TableRow>
              </TableHeader>
              <TableBody className="divide-y divide-gray-100 dark:divide-white/[0.05]">
                {fwd.rows.map((r) => (
                  <Fragment key={r.id}>
                    <TableRow className={`cursor-pointer hover:bg-gray-50 dark:hover:bg-white/[0.03] ${open === r.id ? "bg-gray-50 dark:bg-white/[0.03]" : ""}`}
                      onClick={() => { setOpen(open === r.id ? null : r.id); setTPage(1); }}>
                      <TableCell className={`${td} font-medium`}>#{r.id}{r.live ? " (the live room's rules)" : ""}</TableCell>
                      <TableCell className={`${td} font-semibold`}>{pct(r.win_rate)}</TableCell>
                      <TableCell className={td}>{r.wins} / {r.losses}</TableCell>
                      <TableCell className={td}>{r.trades}</TableCell>
                      <TableCell className={td}>{r.per_day === null ? "—" : r.per_day.toFixed(2)}</TableCell>
                      <TableCell className={`${td} font-semibold ${r.trades ? (r.profit >= 0 ? "text-success-600" : "text-error-600") : ""}`}>{r.trades ? money(r.profit) : "no trade yet"}</TableCell>
                      <TableCell className={td}>{r.per_trade === null ? "—" : money(r.per_trade)}</TableCell>
                      <TableCell className={td}>{!r.trades ? "—" : r.worst_run_trades ? `${money(r.worst_run_usd)} over ${plural(r.worst_run_trades, "trade")}` : "no losses"}</TableCell>
                      <TableCell className={td}>{r.open_now ? `${r.open_now} (${money(r.open_marked)} if closed now)` : "0"}</TableCell>
                      <TableCell className={`${td} min-w-56 whitespace-normal text-theme-xs`}>{fwd.tp_rule}</TableCell>
                      <TableCell className={`${td} min-w-48 whitespace-normal text-theme-xs`}>{fwd.sl_rule}</TableCell>
                      <TableCell className={td}>{r.leverage ? (r.leverage[0] === r.leverage[1] ? `${r.leverage[0]}x` : `${r.leverage[0]}x-${r.leverage[1]}x`) : "—"}</TableCell>
                      <TableCell className={td}>{r.strategies} used, {r.on_now} on now</TableCell>
                      <TableCell className={`${td} min-w-96 whitespace-normal text-theme-xs`}>{r.words}{r.same_as.length ? ` Holding the same strategies as ${r.same_as.length} other version${r.same_as.length === 1 ? "" : "s"}: ${r.same_as.slice(0, 6).map((x) => `#${x}`).join(", ")}${r.same_as.length > 6 ? ", ..." : ""}.` : ""}</TableCell>
                    </TableRow>
                    {open === r.id && trades && (
                      <TableRow>
                        <TableCell colSpan={14} className="px-3 py-2">
                          {!trades.found ? <p className="text-theme-sm text-gray-500">{trades.why}</p> : (
                            <>
                              <p className="text-theme-sm font-semibold text-gray-700 dark:text-gray-300">
                                TOTAL PROFIT of #{r.id}&apos;s {plural(trades.matched, "practice trade")} that closed in these days ({trades.wins} won / {trades.matched - trades.wins} lost):{" "}
                                <span className={trades.total_profit >= 0 ? "text-success-600" : "text-error-600"}>{money(trades.total_profit)}</span>
                              </p>
                              <Table>
                                <TableHeader className="border-b border-gray-100 dark:border-white/[0.05]">
                                  <TableRow>{["Coin", "Timeframe", "Strategy", "Side", "Opened", "At", "Closed", "At", "Leverage", "Profit"].map((h, i) => <TableCell key={i} isHeader className={th}>{h}</TableCell>)}</TableRow>
                                </TableHeader>
                                <TableBody className="divide-y divide-gray-100 dark:divide-white/[0.05]">
                                  {tradeRows(trades.trades, false)}
                                </TableBody>
                              </Table>
                              {trades.matched === 0 && <p className="text-theme-sm text-gray-500">This version has closed no practice trade in these days yet.</p>}
                              <PageButtons cur={trades.page} pages={trades.pages} goto={setTPage} what="Practice trades" />
                              {trades.open.length > 0 && (
                                <>
                                  <p className="mt-2 text-theme-sm text-gray-700 dark:text-gray-300">Still open ({trades.open.length}), not counted in the total:</p>
                                  <Table><TableBody className="divide-y divide-gray-100 dark:divide-white/[0.05]">{tradeRows(trades.open, true)}</TableBody></Table>
                                </>
                              )}
                            </>
                          )}
                        </TableCell>
                      </TableRow>
                    )}
                  </Fragment>
                ))}
              </TableBody>
            </Table>
          </div>
          <PageButtons cur={fwd.page} pages={fwd.pages} goto={setPage} what="Room versions" />
        </>
      )}
    </div>
  );
}
