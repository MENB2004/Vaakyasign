import { useState, useRef, useCallback } from 'react';
import * as words from '../animations/sign-kit/words';
import * as alphabets from '../animations/sign-kit/alphabets';

export function useSignKitAnimations() {
  const [processedText, setProcessedText] = useState("");
  const animationsQueue = useRef([]);
  const isPending = useRef(false);
  const isPaused = useRef(false);
  const speed = useRef(0.1);
  const pauseTime = useRef(800);

  const sign = useCallback((text, letterByLetter = false) => {
    const str = text.toUpperCase();
    const strWords = str.split(/\s+/).filter(w => w.length > 0);
    setProcessedText("");

    // Reset pending state before starting a new sign sequence
    isPending.current = false;
    animationsQueue.current = [];

    let i = 0;
    while (i < strWords.length) {
      let foundMatch = false;

      if (!letterByLetter) {
        // Greedy longest-prefix match (check for phrases up to 5 words long)
        for (let len = Math.min(5, strWords.length - i); len >= 1; len--) {
          const phrase = strWords.slice(i, i + len).join('_');
          const phraseSpace = strWords.slice(i, i + len).join(' '); // For UI text
          
          if (words[phrase] && typeof words[phrase] === "function") {
            const startLen = animationsQueue.current.length;
            words[phrase]({ 
              animations: animationsQueue.current, 
              pending: isPending.current,
              animate: () => { isPending.current = true; }
            });
            
            // Check if any actual animation steps were added (not just 'add-text')
            const addedSteps = animationsQueue.current.slice(startLen).filter(s => Array.isArray(s) && s[0] !== 'add-text');
            
            if (addedSteps.length > 0) {
              animationsQueue.current.splice(startLen, 0, ['add-text', phraseSpace + ' ']);
              i += len;
              foundMatch = true;
              break;
            } else {
              // Rollback and try shorter phrase or fingerspelling
              animationsQueue.current.splice(startLen);
            }
          }
        }
      }

      if (!foundMatch) {
        // Fallback to fingerspelling the current single word
        const word = strWords[i];
        for (const [index, ch] of word.split('').entries()) {
          const textToAdd = index === word.length - 1 ? ch + ' ' : ch;
          animationsQueue.current.push(['add-text', textToAdd]);
          if (alphabets[ch]) {
            alphabets[ch]({ 
              animations: animationsQueue.current, 
              pending: isPending.current,
              animate: () => { isPending.current = true; }
            });
          }
        }
        i++;
      }
    }
    isPending.current = true;
  }, []);

  return {
    sign,
    processedText,
    setProcessedText,
    animationsQueue,
    isPending,
    isPaused,
    speed,
    pauseTime
  };
}
