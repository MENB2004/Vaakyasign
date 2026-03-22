// src/utils/api.js
import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const API_PREFIX = "/api"; // must match backend app.config.API_PREFIX

const API = axios.create({
  baseURL: `${API_BASE}${API_PREFIX}`,
  timeout: 20000,
  headers: {
    "Content-Type": "application/json",
  },
});

// ✅ Text → Sign helper
export const postTextToSign = async (text) => {
  const res = await API.post("/text-to-sign/", { text });
  return res.data; // { gloss, animation }
};

// ✅ Video → Gloss helper with optional progress callback
export const postVideoToGloss = async (file, onProgress) => {
  const form = new FormData();
  form.append("file", file);

  const res = await API.post("/video2gloss/", form, {
    headers: { "Content-Type": "multipart/form-data" },
    ...(onProgress && {
      onUploadProgress: (evt) => {
        if (evt.total) {
          const percent = Math.round((evt.loaded / evt.total) * 100);
          onProgress(percent);
        }
      },
    }),
  });

  return res.data; // { gloss, text }
};

export default API;
