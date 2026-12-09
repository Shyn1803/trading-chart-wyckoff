import { darkTheme, lightTheme } from "openalgo-charts";

export const chartTheme = (theme: "dark" | "light") =>
  theme === "dark"
    ? {
        ...darkTheme,
        background: "#131722",
        grid: "#242833",
        axisText: "#b2b5be",
        axisFontSize: 12,
        axisLine: "#2a2e39",
        upColor: "#089981",
        downColor: "#f23645",
        wickUpColor: "#089981",
        wickDownColor: "#f23645",
        lineColor: "#8abfff",
      }
    : {
        ...lightTheme,
        background: "#ffffff",
        grid: "#edf0f5",
        axisText: "#425369",
        axisFontSize: 12,
        upColor: "#089981",
        downColor: "#f23645",
        wickUpColor: "#089981",
        wickDownColor: "#f23645",
      };

export const overlayPalette = (theme: "dark" | "light") =>
  theme === "dark"
    ? {
        entry: "#a3ccff",
        profit: "#88f0c4",
        loss: "#ff9baa",
        warning: "#f6ce83",
        neutral: "#bfccdd",
        surface: "#1e222d",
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
