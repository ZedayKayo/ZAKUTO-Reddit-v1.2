import {AbsoluteFill, Audio, Sequence, staticFile, Video, useCurrentFrame} from "remotion";
import {WordByWord} from "./WordByWord";
import {ThumbnailOverlay} from "./ThumbnailOverlay";
import React, { useMemo } from 'react';
import { TimingData, TimingScene } from '../types/timing';

const data = require('../../public/metadata/timing.json') as TimingData;

export interface VideoVerticalStockVideoProps {
  nicheName?: string;
}

export const VideoVerticalStockVideo: React.FC<VideoVerticalStockVideoProps> = ({ nicheName }) => {
  // Use niche from timing.json if not provided as prop
  const activeNiche = nicheName || data.niche || 'true_crime';
  const totalFrames = Math.floor(data.totalDuration * data.frameRate);
  const frame = useCurrentFrame();
  
  // Pre-defined stock videos with known durations
  const stockVideos = [
    'vertical_1.mp4',
    'vertical_2.mp4',
    'vertical_3.mp4',
    'vertical_4.mp4',
    'vertical_5.mp4',
    'vertical_6.mp4',
    'vertical_7.mp4',
    'vertical_8.mp4',
    'vertical_9.mp4',
    'vertical_10.mp4',
    'vertical_11.mp4',
    'vertical_12.mp4',
    'vertical_13.mp4',
    'vertical_14.mp4',
    'vertical_15.mp4'
  ];

  // State for tracking video loading
  const [loadedVideos, setLoadedVideos] = React.useState<{[key: string]: boolean}>({});
  
  // Calculate video segments to play different videos sequentially
  const videoSequence = useMemo(() => {
    const segments = [];
    const videoDuration = 15 * 30; // 15 seconds at 30fps
    let currentFrame = 0;
    
    // Use deterministic shuffling based on video index
    const shuffledVideos = [...stockVideos]
      .filter(video => video.trim()) // Remove empty entries
      .sort((a, b) => a.localeCompare(b)); // Consistent ordering
    
    // Calculate current video based on frame
    const currentVideoIndex = Math.floor(frame / videoDuration) % shuffledVideos.length;
    let videoIndex = currentVideoIndex;
    
    while (currentFrame < totalFrames) {
      if (shuffledVideos[videoIndex]) {
        segments.push({
          src: shuffledVideos[videoIndex],
          startFrame: currentFrame,
          duration: videoDuration,
          id: `${videoIndex}-${currentFrame}`
        });
      }
      
      currentFrame += videoDuration;
      videoIndex = (videoIndex + 1) % shuffledVideos.length;
    }
    
    return segments;
  }, [totalFrames]);





  return (
    <AbsoluteFill style={{
      backgroundColor: '#1a1a1a',
      width: 1080,
      height: 1920,
    }}>
      {/* Main voiceover audio for entire duration */}
      <Sequence from={0} durationInFrames={totalFrames}>
        <Audio src={staticFile('generatedVoice/generated_voice.wav')} />
      </Sequence>

      {/* Background music for entire duration */}
      <Sequence from={0} durationInFrames={totalFrames}>
        <Audio src={staticFile('generatedVoice/background_music.wav')} volume={0.3} loop />
      </Sequence>

      {/* Background Videos with Sequential Loading */}
      <AbsoluteFill style={{backgroundColor: '#1a1a1a'}}>
        {videoSequence.map((video, index) => {
          // Determine if this video should be rendered based on the current frame
          const isCurrentVideo = frame >= video.startFrame && 
                               frame < (video.startFrame + video.duration);
          const shouldPreload = frame >= video.startFrame - 30 && 
                              frame < (video.startFrame + video.duration);
          
          if (!isCurrentVideo && !shouldPreload) {
            return null;
          }

          return (
            <Sequence
              key={`video-${video.id}`}
              from={video.startFrame}
              durationInFrames={video.duration}
            >
              <AbsoluteFill>
                <Video
                  src={staticFile(`vertical_stock_videos/${video.src}`)}
                  style={{
                    width: '100%',
                    height: '100%',
                    objectFit: 'cover'
                  }}
                  volume={0}
                  loop={false}
                  muted
                  onLoad={() => {
                    setLoadedVideos(prev => ({
                      ...prev,
                      [video.id]: true
                    }));
                  }}
                />
              </AbsoluteFill>
            </Sequence>
          );
        })}
      </AbsoluteFill>

      {/* Scenes with Words Overlay */}
      {data.scenes.map((scene: TimingScene, index: number) => {
        const frameRate = data.frameRate;
        const sceneStart = Math.floor(scene.start_time * frameRate);
        const nextScene = data.scenes[index + 1];
        const sceneEnd = nextScene 
          ? Math.floor(nextScene.start_time * frameRate)
          : totalFrames;
        const sceneDuration = Math.max(1, sceneEnd - sceneStart);

        if (sceneDuration <= 0) return null;

        return (
          <Sequence
            key={`scene-${index}`}
            from={sceneStart}
            durationInFrames={sceneDuration}
          >
            <WordByWord
              words={scene.words}
              fps={frameRate}
              wordsToDisplay={scene.words_to_display}
              nicheName={activeNiche}
              style={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                textAlign: 'center',
                justifyContent: 'center',
                zIndex: 10,
                width: '100%'
              }}
            />

            {/* Scene audio - removed since we're using the main voiceover */}
          </Sequence>
        );
      })}

      {/* Add thumbnail overlay for the first scene only */}
      {data.scenes.length > 0 && (
        <Sequence
          from={0}
          durationInFrames={Math.floor(data.scenes[0].duration * data.frameRate)}
        >
          <ThumbnailOverlay
            duration={Math.floor(data.scenes[0].duration * data.frameRate)}
            fps={data.frameRate}
            thumbnailPath={data.thumbnailPath || "generatedThumbnail/generated_thumbnail.png"}
            nicheName={activeNiche}
          />
        </Sequence>
      )}
    </AbsoluteFill>
  );
};