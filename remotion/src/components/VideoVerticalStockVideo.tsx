import {AbsoluteFill, Audio, Sequence, staticFile, Video, useVideoConfig} from "remotion";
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

  // Define available videos with their durations
  const availableVideos = useMemo(() => [
    { src: 'vertical_1.mp4', duration: Math.floor((30 * 30) / 1.5) }, // 30 seconds at 30fps, sped up 1.5x
    { src: 'vertical_2.mp4', duration: Math.floor((30 * 30) / 1.5) },
    { src: 'vertical_3.mp4', duration: Math.floor((30 * 30) / 1.5) },
    { src: 'vertical_4.mp4', duration: Math.floor((30 * 30) / 1.5) },
    { src: 'vertical_5.mp4', duration: Math.floor((30 * 30) / 1.5) },
    { src: 'vertical_6.mp4', duration: Math.floor((30 * 30) / 1.5) },
    { src: 'vertical_7.mp4', duration: Math.floor((30 * 30) / 1.5) }
  ], []);

  // Calculate total frames needed for all scenes
  const totalNeededDuration = Math.floor(data.totalDuration * data.frameRate);

  // Assign videos to cover the entire duration
  const sceneVideos = useMemo(() => {
    const videos = [];
    let currentFrame = 0;
    
    while (currentFrame < totalNeededDuration) {
      const videoIndex = Math.floor(Math.random() * availableVideos.length);
      const video = availableVideos[videoIndex];
      videos.push({
        ...video,
        startFrame: currentFrame,
        endFrame: currentFrame + video.duration
      });
      currentFrame += video.duration;
    }
    return videos;
  }, [availableVideos, totalNeededDuration]);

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

      {/* Background Videos */}
      {sceneVideos.map((video, index) => (
        <Sequence
          key={index}
          from={video.startFrame}
          durationInFrames={video.duration}
        >
          <AbsoluteFill style={{backgroundColor: '#1a1a1a'}}>
            <Video
              src={staticFile(`vertical_stock_videos/${video.src}`)}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover'
              }}
              muted
              loop={false}
            />
          </AbsoluteFill>
        </Sequence>
      ))}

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