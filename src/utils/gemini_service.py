#!/usr/bin/env python3
import os
import json
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
import time
import google.generativeai as genai
import google.api_core.exceptions
from dotenv import load_dotenv

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger('gemini_service')

class GeminiService:
    def __init__(self):
        """Initialize the Gemini service with API keys from environment."""
        # Load environment variables
        root_dir = Path(__file__).resolve().parent.parent.parent
        env_path = root_dir / '.env'
        load_dotenv(str(env_path))
        
        # Get API keys
        self.api_keys = self._get_api_keys()
        if not self.api_keys:
            raise ValueError("No Gemini API keys found in environment variables")
        logger.info(f"Initialized with {len(self.api_keys)} API key(s)")
        
        # Set model names for different tasks
        self.default_model = 'gemini-2.5-flash'
        self.content_model = 'gemini-2.5-flash'
        self.image_model = 'gemini-2.5-flash'
        self.metadata_model = 'gemini-2.5-flash'

    def _get_api_keys(self) -> List[str]:
        """Get all available Gemini API keys from environment variables."""
        keys = []
        i = 1
        while True:
            key = os.environ.get(f'GEMINI_API_KEY_{i}')
            if not key:
                break
            if key.strip():
                keys.append(key.strip())
            i += 1
        return keys

    def _try_generate_content(self, prompt: str, model_name: str = None) -> Optional[str]:
        """Try to generate content using available API keys."""
        # Default to content model if none specified
        model_name = model_name or self.content_model
        
        for key_index, api_key in enumerate(self.api_keys, 1):
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(model_name)
                
                # Configure generation parameters
                generation_config = {
                    "temperature": 0.3,  # Lower temperature for more consistent output
                    "top_p": 0.8,
                    "top_k": 40,
                }
                
                # Configure safety settings
                safety_settings = [
                    {
                        "category": "HARM_CATEGORY_HARASSMENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_HATE_SPEECH",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    }
                ]
                
                response = model.generate_content(
                    prompt,
                    generation_config=generation_config,
                    safety_settings=safety_settings
                )
                
                if response and response.text:
                    text = response.text.strip()
                    # Log first 100 chars of response for debugging
                    logger.info(f"Response preview: {text[:100]}...")
                    
                    # Try to clean the response if it's not valid JSON
                    if not text.startswith('{'):
                        # Look for the first { and last }
                        start = text.find('{')
                        end = text.rfind('}')
                        if start != -1 and end != -1:
                            text = text[start:end+1]
                            logger.info("Cleaned JSON response")
                    
                    logger.info(f"Successfully generated content using API key {key_index}")
                    return text
                
            except google.api_core.exceptions.ResourceExhausted:
                logger.warning(f"API key {key_index} rate limited, trying next key...")
            except Exception as e:
                logger.error(f"Error with API key {key_index}: {str(e)}")
        
        return None

    def generate_image_prompts(self, sentences: List[str], theme_prompt: str) -> Dict[str, List[Dict[str, str]]]:
        """Generate image prompts for multiple sentences in a single request."""
        sentences_json = json.dumps(sentences)
        example_output = {
            "image_prompts": [
                {
                    "sentence": "A detective stares out the window.",
                    "prompt": "Close-up profile shot of the detective's weathered face, partially reflected in a rain-streaked window, dim city lights blurred in the background., A dark, moody photograph, noir aesthetic"
                }
            ]
        }
        
        prompt = (
            f"You are a professional cinematographer tasked with creating tasteful, artistic scene descriptions.\n"
            f"Theme prompt to follow: {theme_prompt}\n\n"
            "TECHNICAL REQUIREMENTS:\n"
            "1. Return valid JSON in this exact format:\n"
            f"{json.dumps(example_output, indent=2)}\n\n"
            "2. Each scene description must specify:\n"
            "   - Professional camera techniques (framing, focus, movement)\n"
            "   - Artistic composition elements (layout, perspective)\n"
            "   - Lighting design and mood\n\n"
            "Input scenes to visualize:\n"
            f"{sentences_json}\n\n"
            "FORMATTING RULES:\n"
            "- Generate professional descriptions for all scenes in sequence\n"
            "- Response must be pure JSON data\n"
            "- Use exact format: {\"image_prompts\": [{\"sentence\": \"...\", \"prompt\": \"...\"}]}\n"
            "- Each input sentence needs one corresponding visual description\n"
            "- Keep descriptions artistic and documentary-style\n\n"
            "Provide the JSON output only, with no additional text."
        )
        
        response = self._try_generate_content(prompt, self.image_model)
        if not response:
            raise Exception("Failed to generate image prompts")
        
        try:
            # Clean the response first
            cleaned_response = self._clean_json_response(response)
            logger.info("Cleaned JSON response")
            
            # Parse the response as JSON
            result = json.loads(cleaned_response)
            
            # Validate and extract the prompts array
            if not isinstance(result, dict) or "image_prompts" not in result:
                raise ValueError("Missing image_prompts array in response")
                
            prompts = result["image_prompts"]
            if not isinstance(prompts, list) or not prompts:
                raise ValueError("Empty or invalid prompts array")
            
            # If we got at least one valid prompt, consider it successful
            logger.info(f"Generated {len(prompts)} prompts for {len(sentences)} sentences")
            
            # Add theme prompt to each description
            for p in prompts:
                if isinstance(p, dict) and "prompt" in p:
                    p["prompt"] = f"{p['prompt']}, {theme_prompt}"
            
            return {"image_prompts": prompts}
            
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"Failed to parse image prompts response: {str(e)}")
            logger.error(f"Raw response: {response[:500]}...")
            
            # Try to retry with a different approach or return fallback
            try:
                # Attempt to extract individual prompts from malformed JSON
                fallback_prompts = self._extract_prompts_from_text(response, sentences)
                if fallback_prompts:
                    logger.info(f"Used fallback extraction, got {len(fallback_prompts)} prompts")
                    return {"image_prompts": fallback_prompts}
            except Exception:
                pass
                
            raise Exception(f"Invalid response format from Gemini: {str(e)}")
            
    def generate_image_prompt(self, sentence: str, theme_prompt: str) -> Dict[str, str]:
        """Generate an image prompt for a single sentence."""
        prompts = self.generate_image_prompts([sentence], theme_prompt)
        return prompts[0]

    def generate_content(self, prompt_template: str, niche_context: str) -> str:
        """Generate story content."""
        full_prompt = f"{prompt_template}\n\nContext:\n{niche_context}"
        
        response = self._try_generate_content(full_prompt, self.content_model)
        if not response:
            raise Exception("Failed to generate content")
            
        return response

    def generate_youtube_metadata(self, content: str, metadata_prompt: str) -> Dict[str, str]:
        """Generate YouTube metadata (title, description, tags)."""
        prompt = (
            f"Content to create metadata for:\n{content}\n\n"
            f"Instructions:\n{metadata_prompt}"
        )
        
        response = self._try_generate_content(prompt, self.metadata_model)  # Use flash model for metadata
        if not response:
            raise Exception("Failed to generate YouTube metadata")
        
        try:
            # Assuming response is in JSON format
            metadata = json.loads(response)
            return metadata
        except json.JSONDecodeError:
            logger.error("Failed to parse metadata response as JSON")
            raise Exception("Invalid metadata format received")

    def generate_structured_content(self, prompt: str, system_prompt: str = None, model_name: str = None) -> Dict[str, Any]:
        """
        Generate structured content using Gemini API with JSON response format.
        
        Args:
            prompt (str): The main prompt for content generation
            system_prompt (str): Optional system instruction
            model_name (str): Optional model name override
            
        Returns:
            Dict[str, Any]: Parsed JSON response from Gemini
        """
        # Combine system prompt with main prompt if provided
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"SYSTEM: {system_prompt}\n\nUSER: {prompt}"
        
        # Add JSON format instruction
        full_prompt += "\n\nIMPORTANT: Return ONLY valid JSON. No other text or formatting."
        
        logger.info(f"Generating structured content with model: {model_name or self.default_model}")
        
        # Use the existing _try_generate_content pattern
        for key_index, api_key in enumerate(self.api_keys, 1):
            try:
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel(model_name or self.default_model)
                
                # Configure generation parameters for JSON output
                generation_config = {
                    "temperature": 0.3,  # Lower temperature for consistent JSON
                    "top_p": 0.8,
                    "top_k": 40,
                }
                
                # Configure safety settings
                safety_settings = [
                    {
                        "category": "HARM_CATEGORY_HARASSMENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_HATE_SPEECH",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    }
                ]
                
                response = model.generate_content(
                    full_prompt,
                    generation_config=generation_config,
                    safety_settings=safety_settings
                )
                
                if not response or not response.text:
                    logger.warning(f"Empty response from API key {key_index}, trying next key...")
                    continue
                
                # Clean response text
                response_text = response.text.strip()
                
                # Remove potential markdown code blocks
                if response_text.startswith('```json'):
                    response_text = response_text[7:]  # Remove ```json
                if response_text.startswith('```'):
                    response_text = response_text[3:]   # Remove ```
                if response_text.endswith('```'):
                    response_text = response_text[:-3]  # Remove trailing ```
                
                response_text = response_text.strip()
                
                # Parse JSON
                try:
                    result = json.loads(response_text)
                    logger.info("Successfully generated and parsed structured content")
                    return result
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON response: {e}")
                    logger.error(f"Raw response: {response_text[:500]}...")
                    # Try next API key if JSON parsing fails
                    continue
                
            except google.api_core.exceptions.ResourceExhausted:
                logger.warning(f"API key {key_index} exhausted, trying next key...")
                continue
            except Exception as e:
                logger.warning(f"API key {key_index} failed: {str(e)}, trying next key...")
                continue
        
        # If all keys failed, raise exception
        raise Exception("All API keys failed to generate structured content")

    def with_retry(self, func: callable, max_retries: int = 3, delay: float = 1.0) -> Any:
        """Retry a function with exponential backoff."""
        for attempt in range(max_retries):
            try:
                return func()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                wait_time = delay * (2 ** attempt)
                logger.warning(f"Attempt {attempt + 1} failed: {str(e)}. Retrying in {wait_time}s...")
                time.sleep(wait_time)

    def _clean_json_response(self, response: str) -> str:
        """Clean JSON response by removing markdown code blocks and extra text."""
        # Remove markdown code blocks
        if "```json" in response:
            start = response.find("```json") + 7
            end = response.find("```", start)
            if end != -1:
                response = response[start:end].strip()
        elif "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            if end != -1:
                response = response[start:end].strip()
        
        # Remove any leading/trailing whitespace
        response = response.strip()
        
        return response
    
    def _extract_prompts_from_text(self, response: str, sentences: List[str]) -> List[Dict[str, str]]:
        """Fallback method to extract prompts from malformed JSON response."""
        prompts = []
        
        try:
            # Try to find individual prompt patterns in the text
            import re
            
            # Look for patterns like "sentence": "...", "prompt": "..."
            pattern = r'"sentence":\s*"([^"]+)",\s*"prompt":\s*"([^"]+)"'
            matches = re.findall(pattern, response, re.DOTALL)
            
            for sentence, prompt in matches:
                prompts.append({
                    "sentence": sentence.strip(),
                    "prompt": prompt.strip()
                })
            
            # If we didn't get enough prompts, create generic ones
            while len(prompts) < len(sentences):
                remaining_idx = len(prompts)
                if remaining_idx < len(sentences):
                    sentence = sentences[remaining_idx]
                    generic_prompt = f"A cinematic scene depicting: {sentence[:100]}..."
                    prompts.append({
                        "sentence": sentence,
                        "prompt": generic_prompt
                    })
                else:
                    break
                    
            return prompts[:len(sentences)]  # Don't return more than requested
            
        except Exception:
            # Ultimate fallback - create basic prompts for all sentences
            return [
                {
                    "sentence": sentence,
                    "prompt": f"A cinematic scene showing: {sentence[:100]}..."
                }
                for sentence in sentences
            ]

# Global instance
gemini = GeminiService()
