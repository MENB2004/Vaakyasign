// src/pages/ISLSubsetGenerator.jsx
import React, { useState, useRef, useEffect } from "react";
import AvatarViewer from "../components/AvatarViewer";
import API from "../utils/api";
import { useSignKitAnimations } from "../hooks/useSignKitAnimations";

const GLOSSES_TO_GENERATE = [
  "BAD",
  "CAN YOU REPEAT THAT PLEASE",
  "GOOD",
  "HELLO",
  "HELP",
  "NO",
  "PLEASE",
  "SORRY",
  "THANK_YOU",
  "YES"
];

export default function ISLSubsetGenerator() {
  const [currentIndex, setCurrentIndex] = useState(-1); // -1 means ready to start
  const [isGenerating, setIsGenerating] = useState(false);
  const [logs, setLogs] = useState([]);
  const [currentText, setCurrentText] = useState("");
  
  const signKit = useSignKitAnimations();
  const canvasRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);

  const addLog = (msg) => setLogs(prev => [...prev, `[${new Date().toLocaleTimeString()}] ${msg}`]);

  useEffect(() => {
    // Attempt to find the canvas in AvatarViewer to record from it
    const findCanvas = () => {
      const canvas = document.querySelector("canvas");
      if (canvas) {
        canvasRef.current = canvas;
        addLog("Canvas found and ready for recording.");
      } else {
        setTimeout(findCanvas, 500);
      }
    };
    findCanvas();
  }, []);

  const startGeneration = () => {
    if (!canvasRef.current) return alert("Canvas not found yet!");
    setIsGenerating(true);
    addLog("Starting synthetic generation...");
    processNext(0);
  };

  const processNext = async (index) => {
    if (index >= GLOSSES_TO_GENERATE.length) {
      setIsGenerating(false);
      setCurrentIndex(-1);
      addLog("Done! All clips generated.");
      return;
    }

    const gloss = GLOSSES_TO_GENERATE[index];
    setCurrentIndex(index);
    addLog(`Processing: ${gloss}`);

    // 1. Prepare for recording
    chunksRef.current = [];
    const stream = canvasRef.current.captureStream(30); // 30 FPS
    mediaRecorderRef.current = new MediaRecorder(stream, { mimeType: "video/webm;codecs=vp9" });
    
    mediaRecorderRef.current.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data);
    };

    mediaRecorderRef.current.onstop = async () => {
      const blob = new Blob(chunksRef.current, { type: "video/webm" });
      addLog(`Captured ${gloss} (${(blob.size / 1024).toFixed(1)} KB)`);
      
      // Upload to backend
      const formData = new FormData();
      formData.append("file", blob, `${gloss.toLowerCase()}.webm`);
      formData.append("gloss", gloss);

      try {
        await API.post("/dataset/upload-synthetic", formData);
        addLog(`Successfully uploaded ${gloss}`);
      } catch (err) {
        addLog(`Error uploading ${gloss}: ${err.message}`);
      }

      // Next word
      setTimeout(() => processNext(index + 1), 1000);
    };

    // 2. Start Animation and Recording
    mediaRecorderRef.current.start();
    signKit.sign(gloss);

    // We need a way to know when procedural animation is done.
    // signKit.isPending becomes true when signing starts and false when queue empty.
    // However, we just started it, so it might take a frame to become true.
    
    const checkStatus = () => {
      if (signKit.animationsQueue.current.length === 0 && !signKit.isPending.current) {
        // Animation finished
        setTimeout(() => {
          if (mediaRecorderRef.current.state === "recording") {
            mediaRecorderRef.current.stop();
          }
        }, 500); // Small buffer at end
      } else {
        setTimeout(checkStatus, 100);
      }
    };

    // Wait for it to become pending first
    let attempts = 0;
    const waitForStart = () => {
      if (signKit.isPending.current || attempts > 10) {
        checkStatus();
      } else {
        attempts++;
        setTimeout(waitForStart, 50);
      }
    };
    waitForStart();
  };

  return (
    <div className="max-w-4xl mx-auto p-8 space-y-8">
      <div className="bg-white dark:bg-slate-800 rounded-2xl p-8 shadow-soft">
        <h1 className="text-2xl font-bold mb-4">ISL Subset Synthetic Generator</h1>
        <p className="text-slate-600 dark:text-slate-300 mb-6">
          This tool generates synthetic sign clips for the ISL Subset using the Sign-Kit avatar engine.
          It will automatically capture the canvas and upload the videos to the backend.
        </p>

        <div className="flex gap-4 mb-8">
          <button
            onClick={startGeneration}
            disabled={isGenerating || !canvasRef.current}
            className="px-6 py-3 rounded-xl bg-primary text-white font-bold shadow-lg disabled:opacity-50"
          >
            {isGenerating ? "Generating..." : "Start Generation"}
          </button>
          
          <button
            onClick={() => setLogs([])}
            className="px-6 py-3 rounded-xl border bg-slate-50 dark:bg-slate-700 font-bold"
          >
            Clear Logs
          </button>
        </div>

        <div className="grid lg:grid-cols-2 gap-8">
          <div className="bg-surface dark:bg-slate-900 rounded-xl overflow-hidden border border-slate-100 dark:border-slate-700">
            <AvatarViewer 
              mode="procedural"
              animationsQueue={signKit.animationsQueue}
              isPending={signKit.isPending}
              isPaused={signKit.isPaused}
              speed={signKit.speed}
              pauseTime={signKit.pauseTime}
              onTextUpdate={setCurrentText}
            />
            <div className="p-4 bg-slate-100 dark:bg-slate-800 text-center font-mono">
              Current: {currentIndex >= 0 ? GLOSSES_TO_GENERATE[currentIndex] : "IDLE"}
              <br/>
              Text: {currentText}
            </div>
          </div>

          <div className="bg-black/90 text-green-400 p-4 rounded-xl font-mono text-xs h-96 overflow-y-auto custom-scrollbar">
            {logs.length === 0 ? "Ready for generation..." : logs.map((log, i) => (
              <div key={i}>{log}</div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
