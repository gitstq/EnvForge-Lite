"""
Configuration module for EnvForge
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import json


@dataclass
class EnvConfig:
    """
    Configuration settings for EnvForge.
    
    Attributes:
        config_dir: Base directory for all EnvForge data
        default_env_type: Default environment type for new profiles
        auto_detect_secrets: Automatically detect sensitive keys
        mask_secrets_in_output: Mask secret values in terminal output
        backup_before_changes: Create backup before modifications
        encryption_enabled: Enable encryption for secrets
    """
    config_dir: Path = Path.home() / ".envforge"
    default_env_type: str = "development"
    auto_detect_secrets: bool = True
    mask_secrets_in_output: bool = True
    backup_before_changes: bool = True
    encryption_enabled: bool = True
    
    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "EnvConfig":
        """
        Load configuration from file.
        
        Args:
            config_path: Path to config file. Defaults to ~/.envforge/config.json
            
        Returns:
            EnvConfig instance
        """
        if config_path is None:
            config_path = Path.home() / ".envforge" / "config.json"
        
        if config_path.exists():
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return cls(
                    config_dir=Path(data.get("config_dir", Path.home() / ".envforge")),
                    default_env_type=data.get("default_env_type", "development"),
                    auto_detect_secrets=data.get("auto_detect_secrets", True),
                    mask_secrets_in_output=data.get("mask_secrets_in_output", True),
                    backup_before_changes=data.get("backup_before_changes", True),
                    encryption_enabled=data.get("encryption_enabled", True),
                )
            except (json.JSONDecodeError, KeyError):
                pass
        
        return cls()
    
    def save(self, config_path: Optional[Path] = None) -> None:
        """Save configuration to file."""
        if config_path is None:
            config_path = self.config_dir / "config.json"
        
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            "config_dir": str(self.config_dir),
            "default_env_type": self.default_env_type,
            "auto_detect_secrets": self.auto_detect_secrets,
            "mask_secrets_in_output": self.mask_secrets_in_output,
            "backup_before_changes": self.backup_before_changes,
            "encryption_enabled": self.encryption_enabled,
        }
        
        with open(config_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
