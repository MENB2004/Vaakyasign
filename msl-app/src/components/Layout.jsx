// src/components/Layout.jsx
import React from "react";
import { Outlet } from "react-router-dom";
import Navbar from "./Navbar";
import Footer from "./Footer";
import ErrorBoundary from "./ErrorBoundary";
import useDarkMode from "../hooks/useDarkMode";

export default function Layout() {
  // ensure the hook runs at root so dark class is applied
  const [/*isDark*/, /*setIsDark*/] = useDarkMode(false);

  return (
    <div className="flex flex-col min-h-screen bg-surface dark:bg-slate-900 text-slate-800 dark:text-slate-100 transition-colors">
      <Navbar />
      <ErrorBoundary>
        <main className="flex-1 container mx-auto px-4 py-8">
          <Outlet />
        </main>
      </ErrorBoundary>
      <Footer />
    </div>
  );
}
