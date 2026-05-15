"""
EnvForge CLI - Command Line Interface
"""

import sys
import argparse
from pathlib import Path
from typing import Optional
from datetime import datetime

from envforge.core import EnvForge, EnvType, EnvProfile
from envforge.config import EnvConfig
from envforge.validator import EnvValidator
from envforge.diff import EnvDiffer


class Colors:
    """ANSI color codes for terminal output"""
    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"
    
    @classmethod
    def disable(cls):
        """Disable colors for non-TTY output"""
        cls.HEADER = ""
        cls.BLUE = ""
        cls.CYAN = ""
        cls.GREEN = ""
        cls.YELLOW = ""
        cls.RED = ""
        cls.BOLD = ""
        cls.DIM = ""
        cls.RESET = ""


def print_header():
    """Print EnvForge header"""
    print()
    print(f"{Colors.CYAN}{Colors.BOLD}🔐 EnvForge - Environment Variables Manager{Colors.RESET}")
    print(f"{Colors.DIM}Lightweight, Zero-Dependency CLI Tool{Colors.RESET}")
    print()


def print_success(message: str):
    """Print success message"""
    print(f"{Colors.GREEN}✓{Colors.RESET} {message}")


def print_error(message: str):
    """Print error message"""
    print(f"{Colors.RED}✗{Colors.RESET} {message}", file=sys.stderr)


def print_warning(message: str):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠{Colors.RESET} {message}")


def print_info(message: str):
    """Print info message"""
    print(f"{Colors.BLUE}ℹ{Colors.RESET} {message}")


def mask_secret(value: str, show: int = 4) -> str:
    """Mask a secret value"""
    if len(value) <= show * 2:
        return "*" * len(value)
    return f"{value[:show]}{'*' * 8}{value[-show:]}"


def handle_profile_create(args, engine: EnvForge):
    """Create a new profile"""
    try:
        env_type = EnvType(args.env_type)
    except ValueError:
        env_type = EnvType.CUSTOM
    
    try:
        profile = engine.create_profile(
            name=args.name,
            env_type=env_type,
            description=args.description or ""
        )
        print_success(f"Created profile: {profile.name}")
        print_info(f"Type: {profile.env_type.value}")
    except ValueError as e:
        print_error(str(e))
        return 1
    return 0


def handle_profile_list(args, engine: EnvForge):
    """List all profiles"""
    profiles = engine.list_profiles()
    
    if not profiles:
        print_info("No profiles found. Create one with: envforge profile create <name>")
        return 0
    
    print_header()
    print(f"{Colors.BOLD}Profiles:{Colors.RESET}")
    print()
    
    for name in sorted(profiles):
        profile = engine.get_profile(name)
        if profile:
            var_count = len(profile.variables)
            secret_count = sum(1 for v in profile.variables.values() if v.is_secret)
            
            type_color = {
                EnvType.PRODUCTION: Colors.RED,
                EnvType.STAGING: Colors.YELLOW,
                EnvType.DEVELOPMENT: Colors.GREEN,
                EnvType.TESTING: Colors.BLUE,
                EnvType.CUSTOM: Colors.CYAN,
            }.get(profile.env_type, Colors.CYAN)
            
            print(f"  {type_color}●{Colors.RESET} {Colors.BOLD}{name}{Colors.RESET}")
            print(f"    Type: {profile.env_type.value}")
            print(f"    Variables: {var_count} ({secret_count} secrets)")
            if profile.description:
                print(f"    {Colors.DIM}{profile.description}{Colors.RESET}")
            print()
    
    return 0


def handle_profile_delete(args, engine: EnvForge):
    """Delete a profile"""
    if not args.force:
        print_warning(f"This will delete profile '{args.name}' and all its variables.")
        response = input("Continue? [y/N]: ")
        if response.lower() != "y":
            print_info("Cancelled")
            return 0
    
    if engine.delete_profile(args.name):
        print_success(f"Deleted profile: {args.name}")
    else:
        print_error(f"Profile not found: {args.name}")
        return 1
    return 0


