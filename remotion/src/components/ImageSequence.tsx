import React from 'react';
import {useCurrentFrame, Img, staticFile, interpolate} from 'remotion';
import {motion} from 'framer-motion';

interface ImageSequenceProps {
  src: string;
  fps: number;
  duration: number;
}

// Define types for animation patterns and effects
type AnimationPatternName = keyof typeof ANIMATION_PATTERNS;
type VisualEffectName = keyof typeof VISUAL_EFFECTS;
type TransitionType = 
  | 'fade' 
  | 'slideLeft' 
  | 'slideRight'
  | 'slideUp' 
  | 'slideDown'
  | 'zoomIn' 
  | 'zoomOut' 
  | 'flip' 
  | 'flipX'
  | 'flipY'
  | 'expandFade'
  | 'contractFade'
  | 'diagonalSlide'
  | 'crossfade'
  | 'bounceScale'
  | 'cardFlip'
  | 'pageTurn'
  | 'cubeTurn'
  | 'doorway'
  | 'ripple';

const TRANSITIONS: Record<TransitionType, {
  initial: any;
  animate: any;
  exit: any;
}> = {
  fade: {
    initial: { scale: 1.15 },
    animate: { scale: 1.05, transition: { duration: 8, ease: "easeOut" } },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  },
  slideLeft: {
    initial: { scale: 1.2, x: 0 },
    animate: { scale: 1.05, x: -40, transition: { duration: 10, ease: "easeOut" } },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  },
  slideRight: {
    initial: { scale: 1.2, x: 0 },
    animate: { scale: 1.05, x: 40, transition: { duration: 10, ease: "easeOut" } },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  },
  slideUp: {
    initial: { scale: 1.2, x: -40 },
    animate: { scale: 1.05, x: 40, transition: { duration: 10, ease: "easeOut" } },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  },
  slideDown: {
    initial: { scale: 1.2, x: 40 },
    animate: { scale: 1.05, x: -40, transition: { duration: 10, ease: "easeOut" } },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  },
  zoomIn: {
    initial: { scale: 1.3 },
    animate: { scale: 1.05, transition: { duration: 8, ease: "easeOut" } },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  zoomOut: {
    initial: { scale: 1.1 },
    animate: { scale: 1.25, transition: { duration: 8, ease: "easeOut" } },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  flip: {
    initial: { scale: 1.2, x: 40 },
    animate: { scale: 1.1, x: -20, transition: { duration: 9, ease: "easeOut" } },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  flipX: {
    initial: { scale: 1.25, y: -30 },
    animate: { scale: 1.05, y: 30, transition: { duration: 9, ease: "easeOut" } },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  flipY: {
    initial: { scale: 1.25, y: 30 },
    animate: { scale: 1.05, y: -30, transition: { duration: 9, ease: "easeOut" } },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  expandFade: {
    initial: { scale: 1.3 },
    animate: { scale: 1.05, transition: { duration: 7, ease: "easeOut" } },
    exit: { scale: 1.2, transition: { duration: 1, ease: "easeInOut" } },
  },
  contractFade: {
    initial: { scale: 1.05 },
    animate: { scale: 1.3, transition: { duration: 7, ease: "easeOut" } },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  diagonalSlide: {
    initial: { scale: 1.2, x: -30, y: -20 },
    animate: { scale: 1.05, x: 30, y: 20, transition: { duration: 10, ease: "easeOut" } },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  },
  crossfade: {
    initial: { scale: 1.15 },
    animate: { scale: 1.05, transition: { duration: 6, ease: "easeOut" } },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  },
  bounceScale: {
    initial: { scale: 1.2, x: -25, y: 15 },
    animate: { 
      scale: 1.08, 
      x: 25, 
      y: -15,
      transition: { 
        duration: 8, 
        ease: "easeOut"
      } 
    },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  cardFlip: {
    initial: { scale: 1.25, x: 35 },
    animate: { 
      scale: 1.05,
      x: -35,
      transition: { 
        duration: 9, 
        ease: "easeOut"
      } 
    },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  pageTurn: {
    initial: { scale: 1.3, x: -40 },
    animate: { 
      scale: 1.05,
      x: 20,
      transition: { 
        duration: 10, 
        ease: "easeOut"
      } 
    },
    exit: { scale: 1.18, transition: { duration: 1, ease: "easeInOut" } },
  },
  cubeTurn: {
    initial: { scale: 1.2, y: -25 },
    animate: { 
      scale: 1.05,
      y: 25,
      transition: { 
        duration: 9,
        ease: "easeOut"
      } 
    },
    exit: { scale: 1.12, transition: { duration: 1, ease: "easeInOut" } },
  },
  doorway: {
    initial: { scale: 1.25, x: 30, y: -20 },
    animate: { 
      scale: 1.05, 
      x: -20,
      y: 15,
      transition: { 
        duration: 10,
        ease: "easeOut"
      } 
    },
    exit: { scale: 1.15, transition: { duration: 1, ease: "easeInOut" } },
  },
  ripple: {
    initial: { scale: 1.15, x: 20, y: 20 },
    animate: { 
      scale: 1.05, 
      x: -20, 
      y: -20,
      transition: { 
        duration: 8,
        ease: "easeOut"
      } 
    },
    exit: { scale: 1.1, transition: { duration: 1, ease: "easeInOut" } },
  }
};

const ANIMATION_PATTERNS = {
  kenBurns: (p: number) => ({
    zoom: 1,
    x: Math.sin(p * Math.PI * 0.5) * 2, // Gentle vibration
    y: Math.cos(p * Math.PI * 0.7) * 1.5,
    rotate: 0,
  }),
  spiralZoom: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 0.8) * 0.03, // Soft breathing pulse
    x: Math.sin(p * Math.PI * 0.3) * 3,
    y: Math.cos(p * Math.PI * 0.4) * 2,
    rotate: 0,
  }),
  gentlePulse: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 1.2) * 0.025, // Gentle breathing
    x: Math.sin(p * Math.PI * 0.6) * 1.5,
    y: Math.sin(p * Math.PI * 0.8) * 1,
    rotate: 0,
  }),
  diagonalPan: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI) * 0.02, // Subtle pulse
    x: Math.sin(p * Math.PI * 0.4) * 2,
    y: Math.cos(p * Math.PI * 0.5) * 1.5,
    rotate: 0,
  }),
  breathe: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 0.9) * 0.035, // Natural breathing
    x: Math.sin(p * Math.PI * 0.3) * 2,
    y: Math.sin(p * Math.PI * 0.7) * 1,
    rotate: 0,
  }),
  zoomInOut: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 0.6) * 0.04, // Soft pulsing
    x: Math.cos(p * Math.PI * 0.4) * 1.5,
    y: Math.sin(p * Math.PI * 0.5) * 1.2,
    rotate: 0,
  }),
  topToBottom: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 1.1) * 0.025, // Gentle pulse
    x: Math.sin(p * Math.PI * 0.35) * 2.5,
    y: Math.cos(p * Math.PI * 0.45) * 1.8,
    rotate: 0,
  }),
  bottomToTop: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 0.8) * 0.03, // Breathing pulse
    x: Math.sin(p * Math.PI * 0.4) * 2.2,
    y: Math.cos(p * Math.PI * 0.6) * 1.6,
    rotate: 0,
  }),
  leftToRight: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 1.0) * 0.028, // Gentle pulse
    x: Math.cos(p * Math.PI * 0.35) * 2.8,
    y: Math.sin(p * Math.PI * 0.42) * 1.4,
    rotate: 0,
  }),
  rightToLeft: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 0.7) * 0.032, // Soft breathing
    x: Math.sin(p * Math.PI * 0.38) * 2.4,
    y: Math.cos(p * Math.PI * 0.48) * 1.7,
    rotate: 0,
  }),
  zoomInStatic: (p: number) => ({
    zoom: 1 + Math.sin(p * Math.PI * 0.95) * 0.027, // Natural pulse
    x: Math.sin(p * Math.PI * 0.32) * 2.1,
    y: Math.sin(p * Math.PI * 0.55) * 1.3,
    rotate: 0,
  })
};

