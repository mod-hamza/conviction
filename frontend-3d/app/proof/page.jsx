"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowUpRight,
  Bug,
  ShieldCheck,
  ChevronDown,
} from "lucide-react";
import experiments from "../../data/proof.json";
import s from "./proof.module.css";

const paths = ["Actual prices", "Simulated jump", "Simulated drop"];
const tones = ["#88caff", "#fc91af", "#b8a4ff"];
const modes = [
  "Original rules",
  "Use tomorrow’s score",
  "Buy on tomorrow’s rise",
];
const dates = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});
const pretty = (iso) => dates.format(new Date(iso));
const pct = (n) => (n > 0 ? "+" : "") + n.toFixed(2) + "%";
function Dot({ i }) {
  return <span className={s.dot} style={{ background: tones[i] }} />;
}

function Chart({ data }) {
  const [cursor, setCursor] = useState(null);
  const { prices, labels } = data;
  const mid = (labels.length - 1) / 2;
  const i = cursor ?? mid;
  const max = Math.ceil(Math.max(...prices.flat()) / 40) * 40;
  const x = (j) => (j / (labels.length - 1)) * 100;
  const y = (v) => (1 - v / max) * 100;
  return (
    <section className={s.visual} aria-label="AAPL closing prices">
      <div className={s.chartHeader}>
        <strong>AAPL · Daily close</strong>
        <span>{pretty(labels[i])}</span>
      </div>
      <div className={s.legend}>
        {paths.map((label, k) => (
          <span key={label}>
            <Dot i={k} />
            {label}
            <b>${prices[k][i].toFixed(2)}</b>
          </span>
        ))}
      </div>
      <div
        className={s.plot}
        onPointerMove={(e) => {
          const r = e.currentTarget.getBoundingClientRect();
          setCursor(
            Math.max(
              0,
              Math.min(
                labels.length - 1,
                Math.round(
                  ((labels.length - 1) * (e.clientX - r.left)) / r.width,
                ),
              ),
            ),
          );
        }}
        onPointerLeave={() => setCursor(null)}
      >
        {[0, 1, 2, 3, 4].map((k) => (
          <div key={k} className={s.tick} style={{ top: k * 25 + "%" }}>
            <span>${(max * (4 - k)) / 4}</span>
          </div>
        ))}
        <svg
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          {prices.map((series, k) => (
            <polyline
              key={k}
              points={series
                .map((v, j) => (k && j < mid ? "" : x(j) + "," + y(v)))
                .join(" ")}
              fill="none"
              stroke={tones[k]}
              strokeWidth="2"
              strokeLinejoin="round"
              vectorEffect="non-scaling-stroke"
            />
          ))}
        </svg>
        <div className={s.cut}>
          <span>Cutoff</span>
        </div>
        <div className={s.cursor} style={{ left: x(i) + "%" }}>
          {prices.map((series, k) =>
            k && i <= mid ? null : (
              <i
                key={k}
                style={{ top: y(series[i]) + "%", background: tones[k] }}
              />
            ),
          )}
        </div>
        <input
          type="range"
          aria-label="Inspect a trading day"
          aria-valuetext={
            pretty(labels[i]) + " actual price $" + prices[0][i].toFixed(2)
          }
          min={0}
          max={labels.length - 1}
          value={i}
          onChange={(e) => setCursor(Number(e.target.value))}
        />
      </div>
      <div className={s.axis}>
        <span>{pretty(labels[0])}</span>
        <span>{pretty(data.date)}</span>
        <span>{pretty(labels.at(-1))}</span>
      </div>
    </section>
  );
}