def handle_var_set(args, engine: EnvForge):
    """Set a variable"""
    try:
        is_secret = args.secret if args.secret is not None else None
        engine.set_var(
            profile_name=args.profile,
            key=args.key,
            value=args.value,
            description=args.description or "",
            is_secret=is_secret
        )
        secret_marker = f" {Colors.RED}[SECRET]{Colors.RESET}" if args.secret else ""
        print_success(f"Set {args.key} in {args.profile}{secret_marker}")
    except ValueError as e:
        print_error(str(e))
        return 1
    return 0


def handle_var_get(args, engine: EnvForge):
    """Get a variable"""
    var = engine.get_var(args.profile, args.key)
    
    if not var:
        print_error(f"Variable '{args.key}' not found in profile '{args.profile}'")
        return 1
    
    print(f"{Colors.BOLD}{var.key}:{Colors.RESET}")
    if var.is_secret and not args.show:
        print(f"  Value: {mask_secret(var.value)}")
        print(f"  {Colors.DIM}(Use --show to reveal){Colors.RESET}")
    else:
        print(f"  Value: {var.value}")
    print(f"  Secret: {'Yes' if var.is_secret else 'No'}")
    if var.description:
        print(f"  Description: {var.description}")
    
    return 0


def handle_var_list(args, engine: EnvForge):
    """List variables in a profile"""
    profile = engine.get_profile(args.profile)
    
    if not profile:
        print_error(f"Profile not found: {args.profile}")
        return 1
    
    variables = profile.variables
    
    if not variables:
        print_info(f"No variables in profile '{args.profile}'")
        return 0
    
    print()
    print(f"{Colors.BOLD}Variables in {args.profile}:{Colors.RESET}")
    print()
    
    for key, var in sorted(variables.items()):
        secret_marker = f" {Colors.RED}[SECRET]{Colors.RESET}" if var.is_secret else ""
        value = var.value if args.show or not var.is_secret else mask_secret(var.value)
        
        print(f"  {Colors.CYAN}{key}{Colors.RESET}{secret_marker}")
        print(f"    {value}")
        if var.description:
            print(f"    {Colors.DIM}{var.description}{Colors.RESET}")
    
    print()
    return 0


def handle_var_delete(args, engine: EnvForge):
    """Delete a variable"""
    if engine.delete_var(args.profile, args.key):
        print_success(f"Deleted {args.key} from {args.profile}")
    else:
        print_error(f"Variable '{args.key}' not found in profile '{args.profile}'")
        return 1
    return 0


def handle_import(args, engine: EnvForge):
    """Import from .env file"""
    file_path = Path(args.file)
    
    if not file_path.exists():
        print_error(f"File not found: {file_path}")
        return 1
    
    try:
        count = engine.import_from_env_file(
            profile_name=args.profile,
            file_path=file_path,
            auto_detect_secrets=not args.no_auto_detect
        )
        print_success(f"Imported {count} variables to {args.profile}")
    except ValueError as e:
        print_error(str(e))
        return 1
    return 0


def handle_export(args, engine: EnvForge):
    """Export to file"""
    file_path = Path(args.file)
    
    try:
        if args.format == "json":
            engine.export_to_json(args.profile, file_path)
        elif args.format == "yaml":
            engine.export_to_yaml(args.profile, file_path)
        else:
            engine.export_to_env_file(
                args.profile, 
                file_path,
                include_secrets=not args.no_secrets,
                mask_secrets=args.mask
            )
        
        print_success(f"Exported {args.profile} to {file_path}")
    except ValueError as e:
        print_error(str(e))
        return 1
    return 0


def handle_diff(args, engine: EnvForge):
    """Compare two profiles"""
    try:
        diff_result = engine.diff_profiles(args.profile1, args.profile2)
    except ValueError as e:
        print_error(str(e))
        return 1
    
    differ = EnvDiffer()
    output = differ.format_diff(diff_result, show_unchanged=args.all)
    print(output)
    
    return 0


