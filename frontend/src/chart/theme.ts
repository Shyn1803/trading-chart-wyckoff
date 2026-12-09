import { darkTheme, lightTheme, type ChartTheme } from "openalgo-charts";

export type ChartBackground = "default" | "neutral" | "blue" | `#${string}`;
export const chartBackgrounds = {
  default: "Theo giao diện",
  neutral: "Xám trung tính",
  blue: "Xanh xám",
};
export function isChartBackground(value: unknown): value is ChartBackground {
  return typeof value === "string" &&
    (Object.hasOwn(chartBackgrounds, value) || /^#[0-9a-f]{6}$/i.test(value));
}

const candleColors = {
  upColor: "#089981",
  downColor: "#f23645",
  wickUpColor: "#089981",
  wickDownColor: "#f23645",
};

const backgrounds = {
  dark: { default: "#131722", neutral: "#202124", blue: "#172334" },
  light: { default: "#ffffff", neutral: "#f5f5f5", blue: "#eef4fb" },
};

export const chartTheme = (
  theme: "dark" | "light",
  background: ChartBackground = "default",
): ChartTheme =>
  theme === "dark"
    ? {
        ...darkTheme,
        ...candleColors,
        background: background.startsWith("#") ? background : backgrounds.dark[background as keyof typeof chartBackgrounds],
        grid: "#252b35",
        axisText: "#d0d6e1",
        axisFontSize: 12,
        axisLine: "#404653",
        paneSeparator: "#404653",
        crosshair: "#7e899b",
        crosshairLabelBackground: "#434a57",
        lastPriceUp: "#087864",
        lastPriceDown: "#ad3549",
        lastPriceText: "#ffffff",
        lineColor: "#abcfff",
      }
    : {
        ...lightTheme,
        ...candleColors,
        background: background.startsWith("#") ? background : backgrounds.light[background as keyof typeof chartBackgrounds],
        grid: "#edf0f5",
        axisText: "#425369",
        axisFontSize: 12,
        crosshairLabelBackground: "#48596e",
        lastPriceUp: "#087864",
        lastPriceDown: "#ad3549",
        lastPriceText: "#ffffff",
      };

export const overlayPalette = (theme: "dark" | "light") =>
  theme === "dark"
    ? {
        entry: "#abcfff",
        profit: "#72e1bd",
        loss: "#ffa3af",
        warning: "#f3cd8f",
        neutral: "#c8cdd6",
        surface: "#12151b",
        ink: "#f3f5f8",
        bullBg: "#16342e",
        bearBg: "#3b222c",
        rewardFill: "rgba(25, 167, 138, 0.22)",
        riskFill: "rgba(222, 71, 91, 0.24)",
        entryFill: "rgba(146, 172, 204, 0.14)",
        supportFill: "rgba(25, 167, 138, 0.16)",
        resistanceFill: "rgba(222, 71, 91, 0.18)",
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
        rewardFill: "rgba(8, 105, 78, 0.12)",
        riskFill: "rgba(172, 36, 66, 0.12)",
        entryFill: "rgba(33, 90, 155, 0.10)",
        supportFill: "rgba(8, 105, 78, 0.12)",
        resistanceFill: "rgba(172, 36, 66, 0.12)",
      };
