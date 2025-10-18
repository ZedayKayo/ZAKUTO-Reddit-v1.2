import "./index.css";
import { Composition } from "remotion";
import { VideoHorizontal } from "./components/VideoHorizontal";
import { VideoVertical } from "./components/VideoVertical";
import { VideoSplitVertical } from "./components/VideoSplitVertical";
import { VideoVerticalStockVideo } from "./components/VideoVerticalStockVideo";
import data from "../public/metadata/timing.json";


export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="VideoHorizontal"
        component={VideoHorizontal}
        durationInFrames={Math.floor(data.totalDuration * data.frameRate)}
        fps={data.frameRate}
        width={1920}
        height={1080}
        defaultProps={{
          nicheName: process.env.NICHE_NAME || 'true_crime'
        }}
      />
      <Composition
        id="VideoVertical"
        component={VideoVertical}
        durationInFrames={Math.floor(data.totalDuration * data.frameRate)}
        fps={data.frameRate}
        width={1080}
        height={1920}
        defaultProps={{
          nicheName: process.env.NICHE_NAME || 'true_crime'
        }}
      />
      <Composition
        id="VideoSplitVertical"
        component={VideoSplitVertical}
        durationInFrames={Math.floor(data.totalDuration * data.frameRate)}
        fps={data.frameRate}
        width={1080}
        height={1920}
        defaultProps={{
          nicheName: process.env.NICHE_NAME || 'true_crime',
          bottomVideoSrc: 'generatedStockVideo/stock_compilation.mp4'
        }}
      />
      <Composition
        id="VideoVerticalStockVideo"
        component={VideoVerticalStockVideo}
        durationInFrames={Math.floor(data.totalDuration * data.frameRate)}
        fps={data.frameRate}
        width={1080}
        height={1920}
        defaultProps={{
          nicheName: process.env.NICHE_NAME || 'true_crime'
        }}
      />
    </>
  );
};
