"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  CirclePlay,
  SlidersHorizontal,
  ShieldCheck,
  BookOpen,
  CandlestickChart,
  Eye,
  EyeOff,
} from "lucide-react";
import { createContext, useContext } from "react";
import s from "./lab.module.css";

const Archive = createContext(null);
export default function Research() {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const ctrl = new AbortController();
    fetch("/archive.json", { signal: ctrl.signal })
      .then((r) => r.json())
      .then((archive) => {
        const demoDay = archive.days.findIndex((d) => d.date === "2026-11-30");
        if (demoDay < 0) throw new Error("Missing demo trade");
        setData({ ...archive, demoDay });
      })
      .catch(() => {
        if (!ctrl.signal.aborted) setFailed(true);
      });
    return () => ctrl.abort();
  }, []);
  if (!data)
    return (
      <main className={s.main}>
        <div className={s.wrap} style={{ paddingTop: "10vh" }}>
          <Link href="/">← Back to Vic</Link>
          <h1>Research lab</h1>
          <p role="status">
            {failed
              ? "The local trade archive could not load."
              : "Opening 2,509 trading sessions…"}
          </p>
          {failed && <a href="/lab">Reload archive ↗</a>}
        </div>
      </main>
    );
  return (
    <Archive.Provider value={data}>
      <Lab />
    </Archive.Provider>
  );
}
const tabs = [
  ["replay", "Replay", CandlestickChart],
  ["factors", "Factor lab", SlidersHorizontal],
  ["risk", "Risk & results", ShieldCheck],
  ["journal", "Journal", BookOpen],
];
const factors = [
  ["Trend", 25, "Is the 50-day average above the 200-day average?"],
  ["Momentum", 20, "How much has the price moved over 20 sessions?"],
  ["Volume", 15, "Are up days busier than down days?"],
  ["Volatility", 20, "Is the last month calmer than the last year?"],
  [
    "Rejection Pressure",
    20,
    "Do buyers keep stepping in after dips? Recent, high-volume sessions carry more weight.",
  ],
];
const money = (v) =>
  v.toLocaleString("en-US", { style: "currency", currency: "USD" });
const signed = (v, n = 1) => (v > 0 ? "+" : "") + v.toFixed(n);
const month = new Intl.DateTimeFormat("en-GB", {
  month: "short",
  day: "numeric",
  year: "numeric",
  timeZone: "UTC",
});
const date = (str) => month.format(new Date(str));
const pct = (v) => (v * 100).toFixed(2) + "%";
const blue = "#91aaff",
  rose = "#ff92af";

function Vic({ mood }) {
  return (
    <picture className={s.vic} aria-hidden="true">
      <source
        media="(prefers-reduced-motion: reduce)"
        srcSet={"/vic/" + mood + "-still.webp"}
      />
      <img src={"/vic/" + mood + ".webp"} alt="" width="90" height="90" />
    </picture>
  );
}

