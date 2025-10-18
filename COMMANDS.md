# 🎬 ZAKUTO Video Generation - Complete Command Reference

## 📋 Table of Contents
- [Quick Start](#-quick-start)
- [Main Generation Modes](#-main-generation-modes)
- [Individual Generator Commands](#-individual-generator-commands)
- [YouTube Management](#-youtube-management)
- [Interactive Loop Mode](#-interactive-loop-mode)
- [Development & Testing](#-development--testing)
- [Setup Commands](#-setup-commands)

---

## 🚀 Quick Start

### Generate Complete Video (Full Pipeline)
```bash
# Generate video with full pipeline (content → images → voice → timing → music → thumbnail → render)
python src/generate_video.py --niche honesty_first --format splitShort

# Generate and auto-upload to YouTube
python src/generate_video.py --niche honesty_first --format splitShort --upload
```

### Generate Video from Custom Content
```bash
# Use existing content file (skip content generation)
python src/gen_video_from_content.py --niche honesty_first --format splitShort

# Generate from custom content and upload
python src/gen_video_from_content.py --niche honesty_first --format splitShort --upload
```

### Interactive Multi-Video Generation
```bash
# Launch interactive mode to generate multiple videos across niches
python src/generate_videos_loop.py
```

---

## 🎯 Main Generation Modes

### 1. Full Pipeline Generation
**Command:** `python src/generate_video.py`

Generate everything from scratch including content, images, voice, timing, music, thumbnail, and video rendering.

#### Basic Usage:
```bash
# Horizontal video (16:9 landscape)
python src/generate_video.py --niche sleepy_trip --format video

# Vertical video (9:16 portrait)  
python src/generate_video.py --niche honesty_first --format short

# Split vertical (top image + bottom video)
python src/generate_video.py --niche true_crime --format splitShort
```

#### Advanced Options:
```bash
# Skip content generation (use existing)
python src/generate_video.py --niche honesty_first --format splitShort --skip-content

# Skip image generation (use existing)
python src/generate_video.py --niche honesty_first --format splitShort --skip-images

# Generate and upload to YouTube
python src/generate_video.py --niche honesty_first --format splitShort --upload

# Skip multiple steps
python src/generate_video.py --niche honesty_first --format splitShort --skip-content --skip-images --upload
```

### 2. Custom Content Generation
**Command:** `python src/gen_video_from_content.py`

Generate video using existing/custom content files without regenerating content.

#### Required Setup:
Create custom content in: `remotion/public/generatedContent/generated_content.json`
```json
{
  "intro": "Your compelling opening line (10-15 words)",
  "content": "Your main story content here...", 
  "outro": "Your call-to-action (10-20 words)"
}
```

#### Usage:
```bash
# Basic generation from custom content
python src/gen_video_from_content.py --niche honesty_first --format splitShort

# Skip specific steps
python src/gen_video_from_content.py --niche honesty_first --format splitShort --skip-images --skip-voice

# Generate and upload
python src/gen_video_from_content.py --niche honesty_first --format splitShort --upload

# Show content format help
python src/gen_video_from_content.py --help-content
```

#### Skip Options:
- `--skip-images` - Use existing images
- `--skip-voice` - Use existing audio
- `--skip-timing` - Use existing timing
- `--skip-music` - Use existing music
- `--skip-thumbnail` - Use existing thumbnail
- `--skip-metadata` - Use existing metadata

### 3. Generate Video from Existing Voice
**Command:** `python src/generate_video_from_voice.py`

Generate a video using only a pre-existing voice file (`generated_voice.wav`). The script will automatically transcribe the audio to generate the necessary text content for subtitles and image prompts.

#### Required Setup:
- Ensure `remotion/public/generatedVoice/generated_voice.wav` exists.

#### Usage:
```bash
# Generate a video from the existing voice file
python src/generate_video_from_voice.py --niche honesty_first --format splitShort

# Skip image generation and use existing images
python src/generate_video_from_voice.py --niche honesty_first --format splitShort --skip-images
```

### 4. Interactive Loop Mode
**Command:** `python src/generate_videos_loop.py`

Modern interactive interface for generating multiple videos across different niches.

#### Features:
- ✅ Arrow key navigation (like create-react-app)
- ✅ Multi-select niches with checkboxes
- ✅ Custom video counts per format
- ✅ Auto-upload option
- ✅ Progress tracking

#### Usage Flow:
1. Run command
2. Select niches with ↑↓ arrow keys and Space
3. Choose video counts for each format
4. Confirm generation plan
5. Choose auto-upload option
6. Watch progress as videos generate

---

## 🛠️ Individual Generator Commands

### Content Generation
```bash
# Generate story content for specific niche
python src/generators/gen_content.py --auto honesty_first

# Interactive content generation
python src/generators/gen_content.py
```

### Image Generation
```bash
# Generate image prompts
python src/generators/gen_image_prompts.py --auto honesty_first

# Generate images for video format
python src/generators/gen_image.py --auto honesty_first --format video

# Generate images for short format
python src/generators/gen_image.py --auto honesty_first --format short

# Generate images with custom dimensions
python src/generators/gen_image.py --auto honesty_first --format short --width 1080 --height 960
```

### Voice Generation
```bash
# Generate voice audio
python src/generators/gen_voice.py --auto honesty_first

# Interactive voice generation
python src/generators/gen_voice.py
```

### Timing Generation
```bash
# Generate timing synchronization
python src/generators/gen_timing.py --auto honesty_first

# Interactive timing generation
python src/generators/gen_timing.py
```

### Music Generation
```bash
# Generate background music
python src/generators/gen_music.py --auto honesty_first

# Interactive music selection
python src/generators/gen_music.py
```

### Thumbnail Generation
```bash
# Generate niche-specific thumbnail
python src/generators/gen_thumbnail.py --auto honesty_first

# Interactive thumbnail generation
python src/generators/gen_thumbnail.py
```

### YouTube Metadata Generation
```bash
# Generate SEO-optimized YouTube metadata
python src/generators/gen_ytb_metadata.py --auto honesty_first

# Interactive metadata generation
python src/generators/gen_ytb_metadata.py
```

### Video Rendering
```bash
# Render horizontal video
python src/generators/video_renderer.py honesty_first VideoHorizontal

# Render vertical video
python src/generators/video_renderer.py honesty_first VideoVertical

# Render split vertical video
python src/generators/video_renderer.py honesty_first VideoSplitVertical
```

---

## 📤 YouTube Management

### Upload Video
```bash
# Upload using niche configuration (automatic account/channel selection)
python src/generators/ytb_uploader.py --niche honesty_first

# Upload using specific account/channel
python src/generators/ytb_uploader.py --account googleAccount_1 --channel true_crime

# Upload specific video file
python src/generators/ytb_uploader.py --niche honesty_first --video path/to/video.mp4

# Upload with custom metadata
python src/generators/ytb_uploader.py --niche honesty_first --metadata path/to/metadata.json

# Schedule upload for later
python src/generators/ytb_uploader.py --niche honesty_first --schedule "2024-12-25 15:30"
python src/generators/ytb_uploader.py --niche honesty_first --schedule "in 2h"
```

### Setup YouTube Credentials
```bash
# Interactive setup for channel credentials
python setup4app2run/setup_youtube_credentials.py
```

---

## 🔧 Development & Testing

### Quick Testing Commands
```bash
# Test video generation without content generation
python src/generate_video.py --niche honesty_first --format splitShort --skip-content

# Test video generation with existing images
python src/generate_video.py --niche honesty_first --format splitShort --skip-content --skip-images

# Test just video rendering
python src/gen_video_from_content.py --niche honesty_first --format splitShort --skip-images --skip-voice --skip-timing --skip-music --skip-thumbnail --skip-metadata

# Test YouTube upload without generating new video
python src/generators/ytb_uploader.py --niche honesty_first --video remotion/public/ResultVideo/product.mp4
```

### Development Workflow
```bash
# 1. Generate content once
python src/generators/gen_content.py --auto honesty_first

# 2. Test video changes quickly (skip expensive operations)
python src/generate_video.py --niche honesty_first --format splitShort --skip-content --skip-images

# 3. Test specific components
python src/generators/gen_voice.py --auto honesty_first
python src/generators/gen_timing.py --auto honesty_first
python src/generators/video_renderer.py honesty_first VideoSplitVertical
```

---

## 🏗️ Setup Commands

### Environment Setup
```bash
# Install Python dependencies
python setup4app2run/setup.py

# Setup YouTube credentials
python setup4app2run/setup_youtube_credentials.py
```

### Project Structure Validation
```bash
# Check if all required files exist
python -c "from src.utils.paths import ensure_directories_exist; ensure_directories_exist()"
```

---

## 📊 Available Formats

| Format | Description | Dimensions | Use Case |
|--------|-------------|------------|----------|
| `video` | Horizontal landscape | 16:9 | YouTube main content, desktop viewing |
| `short` | Vertical portrait | 9:16 | YouTube Shorts, TikTok, Instagram Reels |
| `splitShort` | Top image + bottom video | 9:16 split | Engaging short-form content |

---

## 🎯 Available Niches

| Niche | Description | Formats | Voice Style |
|-------|-------------|---------|-------------|
| `honesty_first` | Family drama, relationship stories | short, splitShort | Emotional, relatable |
| `true_crime` | Crime investigations, mysteries | video, short, splitShort | Serious, suspenseful |
| `sleepy_trip` | Calming bedtime stories | video | Slow, soothing |

---

## 💡 Pro Tips

### Batch Operations
```bash
# Generate multiple videos in sequence
for format in video short splitShort; do
  python src/generate_video.py --niche true_crime --format $format --upload
done
```

### Content Customization Workflow
```bash
# 1. Generate base content
python src/generators/gen_content.py --auto honesty_first

# 2. Edit the generated content file manually
# Edit: remotion/public/generatedContent/generated_content.json

# 3. Generate video from custom content
python src/gen_video_from_content.py --niche honesty_first --format splitShort --upload
```

### Testing New Niches
```bash
# 1. Create niche config file
# Create: config/niches/new_niche.json

# 2. Test content generation
python src/generators/gen_content.py --auto new_niche

# 3. Test full pipeline
python src/generate_video.py --niche new_niche --format short
```

---

## 🆘 Common Issues

### Missing Files
```bash
# Check content file exists
ls remotion/public/generatedContent/generated_content.json

# Check thumbnail exists  
ls remotion/public/generatedThumbnail/generated_thumbnail.png

# Check video output
ls remotion/public/ResultVideo/product.mp4
```

### YouTube Upload Issues
```bash
# Verify credentials exist
ls config/g_accounts/googleAccount_1/channels/honesty_first/credentials.json

# Test upload with existing video
python src/generators/ytb_uploader.py --niche honesty_first --video remotion/public/ResultVideo/product.mp4
```

---

## 🎉 Happy Video Generation!

For more help, check individual script help:
```bash
python src/generate_video.py --help
python src/gen_video_from_content.py --help
python src/generators/ytb_uploader.py --help
```
