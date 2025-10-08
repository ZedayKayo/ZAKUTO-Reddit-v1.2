"""
Configuration loading utilities.
"""

import os
import yaml
import json
from pathlib import Path
from typing import Dict, Any, Optional
from .logger_config import setup_logger

logger = setup_logger(__name__)

def load_config(config_file: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from a YAML or JSON file.
    
    Args:
        config_file: Path to configuration file
        
    Returns:
        Dictionary containing configuration data
    """
    try:
        config_path = Path(__file__).resolve().parent.parent.parent / "config" / config_file
        
        if not config_path.exists():
            logger.warning(f"Config file not found: {config_path}")
            return {}
        
        with open(config_path, 'r', encoding='utf-8') as f:
            if config_path.suffix.lower() == '.yaml' or config_path.suffix.lower() == '.yml':
                config = yaml.safe_load(f)
            elif config_path.suffix.lower() == '.json':
                config = json.load(f)
            else:
                logger.error(f"Unsupported config file format: {config_path.suffix}")
                return {}
        
        logger.info(f"Loaded configuration from: {config_path}")
        return config or {}
        
    except Exception as e:
        logger.error(f"Error loading config file {config_file}: {e}")
        return {}

def get_config_value(key: str, default: Any = None, config_file: str = "config.yaml") -> Any:
    """
    Get a specific configuration value.
    
    Args:
        key: Configuration key (supports dot notation for nested keys)
        default: Default value if key not found
        config_file: Path to configuration file
        
    Returns:
        Configuration value or default
    """
    try:
        config = load_config(config_file)
        
        # Support dot notation for nested keys
        keys = key.split('.')
        value = config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
        
    except Exception as e:
        logger.error(f"Error getting config value for key '{key}': {e}")
        return default

def save_config(config: Dict[str, Any], config_file: str = "config.yaml") -> bool:
    """
    Save configuration to a file.
    
    Args:
        config: Configuration dictionary to save
        config_file: Path to configuration file
        
    Returns:
        True if successful, False otherwise
    """
    try:
        config_path = Path(__file__).resolve().parent.parent.parent / "config" / config_file
        
        # Ensure config directory exists
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, 'w', encoding='utf-8') as f:
            if config_path.suffix.lower() == '.yaml' or config_path.suffix.lower() == '.yml':
                yaml.dump(config, f, default_flow_style=False, indent=2)
            elif config_path.suffix.lower() == '.json':
                json.dump(config, f, indent=2)
            else:
                logger.error(f"Unsupported config file format: {config_path.suffix}")
                return False
        
        logger.info(f"Saved configuration to: {config_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error saving config file {config_file}: {e}")
        return False
