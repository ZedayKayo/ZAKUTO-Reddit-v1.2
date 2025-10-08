import {AbsoluteFill, Audio, Sequence, staticFile} from "remotion";
import data from "../../public/metadata/timing.json";
import {WordByWord} from "./WordByWord";
import {ImageSequence} from "./ImageSequence";
import {ThumbnailOverlay} from "./ThumbnailOverlay";
import React from 'react';

interface TimingScene {
  start_time: number;
  duration: number;
  fps: number;
  image: string;
  audio: string;
  words: Array<{
    word: string;
    start: number;
    end: number;
  }>;
  words_to_display?: number;
  gif?: string;  // Optional GIF field for subscribe scenes
}

export interface VideoVerticalProps {
  nicheName?: string;
}

export const VideoVertical: React.FC<VideoVerticalProps> = ({ nicheName }) => {
  // Use niche from timing.json if not provided as prop
  const activeNiche = nicheName || data.niche || 'true_crime';
  const totalFrames = Math.floor(data.totalDuration * data.frameRate);
  
  console.log('VideoVertical - activeNiche:', activeNiche);
  console.log('VideoVertical - data.niche:', data.niche);

  return (
    <AbsoluteFill style={{
      backgroundColor: '#1a1a1a', // Dark gray instead of pure black
      width: 1080,
      height: 1920,
    }}>
      {/* Background music for the entire video duration */}
      <Sequence from={0} durationInFrames={totalFrames}>
        <Audio
          src={staticFile("generatedVoice/background_music.wav")}
          volume={0.3}
          loop
        />
      </Sequence>

      {/* Main voiceover audio for entire duration - THIS WAS MISSING! */}
      <Sequence from={0} durationInFrames={totalFrames}>
        <Audio src={staticFile('generatedVoice/generated_voice.wav')} />
      </Sequence>

      {/* Scene-based images and captions - using splitShort approach */}
      {data.scenes.map((scene: TimingScene, index: number) => {
        // Use consistent frame rate from data instead of scene.fps
        const frameRate = data.frameRate;
        const sceneStart = Math.floor(scene.start_time * frameRate);
        const nextScene = data.scenes[index + 1];
        
        // Calculate end frame: either next scene start or total duration
        let sceneEnd;
        if (nextScene) {
          sceneEnd = Math.floor(nextScene.start_time * frameRate);
        } else {
          sceneEnd = totalFrames;
        }
        
        const sceneDuration = Math.max(1, sceneEnd - sceneStart); // Ensure at least 1 frame
        
        // Debug logging for problematic scenes
        if (sceneDuration <= 0) {
          console.warn(`Scene ${index} has invalid duration:`, {
            sceneStart,
            sceneEnd,
            sceneDuration,
            scene_start_time: scene.start_time,
            next_scene_start_time: nextScene?.start_time,
            frameRate
          });
          return null; // Skip invalid scenes
        }

        return (
          <Sequence
            key={index}
            from={sceneStart}
            durationInFrames={sceneDuration}
          >
          {/* Full screen image for each scene */}
          <div style={{ 
            position: 'absolute', 
            width: '100%', 
            height: '100%', 
            top: 0, 
            left: 0, 
            overflow: 'hidden', 
            zIndex: 1, 
            backgroundColor: 'black' 
          }}>
            <ImageSequence 
              src={scene.image} 
              fps={scene.fps} 
              duration={scene.duration} 
            />
          </div>

          {/* Subscribe GIF overlay for scenes with gif field */}
          {scene.gif && (
            <div style={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              zIndex: 5,
              width: '400px',
              height: '400px',
            }}>
              <img 
                src={staticFile(scene.gif)} 
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'contain',
                  filter: 'drop-shadow(0 0 20px rgba(255, 255, 255, 0.8))'
                }}
                alt="Subscribe GIF"
              />
            </div>
          )}

          {/* Text captions at bottom - Skip first scene since it's shown in thumbnail */}
          {index > 0 && (
            <WordByWord 
              words={scene.words} 
              fps={scene.fps}
              wordsToDisplay={scene.words_to_display || 3}
              nicheName={activeNiche}
              style={{
                position: 'absolute',
                bottom: '20%',
                left: 0,
                right: 0,
                textAlign: 'center',
                justifyContent: 'center',
                zIndex: 10
              }}
            />
          )}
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
          />
        </Sequence>
      )}
    </AbsoluteFill>
  );
};