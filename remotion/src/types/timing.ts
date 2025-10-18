// Types for timing.json data
export interface TimingData {
  version: string;
  totalDuration: number;
  frameRate: number;
  niche: string;
  style_config: any;
  thumbnailPath?: string;
  scenes: TimingScene[];
}

export interface TimingScene {
  text: string;
  audio: string;
  image: string;
  video?: string;
  duration: number;
  start_time: number;
  end_time: number;
  fps: number;
  words: Array<{
    word: string;
    start: number;
    end: number;
    special_type: null;
  }>;
  words_to_display: number;
}