// Subtle visual effects for emotional depth
const VISUAL_EFFECTS = {
  dramatic: (p: number) => ({
    brightness: 0.95 + Math.sin(p * Math.PI * 0.3) * 0.05, // Gentle breathing light
    contrast: 1.08,
    vignette: 0.1,
  }),
  dreamy: (p: number) => ({
    brightness: 1.02 + Math.sin(p * Math.PI * 0.4) * 0.03,
    contrast: 1.05,
    vignette: 0.05 + Math.sin(p * Math.PI * 0.2) * 0.03,
  }),
  crisp: (p: number) => ({
    brightness: 1.03,
    contrast: 1.12,
    vignette: 0.03,
  }),
  soft: (p: number) => ({
    brightness: 1.01 + Math.sin(p * Math.PI * 0.5) * 0.02,
    contrast: 1.03,
    vignette: 0.08,
  })
};

export const ImageSequence: React.FC<ImageSequenceProps> = ({src, fps, duration}) => {
  const frame = useCurrentFrame();
  const progress = (frame / (fps * duration)) * 1.2; // Speed up by 20%
  
  // Generate a consistent random pattern for this image based on src
  const hashCode = React.useMemo(() => {
    return src.split('').reduce((a, b) => {
      a = ((a << 5) - a) + b.charCodeAt(0);
      return a & a;
    }, 0);
  }, [src]);
  
  // Get animation, effect, and transition names based on hash
  const [patternName, effectName, transitionName] = React.useMemo(() => {
    const patterns = Object.keys(ANIMATION_PATTERNS) as AnimationPatternName[];
    const effects = Object.keys(VISUAL_EFFECTS) as VisualEffectName[];
    const transitions = Object.keys(TRANSITIONS) as TransitionType[];
    
    // Use different parts of the hash for more variety
    const patternIndex = Math.abs(hashCode) % patterns.length;
    const effectIndex = Math.abs((hashCode >> 8) + (patternIndex * 3)) % effects.length;
    const transitionIndex = Math.abs((hashCode >> 16) + (patternIndex * 7)) % transitions.length;
    
    return [
      patterns[patternIndex],
      effects[effectIndex],
      transitions[transitionIndex],
    ];
  }, [hashCode]);

  // Smooth progress that wraps around
  const wrappedProgress = progress % 1;
  const smoothProgress = interpolate(
    wrappedProgress,
    [0, 1],
    [0, 1],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    }
  );

  // Get animation and visual effect values for current frame
  const animation = ANIMATION_PATTERNS[patternName](smoothProgress);
  const visualEffect = VISUAL_EFFECTS[effectName](smoothProgress);

  return (
    <motion.div
      style={{
        position: 'absolute',
        width: '100%',
        height: '100%',
        overflow: 'hidden',
        backgroundColor: 'transparent', // Ensure no black background
      }}
      initial={TRANSITIONS[transitionName].initial}
      animate={TRANSITIONS[transitionName].animate}
      exit={TRANSITIONS[transitionName].exit}
      transition={{ duration: 0.8, ease: "easeInOut" }}
    >
      <motion.div
        style={{
          position: 'absolute',
          width: '120%', // Make image bigger to cover movement
          height: '120%', // Make image bigger to cover movement
          left: '-10%', // Center the oversized image
          top: '-10%', // Center the oversized image
          filter: `
            brightness(${visualEffect.brightness}) 
            contrast(${visualEffect.contrast})
          `,
        }}
        animate={{
          scale: animation.zoom,
          x: animation.x,
          y: animation.y,
          rotate: animation.rotate,
        }}
        transition={{
          duration: 0.8,
          ease: "easeOut"
        }}
      >
        <Img
          src={staticFile(src)}
          style={{
            position: 'absolute',
            width: '100%',
            height: '100%',
            objectFit: 'cover',
          }}
        />

      </motion.div>
    </motion.div>
  );
};