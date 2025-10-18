import { delayRender, continueRender } from 'remotion';
import { useCallback, useEffect, useState } from 'react';

export const useStockVideos = () => {
  const [videos, setVideos] = useState<string[]>([]);
  const [handle] = useState(() => delayRender());

  useEffect(() => {
    const getVideos = async () => {
      try {
        // This will run in the browser and get all files in the public/videos directory
        const response = await fetch('/api/stockvideos');
        if (!response.ok) throw new Error('Failed to fetch videos');
        const videosList = await response.json();
        setVideos(videosList);
        continueRender(handle);
      } catch (error) {
        console.error('Failed to get stock videos:', error);
        continueRender(handle);
      }
    };
    getVideos();
  }, [handle]);

  const getRandomVideo = useCallback(() => {
    if (videos.length === 0) return '';
    const randomIndex = Math.floor(Math.random() * videos.length);
    return videos[randomIndex];
  }, [videos]);

  return { videos, getRandomVideo };
};