"use client";
import { useEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  ArrowRight,
  ArrowLeft,
  Play,
  Pause,
  RotateCcw,
  Eye,
  AudioLines,
  ChevronRight,
  X,
  Menu,
  FlaskConical,
} from "lucide-react";
const ids = [
  "hello",
  "signals",
  "trade",
  "risk",
  "results",
  "chance",
  "proof",
  "finish",
];
const names = [
  "Meet Vic",
  "Five signals",
  "The trade",
  "Risk rules",
  "The result",
  "Luck test",
  "Proof",
  "Your turn",
];
const factors = [
  [
    "Trend",
    "Is the long-term direction up?",
    "The 50-day average was 12.6% above the 200-day average.",
    "+9.4",
  ],
  [
    "Momentum",
    "Has the price climbed recently?",
    "Apple gained 2.7% over the last 20 trading sessions.",
    "+3.1",
  ],
  [
    "Volume",
    "Are the up days the busy days?",
    "Relative volume on up days averaged 96% of the volume on down days.",
    "−4.1",
  ],
  [
    "Volatility",
    "Is the market calm?",
    "The volatility signal scored 38.9 out of 100, below the neutral 50.",
    "−2.2",
  ],
  [
    "Rejection",
    "Do buyers step in after a dip?",
    "Vic weighs how far prices bounce off their lows against how far they fall from their highs. Recent, busy days count more.",
    "+6.0",
  ],
];
function Brand() {
  return (
    <a className="brand" href="#hello" aria-label="Conviction home">
      <svg width="36" height="36" viewBox="0 0 36 36" fill="none">
        <path
          d="M6 21L14 9L22 26L31 12"
          stroke="#95bdff"
          strokeWidth="5.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="6" cy="21" r="4" fill="#fc91b0" />
        <circle cx="31" cy="12" r="4" fill="#f9fbff" />
      </svg>
      Conviction
    </a>
  );
}
export default function Story() {
  const [i, setI] = useState(0),
    [focus, setFocus] = useState(0),
    [revealed, reveal] = useState(false),
    [cheat, setCheat] = useState(false),
    [paused, pause] = useState(false),
    [menu, setMenu] = useState(false),
    [ready, readySet] = useState(false),
    [tap, setTap] = useState(0);
  const canvas = useRef(),
    model = useRef({}),
    input = useRef(false),
    last = useRef(0);
  const film = useRef(),
    playing = useRef(false),
    [tour, setTour] = useState("off"),
    [audioError, setError] = useState(false);
  const drag = useRef({ x: 0, y: 0 }),
    grab = useRef(null);
  const stopTour = () => {
    film.current?.pause();
    playing.current = false;
    setTour("off");
  };
  function tourToggle() {
    const audio = film.current;
    if (tour === "playing") {
      audio.pause();
      setTour("held");
      return;
    }
    if (tour === "off") {
      setMenu(false);
      setError(false);
      setFocus(0);
      reveal(false);
      setCheat(false);
      setI(0);
      audio.currentTime = 0;
      history.replaceState(null, "", "#hello");
    }
    playing.current = true;
    setTour("playing");
    audio.play().catch(() => {
      if (playing.current) {
        setError(true);
        stopTour();
      }
    });
  }
  function syncAudio() {
    if (!playing.current || film.current.paused) return;
    const t = film.current.currentTime;
    const chapter = [6.1, 19.4, 28.1, 35.1, 47.4, 55.2, 65.5].filter(
      (at) => at <= t,
    ).length;
    setI(chapter);
    if (location.hash !== "#" + ids[chapter])
      history.replaceState(null, "", "#" + ids[chapter]);
    if (chapter === 1)
      setFocus([10.9, 12.4, 14.1, 15.4].filter((at) => at <= t).length);
    if (chapter === 6) setCheat(t >= 62.65);
  }
  function startDrag(e) {
    if (paused || e.button !== 0) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    grab.current = { x: e.clientX, y: e.clientY, id: e.pointerId };
  }
  function moveDrag(e) {
    const at = grab.current;
    if (at?.id !== e.pointerId) return;
    const size = Math.max(1, e.currentTarget.parentNode.clientHeight) / 5.3;
    drag.current.x = Math.max(-1.24, Math.min(1.24, (e.clientX - at.x) / size));
    drag.current.y = Math.max(-0.85, Math.min(0.84, (at.y - e.clientY) / size));
  }
  function release() {
    grab.current = null;
    drag.current.x = drag.current.y = 0;
  }
  const go = (n) => {
    stopTour();
    release();
    n = Math.max(0, Math.min(7, n));
    if (i === 7 && n === 0) {
      setCheat(false);
      reveal(false);
      setFocus(0);
      setTap(0);
    }
    setI(n);
    setMenu(false);
    history.replaceState(null, "", "#" + ids[n]);
  };
  useEffect(() => {
    const sync = () => {
      stopTour();
      setI(Math.max(0, ids.indexOf(location.hash.slice(1))));
    };
    sync();
    window.addEventListener("hashchange", sync);
    pause(matchMedia("(prefers-reduced-motion: reduce)").matches);
    let done = false,
      cleanup;
    import("../scene/stage")
      .then(({ start }) => {
        if (!done)
          cleanup = start(canvas.current, model, readySet, (j) => {
            stopTour();
            setFocus(j);
          });
      })
      .catch((e) => console.warn("Using illustrated fallback", e));
    return () => {
      done = true;
      cleanup?.();
      window.removeEventListener("hashchange", sync);
    };
  }, []);
  useEffect(() => {
    let sum = 0,
      until = 0;
    const key = (e) => {
      if (e.key === "Escape") setMenu(false);
      if (e.altKey || e.metaKey || e.ctrlKey) return;
      if (["ArrowRight", "ArrowLeft"].includes(e.key)) {
        e.preventDefault();
        go(i + (e.key === "ArrowRight" ? 1 : -1));
      }
    };
    const wheel = (e) => {
      if (
        menu ||
        playing.current ||
        e.ctrlKey ||
        innerHeight < 630 ||
        innerWidth < 900 ||
        Math.abs(e.deltaY) < 4
      )
        return;
      const now = performance.now();
      if (now - last.current < 900) return;
      if (now > until) sum = 0;
      until = now + 230;
      sum += e.deltaY;
      if (Math.abs(sum) > 60) {
        go(i + Math.sign(sum));
        last.current = now;
        sum = 0;
      }
    };
    window.addEventListener("keydown", key);
    window.addEventListener("wheel", wheel, { passive: true });
    return () => {
      window.removeEventListener("keydown", key);
      window.removeEventListener("wheel", wheel);
    };
  }, [i, menu]);
  const mood = [
    "happy",
    "curious",
    revealed ? "sad" : "smug",
    "nervous",
    "sad",
    "nervous",
    cheat ? "caught" : "smug",
    "happy",
  ][i];
  useEffect(() => {
    model.current = { i, focus, revealed, cheat, paused, tap, mood, drag };
  }, [i, focus, revealed, cheat, paused, tap, mood]);
  const f = factors[focus],
    next = [
      "Start the story",
      "See the trade",
      "Check the rules",
      "See the results",
      "Test his luck",
      "Try to catch him",
      "Finish story",
      "Replay story",
    ][i];
  const sections = [
    <>
      <h1>
        Can Vic beat
        <br />
        the <em>market?</em>
      </h1>
      <p>
        Meet Vic, a little trading bot with five signals and ten years of Apple
        prices. See how his decisions hold up.
      </p>
    </>,
    <>
      <h1>
        Five signals.
        <br />
        <em>One score.</em>
      </h1>
      <div className="switches">
        {factors.map(([name], j) => (
          <button
            key={name}
            aria-pressed={focus === j}
            onClick={() => {
              stopTour();
              setFocus(j);
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <div className="fact">
        <b>{f[1]}</b>
        <p>{f[2]}</p>
        <strong>{f[3]} points</strong> · 30 Nov 2026
      </div>
    </>,
    <>
      <h1>
        {revealed ? "A $626" : "62 out of 100."}
        <br />
        <em>{revealed ? "loss." : "Vic buys."}</em>
      </h1>
      <p>
        {revealed
          ? "Vic bought 40 shares at the next open. On 14 December, the price hit his stop. Fees and slippage pushed the loss past the planned $607."
          : "30 November 2026. A strong trend pushed Vic above his buy threshold of 60. He plans to buy 40 shares at the next open."}
      </p>
      <button
        className="smallAction"
        onClick={() => {
          stopTour();
          reveal(!revealed);
        }}
      >
        <Eye size={18} />
        {revealed ? "Hide outcome" : "Reveal what happened"}
      </button>
    </>,
    <>
      <h1>
        Even Vic
        <br />
        <em>has limits.</em>
      </h1>
      <p>
        Vic plans to risk 0.5% per trade. A sudden price gap can cost more. If
        the account falls 10% from its peak, he exits and sits out 21 sessions.
      </p>
      <a className="smallAction" href="/lab#risk">
        Inspect risk rules <ArrowUpRight size={16} />
      </a>
    </>,
    <>
      <h1>
        Vic made
        <br />
        <em>+0.83%</em>
      </h1>
      <p>
        Holding the same average amount of Apple returned <b>+3.18%</b>. We
        locked the rules before opening the final two years of prices.
      </p>
      <div className="fact">2025–26 · After costs · 7 closed trades</div>
    </>,
    <>
      <h1>
        Better
        <br />
        than <em>luck?</em>
      </h1>
      <p>
        We shifted Vic’s signals to different dates. <b>683 of 1,000</b>{" "}
        versions matched or beat his return. Seven trades leave us with no
        reliable evidence of an edge.
      </p>
    </>,
    <>
      <h1>
        {cheat ? "Caught" : "Can he see"}
        <br />
        <em>{cheat ? "peeking!" : "tomorrow?"}</em>
      </h1>
      <p>
        {cheat
          ? "The planted bug used tomorrow’s price. One earlier decision changed, exposing the leak."
          : "We changed prices after 30 June 2021. All 1,131 earlier decisions stayed the same. Try giving Vic a peek at tomorrow."}
      </p>
      <button
        className="smallAction"
        onClick={() => {
          stopTour();
          setCheat(!cheat);
        }}
      >
        {cheat ? "Remove the bug" : "Plant a bug"} <RotateCcw size={16} />
      </button>{" "}
      <a className="prooflink" href="/proof">
        Run the check ↗
      </a>
    </>,
    <>
      <h1>
        Your turn
        <br />
        to <em>test Vic.</em>
      </h1>
      <p>
        Replay a day, take away a signal or audit a trade. The research lab puts
        ten years of decisions in your hands.
      </p>
      <a className="smallAction" href="/one-page.pdf">
        Read the one-pager <ArrowUpRight size={16} />
      </a>
    </>,
  ];
  return (
    <main
      className={"story c" + i + (paused ? " paused" : "")}
      onTouchStart={(e) => {
        if (e.target.closest(".hit")) {
          input.current = null;
          return;
        }
        const t = e.touches[0];
        input.current = [t.clientX, t.clientY];
      }}
      onTouchEnd={(e) => {
        if (!input.current) return;
        const t = e.changedTouches[0];
        const dx = t.clientX - input.current[0];
        if (
          !menu &&
          Math.abs(dx) > 70 &&
          Math.abs(dx) > Math.abs(t.clientY - input.current[1]) * 2
        )
          go(i - Math.sign(dx));
      }}
    >
      <audio
        src="/tour.mp3"
        preload="none"
        ref={film}
        onTimeUpdate={syncAudio}
        onEnded={() => {
          stopTour();
          setI(7);
          history.replaceState(null, "", "#finish");
        }}
      />
      <div className="sky" />
      <header className="top">
        <Brand />
        <div className="topnav">
          <div className="tourBtns">
            <button
              className="tourBtn"
              aria-label={
                tour === "off"
                  ? "Start narrated tour"
                  : tour === "playing"
                    ? "Pause tour"
                    : "Resume tour"
              }
              title="Narrated tour · 75 seconds"
              onClick={tourToggle}
            >
              {tour === "playing" ? (
                <Pause size={17} />
              ) : tour === "held" ? (
                <Play size={17} />
              ) : (
                <AudioLines size={18} />
              )}{" "}
              <span>
                {tour === "off"
                  ? "Guided tour"
                  : tour === "playing"
                    ? "Pause tour"
                    : "Resume tour"}
              </span>
            </button>
            {tour !== "off" && (
              <button aria-label="Exit tour" onClick={() => go(i)}>
                <X size={16} />
              </button>
            )}
          </div>
          <button
            aria-label="Chapters"
            title="Chapters"
            className="chapterMenu"
            onClick={() => setMenu(!menu)}
            aria-expanded={menu}
          >
            {menu ? <X size={17} /> : <Menu size={17} />} Chapters
          </button>
          <i />
          <a href="/lab">
            <FlaskConical size={17} />
            Research lab
            <ArrowUpRight size={16} />
          </a>
        </div>
        {audioError && (
          <a className="audioError" href="/video">
            Audio unavailable · Open film
          </a>
        )}
        {menu && (
          <nav className="dropdown">
            {names.map((s, n) => (
              <button
                key={s}
                aria-current={n === i ? "step" : undefined}
                onClick={() => go(n)}
              >
                0{n + 1}　{s}
                <ChevronRight size={16} />
              </button>
            ))}
            <a href="/video">
              Watch demo <Play size={14} />
            </a>
          </nav>
        )}
      </header>
      <div className="spread" onClick={() => setMenu(false)}>
        <section className="copy" key={i} aria-live="polite">
          <div className="eyebrow">
            <span />
            {
              [
                "An interactive trading story",
                "Inside the model",
                "Decision replay",
                "Risk management",
                "The sealed test",
                "Random timing",
                "Look-ahead test",
                "Explore the data",
              ][i]
            }
          </div>
          {sections[i]}
          <div className="actions">
            {i === 7 ? (
              <a href="/lab" className="mainAction">
                Open research lab <ArrowUpRight size={19} />
              </a>
            ) : (
              <button className="mainAction" onClick={() => go(i + 1)}>
                {next}
                <ArrowRight size={20} />
              </button>
            )}
            {i === 0 ? (
              <a className="watch" href="/video">
                <span>
                  <Play size={14} fill="currentColor" />
                </span>
                Watch demo <small>1:15</small>
              </a>
            ) : i === 7 ? (
              <button className="watch" onClick={() => go(0)}>
                <RotateCcw size={16} />
                Replay
              </button>
            ) : (
              <button className="watch" onClick={() => go(i - 1)}>
                <ArrowLeft size={16} />
                Back
              </button>
            )}
          </div>
        </section>
        <div className="stage">
          <canvas
            ref={canvas}
            aria-hidden="true"
            style={{ opacity: ready ? 1 : 0 }}
          />
          {!ready && (
            <img
              className="proxy"
              alt="Vic"
              src={
                "/vic/" +
                ({ nervous: "cautious", smug: "suspicious" }[mood] || mood) +
                (paused ? "-still" : "") +
                ".webp"
              }
            />
          )}
          <button
            className="hit"
            aria-label="Play with Vic"
            onPointerDown={startDrag}
            onPointerMove={moveDrag}
            onPointerUp={release}
            onPointerCancel={release}
            onLostPointerCapture={release}
            onClick={() => setTap((n) => n + 1)}
          />
          {i === 0 && (
            <aside className="note">
              {tap
                ? ["Wheee!", "Drag me!", "Hi there!"][tap % 3]
                : "Psst, tap me!"}
              <svg width="75" height="42" viewBox="0 0 75 42" fill="none">
                <path
                  d="M71 3Q62 34 7 32M17 21L4 32L18 39"
                  stroke="currentColor"
                  strokeWidth="2.2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </aside>
          )}
        </div>
      </div>
      <footer className="rail">
        <div className="pageNum">
          <b>0{i + 1}</b> / 08 <span>{names[i]}</span>
        </div>
        <div className="steps">
          {names.map((s, n) => (
            <button
              title={s}
              aria-label={s}
              key={s}
              aria-current={n === i ? "step" : undefined}
              className={n <= i ? "filled" : ""}
              onClick={() => go(n)}
            />
          ))}
        </div>
        <div className="move">
          <button
            aria-label={paused ? "Resume motion" : "Pause motion"}
            title={paused ? "Resume motion" : "Pause motion"}
            onClick={() => pause(!paused)}
          >
            {paused ? <Play size={16} /> : <Pause size={16} />}
          </button>
          <button
            disabled={!i}
            aria-label="Previous chapter"
            onClick={() => go(i - 1)}
          >
            <ArrowLeft size={19} />
          </button>
          <button
            aria-label={i === 7 ? "Restart" : "Next chapter"}
            onClick={() => go((i + 1) % 8)}
          >
            {i === 7 ? <RotateCcw size={19} /> : <ArrowRight size={19} />}
          </button>
        </div>
      </footer>
    </main>
  );
}
