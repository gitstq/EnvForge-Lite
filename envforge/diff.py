"""
Diff module for EnvForge - Compare and visualize differences between profiles
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum


class DiffType(Enum):
    """Types of differences"""
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    UNCHANGED = "unchanged"


@dataclass
class DiffEntry:
    """Represents a single difference entry"""
    key: str
    diff_type: DiffType
    value1: Optional[str] = None
    value2: Optional[str] = None
    is_secret1: bool = False
    is_secret2: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "type": self.diff_type.value,
            "value1": self.value1,
            "value2": self.value2,
            "is_secret1": self.is_secret1,
            "is_secret2": self.is_secret2,
        }


class EnvDiffer:
    """
    Compare environment profiles and show differences.
    
    Features:
    - Side-by-side comparison
    - Highlight added/removed/modified variables
    - Secret masking in diff output
    - Merge suggestions
    """
    
    def __init__(self, mask_secrets: bool = True):
        """
        Initialize the differ.
        
        Args:
            mask_secrets: Whether to mask secret values in output
        """
        self.mask_secrets = mask_secrets
    
    def diff(
        self, 
        profile1: Dict[str, Any],
        profile2: Dict[str, Any],
        name1: str = "profile1",
        name2: str = "profile2"
    ) -> Dict[str, Any]:
        """
        Compare two profiles.
        
        Args:
            profile1: First profile's variables dict
            profile2: Second profile's variables dict
            name1: Name of first profile
            name2: Name of second profile
            
        Returns:
            Diff result with categorized changes
        """
        keys1 = set(profile1.keys())
        keys2 = set(profile2.keys())
        
        entries: List[DiffEntry] = []
        
        # Keys only in profile1 (removed in profile2)
        for key in sorted(keys1 - keys2):
            var = profile1[key]
            entries.append(DiffEntry(
                key=key,
                diff_type=DiffType.REMOVED,
                value1=var.value if hasattr(var, 'value') else str(var),
                value2=None,
                is_secret1=var.is_secret if hasattr(var, 'is_secret') else False,
            ))
        
        # Keys only in profile2 (added in profile2)
        for key in sorted(keys2 - keys1):
            var = profile2[key]
            entries.append(DiffEntry(
                key=key,
                diff_type=DiffType.ADDED,
                value1=None,
                value2=var.value if hasattr(var, 'value') else str(var),
                is_secret2=var.is_secret if hasattr(var, 'is_secret') else False,
            ))
        
        # Keys in both - check for modifications
        for key in sorted(keys1 & keys2):
            v1 = profile1[key]
            v2 = profile2[key]
            
            val1 = v1.value if hasattr(v1, 'value') else str(v1)
            val2 = v2.value if hasattr(v2, 'value') else str(v2)
            is_secret1 = v1.is_secret if hasattr(v1, 'is_secret') else False
            is_secret2 = v2.is_secret if hasattr(v2, 'is_secret') else False
            
            if val1 == val2:
                entries.append(DiffEntry(
                    key=key,
                    diff_type=DiffType.UNCHANGED,
                    value1=val1,
                    value2=val2,
                    is_secret1=is_secret1,
                    is_secret2=is_secret2,
                ))
            else:
                entries.append(DiffEntry(
                    key=key,
                    diff_type=DiffType.MODIFIED,
                    value1=val1,
                    value2=val2,
                    is_secret1=is_secret1,
                    is_secret2=is_secret2,
                ))
        
        # Categorize
        added = [e for e in entries if e.diff_type == DiffType.ADDED]
        removed = [e for e in entries if e.diff_type == DiffType.REMOVED]
        modified = [e for e in entries if e.diff_type == DiffType.MODIFIED]
        unchanged = [e for e in entries if e.diff_type == DiffType.UNCHANGED]
        
        return {
            "profile1": name1,
            "profile2": name2,
            "summary": {
                "added": len(added),
                "removed": len(removed),
                "modified": len(modified),
                "unchanged": len(unchanged),
                "total1": len(keys1),
                "total2": len(keys2),
            },
            "added": [e.to_dict() for e in added],
            "removed": [e.to_dict() for e in removed],
            "modified": [e.to_dict() for e in modified],
            "unchanged": [e.to_dict() for e in unchanged],
        }
    
    def format_diff(
        self, 
        diff_result: Dict[str, Any],
        show_unchanged: bool = False,
        mask_secrets: bool = True
    ) -> str:
        """
        Format diff result for terminal output.
        
        Args:
            diff_result: Result from diff() method
            show_unchanged: Whether to show unchanged variables
            mask_secrets: Whether to mask secret values
            
        Returns:
            Formatted string for display
        """
        lines = []
        
        # Header
        lines.append(f"📊 Comparing: {diff_result['profile1']} ↔ {diff_result['profile2']}")
        lines.append("")
        
        summary = diff_result["summary"]
        lines.append(f"📈 Summary: +{summary['added']} -{summary['removed']} ~{summary['modified']} ={summary['unchanged']}")
        lines.append("")
        
        # Added
        if diff_result["added"]:
            lines.append("➕ Added in " + diff_result["profile2"])
            for entry in diff_result["added"]:
                value = self._mask_if_secret(entry["value2"], entry.get("is_secret2", False), mask_secrets)
                lines.append(f"   + {entry['key']} = {value}")
            lines.append("")
        
        # Removed
        if diff_result["removed"]:
            lines.append("➖ Removed from " + diff_result["profile2"])
            for entry in diff_result["removed"]:
                value = self._mask_if_secret(entry["value1"], entry.get("is_secret1", False), mask_secrets)
                lines.append(f"   - {entry['key']} = {value}")
            lines.append("")
        
        # Modified
        if diff_result["modified"]:
            lines.append("📝 Modified")
            for entry in diff_result["modified"]:
                v1 = self._mask_if_secret(entry["value1"], entry.get("is_secret1", False), mask_secrets)
                v2 = self._mask_if_secret(entry["value2"], entry.get("is_secret2", False), mask_secrets)
                lines.append(f"   ~ {entry['key']}")
                lines.append(f"     - {v1}")
                lines.append(f"     + {v2}")
            lines.append("")
        
        # Unchanged (optional)
        if show_unchanged and diff_result["unchanged"]:
            lines.append("✓ Unchanged")
            for entry in diff_result["unchanged"]:
                lines.append(f"   = {entry['key']}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _mask_if_secret(
        self, 
        value: Optional[str], 
        is_secret: bool, 
        mask: bool
    ) -> str:
        """Mask a value if it's a secret."""
        if value is None:
            return "(none)"
        
        if is_secret and mask:
            if len(value) <= 8:
                return "*" * len(value)
            return f"{value[:4]}{'*' * 8}{value[-4:]}"
        
        return value
    
    def generate_merge_plan(
        self, 
        diff_result: Dict[str, Any],
        strategy: str = "prefer_new"
    ) -> Dict[str, Any]:
        """
        Generate a merge plan based on diff.
        
        Args:
            diff_result: Result from diff() method
            strategy: Merge strategy ('prefer_new', 'prefer_old', 'combine')
            
        Returns:
            Merge plan with actions
        """
        actions = []
        
        # Added variables - add to target
        for entry in diff_result["added"]:
            actions.append({
                "action": "add",
                "key": entry["key"],
                "value": entry["value2"],
                "is_secret": entry.get("is_secret2", False),
            })
        
        # Removed variables - optionally remove from target
        for entry in diff_result["removed"]:
            actions.append({
                "action": "remove",
                "key": entry["key"],
                "value": entry["value1"],
            })
        
        # Modified variables - resolve based on strategy
        for entry in diff_result["modified"]:
            if strategy == "prefer_new":
                value = entry["value2"]
                is_secret = entry.get("is_secret2", False)
            elif strategy == "prefer_old":
                value = entry["value1"]
                is_secret = entry.get("is_secret1", False)
            else:  # combine - keep both with suffix
                actions.append({
                    "action": "add",
                    "key": entry["key"] + "_OLD",
                    "value": entry["value1"],
                    "is_secret": entry.get("is_secret1", False),
                })
                value = entry["value2"]
                is_secret = entry.get("is_secret2", False)
            
            actions.append({
                "action": "update",
                "key": entry["key"],
                "value": value,
                "is_secret": is_secret,
            })
        
        return {
            "strategy": strategy,
            "actions": actions,
            "total_actions": len(actions),
        }
    
    def find_conflicts(
        self, 
        diff_result: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Find potential conflicts in the diff.
        
        A conflict is when:
        - A variable is modified and both values look like secrets
        - A variable is removed but exists in target as secret
        
        Returns:
            List of conflicts
        """
        conflicts = []
        
        for entry in diff_result["modified"]:
            if entry.get("is_secret1") and entry.get("is_secret2"):
                conflicts.append({
                    "key": entry["key"],
                    "type": "both_secrets",
                    "message": f"Both values for '{entry['key']}' are secrets - manual review recommended",
                })
        
        for entry in diff_result["removed"]:
            if entry.get("is_secret1"):
                conflicts.append({
                    "key": entry["key"],
                    "type": "secret_removed",
                    "message": f"Secret '{entry['key']}' would be removed",
                })
        
        return conflicts
