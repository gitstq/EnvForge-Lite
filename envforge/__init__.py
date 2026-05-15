"""
🔐 EnvForge - Lightweight Environment Variables Intelligent Management Engine CLI
轻量级环境变量智能管理引擎

A zero-dependency, pure Python solution for managing environment variables
across multiple environments with encryption, validation, and intelligent diff.
"""

__version__ = "1.0.0"
__author__ = "SOLO Agent"
__license__ = "MIT"

from envforge.core import EnvForge
from envforge.config import EnvConfig
from envforge.crypto import CryptoEngine
from envforge.validator import EnvValidator
from envforge.diff import EnvDiffer

__all__ = [
    "EnvForge",
    "EnvConfig", 
    "CryptoEngine",
    "EnvValidator",
    "EnvDiffer",
]