export default function ProofPage() {
  const [index, setIndex] = useState(0);
  const [mode, setMode] = useState(0);
  const data = experiments[index];
  const run = data.examples[mode];
  const caught = run.changed > 0;
  const emotion = caught ? "caught" : "happy";
  const Icon = caught ? Bug : ShieldCheck;
  return (
    <main className={s.page}>
      <div className={s.wrap}>
        <nav className={s.nav}>
          <Link href="/#proof">
            <ArrowLeft size={17} /> Back to the story
          </Link>
          <Link href="/lab">
            Research lab <ArrowUpRight size={17} />
          </Link>
        </nav>
        <div className={s.heading}>
          <div>
            <div className={s.kicker}>AAPL &nbsp; / &nbsp; LOOK-AHEAD TEST</div>
            <h1>
              Catch Vic <em>cheating.</em>
            </h1>
            <p>
              Change every price after a date. If Vic only used information he
              had then, every earlier decision should stay the same.
            </p>
          </div>
          <picture key={emotion}>
            <source
              media="(prefers-reduced-motion: reduce)"
              srcSet={"/vic/" + emotion + "-still.webp"}
            />
            <img
              src={"/vic/" + emotion + ".webp"}
              alt=""
              width="176"
              height="176"
            />
          </picture>
        </div>
        <div className={s.controls}>
          <label>
            Change prices after
            <span className={s.select}>
              <select
                value={index}
                onChange={(e) => setIndex(Number(e.target.value))}
              >
                {experiments.map(({ date }, k) => (
                  <option value={k} key={date}>
                    {pretty(date)}
                  </option>
                ))}
              </select>
              <ChevronDown size={17} />
            </span>
          </label>
          <div>
            <span>Choose a rule to test</span>
            <div className={s.buttons}>
              {modes.map((title, k) => (
                <button
                  key={title}
                  aria-pressed={mode === k}
                  onClick={() => setMode(k)}
                >
                  {k === 0 ? <ShieldCheck size={16} /> : <Bug size={16} />}
                  {title}
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className={s.columns}>
          <Chart key={data.date} data={data} />
          <section className={s.audit} data-failed={caught} aria-live="polite">
            <h2>
              <Icon size={25} />
              {caught ? "Caught in the act." : "No changes detected."}
            </h2>
            <p>
              {caught
                ? "Changing later prices changed Vic’s score on " +
                  pretty(data.date) +
                  ". That exposes a look-ahead bug."
                : "Every score, signal and order through " +
                  pretty(data.date) +
                  " matched. Try a rule that peeks at tomorrow."}
            </p>
            <div className={s.metrics}>
              <div>
                <b>{run.count.toLocaleString("en-US")}</b>Days checked
              </div>
              <div>
                <b>{run.changed}</b>Days changed
              </div>
            </div>
            <table>
              <thead>
                <tr>
                  <th>At cutoff</th>
                  <th>Score</th>
                  <th>Signal</th>
                  <th>Order</th>
                </tr>
              </thead>
              <tbody>
                {run.rows.map((items, k) => (
                  <tr key={k}>
                    <th>
                      <Dot i={k} />
                      {paths[k]}
                    </th>
                    {items.map((v, j) => (
                      <td key={j} data-change={v !== run.rows[0][j]}>
                        {j === 0 ? v.toFixed(2) : v.replaceAll("_", " ")}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </div>
        <div className={s.note}>
          <strong>
            {pct(run.pct)} <small>2017–22 return</small>
          </strong>
          <p>
            {caught
              ? "This return is invalid. The simulated trader had information a real trader could not have known. The original rules returned " +
                pct(data.examples[0].pct) +
                " over the same period."
              : "This is the development return after costs. Passing these checks does not guarantee that the strategy will work on unseen prices."}
          </p>
        </div>
        <details className={s.info}>
          <summary>How this experiment works</summary>
          <p>
            These comparisons were precomputed with the original Python strategy
            using only development and validation data through 2024. Each
            scenario reruns the strategy on real AAPL bars and two synthetic
            futures. One starts with a jump and one with a drop. We perturb
            volume too. The chart shows 75 sessions either side of the cutoff.
            The audit checks every session from January 2017 through the cutoff.
          </p>
          <p>
            The first planted bug moves each following day’s score back one
            session. The second sets the score to 100 if tomorrow closes higher,
            or 0 otherwise. Both can change the cutoff decision when only future
            data changes. The original strategy is untouched.
          </p>
        </details>
      </div>
    </main>
  );
}
