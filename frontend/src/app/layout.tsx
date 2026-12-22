import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GridWorld RL Lab — Value & Policy Iteration Visualizer",
  description:
    "Interactive visualization dashboard for the 5×5 stochastic grid-world MDP powered directly by the Python implementation.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className="h-full antialiased dark">
      <body className="min-h-full bg-[#0b0e14] text-[#e8edf5]">{children}</body>
    </html>
  );
}