function Chart({ index, revealed }) {
  const { days } = useContext(Archive);
  const [hover, setHover] = useState(null);
  const first = Math.max(0, index - 59);
  const series = days.slice(first, index + (revealed ? 21 : 1));
  const high = Math.max(...series.map((d) => d.high)),
    low = Math.min(...series.map((d) => d.low));
  const range = high - low || 1;
  const step = 628 / Math.max(series.length, 12);
  const x = (i) => (i + 0.5) * step;
  const y = (price) => 20 + (230 * (high - price)) / range;
  const divider = (index - first + 1) * step;
  const active = series[hover] || days[index];
  return (
    <div className={s.graph}>
      <div className={s.readout}>
        <b>{date(active.date)}</b>
        <span>O {money(active.open)}</span>
        <span>H {money(active.high)}</span>
        <span>L {money(active.low)}</span>
        <span>C {money(active.close)}</span>
      </div>
      <svg
        role="img"
        aria-label={
          "Apple candlesticks from " +
          series[0].date +
          " through " +
          series.at(-1).date
        }
        viewBox="0 0 706 270"
        onPointerMove={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          setHover(
            Math.floor((706 * (e.clientX - rect.left)) / rect.width / step),
          );
        }}
        onPointerLeave={() => setHover(null)}
      >
        {revealed && divider < 628 && (
          <rect
            x={divider}
            y="5"
            width={628 - divider}
            height="260"
            fill="#96aaff"
            opacity=".08"
          />
        )}
        {[0, 0.25, 0.5, 0.75, 1].map((k) => (
          <g key={k}>
            <line
              x1="0"
              x2="628"
              y1={20 + k * 230}
              y2={20 + k * 230}
              stroke="#303852"
            />
            <text
              x="705"
              y={25 + k * 230}
              fontSize="14"
              fill="#abb6d7"
              textAnchor="end"
            >
              {money(high - k * range)}
            </text>
          </g>
        ))}
        {series.map((d, i) => (
          <g key={d.date} color={d.close >= d.open ? blue : rose}>
            <line
              x1={x(i)}
              x2={x(i)}
              y1={y(d.high)}
              y2={y(d.low)}
              stroke="currentColor"
              strokeWidth="1.35"
            />
            <rect
              rx="1"
              x={x(i) - step * 0.34}
              width={step * 0.68}
              y={y(Math.max(d.open, d.close))}
              height={Math.max(1.5, Math.abs(y(d.open) - y(d.close)))}
              fill="currentColor"
            />
          </g>
        ))}
        {revealed && (
          <line
            x1={divider}
            x2={divider}
            y1="4"
            y2="265"
            stroke="#ffdda7"
            strokeDasharray="4 5"
          />
        )}
        {series[hover] && (
          <line
            x1={x(hover)}
            x2={x(hover)}
            y1="4"
            y2="265"
            stroke="white"
            opacity=".6"
          />
        )}
      </svg>
      <div className={s.axis}>
        <span>{date(series[0].date)}</span>
        <span>
          {revealed
            ? "Dashed line marks the decision"
            : "Through the selected close"}
        </span>
        <span>{date(series.at(-1).date)}</span>
      </div>
    </div>
  );
}

