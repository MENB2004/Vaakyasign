import React, { useEffect, useRef } from "react";
import { useGLTF } from "@react-three/drei";
import { useFrame } from "@react-three/fiber";

export default function SignKitAvatar({ 
  url, 
  animationsQueue, 
  isPending, 
  isPaused, 
  speed, 
  pauseTime,
  onTextUpdate 
}) {
  const { scene } = useGLTF(url);
  const avatarRef = useRef();
  const pauseTimer = useRef(0);

  useEffect(() => {
    if (scene) {
      scene.traverse((child) => {
        if (child.isMesh) {
          child.frustumCulled = false;
        }
      });
      avatarRef.current = scene;
    }
  }, [scene]);

  // Helper to find bones even if the prefix is different (e.g. "Armature_mixamorig" vs "mixamorig")
  const findBone = (name) => {
    if (!avatarRef.current) return null;
    // Try exact match
    let bone = avatarRef.current.getObjectByName(name);
    if (bone) return bone;

    // Try fuzzy match (ends with name)
    avatarRef.current.traverse((child) => {
      if (child.isBone && !bone) {
        if (child.name.endsWith(name) || name.endsWith(child.name)) {
          bone = child;
        }
      }
    });
    return bone;
  };

  useFrame((state, delta) => {
    if (!isPending.current || animationsQueue.current.length === 0 || !avatarRef.current) return;

    // Handle internal pause timer
    if (pauseTimer.current > 0) {
      pauseTimer.current -= delta * 1000;
      return;
    }

    if (animationsQueue.current[0].length === 0) {
      // Step completed, set pause timer for next step
      pauseTimer.current = pauseTime.current;
      animationsQueue.current.shift();
      
      // If queue is empty, we are done
      if (animationsQueue.current.length === 0) {
        isPending.current = false;
        if (onTextUpdate) onTextUpdate(""); // Clear text
      }
      return;
    }

    const currentAnimGroup = animationsQueue.current[0];

    if (currentAnimGroup[0] === 'add-text') {
      if (onTextUpdate) onTextUpdate(currentAnimGroup[1]);
      animationsQueue.current.shift();
    } else {
      // Process bone animations
      let allDone = true;
      for (let i = 0; i < currentAnimGroup.length; i++) {
        const [boneName, action, axis, limit, sign] = currentAnimGroup[i];
        const bone = findBone(boneName);
        
        if (!bone) {
          // If bone not found, skip it
          currentAnimGroup[i] = [...currentAnimGroup[i], true]; // Mark as done internally
          continue;
        }

        const currentVal = bone[action][axis];
        const step = speed.current; // Animation speed

        if (sign === "+" && currentVal < limit) {
          bone[action][axis] = Math.min(currentVal + step, limit);
          allDone = false;
        } else if (sign === "-" && currentVal > limit) {
          bone[action][axis] = Math.max(currentVal - step, limit);
          allDone = false;
        } else {
          currentAnimGroup[i] = [...currentAnimGroup[i], true]; // Mark as done
        }
      }

      // If all movements in this group are finished, shift
      if (allDone) {
        animationsQueue.current.shift();
        pauseTimer.current = 50; // Micro-pause between frames
      }
    }
  });

  return <primitive object={scene} />;
}
