import "./story.css";
export const metadata = {
  title: "Conviction — Can Vic beat the market?",
  description:
    "An interactive experiment with five signals, ten years of Apple prices and one very curious trading robot.",
};
export default function Root({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
