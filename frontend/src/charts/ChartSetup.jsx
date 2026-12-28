import {
  Chart as ChartJS,
  ArcElement,
  BarElement,
  CategoryScale,
  Filler,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
  Title,
} from "chart.js";

ChartJS.register(
  ArcElement,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

export const CHART_COLORS = {
  navy: "#162d4c",
  teal: "#0d9488",
  tealLight: "#14b8a6",
  coral: "#e11d48",
  amber: "#d97706",
  emerald: "#059669",
  slate: "#64748b",
  indigo: "#4f46e5",
};
