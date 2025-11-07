import React from 'react';
import { Img, staticFile, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';

interface ThumbnailOverlayProps {
  thumbnailPath?: string;
  duration: number; // Duration in frames
  fps: number;
  isSplitLayout?: boolean; // New prop to identify split layout
  nicheName?: string; // Optional niche name to select appropriate thumbnail
  isIntro?: boolean; // Whether this is used in the intro section
}

export const ThumbnailOverlay: React.FC<ThumbnailOverlayProps> = ({
  duration,
  fps,
  isSplitLayout = false,
  isIntro = false,
  thumbnailPath = undefined
}) => {
  const frame = useCurrentFrame();
  const { height } = useVideoConfig();

  // Calculate the actual thumbnail path based on isIntro
  const actualThumbnailPath = thumbnailPath ?? `generatedThumbnail/generated_${isIntro ? 'intro_' : ''}thumbnail.png`;

  // Always render the thumbnail

  // Calculate opacity with fade in/out animation
  const fadeInDuration = fps * 0.3; // 0.3 second fade in
  const growDuration = fps * 0.6; // 0.6 seconds to fully grow (faster growth)
  const fadeOutStart = duration - (fps * 0.4); // Start fade out 0.4 seconds before end
  const fadeOutDuration = fps * 0.4; // 0.4 second fade out

  let opacity = 1;

  if (frame < fadeInDuration) {
    // Fade in
    opacity = interpolate(frame, [0, fadeInDuration], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
  } else if (frame >= fadeOutStart) {
    // Fade out
    opacity = interpolate(frame, [fadeOutStart, duration], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    });
  }

  // Scale animation - starts small and grows slowly to full size
  const scale = interpolate(
    frame,
    [0, growDuration, duration - fadeOutDuration, duration],
    [0.4, 1, 1, 0.9], // Start at 40%, slowly grow to 100% over 1.5 seconds, stay full, then shrink to 90%
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    }
  );

  return (
    <div
      style={{
        position: 'absolute',
        top: isSplitLayout ? '50%' : '15%', // Center vertically for split layout, higher up for others
        left: isSplitLayout ? '50%' : '5%', // Center horizontally for split layout
        width: '90%', // Force the container to be 90% width
        opacity,
        zIndex: 100, // Much higher z-index to ensure it's above text captions
        borderRadius: '20px',
        overflow: 'hidden',
        boxShadow: '0 20px 60px rgba(0, 0, 0, 0.6)',
        border: '4px solid rgba(255, 255, 255, 0.3)',
        background: 'rgba(0, 0, 0, 0.2)', // Slight background for better visibility
        transform: isSplitLayout ? `translate(-50%, -50%) scale(${scale})` : `scale(${scale})`,
      }}
    >
      <Img
        src={staticFile(actualThumbnailPath)}
        style={{
          width: '100%', // Fill the entire container (which is 90% of video width)
          height: 'auto',
          display: 'block',
          maxHeight: height * 0.8, // Don't exceed 80% of video height
          objectFit: 'cover',
        }}
      />
      {/* Add a subtle overlay effect like in the reference image */}
      <div
        style={{
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'linear-gradient(135deg, rgba(255,255,255,0.15) 0%, rgba(0,0,0,0.15) 100%)',
          pointerEvents: 'none',
        }}
      />
    </div>
  );
};