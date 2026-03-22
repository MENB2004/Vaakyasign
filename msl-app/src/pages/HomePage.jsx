// src/pages/HomePage.jsx
import React, { useEffect, useState } from "react";
import AvatarViewer from "../components/AvatarViewer";
import { SparklesIcon } from "@heroicons/react/24/solid";
import { loadAnimationsMap } from "../utils/animations";

export default function HomePage() {
  const [selection, setSelection] = useState(null);
  const [options, setOptions] = useState([
    { id: "greeting", label: "Greeting" },
    { id: "intro", label: "Introduce Self" },
  ]);
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(false);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const animMap = await loadAnimationsMap(); // expected to return an object
        // animMap could be:
        // { "greeting": "greeting_clip.glb", "intro": "intro_clip.glb" }
        // or { "greeting": { label: "Greeting", clip: "greeting_clip" }, ... }
        if (!animMap || Object.keys(animMap).length === 0) {
          throw new Error("empty animations map");
        }

        const built = Object.keys(animMap)
          .filter((key) => key.toUpperCase() === "HELLO")
          .map((key) => {
            const val = animMap[key];
            if (val && typeof val === "object") {
              return { id: key, label: val.label || key };
            }
            return { id: key, label: key };
          });

        if (mounted) {
          setOptions(built.length > 0 ? built : options);
          setSelection((prev) => prev || (built.length > 0 ? built[0].id : options[0].id));
        }
      } catch (err) {
        // If loading fails, keep fallback options (already set)
        console.warn("Failed to load animations.json — using defaults:", err);
        setSelection((prev) => prev || options[0].id);
      } finally {
        if (mounted) setLoading(false);
      }
    })();

    return () => {
      mounted = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Ensure selection is never null while loading UI
  const currentSelection = selection || options[0].id;

  return (
    <div className="grid lg:grid-cols-2 gap-8">
      {/* Left: Avatar + controls */}
      <div className="rounded-2xl p-1 bg-gradient-to-br from-primary to-mag dark:from-slate-800 dark:to-slate-900 shadow-soft">
        <div className="bg-white dark:bg-slate-800 rounded-2xl p-6 text-slate-800 dark:text-slate-100">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className="bg-primary text-white p-2 rounded-xl dark:bg-slate-700">
                <SparklesIcon className="h-6 w-6" />
              </div>
              <div>
                <h2 className="text-xl font-bold">Try MSL Animation</h2>
                <p className="text-sm text-slate-600 dark:text-slate-300">Select a phrase and preview the avatar</p>
              </div>
            </div>
            {/* Demo Toggle */}
            <button
              onClick={() => setIsDemo(!isDemo)}
              className={`text-[10px] px-2 py-1 rounded-full border transition ${
                isDemo 
                  ? "bg-green-100 border-green-200 text-green-700 dark:bg-green-900/40 dark:border-green-800 dark:text-green-400 font-bold"
                  : "bg-slate-100 border-slate-200 text-slate-600 dark:bg-slate-700 dark:border-slate-600 dark:text-slate-300"
              }`}
            >
              DEMO {isDemo ? "ON" : "OFF"}
            </button>
          </div>

          <div className="mt-4 flex flex-wrap gap-3">
            {loading ? (
              <div className="text-sm text-slate-600 dark:text-slate-300">Loading animations…</div>
            ) : (
              options.map((o) => (
                <button
                  key={o.id}
                  onClick={() => setSelection(o.id)}
                  className={`px-4 py-2 rounded-xl font-medium transition ${currentSelection === o.id
                      ? "bg-primary text-white shadow-md"
                      : "bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-200 dark:hover:bg-slate-600"
                    }`}
                  aria-pressed={currentSelection === o.id}
                >
                  {o.label}
                </button>
              ))
            )}
          </div>

          <div className="mt-6 bg-surface dark:bg-slate-900 rounded-lg overflow-hidden border border-slate-100 dark:border-slate-700">
            <div className="p-4">
              <AvatarViewer animationId={currentSelection} isDemo={isDemo} />
            </div>
          </div>
        </div>
      </div>

      {/* Right: Info card */}
      <div className="bg-gradient-to-br from-sun to-mag p-1 rounded-2xl shadow-soft dark:from-amber-600/30">
        <div className="bg-white dark:bg-slate-800 rounded-2xl p-6 text-slate-800 dark:text-slate-100">
          <h3 className="text-lg font-bold">Welcome to VaakyaSign</h3>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">Bridge between Malayalam Speech ↔ Text ↔ Sign.</p>

          <ul className="mt-6 space-y-2 text-sm text-slate-700 dark:text-slate-300">
            <li>✨ Use <strong>Text → Animation</strong> to convert input into avatar signs.</li>
            <li>📹 Use <strong>Video → Text</strong> to recognize sign videos.</li>
            <li>🌈 Responsive UI with light/dark themes.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
