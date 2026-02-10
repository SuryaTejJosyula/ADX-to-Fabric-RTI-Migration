#!/usr/bin/env python3
"""
ADX to Fabric Eventhouse Migration Tool - Main Entry Point
"""
import sys
import argparse
import logging
from pathlib import Path

from src.utils import setup_logger, load_config, ConfigurationException
from src.migration import run_migration


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Migrate Azure Data Explorer to Fabric Eventhouse",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full migration (metadata, data, and streaming)
  python main.py
  
  # Dry run (show what would be done)
  python main.py --dry-run
  
  # Metadata only
  python main.py --metadata-only
  
  # Data only
  python main.py --data-only
  
  # Custom log level
  python main.py --log-level DEBUG
        """,
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run in dry-run mode (show what would be done without making changes)",
    )
    
    parser.add_argument(
        "--metadata-only",
        action="store_true",
        help="Migrate metadata only (skip data and streaming)",
    )
    
    parser.add_argument(
        "--data-only",
        action="store_true",
        help="Migrate data only (skip metadata and streaming)",
    )
    
    parser.add_argument(
        "--streaming-only",
        action="store_true",
        help="Migrate streaming connections only",
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Set logging level (default: INFO)",
    )
    
    parser.add_argument(
        "--config-file",
        type=str,
        help="Path to custom configuration file (default: .env)",
    )
    
    parser.add_argument(
        "--report-path",
        type=str,
        help="Path to save migration report (default: reports/migration_<timestamp>.json)",
    )
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = getattr(logging, args.log_level)
    logger = setup_logger(__name__, log_level=log_level, log_dir="logs")
    
    try:
        logger.info("=" * 70)
        logger.info("ADX to Fabric Eventhouse Migration Tool")
        logger.info("=" * 70)
        
        # Load configuration
        config = load_config()
        
        # Override config based on CLI arguments
        if args.dry_run:
            config.dry_run = True
            logger.info("DRY RUN MODE ENABLED - No changes will be made")
        
        if args.metadata_only:
            config.migrate_historical_data = False
            config.migrate_streaming_connections = False
            logger.info("METADATA ONLY - Skipping data and streaming migration")
        elif args.data_only:
            config.migrate_tables = False
            config.migrate_functions = False
            config.migrate_materialized_views = False
            config.migrate_policies = False
            config.migrate_streaming_connections = False
            logger.info("DATA ONLY - Skipping metadata and streaming migration")
        elif args.streaming_only:
            config.migrate_tables = False
            config.migrate_functions = False
            config.migrate_materialized_views = False
            config.migrate_policies = False
            config.migrate_historical_data = False
            logger.info("STREAMING ONLY - Skipping metadata and data migration")
        
        # Run migration
        report = run_migration(config, args.report_path)
        
        # Print summary
        logger.info("=" * 70)
        logger.info("MIGRATION SUMMARY")
        logger.info("=" * 70)
        
        if "error" in report:
            logger.error(f"Migration failed: {report['error']}")
            return 1
        
        if "results" in report:
            results = report["results"]
            
            if "metadata" in results:
                logger.info("Metadata migration results:")
                for key, value in results["metadata"].items():
                    if isinstance(value, dict):
                        success = sum(1 for v in value.values() if v)
                        total = len(value)
                        logger.info(f"  {key}: {success}/{total} successful")
            
            if "data" in results:
                logger.info("Data migration results:")
                for table, stats in results["data"].items():
                    migrated = stats.get("migrated", 0)
                    logger.info(f"  {table}: {migrated} rows migrated")
            
            if "streaming" in results:
                logger.info("Streaming migration results:")
                for name, success in results["streaming"].items():
                    status = "✓" if success else "✗"
                    logger.info(f"  {status} {name}")
        
        duration = report.get("duration_seconds", 0)
        logger.info(f"Migration completed in {duration:.2f} seconds")
        logger.info("=" * 70)
        
        return 0
    
    except ConfigurationException as exc:
        logger.error(f"Configuration error: {exc}")
        logger.error("Please check your environment variables or configuration file")
        return 1
    except Exception as exc:
        logger.error(f"Unexpected error: {exc}")
        logger.exception("Full traceback:")
        return 1


if __name__ == "__main__":
    sys.exit(main())
