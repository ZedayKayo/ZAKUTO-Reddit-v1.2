import React from 'react';
import {OffthreadVideo, staticFile, useVideoConfig, Sequence} from 'remotion';

interface LoopingVideoProps {
  videoFolder?: string; // Folder containing video clips (e.g., 'videos')
  totalDuration: number; // Total duration in seconds
  videoDuration?: number; // Individual video clip duration in seconds (if known)
  muted?: boolean;
  style?: React.CSSProperties;
}

export const LoopingVideo: React.FC<LoopingVideoProps> = ({
  videoFolder = 'videos', // Default to videos folder
  totalDuration,
  videoDuration = 30, // Default assumption: 30 second clips
  muted = true,
  style
}) => {
  const {fps} = useVideoConfig();
  
  // Available video clips - update this list when you add more clips
  const videoClips = [
    'clip_1.mp4',
    'clip_2.mp4', 
    'clip_3.mp4'
    // Add more clips here as needed
  ];
  
  console.log('LoopingVideo: Available clips:', videoClips);
  console.log('LoopingVideo: Video folder:', videoFolder);
  
  // Calculate total frames needed
  const totalFrames = Math.floor(totalDuration * fps);
  const videoFrames = Math.floor(videoDuration * fps);
  
  // Ensure we have valid frame counts
  if (totalFrames <= 0 || videoFrames <= 0) {
    console.warn('LoopingVideo: Invalid frame counts:', { 
      totalFrames, 
      videoFrames, 
      totalDuration, 
      videoDuration, 
      fps 
    });
    return null;
  }
  
  // Calculate how many clips we need
  const numberOfClips = Math.ceil(totalFrames / videoFrames);
  
  console.log('LoopingVideo: Rendering', numberOfClips, 'sequences for', totalDuration, 'seconds');
  
  // Create multiple sequences with different random video clips
  return (
    <>
      {Array.from({ length: numberOfClips }, (_, index) => {
        const sequenceStart = index * videoFrames;
        const remainingFrames = totalFrames - sequenceStart;
        const sequenceDuration = Math.min(videoFrames, remainingFrames);
        
        if (sequenceDuration <= 0) return null;
        
        // Select a random clip for each sequence
        const randomClipIndex = Math.floor(Math.random() * videoClips.length);
        const selectedClip = videoClips[randomClipIndex];
        const videoPath = `${videoFolder}/${selectedClip}`;
        
        console.log(`LoopingVideo: Sequence ${index} using clip: ${videoPath}`);
        
        return (
          <Sequence
            key={index}
            from={sequenceStart}
            durationInFrames={sequenceDuration}
          >
            <div style={{ ...style, backgroundColor: '#333', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'white' }}>
              <OffthreadVideo
                src={staticFile(videoPath)}
                muted={muted}
                style={style}
                onError={(error) => {
                  console.error(`Failed to load video: ${videoPath}`, error);
                }}
              />
            </div>
          </Sequence>
        );
      })}
    </>
  );
};