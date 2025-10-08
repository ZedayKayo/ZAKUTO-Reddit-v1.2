import {useCallback, useState} from 'react';
import {VideoFormat, getVideoDimensions, DEFAULT_FORMAT} from '../config/videoConfig';

export const useVideoFormat = () => {
  const [format, setFormat] = useState<VideoFormat>(DEFAULT_FORMAT);
  
  const toggleFormat = useCallback(() => {
    setFormat((currentFormat) => 
      currentFormat === 'landscape' ? 'portrait' : 'landscape'
    );
  }, []);

  const dimensions = getVideoDimensions(format);

  return {
    format,
    setFormat,
    toggleFormat,
    width: dimensions.width,
    height: dimensions.height,
    isPortrait: format === 'portrait',
  };
};