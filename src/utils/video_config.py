"""
Video configuration module for handling different video formats and dimensions.
"""

from typing import Dict, Any

# Video format types
VideoFormat = str  # 'landscape' | 'portrait'

# Video dimensions interface
class VideoDimensions:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height

# Video format configurations
VIDEO_FORMATS: Dict[str, VideoDimensions] = {
    'landscape': VideoDimensions(width=1920, height=1080),
    'portrait': VideoDimensions(width=1080, height=1920),
}

# Default format
DEFAULT_FORMAT: str = 'video'

# Video configuration mapping for generators
VIDEO_CONFIG: Dict[str, Dict[str, Any]] = {
    'video': {
        'width': 1920,
        'height': 1080,
        'format': 'landscape',
        'aspect_ratio': 16/9
    },
    'short': {
        'width': 1080,
        'height': 1920,
        'format': 'portrait',
        'aspect_ratio': 9/16
    },
    # For split vertical layout top-half images: 1080x960
    'splitShort': {
        'width': 1080,
        'height': 960,
        'format': 'portrait',
        'aspect_ratio': 9/8
    }
}

def get_video_dimensions(format_type: str = DEFAULT_FORMAT) -> VideoDimensions:
    """
    Get video dimensions for a specific format.
    
    Args:
        format_type: The video format ('landscape' or 'portrait')
        
    Returns:
        VideoDimensions object with width and height
    """
    return VIDEO_FORMATS.get(format_type, VIDEO_FORMATS[DEFAULT_FORMAT])

def get_video_config(format_type: str = DEFAULT_FORMAT) -> Dict[str, Any]:
    """
    Get video configuration for a specific format.
    
    Args:
        format_type: The video format ('video' or 'short')
        
    Returns:
        Dictionary containing video configuration
    """
    return VIDEO_CONFIG.get(format_type, VIDEO_CONFIG['video'])
