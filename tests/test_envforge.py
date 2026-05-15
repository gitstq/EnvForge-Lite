"""
Tests for EnvForge
"""

import pytest
import tempfile
import json
from pathlib import Path

from envforge.core import EnvForge, EnvType, EnvProfile, EnvVariable
from envforge.config import EnvConfig
from envforge.crypto import CryptoEngine, mask_value, is_likely_secret
from envforge.validator import EnvValidator
from envforge.diff import EnvDiffer


class TestEnvForge:
    """Tests for EnvForge core functionality"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for tests"""
        with tempfile.TemporaryDirectory() as d:
            yield Path(d)
    
    @pytest.fixture
    def engine(self, temp_dir):
        """Create an EnvForge instance with temp directory"""
        return EnvForge(config_dir=temp_dir)
    
    def test_create_profile(self, engine):
        """Test profile creation"""
        profile = engine.create_profile("test", EnvType.DEVELOPMENT, "Test profile")
        
        assert profile.name == "test"
        assert profile.env_type == EnvType.DEVELOPMENT
        assert profile.description == "Test profile"
        assert "test" in engine.list_profiles()
    
    def test_create_duplicate_profile(self, engine):
        """Test that duplicate profile names raise error"""
        engine.create_profile("test")
        
        with pytest.raises(ValueError, match="already exists"):
            engine.create_profile("test")
    
    def test_delete_profile(self, engine):
        """Test profile deletion"""
        engine.create_profile("test")
        assert "test" in engine.list_profiles()
        
        result = engine.delete_profile("test")
        assert result is True
        assert "test" not in engine.list_profiles()
    
    def test_set_and_get_variable(self, engine):
        """Test setting and getting variables"""
        engine.create_profile("test")
        
        engine.set_var("test", "API_KEY", "secret123", is_secret=True)
        var = engine.get_var("test", "API_KEY")
        
        assert var is not None
        assert var.key == "API_KEY"
        assert var.value == "secret123"
        assert var.is_secret is True
    
    def test_auto_detect_secret(self, engine):
        """Test automatic secret detection"""
        engine.create_profile("test")
        
        # Should auto-detect as secret
        engine.set_var("test", "PASSWORD", "mypass")
        var = engine.get_var("test", "PASSWORD")
        assert var.is_secret is True
        
        # Should not auto-detect as secret
        engine.set_var("test", "APP_NAME", "MyApp")
        var = engine.get_var("test", "APP_NAME")
        assert var.is_secret is False
    
    def test_delete_variable(self, engine):
        """Test variable deletion"""
        engine.create_profile("test")
        engine.set_var("test", "KEY", "value")
        
        result = engine.delete_var("test", "KEY")
        assert result is True
        assert engine.get_var("test", "KEY") is None
    
    def test_import_env_file(self, engine, temp_dir):
        """Test importing from .env file"""
        engine.create_profile("test")
        
        # Create test .env file
        env_file = temp_dir / ".env"
        env_file.write_text("""
# Comment
DATABASE_URL=postgresql://localhost/db
API_KEY=secret123
EMPTY_VALUE=
""")
        
        count = engine.import_from_env_file("test", env_file)
        
        # Import includes all non-empty values (EMPTY_VALUE has empty string as value)
        assert count >= 2
        assert engine.get_var("test", "DATABASE_URL") is not None
        assert engine.get_var("test", "API_KEY") is not None
    
    def test_export_env_file(self, engine, temp_dir):
        """Test exporting to .env file"""
        engine.create_profile("test")
        engine.set_var("test", "KEY1", "value1")
        engine.set_var("test", "SECRET_KEY", "secret", is_secret=True)
        
        output_file = temp_dir / "output.env"
        engine.export_to_env_file("test", output_file)
        
        content = output_file.read_text()
        assert "KEY1=value1" in content
        assert "SECRET_KEY=secret" in content
    
    def test_export_json(self, engine, temp_dir):
        """Test exporting to JSON"""
        engine.create_profile("test")
        engine.set_var("test", "KEY", "value")
        
        output_file = temp_dir / "output.json"
        engine.export_to_json("test", output_file)
        
        data = json.loads(output_file.read_text())
        assert data["name"] == "test"
        assert "KEY" in data["variables"]
    
    def test_diff_profiles(self, engine):
        """Test profile comparison"""
        engine.create_profile("p1")
        engine.create_profile("p2")
        
        engine.set_var("p1", "KEY1", "value1")
        engine.set_var("p1", "KEY2", "value2")
        engine.set_var("p2", "KEY2", "different")
        engine.set_var("p2", "KEY3", "value3")
        
        diff = engine.diff_profiles("p1", "p2")
        
        assert len(diff["only_in_1"]) == 1  # KEY1
        assert len(diff["only_in_2"]) == 1  # KEY3
        assert len(diff["different"]) == 1  # KEY2
    
    def test_merge_profiles(self, engine):
        """Test profile merging"""
        engine.create_profile("source")
        engine.create_profile("target")
        
        engine.set_var("source", "KEY1", "value1")
        engine.set_var("source", "KEY2", "value2")
        engine.set_var("target", "KEY2", "old_value")
        
        stats = engine.merge_profiles("source", "target", overwrite=False)
        
        assert stats["added"] == 1  # KEY1
        assert stats["skipped"] == 1  # KEY2 (not overwritten)
    
    def test_validate_profile(self, engine):
        """Test profile validation"""
        engine.create_profile("test")
        engine.set_var("test", "KEY1", "")  # Empty value
        engine.set_var("test", "KEY2", "your_api_key")  # Placeholder
        
        result = engine.validate_profile("test")
        
        assert result["valid"] is False  # Has empty value
        assert len(result["errors"]) > 0
    
    def test_get_stats(self, engine):
        """Test statistics"""
        engine.create_profile("test")
        engine.set_var("test", "KEY1", "value1")
        engine.set_var("test", "SECRET", "secret", is_secret=True)
        
        stats = engine.get_stats()
        
        assert stats["profiles"] == 1
        assert stats["total_variables"] == 2
        assert stats["total_secrets"] == 1


