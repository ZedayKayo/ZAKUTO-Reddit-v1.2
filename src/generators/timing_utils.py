"""
Timing utilities for text analysis and word timing adjustments.
"""

import re
import logging
from typing import List, Dict, Any, Tuple
import sys
from pathlib import Path

# Add src directory to Python path
src_dir = str(Path(__file__).resolve().parent.parent)
if src_dir not in sys.path:
    sys.path.append(src_dir)

from utils.logger_config import setup_logger

logger = setup_logger(__name__)

def analyze_text_for_pauses(text: str) -> List[Dict[str, Any]]:
    """
    Analyze text to identify natural pause points and timing adjustments.
    
    Args:
        text: Input text to analyze
        
    Returns:
        List of dictionaries containing pause analysis data
    """
    try:
        logger.info("Analyzing text for pauses")
        
        # Split text into sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        pause_data = []
        for i, sentence in enumerate(sentences):
            # Calculate basic timing based on word count
            words = sentence.split()
            word_count = len(words)
            
            # Estimate reading time (words per minute)
            estimated_duration = (word_count / 200) * 60  # 200 WPM average
            
            # Add pause after sentence (except last one)
            pause_duration = 0.5 if i < len(sentences) - 1 else 0.0
            
            pause_data.append({
                'sentence': sentence,
                'word_count': word_count,
                'estimated_duration': estimated_duration,
                'pause_duration': pause_duration,
                'sentence_index': i
            })
        
        logger.info(f"Analyzed {len(sentences)} sentences for pauses")
        return pause_data
        
    except Exception as e:
        logger.error(f"Error analyzing text for pauses: {e}")
        return []

def adjust_word_timing(words: List[str], base_timing: float = 0.3) -> List[Dict[str, Any]]:
    """
    Adjust word timing based on word characteristics.
    
    Args:
        words: List of words to time
        base_timing: Base timing per word in seconds
        
    Returns:
        List of dictionaries containing adjusted timing data
    """
    try:
        logger.info(f"Adjusting timing for {len(words)} words")
        
        timing_data = []
        for i, word in enumerate(words):
            # Base timing
            duration = base_timing
            
            # Adjust for word length
            if len(word) > 8:
                duration *= 1.2  # Longer words take more time
            elif len(word) < 3:
                duration *= 0.8  # Shorter words are faster
            
            # Adjust for punctuation
            if word.endswith(('.', '!', '?')):
                duration *= 1.5  # Pause after sentence endings
            elif word.endswith((',', ';', ':')):
                duration *= 1.2  # Slight pause after commas
            
            # Adjust for special characters
            if any(char in word for char in ['-', '—', '–']):
                duration *= 1.1  # Slight pause for hyphens
            
            timing_data.append({
                'word': word,
                'duration': duration,
                'start_time': sum(item['duration'] for item in timing_data),
                'word_index': i
            })
        
        logger.info(f"Adjusted timing for {len(words)} words")
        return timing_data
        
    except Exception as e:
        logger.error(f"Error adjusting word timing: {e}")
        return []

def calculate_sentence_timing(sentence: str, words_per_minute: int = 200) -> float:
    """
    Calculate timing for a complete sentence.
    
    Args:
        sentence: Input sentence
        words_per_minute: Reading speed in words per minute
        
    Returns:
        Duration in seconds
    """
    try:
        words = sentence.split()
        word_count = len(words)
        duration = (word_count / words_per_minute) * 60
        return duration
        
    except Exception as e:
        logger.error(f"Error calculating sentence timing: {e}")
        return 0.0

def get_word_boundaries(text: str) -> List[Tuple[int, int]]:
    """
    Get word boundaries (start and end positions) in text.
    
    Args:
        text: Input text
        
    Returns:
        List of tuples containing (start, end) positions for each word
    """
    try:
        boundaries = []
        words = re.findall(r'\S+', text)
        
        current_pos = 0
        for word in words:
            start = text.find(word, current_pos)
            end = start + len(word)
            boundaries.append((start, end))
            current_pos = end
        
        return boundaries
        
    except Exception as e:
        logger.error(f"Error getting word boundaries: {e}")
        return []

def is_special_text(word: str) -> bool:
    """
    Determine if a word should be treated as special (highlighted, etc.).
    
    Args:
        word: Word to check
        
    Returns:
        True if word should be treated as special
    """
    try:
        # Check for special patterns
        special_patterns = [
            r'^[A-Z]{2,}$',  # All caps words
            r'^\d+$',        # Numbers
            r'[!]{2,}',      # Multiple exclamation marks
            r'[?]{2,}',      # Multiple question marks
        ]
        
        for pattern in special_patterns:
            if re.search(pattern, word):
                return True
        
        # Check for special keywords (case-insensitive)
        special_keywords = [
            'murder', 'death', 'killer', 'victim', 'crime', 'mystery',
            'haunted', 'ghost', 'spirit', 'demon', 'evil', 'dark'
        ]
        
        return word.lower() in special_keywords
        
    except Exception as e:
        logger.error(f"Error checking special text: {e}")
        return False
