// src/pages/TextToAnimation.jsx
import React, { useState, useEffect, useRef } from "react";
import API, { postTextToSign } from "../utils/api";
import Spinner from "../components/Spinner";
import AvatarViewer from "../components/AvatarViewer";
import { loadAnimationsMap } from "../utils/animations";
import { useSignKitAnimations } from "../hooks/useSignKitAnimations";

export default function TextToAnimation() {
  const [text, setText] = useState("");
  const [gloss, setGloss] = useState(null);
  const [translatedText, setTranslatedText] = useState(null);
  const [animId, setAnimId] = useState(null);
  const [animFile, setAnimFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [animMap, setAnimMap] = useState({});
  const [downloading, setDownloading] = useState(false);
  const [isDemo, setIsDemo] = useState(false);

  // Sign-Kit integration states
  const [useSignKit, setUseSignKit] = useState(true);
  const [letterByLetter, setLetterByLetter] = useState(false);
  const [signKitBot, setSignKitBot] = useState("ybot.glb");
  const signKit = useSignKitAnimations();

  // Initialize slower defaults for better visibility
  useEffect(() => {
    if (signKit) {
      signKit.speed.current = 0.05;
      signKit.pauseTime.current = 1200;
    }
  }, [signKit]);

  // preview modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [previewFetchProgress, setPreviewFetchProgress] = useState(0);
  const previewRef = useRef(null);

  useEffect(() => {
    (async () => {
      try {
        const m = await loadAnimationsMap();
        setAnimMap(m || {});
      } catch (e) {
        console.error("Failed to load animations map:", e);
        setAnimMap({});
      }
    })();
  }, []);

  useEffect(() => {
    // cleanup object URL on unmount
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  // Speech Recognition state
  const [isListening, setIsListening] = useState(false);
  const [speechLang, setSpeechLang] = useState('en-IN');
  const recognitionRef = useRef(null);

  useEffect(() => {
    // Initialize Web Speech API
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;
      // Use the selected language
      recognition.lang = speechLang; 

      recognition.onstart = () => {
        setIsListening(true);
      };

      recognition.onresult = (event) => {
        const current = event.resultIndex;
        const transcript = event.results[current][0].transcript;
        setText((prev) => (prev ? prev + " " + transcript : transcript));
      };

      recognition.onerror = (event) => {
        console.error("Speech recognition error", event.error);
        setIsListening(false);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
    }
  }, [speechLang]);

  const toggleListening = () => {
    if (isListening) {
      recognitionRef.current?.stop();
    } else {
      recognitionRef.current?.start();
    }
  };

  async function onConvert() {
    if (!text.trim()) return;

    if (useSignKit) {
      setLoading(true);
      try {
        // Detect Malayalam: \u0D00-\u0D7F
        const isMalayalam = /[\u0D00-\u0D7F]/.test(text);
        let textToSign = text;

        if (isMalayalam) {
          const data = await postTextToSign(text);
          if (data && data.translated_text) {
            setTranslatedText(data.translated_text);
            textToSign = data.translated_text;
          }
        } else {
          // Clear translation if it's English
          setTranslatedText(null);
        }

        signKit.sign(textToSign, letterByLetter);
        
        // Track the word/phrase for download prioritization (MP4 lookup)
        setAnimId(textToSign.trim().toUpperCase());
      } catch (e) {
        console.warn("Soft-failure: Could not get translation in Sign-Kit mode:", e);
        // Fallback to original text if translation fails
        signKit.sign(text, letterByLetter);
      } finally {
        setLoading(false);
      }
      return;
    }

    setLoading(true);
    setGloss(null);
    setTranslatedText(null);
    setAnimId(null);
    setAnimFile(null);
    setPreviewUrl(null);

    try {
      const data = await postTextToSign(text);
      const { gloss: g, animation, animation_file, translated_text } = data || {};
      setGloss(g || "");
      setTranslatedText(translated_text || null);
      // Ensure animId is a string key for proper UI display and lookup
      const resolvedKey = animation || g || null;
      setAnimId(resolvedKey);
      if (animation_file) setAnimFile(animation_file);
      
      // Also trigger Sign-Kit in the background as a fallback for the 3D viewer
      const textToProcedural = translated_text || text;
      signKit.sign(textToProcedural, letterByLetter);
    } catch (err) {
      console.error("text-to-sign error:", err);
      const msg =
        err?.response?.data?.detail ||
        err?.message ||
        "Server error — check console.";
      alert(`Conversion failed: ${msg}`);
    } finally {
      setLoading(false);
    }
  }

  // Stop animation
  const onStop = () => {
    signKit.animationsQueue.current = [];
    signKit.isPending.current = false;
    signKit.setProcessedText("");
  };

  function resolveAnimationFile(animKey) {
    if (!animKey) return null;
    // If animKey is already an object (from animMap), use it directly
    const entry = (typeof animKey === "object") ? animKey : (animMap && animMap[animKey]);
    
    if (!entry) {
      if (typeof animKey === "string" && animKey.includes(".")) return animKey;
      return null;
    }
    
    if (typeof entry === "string") return entry;
    if (typeof entry === "object") {
      return entry.file || entry.clip || entry.mp4 || null;
    }
    return null;
  }

  function resolveMp4File(animKey) {
    if (!animKey) return null;
    const entry = animMap[animKey];
    if (!entry || typeof entry !== "object") return null;
    return entry.mp4 || entry.file?.endsWith(".mp4") ? entry.file : null;
  }

  function getAvatarModelUrl() {
    if (useSignKit) return `/assets/${signKitBot}`;
    
    const rawFile = animFile || resolveAnimationFile(animId);
    if (!rawFile || typeof rawFile !== "string") return "/assets/ybot.glb";

    // If it's a video file, the 3D avatar should use a fallback model (ybot.glb)
    const lowerFile = rawFile.toLowerCase();
    const isVideo = lowerFile.endsWith(".mp4") || lowerFile.endsWith(".mov");
    if (isVideo) return "/assets/ybot.glb";

    // Ensure it's a 3D model file, otherwise it's likely a clip name (e.g. "metarigAction")
    const isModel = lowerFile.endsWith(".glb") || lowerFile.endsWith(".gltf");
    if (!isModel) return "/assets/ybot.glb";

    // Fix double prefix: if it starts with assets/, don't add another /assets/
    const cleanPath = rawFile.startsWith("assets/") ? `/${rawFile}` : `/assets/${rawFile}`;
    return cleanPath;
  }

  // fetch blob (supports progress) and open preview modal
  async function fetchAndOpenPreview() {
    const key = animId || null;
    if (!key && !animFile) return alert("No animation selected to preview.");
    const filename = animFile || resolveAnimationFile(key) || key;
    if (!filename) return alert("Unable to determine animation filename.");

    setDownloading(true);
    setPreviewFetchProgress(0);
    try {
      let res;
      if (animFile) {
        res = await API.get(`/downloads/animation/${encodeURIComponent(filename)}`, {
          responseType: "blob",
          onDownloadProgress: (evt) => {
            if (evt.total) {
              setPreviewFetchProgress(Math.round((evt.loaded / evt.total) * 100));
            }
          },
        });
      } else {
        // fetch from /assets/
        const sanitized = filename.replace(/^\/?assets\//i, "").replace(/^\//, "");
        const assetUrl = new URL(`/assets/${sanitized}`, window.location.origin).toString();
        // use fetch with streaming progress: fallback to simple fetch then no progress percent
        const fetched = await fetch(assetUrl);
        if (!fetched.ok) throw new Error(`Failed to fetch asset: ${fetched.status}`);
        const blob = await fetched.blob();
        res = { data: blob };
        setPreviewFetchProgress(100);
      }

      const blob = res.data;
      if (!blob.type.startsWith("video/")) {
        // If not a video, try to find an mp4 name in animMap
        const entry = animMap[key];
        const mp4Name = entry && typeof entry === "object" && (entry.mp4 || entry.mp4_file);
        if (mp4Name) {
          // attempt to fetch mp4 instead
          const res2 = await API.get(`/downloads/animation/${encodeURIComponent(mp4Name)}`, {
            responseType: "blob",
            onDownloadProgress: (evt) => {
              if (evt.total) setPreviewFetchProgress(Math.round((evt.loaded / evt.total) * 100));
            },
          });
          const mp4Blob = res2.data;
          const url = URL.createObjectURL(mp4Blob);
          setPreviewUrl(url);
          setModalOpen(true);
          return;
        } else {
          // not previewable as video — download the non-video file
          const url = URL.createObjectURL(blob);
          const a = document.createElement("a");
          a.href = url;
          a.download = filename;
          document.body.appendChild(a);
          a.click();
          a.remove();
          URL.revokeObjectURL(url);
          alert("This asset is not a video — it was downloaded instead.");
          return;
        }
      }

      // preview video
      const url = URL.createObjectURL(blob);
      setPreviewUrl(url);
      setModalOpen(true);
      setPreviewFetchProgress(100);
    } catch (err) {
      console.error("Preview fetch failed:", err);
      alert("Failed to fetch preview — check console.");
    } finally {
      setDownloading(false);
    }
  }

  function closeModal() {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    setModalOpen(false);
    setPreviewFetchProgress(0);
  }

  // force download (no preview)
  async function forceDownload() {
    const key = animId || null;
    
    // Priority 1: Check if there's an MP4 file for the current sign/gloss
    let filename = resolveMp4File(key);

    // Priority 2: If in Real Mode and no MP4, check for original animation file
    if (!filename && !useSignKit) {
      filename = animFile || resolveAnimationFile(key) || key;
    }

    // Priority 3: In Sign-Kit mode or fallback, use the active 3D model bot
    if (!filename) {
      filename = signKitBot;
    }

    if (!filename) return alert("No file to download.");

    try {
      let res;
      // If it's a known static asset not in the backend's special download path
      const isStaticAsset = filename === "xbot.glb" || filename === "ybot.glb" || filename.startsWith("assets/");
      
      if (animFile && !isStaticAsset) {
        res = await API.get(`/downloads/animation/${encodeURIComponent(filename)}`, { responseType: "blob" });
      } else {
        // Normalize filename: remove leading assets/ or /assets/ if it exists
        const sanitized = filename.replace(/^\/?assets\//i, "").replace(/^\//, "");
        const assetUrl = new URL(`/assets/${sanitized}`, window.location.origin).toString();
        
        const fetched = await fetch(assetUrl);
        if (!fetched.ok) throw new Error("Failed to fetch asset");
        const blob = await fetched.blob();
        
        // Safeguard against downloading HTML error pages as .mp4/.glb
        if (blob.type.includes("text/html") || blob.size < 100) {
          throw new Error("Received an invalid file from server (likely a 404 page).");
        }
        
        res = { data: blob };
      }
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      console.error("Download failed:", e);
      alert("Download failed — check console.");
    }
  }

  return (
    <>
      <div className="grid lg:grid-cols-2 gap-8">
        {/* Left: input */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl p-6 shadow-soft text-slate-800 dark:text-slate-100">
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-semibold">Text → Animation</h2>
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium">Letter-by-Letter</span>
                <button
                  onClick={() => setLetterByLetter(!letterByLetter)}
                  className={`w-10 h-5 rounded-full transition-colors relative ${letterByLetter ? 'bg-amber-500' : 'bg-slate-300 dark:bg-slate-600'}`}
                  title="Enable Fingerspelling Mode"
                >
                  <div className={`absolute top-0.5 left-0.5 w-4 h-4 bg-white rounded-full transition-transform ${letterByLetter ? 'translate-x-5' : ''}`} />
                </button>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium">Sign-Kit Mode</span>
                <button
                  onClick={() => setUseSignKit(!useSignKit)}
                  className={`w-12 h-6 rounded-full transition-colors relative ${useSignKit ? 'bg-primary' : 'bg-slate-300 dark:bg-slate-600'}`}
                >
                  <div className={`absolute top-1 left-1 w-4 h-4 bg-white rounded-full transition-transform ${useSignKit ? 'translate-x-6' : ''}`} />
                </button>
              </div>
            </div>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-300 mt-1">
            Type text and convert to sign animation. Sign-Kit mode uses procedural avatar animations.
          </p>

          <textarea
            className="w-full mt-4 p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-primary/40 bg-white dark:bg-slate-700 text-slate-800 dark:text-slate-100"
            rows={4}
            placeholder="Type text here..."
            value={text}
            onChange={(e) => setText(e.target.value)}
          />

          <div className="mt-4 flex flex-wrap gap-3 items-center">
            
            <select
              title="Speech Input Language"
              value={speechLang}
              onChange={(e) => setSpeechLang(e.target.value)}
              className="px-3 py-2 rounded-xl border bg-white dark:bg-slate-700 text-slate-800 dark:text-slate-100 outline-none"
              disabled={isListening}
            >
              <option value="en-IN">English Voice</option>
              <option value="ml-IN">Malayalam Voice</option>
            </select>

            <button
              onClick={toggleListening}
              className={`px-4 py-2 rounded-xl border flex items-center gap-2 transition-colors ${
                isListening
                  ? "bg-red-50 text-red-600 border-red-200 dark:bg-red-900/20 dark:border-red-800 dark:text-red-400"
                  : "bg-slate-50 text-slate-700 dark:bg-slate-700 dark:text-slate-200"
              }`}
              title="Speak in Indian English or Malayalam"
            >
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16">
                <path d="M5 3a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0V3z"/>
                <path d="M3.5 6.5A.5.5 0 0 1 4 7v1a4 4 0 0 0 8 0V7a.5.5 0 0 1 1 0v1a5 5 0 0 1-4.5 4.975V15h3a.5.5 0 0 1 0 1h-7a.5.5 0 0 1 0-1h3v-2.025A5 5 0 0 1 3 8V7a.5.5 0 0 1 .5-.5z"/>
              </svg>
              {isListening ? "Listening..." : "Record Audio"}
            </button>

            <div className="flex gap-2">
              <button
                onClick={onConvert}
                className={`px-6 py-2 rounded-xl font-bold shadow transition-all transform active:scale-95 ${
                  loading || signKit.isPending.current
                    ? "bg-slate-300 dark:bg-slate-700 text-slate-500 cursor-not-allowed"
                    : "bg-primary text-white hover:bg-primary-dark"
                }`}
                disabled={loading || signKit.isPending.current}
                aria-label="Convert text to sign animation"
              >
                {loading ? <Spinner size={1.25} /> : "Convert"}
              </button>

              {signKit.isPending.current && (
                <button
                  onClick={onStop}
                  className="px-6 py-2 rounded-xl bg-red-500 text-white font-bold shadow hover:bg-red-600 transition-all transform active:scale-95"
                >
                  Stop
                </button>
              )}
            </div>

            <button
              onClick={() => {
                setText("");
                setGloss(null);
                setAnimId(null);
                setAnimFile(null);
                signKit.setProcessedText("");
                signKit.animationsQueue.current = [];
                if (previewUrl) {
                  URL.revokeObjectURL(previewUrl);
                  setPreviewUrl(null);
                }
              }}
              className="px-4 py-2 rounded-xl border bg-slate-50 dark:bg-slate-700 text-slate-700 dark:text-slate-200"
            >
              Reset
            </button>

            <button
              onClick={fetchAndOpenPreview}
              className="px-4 py-2 rounded-xl border bg-slate-50 dark:bg-slate-700 text-slate-700 dark:text-slate-200 flex items-center gap-2"
              disabled={downloading || (!useSignKit && !animId && !animFile)}
            >
              {downloading ? <Spinner size={0.9} /> : "Preview"}
            </button>

            <button
              onClick={forceDownload}
              className="px-4 py-2 rounded-xl border bg-slate-50 dark:bg-slate-700 text-slate-700 dark:text-slate-200"
              disabled={!useSignKit && !animId && !animFile}
            >
              Download
            </button>
          </div>

          {(gloss || signKit.processedText || translatedText) && (
            <div className="mt-6 bg-slate-50 dark:bg-slate-700 p-4 rounded-lg border dark:border-slate-600">
              {translatedText && (
                <div className="mb-3">
                  <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Translated (English)</h4>
                  <p className="text-slate-800 dark:text-slate-100 font-medium">{translatedText}</p>
                </div>
              )}
              <h4 className="font-medium text-slate-800 dark:text-slate-100">
                {useSignKit ? "Current Sign Progress" : "Gloss Output"}
              </h4>
              <pre className="mt-2 text-sm text-slate-700 dark:text-slate-200 whitespace-pre-wrap">
                {useSignKit ? signKit.processedText : gloss}
              </pre>
            </div>
          )}

          {useSignKit && (
            <div className="mt-6 space-y-4">
              <div>
                <label className="text-sm font-medium">Animation Speed</label>
                <input 
                  type="range" min="0.01" max="0.5" step="0.01" 
                  value={signKit.speed.current}
                  onChange={(e) => signKit.speed.current = parseFloat(e.target.value)}
                  className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-primary"
                />
              </div>
              <div>
                <label className="text-sm font-medium">Pause between signs (ms)</label>
                <input 
                  type="range" min="0" max="2000" step="100" 
                  value={signKit.pauseTime.current}
                  onChange={(e) => signKit.pauseTime.current = parseInt(e.target.value)}
                  className="w-full h-2 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-primary"
                />
              </div>
            </div>
          )}
        </div>

        {/* Right: Avatar + Preview */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl p-6 shadow-soft text-slate-800 dark:text-slate-100">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold">Avatar Output</h3>
            {useSignKit ? (
              <div className="flex gap-2">
                <button
                  onClick={() => setSignKitBot("xbot.glb")}
                  className={`text-xs px-3 py-1 rounded-full border transition ${signKitBot === "xbot.glb" ? "bg-primary text-white" : "bg-slate-100 dark:bg-slate-700"}`}
                >
                  X-Bot
                </button>
                <button
                  onClick={() => setSignKitBot("ybot.glb")}
                  className={`text-xs px-3 py-1 rounded-full border transition ${signKitBot === "ybot.glb" ? "bg-primary text-white" : "bg-slate-100 dark:bg-slate-700"}`}
                >
                  Y-Bot
                </button>
              </div>
            ) : (
              <button
                onClick={() => setIsDemo(!isDemo)}
                className={`text-xs px-3 py-1 rounded-full border transition ${
                  isDemo 
                    ? "bg-green-100 border-green-200 text-green-700 dark:bg-green-900/40 dark:border-green-800 dark:text-green-400 font-bold"
                    : "bg-slate-100 border-slate-200 text-slate-600 dark:bg-slate-700 dark:border-slate-600 dark:text-slate-300"
                }`}
              >
                {isDemo ? "Demo Mode: ON" : "Real Video Mode"}
              </button>
            )}
          </div>

          <div className="mt-4 bg-surface dark:bg-slate-900 rounded-lg overflow-hidden border border-slate-100 dark:border-slate-700">
            <div className="p-4">
              <AvatarViewer 
                animationId={animId || "character"} 
                url={getAvatarModelUrl()} 
                isDemo={isDemo && !useSignKit}
                mode={(useSignKit || getAvatarModelUrl() === "/assets/ybot.glb") ? "procedural" : "standard"}
                animationsQueue={signKit.animationsQueue}
                isPending={signKit.isPending}
                isPaused={signKit.isPaused}
                speed={signKit.speed}
                pauseTime={signKit.pauseTime}
                onTextUpdate={(t) => signKit.setProcessedText(prev => prev + t)}
              />
            </div>
          </div>

          <div className="mt-3 flex items-center justify-between text-sm text-slate-600 dark:text-slate-300">
            <span>{useSignKit ? "Sign-Kit Procedural Animation" : `Animation: ${typeof animId === "string" ? animId : (animId?.label || "greeting")}`}</span>
            {!useSignKit && animId && (
              <div className="flex gap-2">
                {animMap[animId]?.label && (
                  <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300 text-[10px] font-bold uppercase tracking-wider">
                    {animMap[animId].label}
                  </span>
                )}
                {getAvatarModelUrl() === "/assets/ybot.glb" && animId !== "character" && (
                  <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300 text-[10px] font-bold uppercase tracking-wider">
                    3D Model Fallback: Use Preview for Video
                  </span>
                )}
              </div>
            )}
          </div>

          {/* Preview area: show progress or video when modal open */}
          <div className="mt-4">
            {previewFetchProgress > 0 && previewFetchProgress < 100 && (
              <div className="text-sm text-slate-600 dark:text-slate-300">Fetching preview... {previewFetchProgress}%</div>
            )}
            {!previewUrl && previewFetchProgress === 100 && (
              <div className="text-sm text-slate-600 dark:text-slate-300">Preview ready — open modal to view.</div>
            )}
          </div>
        </div>
      </div>

      {/* Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
          <div className="bg-white dark:bg-slate-800 rounded-lg max-w-3xl w-full overflow-hidden">
            <div className="p-3 border-b dark:border-slate-700 flex items-center justify-between">
              <div className="font-medium">Preview</div>
              <button onClick={closeModal} className="px-3 py-1 rounded bg-slate-100 dark:bg-slate-700">Close</button>
            </div>
            <div className="p-4">
              {previewUrl ? (
                <video ref={previewRef} src={previewUrl} controls autoPlay className="w-full rounded" />
              ) : (
                <div className="text-sm text-slate-600 dark:text-slate-300">No preview available.</div>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
