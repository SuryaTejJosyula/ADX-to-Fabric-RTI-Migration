#!/usr/bin/env python3
"""
Quick reference and diagnostic tool for ADX to Fabric migration application.
"""
import sys
from pathlib import Path


def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def check_dependencies():
    """Check if all required dependencies are installed."""
    print_header("Dependency Check")
    
    required_packages = [
        "azure.kusto.data",
        "azure.kusto.ingest",
        "azure.identity",
        "azure.storage.blob",
        "pandas",
        "pydantic",
        "dotenv",
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} (MISSING)")
            missing.append(package)
    
    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    print("\n✓ All dependencies installed")
    return True


def check_project_structure():
    """Check if project structure is complete."""
    print_header("Project Structure Check")
    
    required_files = [
        "main.py",
        "examples.py",
        "requirements.txt",
        "README.md",
        "IMPLEMENTATION_GUIDE.md",
        "TESTING_GUIDE.md",
        "PROJECT_SUMMARY.md",
        ".env.example",
        "src/__init__.py",
        "src/utils/__init__.py",
        "src/utils/config.py",
        "src/utils/logger.py",
        "src/utils/exceptions.py",
        "src/adx/__init__.py",
        "src/adx/client.py",
        "src/adx/metadata.py",
        "src/fabric/__init__.py",
        "src/fabric/client.py",
        "src/fabric/metadata.py",
        "src/data/__init__.py",
        "src/data/migration.py",
        "src/data/streaming.py",
        "src/migration/__init__.py",
        "src/migration/orchestrator.py",
    ]
    
    missing = []
    for file_path in required_files:
        full_path = Path(file_path)
        if full_path.exists():
            print(f"  ✓ {file_path}")
        else:
            print(f"  ✗ {file_path} (MISSING)")
            missing.append(file_path)
    
    if missing:
        print(f"\nMissing files: {', '.join(missing)}")
        return False
    
    print("\n✓ All project files present")
    return True


def check_environment():
    """Check environment configuration."""
    print_header("Environment Configuration Check")
    
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    required_env_vars = [
        "ADX_CLUSTER_URI",
        "ADX_DATABASE",
        "FABRIC_WORKSPACE_ID",
        "FABRIC_CLUSTER_URI",
    ]
    
    configured = []
    missing = []
    
    for var in required_env_vars:
        value = os.getenv(var)
        if value:
            # Mask sensitive data
            display_value = value[:20] + "..." if len(value) > 20 else value
            print(f"  ✓ {var} = {display_value}")
            configured.append(var)
        else:
            print(f"  ✗ {var} (NOT SET)")
            missing.append(var)
    
    if missing:
        print(f"\nMissing configuration: {', '.join(missing)}")
        print("Edit .env file with your Azure credentials")
        return False
    
    print("\n✓ All required environment variables configured")
    return True


def print_quick_start():
    """Print quick start guide."""
    print_header("Quick Start Guide")
    
    print("""
1. Install Dependencies
   pip install -r requirements.txt

2. Configure Environment
   cp .env.example .env
   # Edit .env with your Azure credentials

3. Test Dry Run
   python main.py --dry-run

4. Execute Migration
   python main.py

5. Check Results
   cat reports/migration_*.json

Common Commands:
   python main.py              # Full migration
   python main.py --dry-run    # Preview changes
   python main.py --metadata-only  # Tables/functions/policies only
   python main.py --data-only  # Historical data only
   python main.py --streaming-only  # Streaming config only
   python main.py --log-level DEBUG  # Verbose logging
   
Run Examples:
   python examples.py basic    # Basic migration
   python examples.py extract  # Metadata extraction
   python examples.py custom   # Custom configuration
   python examples.py streaming # Streaming setup
   python examples.py data     # Data migration
   python examples.py deploy   # Metadata deployment
""")


def print_module_overview():
    """Print module overview."""
    print_header("Module Overview")
    
    modules = {
        "src/utils/": [
            "config.py - Configuration management",
            "logger.py - Logging setup",
            "exceptions.py - Custom exception types",
        ],
        "src/adx/": [
            "client.py - Azure Data Explorer client",
            "metadata.py - Metadata extraction",
        ],
        "src/fabric/": [
            "client.py - Fabric Eventhouse client",
            "metadata.py - Metadata deployment",
        ],
        "src/data/": [
            "migration.py - Data migration",
            "streaming.py - Streaming connections",
        ],
        "src/migration/": [
            "orchestrator.py - Migration orchestration",
        ],
    }
    
    for category, items in modules.items():
        print(f"\n{category}")
        for item in items:
            print(f"  • {item}")


def print_cli_options():
    """Print CLI options reference."""
    print_header("Command-Line Options")
    
    print("""
Usage: python main.py [OPTIONS]

Options:
  --dry-run              Run in dry-run mode (no changes made)
  --metadata-only        Migrate metadata only (skip data/streaming)
  --data-only            Migrate data only (skip metadata/streaming)
  --streaming-only       Migrate streaming only (skip metadata/data)
  --log-level LEVEL      Set logging level (DEBUG/INFO/WARNING/ERROR/CRITICAL)
  --config-file FILE     Custom configuration file path
  --report-path PATH     Custom report output path
  --help                 Show this help message

Examples:
  python main.py
  python main.py --dry-run
  python main.py --metadata-only --log-level DEBUG
  python main.py --data-only --report-path ./report.json
""")


def print_api_reference():
    """Print Python API reference."""
    print_header("Python API Reference")
    
    print("""
Configuration:
  from src.utils import load_config, MigrationConfig
  config = load_config()  # From environment
  
ADX Operations:
  from src.adx import ADXClient, MetadataExtractor
  client = ADXClient(cluster_uri, database)
  extractor = MetadataExtractor(client)
  
Fabric Operations:
  from src.fabric import FabricClient, MetadataDeployer
  client = FabricClient(cluster_uri, database, workspace_id)
  deployer = MetadataDeployer(client)
  
Data Migration:
  from src.data import DataMigrator, StreamingMigrator
  migrator = DataMigrator(adx_client, fabric_client)
  streaming = StreamingMigrator()
  
Orchestration:
  from src.migration import MigrationOrchestrator, run_migration
  orchestrator = MigrationOrchestrator(config)
  report = orchestrator.execute_migration()

See README.md and examples.py for detailed usage examples.
""")


def main():
    """Main diagnostic function."""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        commands = {
            "deps": check_dependencies,
            "structure": check_project_structure,
            "env": check_environment,
            "start": print_quick_start,
            "modules": print_module_overview,
            "cli": print_cli_options,
            "api": print_api_reference,
        }
        
        if command in commands:
            commands[command]()
        else:
            print(f"Unknown command: {command}\n")
            print("Available commands:")
            for cmd in commands.keys():
                print(f"  python main.py {cmd}")
    else:
        # Run all checks
        all_good = True
        all_good &= check_dependencies()
        all_good &= check_project_structure()
        all_good &= check_environment()
        
        print_module_overview()
        print_quick_start()
        
        if all_good:
            print_header("✓ System Ready for Migration")
            print("\nNext steps:")
            print("  1. Review configuration in .env")
            print("  2. Run: python main.py --dry-run")
            print("  3. Run: python main.py")
            print("  4. Check reports/ for results")
        else:
            print_header("⚠ Configuration Issues Found")
            print("\nResolve issues above, then run diagnostic again.")
        
        print("\nFor detailed help:")
        print("  python diagnostic.py cli      # CLI options")
        print("  python diagnostic.py api      # Python API")
        print("  python diagnostic.py modules  # Module overview")


if __name__ == "__main__":
    main()
