// src/components/Navbar.jsx
import React from "react";
import { Link, useLocation } from "react-router-dom";
import { Bars3Icon, XMarkIcon, SunIcon, MoonIcon } from "@heroicons/react/24/outline";
import useDarkMode from "../hooks/useDarkMode";

export default function Navbar() {
  const [open, setOpen] = React.useState(false);
  const loc = useLocation();
  const [isDark, setIsDark] = useDarkMode(false);

  const linkClass = (path) =>
    `px-3 py-2 rounded-lg font-medium transition ${
      loc.pathname === path ? "bg-white text-primary shadow dark:bg-slate-700 dark:text-primary" : "text-white/90 hover:bg-white/10 dark:text-white/90 dark:hover:bg-white/10"
    }`;

  return (
    <header className="sticky top-0 z-40 bg-gradient-to-r from-primary to-mag dark:from-slate-800 dark:to-slate-900">
      <div className="container mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          <Link to="/" className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-white/20 dark:bg-slate-700 flex items-center justify-center text-white font-bold">
              VS
            </div>
            <div className="text-white dark:text-slate-100">
              <div className="font-bold leading-tight">VaakyaSign</div>
              <div className="text-xs opacity-90">Malayalam Sign Communicator</div>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-2">
            <Link to="/" className={linkClass("/")}>Home</Link>
            <Link to="/text-to-animation" className={linkClass("/text-to-animation")}>Text → Animation</Link>
            <Link to="/video-to-text" className={linkClass("/video-to-text")}>Video → Text</Link>

            <button
              onClick={() => setIsDark(d => !d)}
              aria-label="Toggle dark mode"
              className="ml-4 inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-white/10 text-white hover:bg-white/20 dark:bg-slate-700 dark:text-white"
            >
              {isDark ? <SunIcon className="w-5 h-5" /> : <MoonIcon className="w-5 h-5" />}
              <span className="text-sm">{isDark ? "Light" : "Dark"}</span>
            </button>
          </nav>

          <div className="md:hidden flex items-center gap-2">
            <button
              onClick={() => setIsDark(d => !d)}
              aria-label="Toggle dark mode"
              className="p-2 rounded-md text-white/90 hover:bg-white/10 mr-2"
            >
              {isDark ? <SunIcon className="h-6 w-6" /> : <MoonIcon className="h-6 w-6" />}
            </button>

            <button
              onClick={() => setOpen(s => !s)}
              aria-label="Toggle menu"
              className="p-2 rounded-md text-white/90 hover:bg-white/10"
            >
              {open ? <XMarkIcon className="h-6 w-6" /> : <Bars3Icon className="h-6 w-6" />}
            </button>
          </div>
        </div>
      </div>

      {open && (
        <div className="md:hidden bg-gradient-to-b from-primary/90 to-mag/90 dark:from-slate-800 dark:to-slate-900 border-t border-white/10">
          <div className="container mx-auto px-4 py-4 flex flex-col gap-2">
            <Link to="/" onClick={() => setOpen(false)} className="px-3 py-2 rounded-lg text-white/95 hover:bg-white/10">Home</Link>
            <Link to="/text-to-animation" onClick={() => setOpen(false)} className="px-3 py-2 rounded-lg text-white/95 hover:bg-white/10">Text → Animation</Link>
            <Link to="/video-to-text" onClick={() => setOpen(false)} className="px-3 py-2 rounded-lg text-white/95 hover:bg-white/10">Video → Text</Link>
            <button onClick={() => { setIsDark(d => !d); setOpen(false); }} className="mt-2 inline-block px-4 py-2 rounded-lg bg-white text-primary font-semibold shadow dark:bg-slate-700 dark:text-white">
              Toggle Theme
            </button>
          </div>
        </div>
      )}
    </header>
  );
}
