// src/pages/VideoToText.jsx
import React, { useRef, useState, useEffect } from "react";
import API, { postVideoToGloss } from "../utils/api";
import Spinner from "../components/Spinner";

export default function VideoToText() {
  const fileRef = useRef();
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [selectedFile, setSelectedFile] = useState(null);
  const [localPreviewUrl, setLocalPreviewUrl] = useState(null);

  // modal preview of server-downloaded MP4
  const [modalOpen, setModalOpen] = useState(false);
  const [remotePreviewUrl, setRemotePreviewUrl] = useState(null);
  const [remoteFetchProgress, setRemoteFetchProgress] = useState(0);

  useEffect(() => {
    return () => {
      if (localPreviewUrl) URL.revokeObjectURL(localPreviewUrl);
      if (remotePreviewUrl) URL.revokeObjectURL(remotePreviewUrl);
    };
  }, [localPreviewUrl, remotePreviewUrl]);

  function onFileChange() {
    const file = fileRef.current?.files?.[0];
    setResult(null);
    if (!file) {
      setSelectedFile(null);
      if (localPreviewUrl) {
        URL.revokeObjectURL(localPreviewUrl);
        setLocalPreviewUrl(null);
      }
      return;
    }
    setSelectedFile(file);
    if (file.type.startsWith("video/")) {
      if (localPreviewUrl) URL.revokeObjectURL(localPreviewUrl);
      setLocalPreviewUrl(URL.createObjectURL(file));
    } else {
      if (localPreviewUrl) {
        URL.revokeObjectURL(localPreviewUrl);
        setLocalPreviewUrl(null);
      }
    }
  }

  async function onUpload() {
    const file = fileRef.current?.files?.[0];
    if (!file) return alert("Please select a video or animation file.");

    setLoading(true);
    setResult(null);
    setProgress(0);
    setRemotePreviewUrl(null);
    setRemoteFetchProgress(0);

    try {
      const data = await postVideoToGloss(file, (p) => setProgress(p));
      setResult(data || null);

      // if backend returns a download_url (render job or pre-rendered mp4), fetch it for modal preview
      if (data?.download_url) {
        // ensure absolute url
        const url = data.download_url.startsWith("http") ? data.download_url : (window.location.origin + data.download_url);
        // fetch blob with progress using fetch polyfill is tedious; use axios via API if same origin
        try {
          const res = await fetch(url, { method: "GET" });
          if (!res.ok) throw new Error("Failed to fetch remote mp4");
          const blob = await res.blob();
          const objUrl = URL.createObjectURL(blob);
          setRemotePreviewUrl(objUrl);
          setModalOpen(true);
        } catch (err) {
          console.error("Failed to fetch remote mp4:", err);
        }
      }
    } catch (err) {
      console.error("video upload error:", err);
      const msg =
        err?.response?.data?.detail || err?.message || "Upload failed — check console.";
      alert(msg);
    } finally {
      setLoading(false);
      setProgress(0);
    }
  }

  // fetch remote mp4 with axios for progress and show modal
  async function fetchRemotePreviewWithProgress(url) {
    setRemoteFetchProgress(0);
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error("Failed to fetch remote preview");
      const blob = await res.blob();
      const objUrl = URL.createObjectURL(blob);
      setRemotePreviewUrl(objUrl);
      setModalOpen(true);
      setRemoteFetchProgress(100);
    } catch (err) {
      console.error("fetchRemotePreview error:", err);
      alert("Failed to fetch preview video.");
    }
  }

  // Text-to-Speech function for Malayalam
  function speakText(textToSpeak) {
    if (!textToSpeak) return;

    // Use backend proxy to avoid Google TTS CORS issues
    const url = `${API.defaults.baseURL}/tts?text=${encodeURIComponent(textToSpeak)}&lang=ml`;
    const audio = new Audio(url);
    
    audio.play().catch(err => {
      console.warn("Backend TTS proxy failed, falling back to native:", err);
      // Fallback to native SpeechSynthesis
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(textToSpeak);
        utterance.lang = 'ml-IN';
        // Try to find Malayalam or Indian voice
        const voices = window.speechSynthesis.getVoices();
        const mlVoice = voices.find(v => v.lang.includes('ml'));
        if (mlVoice) utterance.voice = mlVoice;
        else {
          const inVoice = voices.find(v => v.lang.includes('IN'));
          if (inVoice) utterance.voice = inVoice;
        }
        utterance.rate = 0.9;
        window.speechSynthesis.speak(utterance);
      }
    });
  }

  return (
    
      <div className="grid lg:grid-cols-2 gap-8">
        {/* Left: upload */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl p-6 shadow-soft text-slate-800 dark:text-slate-100">
          <h2 className="text-xl font-semibold">Video / Animation → Text</h2>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">Upload a short sign video (1–3s recommended) or an animation file (.glb/.gltf) to get gloss & Malayalam text.</p>

          <input ref={fileRef} type="file" accept="video/*, .glb, .gltf" className="mt-4" onChange={onFileChange} />
          <div className="mt-4 flex gap-3">
            <button onClick={onUpload} className="px-4 py-2 rounded-xl bg-primary text-white font-semibold" disabled={loading}>
              {loading ? <Spinner size={1} /> : "Upload & Recognize"}
            </button>

            <button onClick={() => { if (fileRef.current) fileRef.current.value = null; setResult(null); setSelectedFile(null); if (localPreviewUrl) { URL.revokeObjectURL(localPreviewUrl); setLocalPreviewUrl(null); } }} className="px-4 py-2 rounded-xl border bg-slate-50 dark:bg-slate-700 text-slate-700 dark:text-slate-200">
              Reset
            </button>
          </div>

          {loading && (
            <div className="mt-3 text-sm">
              Uploading... {progress}% <span className="inline-block ml-2"><Spinner size={0.8} /></span>
            </div>
          )}

          {selectedFile && localPreviewUrl && (
            <div className="mt-4">
              <h4 className="font-medium">Local Preview</h4>
              <video src={localPreviewUrl} controls className="mt-2 w-full rounded" />
            </div>
          )}

          <p className="text-xs text-slate-500 dark:text-slate-400 mt-3">Tip: short, clear clips (1–3s) work best for demo models. For animations, upload the GLB/GLTF file that contains the clip.</p>
        </div>

        {/* Right: result */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl p-6 shadow-soft text-slate-800 dark:text-slate-100">
          <h3 className="text-lg font-semibold">Recognition Result</h3>

          {result ? (
            <div className="mt-4 space-y-4">

              {/* WORD-LEVEL RESULT */}
              {result.mode === "word" && (
                <>
                  <div>
                    <h4 className="font-medium">Gloss</h4>
                    <pre className="bg-slate-50 dark:bg-slate-700 p-3 rounded">
                      {result.gloss}
                    </pre>
                  </div>

                  <div>
                    <h4 className="font-medium">Malayalam Text</h4>
                    <div className="relative">
                      <pre className="bg-slate-50 dark:bg-slate-700 p-3 rounded pr-12">
                        {result.text}
                      </pre>
                      <button
                        onClick={() => speakText(result.text)}
                        className="absolute right-2 top-2 p-2 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-full text-slate-500 dark:text-slate-400"
                        title="Listen to Malayalam Speech"
                      >
                        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="currentColor" viewBox="0 0 16 16">
                          <path d="M11.536 14.01A8.473 8.473 0 0 0 14.026 8a8.473 8.473 0 0 0-2.49-6.01l-.708.707A7.476 7.476 0 0 1 13.025 8c0 2.071-.84 3.946-2.197 5.303l.708.707z"/>
                          <path d="M10.121 12.596A6.48 6.48 0 0 0 12.025 8a6.48 6.48 0 0 0-1.904-4.596l-.707.707A5.483 5.483 0 0 1 11.025 8a5.483 5.483 0 0 1-1.61 3.89l.706.706z"/>
                          <path d="M8.707 11.182A4.486 4.486 0 0 0 10.025 8a4.486 4.486 0 0 0-1.318-3.182L8 5.525A3.489 3.489 0 0 1 9.025 8 3.49 3.49 0 0 1 8 10.475l.707.707zM6.717 3.55A.5.5 0 0 1 7 4v8a.5.5 0 0 1-.812.39L3.825 10.5H1.5A.5.5 0 0 1 1 10V6a.5.5 0 0 1 .5-.5h2.325l2.363-1.89a.5.5 0 0 1 .529-.06z"/>
                        </svg>
                      </button>
                    </div>
                  </div>

                  <div className="text-sm text-slate-500">
                    Confidence: {(result.confidence * 100).toFixed(1)}%
                  </div>
                </>
              )}

              {/* SENTENCE-LEVEL RESULT */}
              {result.mode === "sentence" && (
                <>
                  <div>
                    <h4 className="font-medium">Gloss Sequence</h4>
                    <pre className="bg-slate-50 dark:bg-slate-700 p-3 rounded">
                      {result.gloss_sequence?.join(" → ")}
                    </pre>
                  </div>

                  <div>
                    <h4 className="font-medium">Sentence</h4>
                    <div className="relative">
                      <pre className="bg-slate-50 dark:bg-slate-700 p-3 rounded pr-12">
                        {result.transcript}
                      </pre>
                      <button
                        onClick={() => speakText(result.transcript)}
                        className="absolute right-2 top-2 p-2 hover:bg-slate-200 dark:hover:bg-slate-600 rounded-full text-slate-500 dark:text-slate-400"
                        title="Listen to Malayalam Speech"
                      >
                        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" fill="currentColor" viewBox="0 0 16 16">
                          <path d="M11.536 14.01A8.473 8.473 0 0 0 14.026 8a8.473 8.473 0 0 0-2.49-6.01l-.708.707A7.476 7.476 0 0 1 13.025 8c0 2.071-.84 3.946-2.197 5.303l.708.707z"/>
                          <path d="M10.121 12.596A6.48 6.48 0 0 0 12.025 8a6.48 6.48 0 0 0-1.904-4.596l-.707.707A5.483 5.483 0 0 1 11.025 8a5.483 5.483 0 0 1-1.61 3.89l.706.706z"/>
                          <path d="M8.707 11.182A4.486 4.486 0 0 0 10.025 8a4.486 4.486 0 0 0-1.318-3.182L8 5.525A3.489 3.489 0 0 1 9.025 8 3.49 3.49 0 0 1 8 10.475l.707.707zM6.717 3.55A.5.5 0 0 1 7 4v8a.5.5 0 0 1-.812.39L3.825 10.5H1.5A.5.5 0 0 1 1 10V6a.5.5 0 0 1 .5-.5h2.325l2.363-1.89a.5.5 0 0 1 .529-.06z"/>
                        </svg>
                      </button>
                    </div>
                  </div>
                </>
              )}

            </div>
          ) : (
            <p className="mt-4 text-slate-500 dark:text-slate-400">
              No result yet — upload a video or animation file to get started.
            </p>
          )}
        </div>


        {/* Modal for remote preview */}
        {modalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
            <div className="bg-white dark:bg-slate-800 rounded-lg max-w-3xl w-full overflow-hidden">
              <div className="p-3 border-b dark:border-slate-700 flex items-center justify-between">
                <div className="font-medium">Preview</div>
                <button onClick={() => { if (remotePreviewUrl) URL.revokeObjectURL(remotePreviewUrl); setRemotePreviewUrl(null); setModalOpen(false); }} className="px-3 py-1 rounded bg-slate-100 dark:bg-slate-700">Close</button>
              </div>
              <div className="p-4">
                {remoteFetchProgress > 0 && remoteFetchProgress < 100 && (
                  <div className="text-sm text-slate-600 dark:text-slate-300 mb-2">Fetching preview... {remoteFetchProgress}%</div>
                )}
                {remotePreviewUrl ? (
                  <video src={remotePreviewUrl} controls autoPlay className="w-full rounded" />
                ) : (
                  <div className="text-sm text-slate-600 dark:text-slate-300">No preview available.</div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
      );
}
