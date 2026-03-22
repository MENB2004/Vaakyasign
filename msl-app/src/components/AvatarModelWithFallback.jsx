// src/components/AvatarModelWithFallback.jsx
import React, { useEffect, useRef } from "react";
import { useGLTF, useAnimations } from "@react-three/drei";
import * as THREE from "three";

export default function AvatarModelWithFallback({ url, animName }) {
  const group = useRef();
  
  // Call useGLTF unconditionally to strictly preserve React Hook order.
  // Any network or suspense errors will be caught natively by the parent ErrorBoundary.
  const { scene, animations } = useGLTF(url);
  const { actions } = useAnimations(animations, group);

  // cleanup and hide floor/planes that might obscure the character
  useEffect(() => {
    if (scene) {
      scene.traverse((child) => {
        if (child.isMesh) {
          // Identify potential obstruction meshes (floors, planes, bounding boxes)
          const name = child.name.toLowerCase();
          if (name.includes("plane") || name.includes("floor") || name.includes("ground") || name.includes("cube") || name.includes("box")) {
            console.log("AvatarModel: Hiding suspected obstruction mesh:", child.name);
            child.visible = false;
          }
        }
      });
    }
  }, [scene]);

  useEffect(() => {
    if (!actions || Object.keys(actions).length === 0) {
      console.warn("AvatarModel: No animation clips found in the current GLB model. Please ensure the model contains skeletal animations if you expect movement.", url);
      return;
    }
    
    // Mapping for standard demo models and common Mixamo files
    const demoMapping = {
      "HELLO": ["metarigAction", "Wave", "ThumbsUp", "greeting"],
      "THANK_YOU": ["metarigAction", "ThumbsUp", "Yes", "thank_you"],
      "PLEASE": ["metarigAction", "Yes", "Sitting", "please"],
      "YES": ["metarigAction", "Yes", "yes"],
      "NO": ["metarigAction", "No", "no"],
      "GOOD": ["metarigAction", "ThumbsUp", "Dance", "good"],
      "BAD": ["metarigAction", "Death", "No", "bad"],
      "HELP": ["metarigAction", "Punch", "Jump", "help"],
      "BRING WATER FOR ME": ["metarigAction", "Walking", "bring_water"],
      "CAN YOU REPEAT THAT PLEASE": ["metarigAction", "No", "repeat"]
    };

    let targetClip = animName;
    const upperAnim = String(animName || "").toUpperCase();
    if (demoMapping[upperAnim]) {
      // Find which of the mapped options actually exists in the model
      const match = demoMapping[upperAnim].find(m => 
        Object.keys(actions).some(k => k.toLowerCase() === m.toLowerCase())
      );
      if (match) targetClip = match;
    }

    const key = Object.keys(actions).find(k => k.toLowerCase().includes(String(targetClip || "").toLowerCase()));
    if (key) {
      actions[key].reset().fadeIn(0.2).play();
      console.log("AvatarModel: Playing clip:", key);
    } else {
      // Fallback logic for single-animation models or missing clips
      const possibleFallbacks = ["metarigAction", "idle", "standing", "t-pose"];
      const fallbackKey = possibleFallbacks.find(f => 
        Object.keys(actions).some(k => k.toLowerCase().includes(f.toLowerCase()))
      ) || Object.keys(actions)[0];

      if (fallbackKey && actions[fallbackKey]) {
        actions[fallbackKey].reset().fadeIn(0.2).play();
        console.log("AvatarModel: Playing fallback clip:", fallbackKey);
      } else {
        console.warn("AvatarModel: No suitable fallback clip found.");
      }
    }

    return () => {
      Object.values(actions).forEach(a => a?.fadeOut && a.fadeOut(0.2));
    };
  }, [actions, animName, url]);

  return <primitive ref={group} object={scene} dispose={null} />;
}
