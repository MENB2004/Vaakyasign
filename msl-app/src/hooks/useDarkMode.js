// src/hooks/useDarkMode.js
import { useEffect, useState } from "react";

export default function useDarkMode(initial = false) {
  const [isDark, setIsDark] = useState(() => {
    try {
      const saved = localStorage.getItem("vaakyasign_dark");
      if (saved !== null) return saved === "1";
    } catch (e) { }
    return initial;
  });

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) root.classList.add("dark");
    else root.classList.remove("dark");
    try {
      localStorage.setItem("vaakyasign_dark", isDark ? "1" : "0");
    } catch (e) { }
  }, [isDark]);

  return [isDark, setIsDark];
}
