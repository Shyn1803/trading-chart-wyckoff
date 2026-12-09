import { darkTheme, lightTheme } from "openalgo-charts";

export const chartTheme = (theme: "dark" | "light") =>
  theme === "dark"
    ? {
        ...darkTheme,
        background: "#0c1118",
        grid: "#263342",
        axisText: "#b9c7d9",
        axisFontSize: 12,
        axisLine: "#3b4b60",
        upColor: "#58e0b0",
        downColor: "#ff8397",
        wickUpColor: "#58e0b0",
        wickDownColor: "#ff8397",
        lineColor: "#8abfff",
      }
    : {
        ...lightTheme,
        axisText: "#425369",
        axisFontSize: 12,
        upColor: "#087456",
        downColor: "#bb2647",
        wickUpColor: "#087456",
        wickDownColor: "#bb2647",
      };

export const overlayPalette = (theme: "dark" | "light") =>
  theme === "dark"
    ? {
        entry: "#a3ccff",
        profit: "#88f0c4",
        loss: "#ff9baa",
        warning: "#f6ce83",
        neutral: "#bfccdd",
        surface: "#101b29",
        ink: "#f2f6fc",
        bullBg: "#123c32",
        bearBg: "#472430",
        rangeFill: "rgba(246,206,131,.05)",
      }
    : {
        entry: "#215a9b",
        profit: "#08694e",
        loss: "#ac2442",
        warning: "#805511",
        neutral: "#46576c",
        surface: "#ffffff",
        ink: "#172638",
        bullBg: "#e4f4ed",
        bearBg: "#fce8ed",
        rangeFill: "rgba(128,85,17,.05)",
      };
