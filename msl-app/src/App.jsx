// src/App.jsx
import React from "react";
import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import HomePage from "./pages/HomePage";
import TextToAnimation from "./pages/TextToAnimation";
import VideoToText from "./pages/VideoToText";
import ISLSubsetGenerator from "./pages/ISLSubsetGenerator";

export default function App() {
  return (
    <Routes>
      {/* Layout wraps all pages and contains Navbar/Footer */}
      <Route path="/" element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="text-to-animation" element={<TextToAnimation />} />
        <Route path="video-to-text" element={<VideoToText />} />
        <Route path="generate-subset" element={<ISLSubsetGenerator />} />
        {/* Fallback route */}
        <Route path="*" element={<div className="p-8 text-center">Page not found</div>} />
      </Route>
    </Routes>
  );
}