function Replay({ index, select }) {
  const { days, trades, demoDay } = useContext(Archive);
  const [reveal, setReveal] = useState(false);
  const [input, setInput] = useState(days[index].date);
  const d = days[index],
    end = Math.min(index + 20, days.length - 1),
    trade = trades.find((t) => t.signal_date === d.date);
  const change = (i) => {
    setReveal(false);
    setInput(days[i].date);
    select(i);
  };
  const mood =
    reveal && trade
      ? trade.net_pnl < 0
        ? "sad"
        : "happy"
      : d.signal === "BUY"
        ? "happy"
        : d.signal === "SELL"
          ? "cautious"
          : "thinking";
  const tone =
    d.signal === "BUY" ? blue : d.signal === "SELL" ? rose : "#ffdfa7";
  const result = days[end].close / d.close - 1;
  return (
    <>
      <div className={s.grid}>
        <article className={s.panel}>
          <div className={s.split}>
            <div>
              <div className={s.label}>AAPL · Apple Inc.</div>
              <h2>{money(d.close)}</h2>
            </div>
            <div className={s.step}>
              <button
                disabled={!index}
                onClick={() => change(index - 1)}
                aria-label="Previous session"
              >
                <ChevronLeft size={18} />
              </button>
              <input
                type="date"
                aria-label="Trading date"
                min={days[0].date}
                max={days.at(-1).date}
                value={input}
                onChange={(e) => {
                  const value = e.target.value;
                  setInput(value);
                  if (value >= days[0].date && value <= days.at(-1).date) {
                    const i = days.findLastIndex((x) => x.date <= value);
                    if (i >= 0) {
                      setReveal(false);
                      select(i);
                    }
                  }
                }}
                onBlur={() => setInput(d.date)}
              />
              <button
                disabled={index === days.length - 1}
                onClick={() => change(index + 1)}
                aria-label="Next session"
              >
                <ChevronRight size={18} />
              </button>
            </div>
          </div>
          {input !== d.date && (
            <p className={s.small}>
              Showing the most recent available session through {date(d.date)}.
            </p>
          )}
          <Chart index={index} revealed={reveal} key={index} />
          <div className={s.footer}>
            <div className={s.step}>
              <button
                disabled={index === days.length - 1}
                className={s.primary}
                onClick={() => setReveal(!reveal)}
              >
                {reveal ? <EyeOff size={17} /> : <Eye size={17} />}
                {index === days.length - 1
                  ? "Last session"
                  : reveal
                    ? "Hide outcome"
                    : "Reveal outcome"}
              </button>
            </div>
            <button className={s.link} onClick={() => change(demoDay)}>
              Replay demo trade <ArrowUpRight size={15} />
            </button>
          </div>
          {reveal && (
            <p className={s.outcome} role="status">
              Over the next {end - index} sessions, Apple moved{" "}
              <strong style={{ color: result < 0 ? rose : blue }}>
                {signed(result * 100, 2)}%
              </strong>
              .{" "}
              {trade && (
                <>
                  The trade opened on {date(trade.entry_date)} and closed on{" "}
                  {date(trade.exit_date)} for{" "}
                  <strong style={{ color: trade.net_pnl < 0 ? rose : blue }}>
                    {money(trade.net_pnl)}
                  </strong>{" "}
                  after costs ({trade.exit_reason.toLowerCase()}).
                </>
              )}
            </p>
          )}
        </article>
        <article className={s.panel}>
          <div className={s.split}>
            <div className={s.label}>Vic’s call · {date(d.date)}</div>
            <Vic mood={mood} />
          </div>
          <div className={s.score}>
            <div
              className={s.gauge}
              style={{
                background:
                  "conic-gradient(" +
                  tone +
                  " " +
                  d.conviction +
                  "%, #2f3857 0)",
              }}
            >
              <b>{d.conviction.toFixed(1)}</b>
            </div>
            <div>
              <h2 style={{ color: tone }}>{d.signal}</h2>
              <span className={s.small}>
                {d.order === "NONE"
                  ? "No new order"
                  : d.order === "ENTER"
                    ? "Enter at next open"
                    : "Exit at next open"}
              </span>
            </div>
          </div>
          <p>{d.reason.charAt(0).toUpperCase() + d.reason.slice(1)}</p>
          <div className={s.rule}>
            <span>Buy ≥ 60</span>
            <span>Sell ≤ 50</span>
          </div>
          <div className={s.rule}>
            <span>Shares at close</span>
            <strong>{d.shares}</strong>
          </div>
          <div className={s.rule}>
            <span>{d.planned_stop ? "Planned stop" : "Current stop"}</span>
            <strong>
              {d.planned_stop || d.stop_price
                ? money(d.planned_stop || d.stop_price)
                : "—"}
            </strong>
          </div>
        </article>
      </div>
      <article className={s.panel}>
        <div className={s.split}>
          <h3>Inside the score</h3>
          <span className={s.small}>
            50 neutral points + five contributions
          </span>
        </div>
        <div className={s.breakdown}>
          {factors.map(([name, weight, q], i) => {
            const contribution = ((d.scores[i] - 50) * weight) / 100;
            const tint = contribution < 0 ? rose : blue;
            return (
              <div key={name}>
                <b>{name}</b>
                <p style={{ color: tint }}>
                  {signed(contribution)} <small>pts</small>
                </p>
                <div className={s.bar}>
                  <i style={{ width: d.scores[i] + "%", background: tint }} />
                </div>
                <span className={s.small}>
                  {d.scores[i].toFixed(1)} score · {weight}% weight
                </span>
                <div className={s.desc}>{q}</div>
              </div>
            );
          })}
        </div>
      </article>
    </>
  );
}