def handle_validate(args, engine: EnvForge):
    """Validate a profile"""
    try:
        result = engine.validate_profile(args.profile)
    except ValueError as e:
        print_error(str(e))
        return 1
    
    print()
    print(f"{Colors.BOLD}Validation Results for {args.profile}:{Colors.RESET}")
    print()
    
    if result["valid"]:
        print_success("Profile is valid!")
    else:
        print_error("Profile has validation errors!")
    
    if result["errors"]:
        print()
        print(f"{Colors.RED}Errors:{Colors.RESET}")
        for err in result["errors"]:
            print(f"  ✗ {err['key']}: {err['message']}")
    
    if result["warnings"]:
        print()
        print(f"{Colors.YELLOW}Warnings:{Colors.RESET}")
        for warn in result["warnings"]:
            print(f"  ⚠ {warn['key']}: {warn['message']}")
    
    if result["info"]:
        print()
        print(f"{Colors.BLUE}Info:{Colors.RESET}")
        for info in result["info"]:
            print(f"  ℹ {info['key']}: {info['message']}")
    
    print()
    print(f"Stats: {result['summary']['total_variables']} variables")
    print()
    
    return 0 if result["valid"] else 1


def handle_stats(args, engine: EnvForge):
    """Show statistics"""
    stats = engine.get_stats()
    
    print()
    print(f"{Colors.BOLD}📊 EnvForge Statistics{Colors.RESET}")
    print()
    print(f"  Profiles: {stats['profiles']}")
    print(f"  Total Variables: {stats['total_variables']}")
    print(f"  Total Secrets: {stats['total_secrets']}")
    print(f"  Templates: {stats['templates']}")
    print(f"  Config Dir: {stats['config_dir']}")
    print()
    
    return 0


def handle_template_create(args, engine: EnvForge):
    """Create a template"""
    keys = args.keys
    descriptions = {}
    
    # Parse descriptions if provided
    if args.descriptions:
        for desc in args.descriptions:
            if ":" in desc:
                key, text = desc.split(":", 1)
                descriptions[key.strip()] = text.strip()
    
    engine.create_template(args.name, keys, descriptions)
    print_success(f"Created template: {args.name}")
    print_info(f"Keys: {', '.join(keys)}")
    return 0


