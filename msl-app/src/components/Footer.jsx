// src/components/Footer.jsx
import React from "react";
import { SparklesIcon } from "@heroicons/react/24/solid";

export default function Footer() {
  return (
    <footer className="bg-gradient-to-r from-mag to-primary dark:from-slate-800 dark:to-slate-900 text-white mt-12">
      <div className="container mx-auto px-4 py-10 grid md:grid-cols-3 gap-8">
        <div>
          <div className="flex items-center gap-2">
            <SparklesIcon className="h-6 w-6" />
            <h3 className="font-bold text-lg">VaakyaSign</h3>
          </div>
          <p className="mt-2 text-sm text-white/80">Bridging Malayalam Sign Language with Speech & Text.</p>
        </div>

        <div>
          <h4 className="font-semibold mb-3">Quick Links</h4>
          <ul className="space-y-2 text-sm">
            <li className="hover:underline"><a href="/">Home</a></li>
            <li className="hover:underline"><a href="/text-to-animation">Text → Animation</a></li>
            <li className="hover:underline"><a href="/video-to-text">Video → Text</a></li>
          </ul>
        </div>

        <div>
          <h4 className="font-semibold mb-3">Contact</h4>
          <p className="text-sm text-white/80">📧 info@vaakyasign.org</p>
          <p className="text-sm text-white/80">📍 Kochi, Kerala, India</p>
        </div>
      </div>

      <div className="bg-black/20 py-3 text-center text-xs text-white/80">
        © {new Date().getFullYear()} VaakyaSign — All Rights Reserved.
      </div>
    </footer>
  );
}