function FactorLab() {
  const { ablation } = useContext(Archive);
  const [period, setPeriod] = useState(0),
    [remove, setRemove] = useState(4);
  const full = ablation[period][0],
    cut = ablation[period][remove + 1];
  const delta = parseFloat(cut[1]) - parseFloat(full[1]);
  return (
    <div className={s.grid}>
      <article className={s.panel}>
        <div className={s.label}>Leave one factor out</div>
        <h2>{signed(delta, 2)} pp</h2>
        <p>
          Removing {factors[remove][0]} {delta < 0 ? "lowered" : "raised"} the
          total return by {Math.abs(delta).toFixed(2)} percentage points.
        </p>
        <div className={s.step}>
          {["Development · 2017–22", "Validation · 2023–24"].map((name, i) => (
            <button
              key={name}
              aria-pressed={period === i}
              onClick={() => setPeriod(i)}
            >
              {name}
            </button>
          ))}
        </div>
        <div className={s.table}>
          <table>
            <thead>
              <tr>
                <th>Metric</th>
                <th>All five</th>
                <th>Four left</th>
              </tr>
            </thead>
            <tbody>
              {[
                "Return",
                "Worst drawdown",
                "Sharpe ratio",
                "Closed trades",
                "Win rate",
                "Avg. exposure",
              ].map((name, i) => (
                <tr key={name}>
                  <td>{name}</td>
                  <td>{full[i + 1]}</td>
                  <td style={{ color: blue }}>{cut[i + 1]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </article>
      <article className={s.panel}>
        <div className={s.split}>
          <h3>Which signal should Vic ignore?</h3>
          <Vic mood={delta > 0 ? "embarrassed" : "curious"} />
        </div>
        <p>The other four weights scale up to 100%.</p>
        {factors.map(([name, w], i) => (
          <button
            className={s.switch}
            key={name}
            onClick={() => setRemove(i)}
            aria-pressed={remove === i}
          >
            {name}
            <span>
              {i === remove
                ? "Removed"
                : ((w / (100 - factors[remove][1])) * 100).toFixed(1) + "%"}
            </span>
          </button>
        ))}
        <p className={s.small}>
          These are saved runs from the original study. The sealed test stays
          out of this comparison so we can’t tune the strategy to the answer.
        </p>
      </article>
    </div>
  );
}

function Months({ run, base }) {
  const periods = new Map();
  for (const d of run) periods.set(d.date.slice(0, 7), d.equity);
  const monthly = Array.from(periods, ([m, equity]) => ({ m, equity }));
  const [focus, setFocus] = useState(0);
  function delta(i) {
    return monthly[i].equity / (i ? monthly[i - 1].equity : base) - 1;
  }
  const label = (m) =>
    new Intl.DateTimeFormat("en-GB", {
      month: "short",
      timeZone: "UTC",
    }).format(new Date(m + "-01"));
  const m = monthly[focus];
  return (
    <article className={s.panel}>
      <div className={s.split}>
        <h3>Monthly returns</h3>
        <span className={s.small}>One month reached the 1% target</span>
      </div>
      <div className={s.months}>
        {monthly.map(({ m }, i) => {
          const r = delta(i);
          const color = r < 0 ? "255,125,162" : "135,165,255";
          return (
            <button
              key={m}
              onClick={() => setFocus(i)}
              onFocus={() => setFocus(i)}
              onPointerEnter={() => setFocus(i)}
              aria-pressed={i === focus}
              style={{
                background:
                  "rgba(" +
                  color +
                  "," +
                  Math.min(0.52, 0.08 + Math.abs(r) * 18) +
                  ")",
              }}
            >
              <span>
                {label(m)} ’{m.slice(2, 4)}
              </span>
              {signed(r * 100, 2)}%
            </button>
          );
        })}
      </div>
      <div className={s.rule} aria-live="polite">
        <span>
          {label(m.m)} {m.m.slice(0, 4)} ·{" "}
          {delta(focus) >= 0.01 ? "Target met" : "Below target"}
        </span>
        <strong>
          {money(m.equity - (focus ? monthly[focus - 1].equity : base))} net
        </strong>
      </div>
    </article>
  );
}

function Results() {
  const { days, metrics, benchmarks } = useContext(Archive);
  const run = days.filter((d) => d.date >= "2025");
  const base = days[days.length - run.length - 1].equity;
  const equity = [base, ...run.map((d) => d.equity)];
  const top = Math.max(...equity),
    bottom = Math.min(...equity);
  const plot = equity
    .map((v, i) =>
      [
        (i / (equity.length - 1)) * 630,
        15 + ((top - v) / (top - bottom)) * 170,
      ].join(","),
    )
    .join(" ");
  return (
    <>
      <div className={s.grid}>
        <article className={s.panel}>
          <div className={s.label}>Sealed test · Net return</div>
          <h2>+{pct(metrics.total_return)}</h2>
          <p>
            Only {metrics.trades} trades closed. Of 1,000 shifted versions, 683
            did at least as well. We found no reliable timing advantage.
          </p>
          <svg
            className={s.equity}
            role="img"
            aria-label="Daily account equity during the final two years"
            viewBox="0 0 630 200"
          >
            <defs>
              <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
                <stop stopColor={blue} stopOpacity=".4" />
                <stop offset="100%" stopColor={blue} stopOpacity="0" />
              </linearGradient>
            </defs>
            <polygon points={"0,200 " + plot + " 630,200"} fill="url(#fill)" />
            <polyline points={plot} stroke={blue} strokeWidth="2" fill="none" />
          </svg>
          <div className={s.axis}>
            <span>Dec 2024 · {money(base)}</span>
            <span>Dec 2026 · {money(equity.at(-1))}</span>
          </div>
          <p className={s.small}>
            Continuous account from 2017, after trading costs. Idle cash earns
            no interest.
          </p>
        </article>
        <article className={s.panel}>
          <h3>Risk limits</h3>
          <p>
            Vic risks 0.5% of equity per entry, with a stop twice the average
            true range below his fill. Fees and gaps can push losses past the
            plan.
          </p>
          {[
            ["Allocation cap at entry", "25%"],
            ["Average exposure", pct(metrics.average_exposure)],
            ["Worst drawdown", pct(metrics.max_drawdown)],
            ["Losses beyond plan", metrics.losses_beyond_plan],
            ["10% drawdown pauses", metrics.breaker_trips],
            [
              "Months at 1% target",
              metrics.months_on_target + " / " + metrics.months,
            ],
          ].map(([k, v]) => (
            <div className={s.rule} key={k}>
              <span>{k}</span>
              <strong>{v}</strong>
            </div>
          ))}
          <p className={s.small}>
            A 10% fall from peak equity triggers an exit at the next open and a
            21-session pause.
          </p>
        </article>
      </div>
      <Months run={run} base={base} />
      <article className={s.panel}>
        <h3>Same dates, different strategies</h3>
        <div className={s.table}>
          <table>
            <thead>
              <tr>
                {[
                  "Portfolio",
                  "Return",
                  "Annualized",
                  "Drawdown",
                  "Volatility",
                  "Sharpe",
                  "Sortino",
                ].map((v) => (
                  <th key={v}>{v}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {benchmarks.map((row, i) => (
                <tr key={row[0]} style={{ color: i === 0 ? blue : undefined }}>
                  {row.map((val, j) => (
                    <td key={j}>{val}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className={s.small}>
          Same average exposure holds the strategy’s average stock allocation
          every day. Buy and hold puts the entire account into Apple.
        </p>
      </article>
    </>
  );
}

function Journal({ jump }) {
  const { trades } = useContext(Archive);
  const [filter, setFilter] = useState("All");
  const rows = trades
    .filter(
      (t) =>
        filter === "All" ||
        (filter === "Wins"
          ? t.net_pnl > 0
          : filter === "Losses"
            ? t.net_pnl < 0
            : t.exit_date >= "2025"),
    )
    .reverse();
  return (
    <article className={s.panel}>
      <div className={s.split}>
        <h3>{rows.length} closed trades</h3>
        <div className={s.step}>
          {["All", "Wins", "Losses", "Sealed test"].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              aria-pressed={filter === f}
            >
              {f}
            </button>
          ))}
        </div>
      </div>
      <p>
        Choose a signal date to replay that evening. Trades count in the period
        they closed.
      </p>
      <div className={s.table}>
        <table>
          <thead>
            <tr>
              {[
                "Signal",
                "Net P&L",
                "Entry",
                "Exit",
                "Shares",
                "Fill",
                "Sold at",
                "Exit reason",
                "Risk multiple",
              ].map((v) => (
                <th key={v}>{v}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((t) => (
              <tr key={t.signal_date}>
                <td>
                  <button
                    className={s.link}
                    onClick={() => jump(t.signal_date)}
                  >
                    {date(t.signal_date)}
                    <ArrowUpRight size={15} />
                  </button>
                </td>
                <td style={{ color: t.net_pnl < 0 ? rose : blue }}>
                  {money(t.net_pnl)}
                </td>
                <td>{date(t.entry_date)}</td>
                <td>{date(t.exit_date)}</td>
                <td>{t.shares}</td>
                <td>{money(t.entry_price)}</td>
                <td>{money(t.exit_price)}</td>
                <td>{t.exit_reason}</td>
                <td>{signed(t.r_multiple, 2)}R</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  );
}

function Lab() {
  const { days, demoDay } = useContext(Archive);
  const [tab, setTab] = useState("replay"),
    [index, setIndex] = useState(demoDay);
  useEffect(() => {
    const route = () =>
      setTab(tabs.find(([k]) => "#" + k === location.hash)?.[0] || "replay");
    route();
    window.addEventListener("hashchange", route);
    return () => window.removeEventListener("hashchange", route);
  }, []);
  function navigate(k) {
    location.hash = k;
    setTab(k);
  }
  function jump(d) {
    setIndex(days.findIndex((row) => row.date === d));
    navigate("replay");
    window.scrollTo(0, 0);
  }
  return (
    <main className={s.main}>
      <div className={s.wrap}>
        <header className={s.header}>
          <Link href="/">
            <ArrowLeft size={18} /> Back to Vic
          </Link>
          <Link href="/video">
            <CirclePlay size={18} /> Watch demo
          </Link>
        </header>
        <div className={s.heading}>
          <h1>
            Research lab<span>.</span>
          </h1>
          <span className={s.label}>AAPL · Historical simulation</span>
        </div>
        <nav className={s.nav} aria-label="Research sections">
          {tabs.map(([k, name, Icon]) => (
            <button
              key={k}
              onClick={() => navigate(k)}
              aria-pressed={k === tab}
            >
              <Icon size={17} />
              {name}
            </button>
          ))}
        </nav>
        {tab === "replay" ? (
          <Replay index={index} select={setIndex} />
        ) : tab === "factors" ? (
          <FactorLab />
        ) : tab === "journal" ? (
          <Journal jump={jump} />
        ) : (
          <Results />
        )}
        <footer>
          <Link href="/proof">
            Try the look-ahead test <ArrowUpRight size={14} />
          </Link>{" "}
          &nbsp; · &nbsp;{" "}
          <a href="/one-page.pdf">
            Read the one-pager <ArrowUpRight size={14} />
          </a>
          <br />
          Conviction &nbsp; / &nbsp; 2,509 sessions · 3 Jan 2017 – 24 Dec 2026 ·
          Simulated trades only
        </footer>
      </div>
    </main>
  );
}