def handle_template_list(args, engine: EnvForge):
    """List templates"""
    templates = engine.list_templates()
    
    if not templates:
        print_info("No templates found. Create one with: envforge template create <name>")
        return 0
    
    print()
    print(f"{Colors.BOLD}Templates:{Colors.RESET}")
    for name in templates:
        print(f"  • {name}")
    print()
    
    return 0


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser"""
    parser = argparse.ArgumentParser(
        prog="envforge",
        description="🔐 EnvForge - Lightweight Environment Variables Intelligent Management Engine CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument(
        "--version", "-v",
        action="version",
        version="%(prog)s 1.0.0"
    )
    
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Profile commands
    profile_parser = subparsers.add_parser("profile", aliases=["p"], help="Profile management")
    profile_sub = profile_parser.add_subparsers(dest="profile_command")
    
    # profile create
    create_parser = profile_sub.add_parser("create", help="Create a new profile")
    create_parser.add_argument("name", help="Profile name")
    create_parser.add_argument("--env-type", "-t", default="development",
                               choices=["development", "staging", "production", "testing", "custom"],
                               help="Environment type")
    create_parser.add_argument("--description", "-d", default="", help="Profile description")
    
    # profile list
    list_parser = profile_sub.add_parser("list", aliases=["ls"], help="List all profiles")
    
    # profile delete
    delete_parser = profile_sub.add_parser("delete", aliases=["rm"], help="Delete a profile")
    delete_parser.add_argument("name", help="Profile name")
    delete_parser.add_argument("--force", "-f", action="store_true", help="Skip confirmation")
    
    # Variable commands
    var_parser = subparsers.add_parser("var", aliases=["v"], help="Variable management")
    var_sub = var_parser.add_subparsers(dest="var_command")
    
    # var set
    set_parser = var_sub.add_parser("set", help="Set a variable")
    set_parser.add_argument("profile", help="Profile name")
    set_parser.add_argument("key", help="Variable key")
    set_parser.add_argument("value", help="Variable value")
    set_parser.add_argument("--secret", "-s", action="store_true", default=None,
                           help="Mark as secret")
    set_parser.add_argument("--description", "-d", default="", help="Variable description")
    
    # var get
    get_parser = var_sub.add_parser("get", help="Get a variable")
    get_parser.add_argument("profile", help="Profile name")
    get_parser.add_argument("key", help="Variable key")
    get_parser.add_argument("--show", action="store_true", help="Show secret values")
    
    # var list
    vlist_parser = var_sub.add_parser("list", aliases=["ls"], help="List variables")
    vlist_parser.add_argument("profile", help="Profile name")
    vlist_parser.add_argument("--show", action="store_true", help="Show secret values")
    
    # var delete
    vdelete_parser = var_sub.add_parser("delete", aliases=["rm"], help="Delete a variable")
    vdelete_parser.add_argument("profile", help="Profile name")
    vdelete_parser.add_argument("key", help="Variable key")
    
    # Import command
    import_parser = subparsers.add_parser("import", help="Import from .env file")
    import_parser.add_argument("profile", help="Target profile")
    import_parser.add_argument("file", help=".env file path")
    import_parser.add_argument("--no-auto-detect", action="store_true",
                              help="Disable auto-detection of secrets")
    
    # Export command
    export_parser = subparsers.add_parser("export", help="Export to file")
    export_parser.add_argument("profile", help="Source profile")
    export_parser.add_argument("file", help="Output file path")
    export_parser.add_argument("--format", "-f", choices=["env", "json", "yaml"],
                              default="env", help="Output format")
    export_parser.add_argument("--no-secrets", action="store_true",
                              help="Exclude secret variables")
    export_parser.add_argument("--mask", action="store_true",
                              help="Mask secret values")
    
    # Diff command
    diff_parser = subparsers.add_parser("diff", help="Compare two profiles")
    diff_parser.add_argument("profile1", help="First profile")
    diff_parser.add_argument("profile2", help="Second profile")
    diff_parser.add_argument("--all", "-a", action="store_true",
                            help="Show unchanged variables")
    
    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate a profile")
    validate_parser.add_argument("profile", help="Profile to validate")
    
    # Stats command
    subparsers.add_parser("stats", help="Show statistics")
    
    # Template commands
    template_parser = subparsers.add_parser("template", aliases=["tpl"], help="Template management")
    template_sub = template_parser.add_subparsers(dest="template_command")
    
    # template create
    tpl_create = template_sub.add_parser("create", help="Create a template")
    tpl_create.add_argument("name", help="Template name")
    tpl_create.add_argument("keys", nargs="+", help="Variable keys")
    tpl_create.add_argument("--descriptions", "-d", nargs="+",
                           help="Key descriptions (format: key:description)")
    
    # template list
    template_sub.add_parser("list", aliases=["ls"], help="List templates")
    
    return parser


def main():
    """Main entry point"""
    parser = create_parser()
    args = parser.parse_args()
    
    # Handle no command
    if not args.command:
        parser.print_help()
        return 0
    
    # Disable colors if requested or not TTY
    if args.no_color or not sys.stdout.isatty():
        Colors.disable()
    
    # Initialize engine
    engine = EnvForge()
    
    # Route commands
    if args.command in ("profile", "p"):
        if not args.profile_command:
            parser.parse_args(["profile", "--help"])
            return 0
        
        if args.profile_command in ("create",):
            return handle_profile_create(args, engine)
        elif args.profile_command in ("list", "ls"):
            return handle_profile_list(args, engine)
        elif args.profile_command in ("delete", "rm"):
            return handle_profile_delete(args, engine)
    
    elif args.command in ("var", "v"):
        if not args.var_command:
            parser.parse_args(["var", "--help"])
            return 0
        
        if args.var_command == "set":
            return handle_var_set(args, engine)
        elif args.var_command == "get":
            return handle_var_get(args, engine)
        elif args.var_command in ("list", "ls"):
            return handle_var_list(args, engine)
        elif args.var_command in ("delete", "rm"):
            return handle_var_delete(args, engine)
    
    elif args.command == "import":
        return handle_import(args, engine)
    
    elif args.command == "export":
        return handle_export(args, engine)
    
    elif args.command == "diff":
        return handle_diff(args, engine)
    
    elif args.command == "validate":
        return handle_validate(args, engine)
    
    elif args.command == "stats":
        return handle_stats(args, engine)
    
    elif args.command in ("template", "tpl"):
        if not args.template_command:
            parser.parse_args(["template", "--help"])
            return 0
        
        if args.template_command == "create":
            return handle_template_create(args, engine)
        elif args.template_command in ("list", "ls"):
            return handle_template_list(args, engine)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
