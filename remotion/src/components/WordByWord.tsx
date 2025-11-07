import React from 'react';
import {useCurrentFrame, staticFile} from 'remotion';
import {motion, AnimatePresence} from 'framer-motion';
import {useNicheStyle} from '../hooks/useNicheStyle';
import './fonts.css';

interface WordData {
  word: string;
  start: number;
  end: number;
  special_type?: 'sound_effect' | 'character_name' | null;
}

interface WordByWordProps {
  words: WordData[];
  fps: number;
  wordsToDisplay: number;
  nicheName?: string;
  style?: React.CSSProperties;
}

export const WordByWord: React.FC<WordByWordProps> = ({
  words,
  fps,
  wordsToDisplay,
  nicheName = 'true_crime',
  style
}) => {
  const frame = useCurrentFrame();
  const currentTime = frame / fps;
  const { regularText, highlightedWord } = useNicheStyle();

  // Find the current word that should be active - simple and reliable approach
  let activeWordIndex = -1;
  
  // Find the last word that has started playing
  for (let i = 0; i < words.length; i++) {
    if (currentTime >= words[i].start) {
      activeWordIndex = i;
    } else {
      break; // Stop at the first word that hasn't started yet
    }
  }
  
  // Ensure we have a valid index
  const safeActiveIndex = Math.max(0, Math.min(activeWordIndex, words.length - 1));

  // Debug logging (remove in production)
  if (frame % 30 === 0) { // Log every second
    console.log(`Frame: ${frame}, Time: ${currentTime.toFixed(2)}s, Active Word: ${safeActiveIndex}/${words.length}, Word: "${words[safeActiveIndex]?.word}"`);
  }

  // Calculate which words to show based on wordsToDisplay
  const wordsCount = wordsToDisplay;
  const setIndex = Math.floor(safeActiveIndex / wordsCount);
  const startIndex = setIndex * wordsCount;
  const visibleWords = words.slice(startIndex, startIndex + wordsCount);
  const positionInSet = safeActiveIndex % wordsCount;

  return (
    <div style={{
      display: 'flex',
      gap: '0rem',
      justifyContent: 'center',
      alignItems: 'center',
      width: '100%',
      height: '30%',
      position: 'absolute',
      left: 0,
      right: 0,
      bottom: '15%',
      padding: '1rem',
      ...style
    }}>
      <AnimatePresence>
        {visibleWords.map((word, i) => {
          const globalIndex = words.indexOf(word);
          const isActive = globalIndex === safeActiveIndex;
          
          return (
            <motion.div
              key={globalIndex !== -1 ? `word-${globalIndex}` : `${setIndex}-${word.word}-${i}`}
              initial={{opacity: 1}}
              animate={{opacity: 1}}
              exit={{opacity: 1}}
              transition={{duration: 0}}
              style={{
                fontSize: regularText.fontSize,
                fontWeight: 'bold',
                padding: isActive ? highlightedWord.padding || '0.3em' : '0.3em',
                minWidth: 'max-content',
                color: isActive ? regularText.highlightColor : regularText.baseColor,
                backgroundColor: isActive && highlightedWord.backgroundColor ? highlightedWord.backgroundColor : 'transparent',
                fontFamily: `'${regularText.fontFamily}', sans-serif`,
                letterSpacing: 'normal',
                position: 'relative',
                WebkitTextStroke: `${regularText.strokeWidth} ${isActive ? regularText.highlightStrokeColor : regularText.baseStrokeColor}`,
                textShadow: isActive ? highlightedWord.textShadow : '4px 4px 8px rgba(0,0,0,0.9), -2px -2px 4px rgba(0,0,0,0.7), 2px 2px 0px #000000, -2px -2px 0px #000000, 2px -2px 0px #000000, -2px 2px 0px #000000',
                transform: isActive && highlightedWord.scale ? `scale(${highlightedWord.scale})` : 'none',
                transition: 'all 0.2s ease-in-out',
                lineHeight: isActive ? highlightedWord.lineHeight || '1.1em' : 'normal',
                borderRadius: isActive ? highlightedWord.borderRadius || '0' : '0',
                animation: isActive ? highlightedWord.animation : 'none'
              }}>
              {word.word}
              {isActive && highlightedWord.drippingGif && (
                <div
                  style={{
                    position: 'absolute',
                    top: '80%',
                    left: 0,
                    width: '100%',
                    height: '100px',
                    overflow: 'hidden',
                    pointerEvents: 'none',
                    zIndex: 3,
                  }}
                >
                  <img
                    src={staticFile(highlightedWord.drippingGif.path)}
                    alt="Dripping Effect"
                    style={{
                      position: 'absolute',
                      top: '-20%',
                      left: '50%',
                      transform: 'translateX(-50%)',
                      width: '120%',
                      height: 'auto',
                      filter: highlightedWord.drippingGif.filter,
                      opacity: highlightedWord.drippingGif.opacity,
                      mixBlendMode: highlightedWord.drippingGif.blendMode as any,
                      pointerEvents: 'none',
                    }}
                  />
                </div>
              )}
              <style>
                {`
                  @keyframes vengeanceGlow {
                    0% { 
                      text-shadow: 3px 3px 6px rgba(51,0,0,0.9), -2px -2px 4px rgba(51,0,0,0.8), 0 0 25px rgba(255,68,68,0.8), 0 0 40px rgba(255,68,68,0.5);
                      transform: scale(${highlightedWord.scale || 1.15});
                    }
                    50% { 
                      text-shadow: 4px 4px 8px rgba(51,0,0,1), -3px -3px 6px rgba(51,0,0,0.9), 0 0 35px rgba(255,68,68,0.9), 0 0 50px rgba(255,68,68,0.7);
                      transform: scale(${(highlightedWord.scale || 1.15) * 1.05});
                    }
                    100% { 
                      text-shadow: 3px 3px 6px rgba(51,0,0,0.9), -2px -2px 4px rgba(51,0,0,0.8), 0 0 25px rgba(255,68,68,0.8), 0 0 40px rgba(255,68,68,0.5);
                      transform: scale(${highlightedWord.scale || 1.15});
                    }
                  }
                `}
              </style>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
};