export const getImageDimensions = (imagePath: string): Promise<{ width: number; height: number }> => {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      resolve({
        width: img.width,
        height: img.height
      });
    };
    img.onerror = reject;
    img.src = imagePath;
  });
};

export const isVerticalImage = async (imagePath: string): Promise<boolean> => {
  try {
    const { width, height } = await getImageDimensions(imagePath);
    return height > width;
  } catch (error) {
    console.error('Error checking image orientation:', error);
    return false;  // Default to horizontal if there's an error
  }
};