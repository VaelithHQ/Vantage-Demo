/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Dark monochrome palette — black/grey backgrounds throughout, light
        // text, zero hue anywhere. Same source as the logo's metallic
        // gradient, just read from the dark end of it instead of the light
        // end.
        paper: "#131313",        // page background — near black
        "paper-card": "#1B1B1D", // card / surface background, one step up
        ink: "#F2F2F0",          // primary text AND solid high-contrast fills (buttons/badges)
        "ink-soft": "#BEBEBC",   // secondary body text
        line: "#2C2C2E",         // standard borders
        "line-soft": "#232325",  // subtle dividers
        slate: "#8C8C8A",        // tertiary text, labels, captions
        ash: "#5C5C5A",          // muted / placeholder / lowest-emphasis text
        fog: "#242426",          // subtle raised surface (hover states, callout boxes)
        // text color to use ON TOP of an `ink`-filled element (buttons,
        // badges, checkmarks) — since ink is now near-white, text on it
        // needs to be dark, so this reuses the page-background tone.
        "on-ink": "#131313",
        // redline = needs attention (darker/bolder in a light theme,
        // brighter/whiter in a dark one — always "the one that pops").
        // signal = calm/positive, deliberately dimmer than redline.
        redline: "#FFFFFF",
        "redline-soft": "#2A2A2C",
        signal: "#9A9A98",
        "signal-soft": "#202022",
      },
      fontFamily: {
        display: ["var(--font-display)", "sans-serif"],
        body: ["var(--font-body)", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
    },
  },
  plugins: [],
};
