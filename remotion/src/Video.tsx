import {AbsoluteFill, Audio, Sequence, staticFile, continueRender, delayRender} from "remotion";
import data from "../public/metadata/timing.json";
import {WordByWord} from "./components/WordByWord";
import {CrossfadeImageSequence} from "./components/CrossfadeImageSequence";
import {ThumbnailOverlay} from "./components/ThumbnailOverlay";
import {VideoFormat, VIDEO_FORMATS} from "./config/videoConfig";
import {isVerticalImage} from "./utils/imageUtils";
import React from 'react';

interface Scene {
  text: string;
  audio: string;
  image: string;
  duration: number;
  start_time: number;
  end_time: number;
  fps: number;
  words: Array<{word: string; start: number; end: number}>;
  words_to_display: number;
}

export interface VideoProps {
  nicheName?: string;
}

export const Video: React.FC<VideoProps> = ({ nicheName }) => {
  const [handle] = React.useState(() => delayRender());
  const [videoFormat, setVideoFormat] = React.useState<VideoFormat>('landscape');
  
  React.useEffect(() => {
    const checkFirstImage = async () => {
      if (data.scenes.length > 0) {
        try {
          // Check orientation of first image
          const isVertical = await isVerticalImage(staticFile(data.scenes[0].image));
          setVideoFormat(isVertical ? 'portrait' : 'landscape');
        } catch (error) {
          console.error('Error checking image orientation:', error);
          setVideoFormat('landscape'); // Default to landscape on error
        }
      }
      continueRender(handle);
    };
    
    checkFirstImage();
  }, [handle]);
  
  const dimensions = VIDEO_FORMATS[videoFormat];
  
  return (
    <AbsoluteFill style={{
      backgroundColor: 'transparent', // Remove black background
      width: dimensions.width,
      height: dimensions.height,
    }}>
      {/* Add background music for the entire video duration */}
      <Sequence from={0} durationInFrames={Math.floor(data.totalDuration * data.frameRate)}>
        <Audio
          src={staticFile("generatedVoice/background_music.wav")}
          volume={0.3}
        />
      </Sequence>
      {data.scenes.map((scene: Scene, index: number) => {
        const nextScene = data.scenes[index + 1];
        const currentStartFrame = Math.floor(scene.start_time * scene.fps);
        const currentDuration = Math.floor(scene.duration * scene.fps);
        const nextStartFrame = nextScene ? Math.floor(nextScene.start_time * scene.fps) : null;
        
        // Extend current scene to next scene start to eliminate gaps
        const extendedDuration = nextStartFrame && nextStartFrame > (currentStartFrame + currentDuration) 
          ? nextStartFrame - currentStartFrame 
          : currentDuration;
        
        return (
          <Sequence
            key={index}
            from={currentStartFrame}
            durationInFrames={extendedDuration}
          >
            <CrossfadeImageSequence
              currentSrc={scene.image}
              nextSrc={nextScene?.image}
              fps={scene.fps}
              duration={extendedDuration / scene.fps}
              transitionDuration={0.5}
            />
            {/* Keep audio timing unchanged */}
            <Sequence
              from={0}
              durationInFrames={currentDuration}
            >
              <Audio src={staticFile(scene.audio)} />
              <WordByWord 
                words={scene.words} 
                fps={scene.fps}
                wordsToDisplay={scene.words_to_display || 3}
                nicheName={nicheName}
              />
            </Sequence>
          </Sequence>
        );
      })}
      
      {/* Add thumbnail overlay for the first scene only */}
      {data.scenes.length > 0 && (
        <Sequence
          from={0}
          durationInFrames={Math.floor(data.scenes[0].duration * data.scenes[0].fps)}
        >
          <ThumbnailOverlay
            duration={Math.floor(data.scenes[0].duration * data.scenes[0].fps)}
            fps={data.scenes[0].fps}
          />
        </Sequence>
      )}
    </AbsoluteFill>
  );
};