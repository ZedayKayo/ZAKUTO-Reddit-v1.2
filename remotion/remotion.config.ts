import {Config} from '@remotion/cli/config';
import {enableTailwind} from '@remotion/tailwind-v4';

Config.setCodec('h264');
Config.setVideoImageFormat('jpeg');
Config.setStillImageFormat('png');
Config.setOverwriteOutput(true);

Config.overrideWebpackConfig((currentConfiguration) => {
  return {
    ...currentConfiguration,
    module: {
      ...currentConfiguration.module,
      rules: [
        ...(currentConfiguration.module?.rules ?? []),
        {
          test: /\.(wav|mp3|gif|mp4|webm)$/,
          type: 'asset/resource',
          generator: {
            filename: 'static/media/[name][ext]'
          }
        },
      ],
    },
    resolve: {
      ...currentConfiguration.resolve,
      fallback: {
        ...currentConfiguration.resolve?.fallback,
        fs: false,
        path: false,  
      },
    },
  };
});

// Using single core to ensure sequential video processing
// Enable multi-core rendering with proper sequencing
Config.setConcurrency(10);


// Set higher quality JPEG compression for better performance while maintaining reasonable file size
Config.setJpegQuality(80);  // Balanced quality vs performance
