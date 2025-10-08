import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import data from "../../public/metadata/timing.json";
import {ImageSequence} from './ImageSequence';
import {WordByWord} from './WordByWord';
import {LoopingVideo} from './LoopingVideo';
import {ThumbnailOverlay} from './ThumbnailOverlay';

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
  gif_start_time?: number;  // Precise timing for when GIF should start
}

export interface VideoSplitVerticalProps {
  nicheName?: string;
  /**
   * Folder name under Remotion public/ containing video clips.
   * Default is 'videos'. The component will randomly cycle through all .mp4 files in this folder.
   */
  videoFolder?: string;
}

export const VideoSplitVertical: React.FC<VideoSplitVerticalProps> = ({ nicheName, videoFolder = 'videos' }) => {
  const activeNiche = nicheName || data.niche || 'true_crime';
  const totalFrames = Math.floor(data.totalDuration * data.frameRate);

  return (
    <AbsoluteFill style={{ backgroundColor: '#1a1a1a', width: 1080, height: 1920 }}>
      <Sequence from={0} durationInFrames={totalFrames}>
        <Audio src={staticFile('generatedVoice/background_music.wav')} volume={0.3} loop />
      </Sequence>

      {/* Divider between halves */}
      <div
        style={{
          position: 'absolute',
          top: 960 - 4,
          left: 0,
          width: '100%',
          height: 8,
          background: 'linear-gradient(90deg, rgba(255,255,255,0.2), rgba(255,255,255,0.9), rgba(255,255,255,0.2))',
          boxShadow: '0 0 12px rgba(255,255,255,0.6)',
          zIndex: 2
        }}
      />

      {/* Main voiceover audio for entire duration */}
      <Sequence from={0} durationInFrames={totalFrames}>
        <Audio src={staticFile('generatedVoice/generated_voice.wav')} />
      </Sequence>

      {/* Scene-based top images and captions */}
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
          {/* Top half image */}
          <div style={{ position: 'absolute', width: '100%', height: 960, top: 0, left: 0, overflow: 'hidden', zIndex: 1, backgroundColor: 'black' }}>
            <ImageSequence src={scene.image} fps={scene.fps} duration={scene.duration} />
          </div>

          {/* Fixed sub_1.gif in top/center position when scene has gif */}
          {scene.gif && (
            <div style={{
              position: 'absolute',
              top: '25%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              zIndex: 5,
              width: '500px',  // Made bigger
              height: '500px', // Made bigger
            }}>
              <img 
                src={staticFile(`assets/gifs/${activeNiche}_gifs/sub_1.gif`)} 
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'contain',
                  filter: 'drop-shadow(0 0 20px rgba(255, 255, 255, 0.8))'
                }}
                alt="Subscribe Top GIF"
              />
            </div>
          )}



          {/* Captions centered near the split line - Skip first scene since it's shown in thumbnail */}
          {index > 0 && (
            <WordByWord
              words={scene.words}
              fps={scene.fps}
              wordsToDisplay={scene.words_to_display || 3}
              nicheName={activeNiche}
              style={{
                top: '50%',
                transform: 'translateY(-50%)',
                textAlign: 'center',
                justifyContent: 'center',
                zIndex: 10
              }}
            />
          )}
        </Sequence>
        );
      })}

      {/* Bottom GIF - Always running behind the video, becomes visible when video disappears */}
      {(() => {
        const lastGifScene = data.scenes.slice().reverse().find((scene: TimingScene) => scene.gif);
        const frameRate = data.frameRate;
        const totalFrames = Math.floor(data.totalDuration * frameRate);
        
        if (lastGifScene) {
          return (
            <Sequence
              from={0}
              durationInFrames={totalFrames}
            >
              <div style={{
                position: 'absolute',
                bottom: 0,
                left: '50%',
                transform: 'translate(-50%, 0)',
                zIndex: 4, // Lower z-index than video (zIndex: 5), so it stays behind
                width: '1000px', // Increased from 400px (400 * 2.5 = 1000px)
                height: '1000px', // Increased from 400px (400 * 2.5 = 1000px)
              }}>
                <img 
                  src={staticFile(lastGifScene.gif!)} 
                  style={{
                    width: '100%',
                    height: '100%',
                    objectFit: 'contain',
                    filter: 'drop-shadow(0 0 15px rgba(255, 255, 255, 0.6))'
                  }}
                  alt="Subscribe Bottom GIF"
                />
              </div>
            </Sequence>
          );
        }
        return null;
      })()}      {/* Bottom half video (muted, continuous) - hide 0.5 seconds before GIF scene */}
      {(() => {
        // Find the last scene with GIF (subscribe scene)
        const lastGifScene = data.scenes.slice().reverse().find((scene: TimingScene) => scene.gif);
        const frameRate = data.frameRate;
        
        if (lastGifScene) {
          // Calculate when to end bottom video (1.5 seconds before GIF scene starts)
          const gifSceneStart = lastGifScene.start_time;
          const bottomVideoEndTime = Math.max(0, gifSceneStart - 1.5); // 1.5 seconds before
          const bottomVideoEndFrame = Math.floor(bottomVideoEndTime * frameRate);
          
          return (
            <Sequence
              from={0}
              durationInFrames={bottomVideoEndFrame}
            >
              <div style={{ position: 'absolute', width: '100%', height: 960, bottom: 0, left: 0, overflow: 'hidden', zIndex: 5, backgroundColor: 'black' }}>
                <LoopingVideo
                  videoFolder={videoFolder}
                  totalDuration={data.totalDuration}
                  videoDuration={30} // Assuming 30-second clips - increase if your clips are longer
                  muted
                  style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center' }}
                />
              </div>
            </Sequence>
          );
        } else {
          // If no GIF scene, show bottom video for the entire duration
          const totalFrames = Math.floor(data.totalDuration * frameRate);
          return (
            <Sequence
              from={0}
              durationInFrames={totalFrames}
            >
              <div style={{ position: 'absolute', width: '100%', height: 960, bottom: 0, left: 0, overflow: 'hidden', zIndex: 5, backgroundColor: 'black' }}>
                <LoopingVideo
                  videoFolder={videoFolder}
                  totalDuration={data.totalDuration}
                  videoDuration={30} // Assuming 30-second clips - increase if your clips are longer
                  muted
                  style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center' }}
                />
              </div>
            </Sequence>
          );
        }
      })()}
      
      {/* Add thumbnail overlay for the first scene only */}
      {data.scenes.length > 0 && (
        <Sequence
          from={0}
          durationInFrames={Math.floor(data.scenes[0].duration * data.frameRate)}
        >
          <ThumbnailOverlay
            duration={Math.floor(data.scenes[0].duration * data.frameRate)}
            fps={data.frameRate}
            isSplitLayout={true}
          />
        </Sequence>
      )}

    </AbsoluteFill>
  );
};


