export type VideoFormat = 'landscape' | 'portrait';

interface VideoDimensions {
  width: number;
  height: number;
}

export const VIDEO_FORMATS: Record<VideoFormat, VideoDimensions> = {
  landscape: {
    width: 1920,
    height: 1080,
  },
  portrait: {
    width: 1080,
    height: 1920,
  },
};

export const DEFAULT_FORMAT: VideoFormat = 'landscape';

export const getVideoDimensions = (format: VideoFormat = DEFAULT_FORMAT): VideoDimensions => {
  return VIDEO_FORMATS[format];
};