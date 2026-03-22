// src/components/AvatarViewer.jsx
import React, { Suspense } from "react";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Center } from "@react-three/drei";
import AvatarModelWithFallback from "./AvatarModelWithFallback";
import SignKitAvatar from "./SignKitAvatar";

export default function AvatarViewer({ 
  animationId = "character", 
  url = "/assets/ybot.glb", 
  isDemo = false,
  mode = "standard", // "standard" or "procedural"
  animationsQueue = null,
  isPending = null,
  isPaused = null,
  speed = { current: 0.1 },
  pauseTime = { current: 800 },
  onTextUpdate = null
}) {
  const modelUrl = isDemo ? "/assets/ybot.glb" : url;
  
  return (
    <div className="w-full h-96 border rounded-lg overflow-hidden bg-white relative">
      <Canvas camera={{ position: [0, 2, 5], fov: 45 }}>
        <ambientLight intensity={1.5} />
        <spotLight position={[10, 10, 10]} angle={0.15} penumbra={1} />
        <pointLight position={[-10, -10, -10]} />
        <Suspense fallback={null}>
          <Center>
            {mode === "procedural" ? (
              <SignKitAvatar 
                url={modelUrl} 
                animationsQueue={animationsQueue}
                isPending={isPending}
                isPaused={isPaused}
                speed={speed}
                pauseTime={pauseTime}
                onTextUpdate={onTextUpdate}
              />
            ) : (
              <AvatarModelWithFallback url={modelUrl} animName={animationId} />
            )}
          </Center>
        </Suspense>
        <OrbitControls enableZoom={true} minPolarAngle={0} maxPolarAngle={Math.PI / 1.75} makeDefault />
      </Canvas>
    </div>
  );
}
