"""
Validation module for EnvForge - Environment variable validation and checking
"""

import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum


class ValidationLevel(Enum):
    """Validation severity levels"""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationIssue:
    """Represents a validation issue"""
    level: ValidationLevel
    key: str
    message: str
    suggestion: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "level": self.level.value,
            "key": self.key,
            "message": self.message,
            "suggestion": self.suggestion,
        }


class EnvValidator:
    """
    Validates environment variables for:
    - Format and naming conventions
    - Security issues
    - Common mistakes
    - Best practices
    """
    
    # Common required keys by environment type
    REQUIRED_KEYS = {
        "production": [
            "DATABASE_URL",
            "SECRET_KEY",
            "ALLOWED_HOSTS",
        ],
        "staging": [
            "DATABASE_URL",
            "SECRET_KEY",
        ],
        "development": [],
        "testing": [],
    }
    
    # Patterns for validation
    KEY_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")
    
    # Common placeholder values
    PLACEHOLDER_PATTERNS = [
        r"^your_",
        r"^example",
        r"^xxx+$",
        r"^change_me",
        r"^todo",
        r"^replace_",
        r"^<.*>$",
        r"^\[.*\]$",
    ]
    
    # URL patterns for validation
    URL_PATTERNS = {
        "DATABASE_URL": re.compile(r"^(postgresql|mysql|mongodb|redis)://.+"),
        "REDIS_URL": re.compile(r"^redis://.+"),
        "MONGODB_URI": re.compile(r"^mongodb(\+srv)?://.+"),
        "API_URL": re.compile(r"^https?://.+"),
    }
    
    # Email patterns
    EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    
    def validate_key(self, key: str) -> List[ValidationIssue]:
        """
        Validate a variable key name.
        
        Args:
            key: Variable key to validate
            
        Returns:
            List of validation issues
        """
        issues = []
        
        # Check empty
        if not key:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                key=key,
                message="Key is empty",
                suggestion="Provide a valid key name",
            ))
            return issues
        
        # Check format
        if not self.KEY_PATTERN.match(key):
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                key=key,
                message=f"Key '{key}' doesn't follow naming convention (UPPER_SNAKE_CASE)",
                suggestion="Use uppercase letters, numbers, and underscores only",
            ))
        
        # Check for common mistakes
        if " " in key:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                key=key,
                message="Key contains spaces",
                suggestion="Replace spaces with underscores",
            ))
        
        if key.startswith("_") or key.endswith("_"):
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                key=key,
                message="Key starts or ends with underscore",
                suggestion="Remove leading/trailing underscores",
            ))
        
        if "__" in key:
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                key=key,
                message="Key contains double underscores",
                suggestion="Consider using single underscores",
            ))
        
        return issues
    
    def validate_value(
        self, 
        key: str, 
        value: str,
        is_secret: bool = False
    ) -> List[ValidationIssue]:
        """
        Validate a variable value.
        
        Args:
            key: Variable key
            value: Variable value
            is_secret: Whether this is a secret value
            
        Returns:
            List of validation issues
        """
        issues = []
        
        # Check empty
        if not value:
            issues.append(ValidationIssue(
                level=ValidationLevel.ERROR,
                key=key,
                message="Value is empty",
                suggestion="Provide a value or remove the variable",
            ))
            return issues
        
        # Check for placeholders
        for pattern in self.PLACEHOLDER_PATTERNS:
            if re.match(pattern, value, re.IGNORECASE):
                issues.append(ValidationIssue(
                    level=ValidationLevel.WARNING,
                    key=key,
                    message="Value appears to be a placeholder",
                    suggestion="Replace with actual value",
                ))
                break
        
        # Check for URLs
        if key in self.URL_PATTERNS:
            if not self.URL_PATTERNS[key].match(value):
                issues.append(ValidationIssue(
                    level=ValidationLevel.WARNING,
                    key=key,
                    message=f"Value doesn't match expected format for {key}",
                    suggestion="Check the URL format",
                ))
        
        # Check for email fields
        if "EMAIL" in key or "MAIL" in key:
            if not self.EMAIL_PATTERN.match(value):
                issues.append(ValidationIssue(
                    level=ValidationLevel.WARNING,
                    key=key,
                    message="Value doesn't appear to be a valid email",
                    suggestion="Verify the email format",
                ))
        
        # Check for boolean values
        if value.lower() in ("true", "false", "yes", "no", "1", "0"):
            if not key.startswith("ENABLE_") and not key.startswith("USE_"):
                issues.append(ValidationIssue(
                    level=ValidationLevel.INFO,
                    key=key,
                    message="Boolean value detected",
                    suggestion="Consider using ENABLE_ or USE_ prefix for clarity",
                ))
        
        # Check for secrets in non-secret variables
        if not is_secret:
            secret_indicators = ["password", "secret", "token", "key"]
            if any(ind in value.lower() for ind in secret_indicators):
                issues.append(ValidationIssue(
                    level=ValidationLevel.WARNING,
                    key=key,
                    message="Value may contain sensitive data but is not marked as secret",
                    suggestion="Mark this variable as a secret",
                ))
        
        # Check for debug mode in production-like keys
        if "DEBUG" in key and value.lower() == "true":
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                key=key,
                message="Debug mode is enabled",
                suggestion="Disable debug mode in production",
            ))
        
        return issues
    
    def validate_profile(
        self, 
        variables: Dict[str, Any],
        env_type: str = "development"
    ) -> Dict[str, Any]:
        """
        Validate all variables in a profile.
        
        Args:
            variables: Dict of key -> EnvVariable
            env_type: Environment type for context
            
        Returns:
            Validation result with all issues
        """
        all_issues: List[ValidationIssue] = []
        keys = set(variables.keys())
        
        # Validate each variable
        for key, var in variables.items():
            all_issues.extend(self.validate_key(key))
            all_issues.extend(self.validate_value(key, var.value, var.is_secret))
        
        # Check for required keys
        required = self.REQUIRED_KEYS.get(env_type, [])
        missing = [k for k in required if k not in keys]
        
        for key in missing:
            all_issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                key=key,
                message=f"Required key '{key}' is missing",
                suggestion=f"Add {key} to your configuration",
            ))
        
        # Check for duplicate-like keys (case insensitive)
        key_lower_map: Dict[str, List[str]] = {}
        for key in keys:
            lower = key.lower()
            if lower not in key_lower_map:
                key_lower_map[lower] = []
            key_lower_map[lower].append(key)
        
        for lower, originals in key_lower_map.items():
            if len(originals) > 1:
                all_issues.append(ValidationIssue(
                    level=ValidationLevel.WARNING,
                    key=lower,
                    message=f"Potential duplicate keys: {', '.join(originals)}",
                    suggestion="Review and consolidate similar keys",
                ))
        
        # Categorize issues
        errors = [i for i in all_issues if i.level == ValidationLevel.ERROR]
        warnings = [i for i in all_issues if i.level == ValidationLevel.WARNING]
        info = [i for i in all_issues if i.level == ValidationLevel.INFO]
        
        return {
            "valid": len(errors) == 0,
            "errors": [e.to_dict() for e in errors],
            "warnings": [w.to_dict() for w in warnings],
            "info": [i.to_dict() for i in info],
            "summary": {
                "total_variables": len(variables),
                "errors": len(errors),
                "warnings": len(warnings),
                "info": len(info),
            },
        }
    
    def check_security(self, variables: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform security-focused validation.
        
        Args:
            variables: Dict of key -> EnvVariable
            
        Returns:
            Security check results
        """
        issues = []
        
        for key, var in variables.items():
            # Check for hardcoded secrets in non-secret variables
            if not var.is_secret:
                # Check for common secret patterns in value
                if self._looks_like_secret(var.value):
                    issues.append({
                        "key": key,
                        "issue": "Potential secret not marked as sensitive",
                        "severity": "high",
                    })
            
            # Check for weak secrets
            if var.is_secret:
                if len(var.value) < 16:
                    issues.append({
                        "key": key,
                        "issue": "Secret value is too short (< 16 chars)",
                        "severity": "medium",
                    })
                
                if var.value.isnumeric():
                    issues.append({
                        "key": key,
                        "issue": "Secret value is numeric only",
                        "severity": "medium",
                    })
        
        return {
            "secure": len([i for i in issues if i["severity"] == "high"]) == 0,
            "issues": issues,
            "recommendations": self._get_security_recommendations(variables),
        }
    
    def _looks_like_secret(self, value: str) -> bool:
        """Check if a value looks like a secret."""
        # Long alphanumeric strings
        if len(value) >= 32 and value.isalnum():
            return True
        
        # JWT-like tokens
        if value.count(".") == 2 and len(value) > 50:
            return True
        
        # Base64 encoded data
        if len(value) >= 20 and re.match(r"^[A-Za-z0-9+/]+=*$", value):
            return True
        
        return False
    
    def _get_security_recommendations(self, variables: Dict[str, Any]) -> List[str]:
        """Generate security recommendations."""
        recommendations = []
        
        secrets = [k for k, v in variables.items() if v.is_secret]
        if not secrets:
            recommendations.append("Consider marking sensitive variables as secrets")
        
        # Check for encryption
        recommendations.append("Enable encryption for secret values")
        recommendations.append("Use strong, unique values for all secrets")
        recommendations.append("Rotate secrets periodically")
        
        return recommendations
