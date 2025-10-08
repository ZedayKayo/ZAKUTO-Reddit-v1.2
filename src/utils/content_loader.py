"""
Utility functions for handling content files in both JSON and TXT formats.
"""
import os
import json
from pathlib import Path
from typing import Dict, Optional, Union

def load_generated_content(story_output_dir: str) -> Dict[str, str]:
    """
    Load generated content, trying JSON first, then falling back to TXT.
    
    Returns:
        dict: Dictionary with 'intro', 'content', and 'outro' keys. If loading from TXT,
              the entire content is put in 'content' and 'intro'/'outro' are empty.
    """
    # Try JSON first
    json_file = os.path.join(story_output_dir, "generated_content.json")
    if os.path.exists(json_file):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict) and 'intro' in data and 'content' in data:
                    # Ensure outro field exists
                    if 'outro' not in data:
                        data['outro'] = ''
                    return data
        except (json.JSONDecodeError, KeyError):
            pass
    
    # Fallback to TXT
    txt_file = os.path.join(story_output_dir, "generated_content.txt")
    if os.path.exists(txt_file):
        with open(txt_file, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            return {
                'intro': '',
                'content': content,
                'outro': ''
            }
    
    raise FileNotFoundError("No generated content file found (neither JSON nor TXT)")

def get_full_content_text(story_output_dir: str) -> str:
    """
    Get the full content text (intro + content + outro combined).
    """
    content_data = load_generated_content(story_output_dir)
    parts = []
    
    if content_data['intro']:
        parts.append(content_data['intro'])
    if content_data['content']:
        parts.append(content_data['content'])
    if content_data['outro']:
        parts.append(content_data['outro'])
    
    return '\n'.join(parts)

def get_content_parts(story_output_dir: str) -> Dict[str, str]:
    """
    Get the content parts separately (intro and content).
    """
    return load_generated_content(story_output_dir)