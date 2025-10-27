import React from 'react';
import {useCurrentFrame, Img, staticFile, interpolate} from 'remotion';

interface CrossfadeImageSequenceProps {
  currentSrc: string;
  nextSrc?: string;
  fps: number;
  duration: number;
  transitionDuration?: number; // Duration of crossfade in seconds
}

export const CrossfadeImageSequence: React.FC<CrossfadeImageSequenceProps> = ({ 
  currentSrc, 
  nextSrc, 
  fps, 
  duration, 
  transitionDuration = 0.5 
}) => {
  const frame = useCurrentFrame();
  
  const totalFrames = Math.floor(duration * fps);
  const transitionFrames = Math.floor(transitionDuration * fps);
  
  // Calculate when to start the transition (near the end of this scene)
  const transitionStartFrame = Math.max(0, totalFrames - transitionFrames);
  
  // Ensure sequential processing by waiting for current image to load
  const [currentImageLoaded, setCurrentImageLoaded] = React.useState(false);
  
  // Current image opacity (starts at 1, fades out during transition)
  const currentOpacity = nextSrc && frame >= transitionStartFrame && currentImageLoaded
    ? interpolate(
        frame,
        [transitionStartFrame, totalFrames],
        [1, 0],
        { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
      )
    : 1;
  
  // Next image opacity (starts at 0, fades in during transition)
  const nextOpacity = nextSrc && frame >= transitionStartFrame && currentImageLoaded
    ? interpolate(
        frame,
        [transitionStartFrame, totalFrames],
        [0, 1],
        { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
      )
    : 0;

  // Ken Burns effect for current image
  const progress = frame / totalFrames;
  const scale = interpolate(progress, [0, 1], [1, 1.1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  
  const translateX = interpolate(progress, [0, 1], [0, -20], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <div style={{
      position: 'absolute',
      width: '100%',
      height: '100%',
      overflow: 'hidden',
    }}>
      {/* Current image */}
      <div
        style={{
          position: 'absolute',
          width: '100%',
          height: '100%',
          opacity: currentOpacity,
          transform: `scale(${scale}) translateX(${translateX}px)`,
          transition: 'opacity 0.3s ease-in-out',
        }}
      >
        <Img
          src={staticFile(currentSrc)}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'cover',
          }}
          onLoad={() => setCurrentImageLoaded(true)}
        />
      </div>
      
      {/* Next image (only render during transition) */}
      {nextSrc && frame >= transitionStartFrame && (
        <div
          style={{
            position: 'absolute',
            width: '100%',
            height: '100%',
            opacity: nextOpacity,
            transform: 'scale(1.05)', // Slightly larger to avoid edges
            transition: 'opacity 0.3s ease-in-out',
          }}
        >
          <Img
            src={staticFile(nextSrc)}
            style={{
              width: '100%',
              height: '100%',
              objectFit: 'cover',
            }}
          />
        </div>
      )}
    </div>
  );
};