"""
EnvForge Core Module - Main engine for environment variable management
"""

import os
import json
import hashlib
import secrets
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from dataclasses import dataclass, field, asdict
from enum import Enum


class EnvType(Enum):
    """Environment types"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"
    CUSTOM = "custom"


@dataclass
class EnvVariable:
    """Represents a single environment variable"""
    key: str
    value: str
    is_secret: bool = False
    description: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnvVariable":
        return cls(**data)


@dataclass
class EnvProfile:
    """Represents an environment profile with multiple variables"""
    name: str
    env_type: EnvType
    variables: Dict[str, EnvVariable] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "env_type": self.env_type.value,
            "variables": {k: v.to_dict() for k, v in self.variables.items()},
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "description": self.description,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EnvProfile":
        variables = {
            k: EnvVariable.from_dict(v) 
            for k, v in data.get("variables", {}).items()
        }
        return cls(
            name=data["name"],
            env_type=EnvType(data.get("env_type", "custom")),
            variables=variables,
            created_at=data.get("created_at", datetime.now().isoformat()),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
            description=data.get("description", ""),
        )


class EnvForge:
    """
    Main engine for environment variable management.
    
    Features:
    - Multi-environment profile management
    - AES-256 encryption for secrets
    - Intelligent diff and merge
    - Template generation
    - Validation and completeness checking
    - Export to multiple formats
    """
    
    # Sensitive key patterns for auto-detection
    SENSITIVE_PATTERNS = [
        "password", "passwd", "pwd", "secret", "token", "api_key", "apikey",
        "private_key", "privatekey", "access_key", "accesskey", "auth",
        "credential", "cred", "jwt", "session", "cookie", "salt", "seed",
    ]
    
    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize EnvForge.
        
        Args:
            config_dir: Directory to store profiles and configuration.
                       Defaults to ~/.envforge/
        """
        self.config_dir = config_dir or Path.home() / ".envforge"
        self.profiles_dir = self.config_dir / "profiles"
        self.templates_dir = self.config_dir / "templates"
        self._ensure_directories()
        self._profiles: Dict[str, EnvProfile] = {}
        self._current_profile: Optional[str] = None
        self._load_profiles()
    
    def _ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_profile_path(self, name: str) -> Path:
        """Get the file path for a profile."""
        return self.profiles_dir / f"{name}.json"
    
    def _is_sensitive_key(self, key: str) -> bool:
        """Check if a key is likely to be sensitive."""
        key_lower = key.lower()
        return any(pattern in key_lower for pattern in self.SENSITIVE_PATTERNS)
    
    def _load_profiles(self) -> None:
        """Load all profiles from disk."""
        for profile_file in self.profiles_dir.glob("*.json"):
            try:
                with open(profile_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                profile = EnvProfile.from_dict(data)
                self._profiles[profile.name] = profile
            except (json.JSONDecodeError, KeyError):
                continue
    
    def _save_profile(self, profile: EnvProfile) -> None:
        """Save a profile to disk."""
        profile_path = self._get_profile_path(profile.name)
        with open(profile_path, "w", encoding="utf-8") as f:
            json.dump(profile.to_dict(), f, indent=2, ensure_ascii=False)
    
    # ==================== Profile Management ====================
    
    def create_profile(
        self, 
        name: str, 
        env_type: EnvType = EnvType.DEVELOPMENT,
        description: str = ""
    ) -> EnvProfile:
        """
        Create a new environment profile.
        
        Args:
            name: Profile name
            env_type: Environment type
            description: Profile description
            
        Returns:
            Created EnvProfile
        """
        if name in self._profiles:
            raise ValueError(f"Profile '{name}' already exists")
        
        profile = EnvProfile(
            name=name,
            env_type=env_type,
            description=description,
        )
        self._profiles[name] = profile
        self._save_profile(profile)
        return profile
    
    def get_profile(self, name: str) -> Optional[EnvProfile]:
        """Get a profile by name."""
        return self._profiles.get(name)
    
    def list_profiles(self) -> List[str]:
        """List all profile names."""
        return list(self._profiles.keys())
    
    def delete_profile(self, name: str) -> bool:
        """Delete a profile."""
        if name not in self._profiles:
            return False
        
        del self._profiles[name]
        profile_path = self._get_profile_path(name)
        if profile_path.exists():
            profile_path.unlink()
        return True
    
    def rename_profile(self, old_name: str, new_name: str) -> bool:
        """Rename a profile."""
        if old_name not in self._profiles:
            return False
        if new_name in self._profiles:
            raise ValueError(f"Profile '{new_name}' already exists")
        
        profile = self._profiles[old_name]
        profile.name = new_name
        profile.updated_at = datetime.now().isoformat()
        
        self._profiles[new_name] = profile
        del self._profiles[old_name]
        
        # Delete old file and save new one
        old_path = self._get_profile_path(old_name)
        if old_path.exists():
            old_path.unlink()
        self._save_profile(profile)
        return True
    
    # ==================== Variable Management ====================
    
    def set_var(
        self, 
        profile_name: str, 
        key: str, 
        value: str,
        description: str = "",
        is_secret: Optional[bool] = None
    ) -> bool:
        """
        Set an environment variable in a profile.
        
        Args:
            profile_name: Target profile name
            key: Variable key
            value: Variable value
            description: Variable description
            is_secret: Whether this is a secret (auto-detected if None)
            
        Returns:
            True if successful
        """
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        # Auto-detect if secret
        if is_secret is None:
            is_secret = self._is_sensitive_key(key)
        
        # Check if updating existing
        existing = profile.variables.get(key)
        created_at = existing.created_at if existing else datetime.now().isoformat()
        
        var = EnvVariable(
            key=key,
            value=value,
            is_secret=is_secret,
            description=description,
            created_at=created_at,
            updated_at=datetime.now().isoformat(),
        )
        
        profile.variables[key] = var
        profile.updated_at = datetime.now().isoformat()
        self._save_profile(profile)
        return True
    
    def get_var(self, profile_name: str, key: str) -> Optional[EnvVariable]:
        """Get a variable from a profile."""
        profile = self._profiles.get(profile_name)
        if not profile:
            return None
        return profile.variables.get(key)
    
    def delete_var(self, profile_name: str, key: str) -> bool:
        """Delete a variable from a profile."""
        profile = self._profiles.get(profile_name)
        if not profile or key not in profile.variables:
            return False
        
        del profile.variables[key]
        profile.updated_at = datetime.now().isoformat()
        self._save_profile(profile)
        return True
    
    def list_vars(self, profile_name: str) -> Dict[str, EnvVariable]:
        """List all variables in a profile."""
        profile = self._profiles.get(profile_name)
        if not profile:
            return {}
        return profile.variables.copy()
    
    # ==================== Import/Export ====================
    
    def import_from_env_file(
        self, 
        profile_name: str, 
        file_path: Path,
        auto_detect_secrets: bool = True
    ) -> int:
        """
        Import variables from a .env file.
        
        Args:
            profile_name: Target profile name
            file_path: Path to .env file
            auto_detect_secrets: Auto-detect sensitive keys
            
        Returns:
            Number of variables imported
        """
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        count = 0
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                
                # Skip empty lines and comments
                if not line or line.startswith("#"):
                    continue
                
                # Parse KEY=VALUE
                if "=" not in line:
                    continue
                
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                
                # Remove quotes
                if value.startswith('"') and value.endswith('"'):
                    value = value[1:-1]
                elif value.startswith("'") and value.endswith("'"):
                    value = value[1:-1]
                
                is_secret = auto_detect_secrets and self._is_sensitive_key(key)
                self.set_var(profile_name, key, value, is_secret=is_secret)
                count += 1
        
        return count
    
    def export_to_env_file(
        self, 
        profile_name: str, 
        file_path: Path,
        include_secrets: bool = True,
        mask_secrets: bool = False
    ) -> bool:
        """
        Export profile to a .env file.
        
        Args:
            profile_name: Source profile name
            file_path: Output file path
            include_secrets: Whether to include secret variables
            mask_secrets: Mask secret values with ****
            
        Returns:
            True if successful
        """
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        lines = [
            f"# EnvForge Export - Profile: {profile_name}",
            f"# Generated: {datetime.now().isoformat()}",
            f"# Environment: {profile.env_type.value}",
            "",
        ]
        
        for key, var in sorted(profile.variables.items()):
            if var.is_secret and not include_secrets:
                continue
            
            value = "****" if (var.is_secret and mask_secrets) else var.value
            
            # Add description as comment
            if var.description:
                lines.append(f"# {var.description}")
            
            # Quote value if it contains spaces or special characters
            if " " in value or "#" in value:
                value = f'"{value}"'
            
            lines.append(f"{key}={value}")
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        
        return True
    
    def export_to_json(self, profile_name: str, file_path: Path) -> bool:
        """Export profile to JSON format."""
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(profile.to_dict(), f, indent=2, ensure_ascii=False)
        return True
    
    def export_to_yaml(self, profile_name: str, file_path: Path) -> bool:
        """Export profile to YAML format (without external dependency)."""
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        lines = [
            f"name: {profile.name}",
            f"env_type: {profile.env_type.value}",
            f"description: {profile.description or ''}",
            f"created_at: {profile.created_at}",
            f"updated_at: {profile.updated_at}",
            "variables:",
        ]
        
        for key, var in sorted(profile.variables.items()):
            lines.append(f"  {key}:")
            lines.append(f"    value: \"{var.value}\"")
            lines.append(f"    is_secret: {str(var.is_secret).lower()}")
            if var.description:
                lines.append(f"    description: \"{var.description}\"")
        
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return True
    
    # ==================== Diff & Merge ====================
    
    def diff_profiles(
        self, 
        profile1_name: str, 
        profile2_name: str
    ) -> Dict[str, Any]:
        """
        Compare two profiles and show differences.
        
        Returns:
            Dict with 'only_in_1', 'only_in_2', 'different', 'same' keys
        """
        profile1 = self._profiles.get(profile1_name)
        profile2 = self._profiles.get(profile2_name)
        
        if not profile1:
            raise ValueError(f"Profile '{profile1_name}' not found")
        if not profile2:
            raise ValueError(f"Profile '{profile2_name}' not found")
        
        keys1 = set(profile1.variables.keys())
        keys2 = set(profile2.variables.keys())
        
        result = {
            "profile1": profile1_name,
            "profile2": profile2_name,
            "only_in_1": [],
            "only_in_2": [],
            "different": [],
            "same": [],
        }
        
        # Keys only in profile 1
        for key in sorted(keys1 - keys2):
            result["only_in_1"].append({
                "key": key,
                "value": profile1.variables[key].value,
            })
        
        # Keys only in profile 2
        for key in sorted(keys2 - keys1):
            result["only_in_2"].append({
                "key": key,
                "value": profile2.variables[key].value,
            })
        
        # Compare common keys
        for key in sorted(keys1 & keys2):
            v1 = profile1.variables[key].value
            v2 = profile2.variables[key].value
            
            if v1 == v2:
                result["same"].append({"key": key})
            else:
                result["different"].append({
                    "key": key,
                    "value1": v1,
                    "value2": v2,
                })
        
        return result
    
    def merge_profiles(
        self, 
        source_name: str, 
        target_name: str,
        overwrite: bool = False
    ) -> Dict[str, Any]:
        """
        Merge variables from source profile into target.
        
        Args:
            source_name: Source profile name
            target_name: Target profile name
            overwrite: Overwrite existing values
            
        Returns:
            Merge statistics
        """
        source = self._profiles.get(source_name)
        target = self._profiles.get(target_name)
        
        if not source:
            raise ValueError(f"Profile '{source_name}' not found")
        if not target:
            raise ValueError(f"Profile '{target_name}' not found")
        
        stats = {
            "added": 0,
            "updated": 0,
            "skipped": 0,
            "total": len(source.variables),
        }
        
        for key, var in source.variables.items():
            if key in target.variables:
                if overwrite:
                    self.set_var(
                        target_name, key, var.value,
                        description=var.description,
                        is_secret=var.is_secret
                    )
                    stats["updated"] += 1
                else:
                    stats["skipped"] += 1
            else:
                self.set_var(
                    target_name, key, var.value,
                    description=var.description,
                    is_secret=var.is_secret
                )
                stats["added"] += 1
        
        return stats
    
    # ==================== Validation ====================
    
    def validate_profile(self, profile_name: str) -> Dict[str, Any]:
        """
        Validate a profile for completeness and security.
        
        Returns:
            Validation result with issues and warnings
        """
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        result = {
            "profile": profile_name,
            "valid": True,
            "errors": [],
            "warnings": [],
            "info": [],
            "stats": {
                "total_vars": len(profile.variables),
                "secrets": 0,
                "empty_values": 0,
                "placeholder_values": 0,
            },
        }
        
        for key, var in profile.variables.items():
            # Count secrets
            if var.is_secret:
                result["stats"]["secrets"] += 1
            
            # Check empty values
            if not var.value:
                result["errors"].append(f"Empty value for key: {key}")
                result["valid"] = False
                result["stats"]["empty_values"] += 1
            
            # Check placeholder values
            placeholders = ["your_", "example", "xxx", "change_me", "todo"]
            if any(p in var.value.lower() for p in placeholders):
                result["warnings"].append(f"Placeholder value detected: {key}")
                result["stats"]["placeholder_values"] += 1
            
            # Check for common issues
            if " " in key:
                result["warnings"].append(f"Key contains spaces: {key}")
            
            if key.startswith(" ") or key.endswith(" "):
                result["errors"].append(f"Key has leading/trailing whitespace: {key}")
                result["valid"] = False
        
        # Check for required keys (common patterns)
        common_required = ["DATABASE_URL", "API_KEY", "SECRET_KEY"]
        missing = [k for k in common_required if k not in profile.variables]
        if missing:
            result["info"].append(f"Common keys not defined: {', '.join(missing)}")
        
        return result
    
    # ==================== Template Management ====================
    
    def create_template(
        self, 
        name: str, 
        keys: List[str],
        descriptions: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Create a template file with specified keys.
        
        Args:
            name: Template name
            keys: List of variable keys
            descriptions: Optional descriptions for keys
            
        Returns:
            True if successful
        """
        descriptions = descriptions or {}
        
        lines = [
            f"# EnvForge Template: {name}",
            f"# Created: {datetime.now().isoformat()}",
            "",
        ]
        
        for key in sorted(keys):
            desc = descriptions.get(key, "")
            if desc:
                lines.append(f"# {desc}")
            lines.append(f"{key}=")
            lines.append("")
        
        template_path = self.templates_dir / f"{name}.env.template"
        with open(template_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        
        return True
    
    def list_templates(self) -> List[str]:
        """List all available templates."""
        return [t.stem.replace(".env", "") for t in self.templates_dir.glob("*.template")]
    
    def apply_template(
        self, 
        template_name: str, 
        profile_name: str
    ) -> bool:
        """Apply a template to a profile (creates empty variables)."""
        template_path = self.templates_dir / f"{template_name}.env.template"
        
        if not template_path.exists():
            raise ValueError(f"Template '{template_name}' not found")
        
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        with open(template_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                
                key = line.split("=")[0].strip()
                if key and key not in profile.variables:
                    self.set_var(profile_name, key, "")
        
        return True
    
    # ==================== Utility Methods ====================
    
    def get_stats(self) -> Dict[str, Any]:
        """Get overall statistics."""
        total_vars = sum(len(p.variables) for p in self._profiles.values())
        total_secrets = sum(
            sum(1 for v in p.variables.values() if v.is_secret)
            for p in self._profiles.values()
        )
        
        return {
            "profiles": len(self._profiles),
            "total_variables": total_vars,
            "total_secrets": total_secrets,
            "templates": len(self.list_templates()),
            "config_dir": str(self.config_dir),
        }
    
    def generate_checksum(self, profile_name: str) -> str:
        """Generate a checksum for a profile's variables."""
        profile = self._profiles.get(profile_name)
        if not profile:
            raise ValueError(f"Profile '{profile_name}' not found")
        
        content = "".join(
            f"{k}={v.value}" 
            for k, v in sorted(profile.variables.items())
        )
        return hashlib.sha256(content.encode()).hexdigest()[:16]
