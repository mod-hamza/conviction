import { ArrowLeft, ArrowUpRight } from "lucide-react";
export default function Video() {
  return (
    <main className="film">
      <header>
        <a href="/">
          <ArrowLeft size={18} />
          Back to story
        </a>
        <a href="/lab">
          Research lab <ArrowUpRight size={18} />
        </a>
      </header>
      <video
        aria-label="Conviction, a captioned 75-second demo"
        src="/conviction.mp4"
        playsInline
        preload="metadata"
        controls
      />
      <footer>
        <strong>Meet Vic</strong>75 seconds · Simulated trades · AI voice
      </footer>
    </main>
  );
}
