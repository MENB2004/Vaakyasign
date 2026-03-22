// src/components/Spinner.jsx
import React from "react";

export default function Spinner({ size = 6, className = "" }) {
  const px = `${size}rem`;
  return (
    <div className={`inline-flex items-center justify-center ${className}`}>
      <svg
        style={{ width: px, height: px }}
        viewBox="0 0 50 50"
        className="animate-spin"
        aria-hidden="true"
      >
        <circle
          cx="25"
          cy="25"
          r="20"
          stroke="currentColor"
          strokeWidth="5"
          fill="none"
          strokeOpacity="0.25"
        />
        <path
          d="M45 25a20 20 0 00-20-20"
          stroke="currentColor"
          strokeWidth="5"
          strokeLinecap="round"
          fill="none"
        />
      </svg>
    </div>
  );
}