class TestCryptoEngine:
    """Tests for encryption functionality"""
    
    def test_encrypt_decrypt(self):
        """Test encryption and decryption"""
        engine = CryptoEngine("test_master_key")
        
        plaintext = "my_secret_password"
        encrypted = engine.encrypt(plaintext)
        
        assert encrypted != plaintext
        assert engine.decrypt(encrypted) == plaintext
    
    def test_different_keys_fail(self):
        """Test that different keys can't decrypt"""
        engine1 = CryptoEngine("key1")
        engine2 = CryptoEngine("key2")
        
        encrypted = engine1.encrypt("secret")
        
        with pytest.raises(ValueError):
            engine2.decrypt(encrypted)
    
    def test_mask_value(self):
        """Test value masking"""
        assert mask_value("abcdefghij", show_chars=2) == "ab********ij"
        assert mask_value("short", show_chars=4) == "*****"
    
    def test_is_likely_secret(self):
        """Test secret detection"""
        assert is_likely_secret("API_KEY", "abc123def456ghi789jkl012mno345pqr") is True
        assert is_likely_secret("APP_NAME", "MyApp") is False
        assert is_likely_secret("password", "anything") is True


class TestEnvValidator:
    """Tests for validation functionality"""
    
    def test_validate_key_format(self):
        """Test key format validation"""
        validator = EnvValidator()
        
        issues = validator.validate_key("VALID_KEY")
        assert len([i for i in issues if i.level.value == "error"]) == 0
        
        issues = validator.validate_key("invalid-key")
        assert len(issues) > 0
    
    def test_validate_value_placeholder(self):
        """Test placeholder detection"""
        validator = EnvValidator()
        
        issues = validator.validate_value("KEY", "your_api_key_here")
        assert len([i for i in issues if "placeholder" in i.message.lower()]) > 0
    
    def test_validate_url_format(self):
        """Test URL validation"""
        validator = EnvValidator()
        
        issues = validator.validate_value("DATABASE_URL", "not_a_url")
        assert len(issues) > 0
        
        issues = validator.validate_value("DATABASE_URL", "postgresql://localhost/db")
        assert len([i for i in issues if i.level.value == "warning"]) == 0


class TestEnvDiffer:
    """Tests for diff functionality"""
    
    def test_diff(self):
        """Test diff generation"""
        differ = EnvDiffer()
        
        profile1 = {
            "KEY1": type("Var", (), {"value": "v1", "is_secret": False})(),
            "KEY2": type("Var", (), {"value": "v2", "is_secret": False})(),
        }
        profile2 = {
            "KEY2": type("Var", (), {"value": "v2_modified", "is_secret": False})(),
            "KEY3": type("Var", (), {"value": "v3", "is_secret": False})(),
        }
        
        result = differ.diff(profile1, profile2, "p1", "p2")
        
        assert result["summary"]["added"] == 1  # KEY3
        assert result["summary"]["removed"] == 1  # KEY1
        assert result["summary"]["modified"] == 1  # KEY2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
