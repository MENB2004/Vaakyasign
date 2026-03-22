// src/utils/animations.js
// Loads animations.json mapping (gloss -> glb animation id)
export async function loadAnimationsMap() {
  try {
    const res = await fetch("/animations.json");
    if (!res.ok) throw new Error("Animations map not found");
    return await res.json();
  } catch (err) {
    console.warn("Failed to load animations.json:", err);
    return {}; // fallback empty map
  }
}
