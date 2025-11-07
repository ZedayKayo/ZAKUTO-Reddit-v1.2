import { useEffect, useState } from 'react';
import { staticFile } from 'remotion';

interface RegularTextStyle {
  fontFamily: string;
  fontSize: string;
  baseColor: string;
  highlightColor: string;
  strokeWidth: string;
  baseStrokeColor: string;
  highlightStrokeColor: string;
  wordsToDisplay: number;
}

interface HighlightedWordStyle {
  drippingGif?: {
    path: string;
    opacity?: number;
    blendMode?: string;
    filter?: string;
  };
  backgroundColor?: string;
  textShadow?: string;
  animation?: string;
  textDecoration?: string;
  transform?: string;
  scale?: number;
  padding?: string;
  lineHeight?: string;
  borderRadius?: string;
}

interface StyleConfig {
  regularText: RegularTextStyle;
  highlightedWord: HighlightedWordStyle;
}

const defaultConfig: StyleConfig = {
  regularText: {
    fontFamily: 'FredokaOne',
    fontSize: '6.5rem',  // Made bigger for better visibility
    baseColor: '#FFFFFF',
    highlightColor: '#8B0000',
    strokeWidth: '3px',
    baseStrokeColor: 'black',
    highlightStrokeColor: 'white',
    wordsToDisplay: 1
  },
  highlightedWord: {
    // No drippingGif by default
    backgroundColor: 'transparent',
    textShadow: '4px 4px 8px rgba(0,0,0,0.8), -2px -2px 4px rgba(0,0,0,0.6), 0 0 20px rgba(255,0,0,0.8), 0 0 30px rgba(139,0,0,0.6)',
    animation: 'pulse 2s infinite',
    scale: 1.1
  }
};

export const useNicheStyle = () => {
  const [styleConfig, setStyleConfig] = useState<StyleConfig>(defaultConfig);

  useEffect(() => {
    const loadConfig = async () => {
      try {
        console.log('🔄 Loading style config from timing.json...');
        // Fetch the timing.json which now contains style_config
        const response = await fetch(staticFile('metadata/timing.json'));
        console.log('📡 Fetch response status:', response.status);
        
        const timingData = await response.json();
        console.log('📋 Timing data loaded:', {
          niche: timingData.niche,
          hasStyleConfig: !!timingData.style_config,
          styleConfigKeys: timingData.style_config ? Object.keys(timingData.style_config) : []
        });
        
        if (timingData && timingData.style_config && timingData.style_config.style_config) {
          // The style_config is nested inside the niche config
          const styleConf = timingData.style_config.style_config;
          console.log('🎨 Found nested style config:', styleConf);
          
          // Merge with defaults to ensure all properties exist
          const mergedConfig: StyleConfig = {
            regularText: { ...defaultConfig.regularText, ...styleConf.regularText },
            highlightedWord: { 
              ...defaultConfig.highlightedWord, 
              ...styleConf.highlightedWord,
              // Explicitly handle drippingGif
              drippingGif: styleConf.highlightedWord?.drippingGif || undefined
            }
          };
          setStyleConfig(mergedConfig);
          console.log(`✅ Loaded style config for niche ${timingData.niche}:`, mergedConfig);
          console.log(`🎬 DrippingGif for ${timingData.niche}:`, mergedConfig.highlightedWord.drippingGif ? 'PRESENT' : 'NOT PRESENT');
          console.log(`🎨 Font should be: ${mergedConfig.regularText.fontFamily}`);
          console.log(`📏 Font size should be: ${mergedConfig.regularText.fontSize}`);
          console.log(`🎨 Base color should be: ${mergedConfig.regularText.baseColor}`);
        } else {
          console.warn('❌ No nested style config found in timing.json, using defaults');
          console.log('🔍 Structure:', timingData.style_config);
        }
      } catch (error) {
        console.error('❌ Could not load style config from timing.json, using defaults:', error);
      }
    };

    loadConfig();
  }, []); // No dependency on nicheName since it's now embedded in timing.json

  return styleConfig;
};