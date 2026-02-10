"""
Main migration orchestration and coordination.
"""
from typing import Dict, Any, Optional
from datetime import datetime
import json
from pathlib import Path

from src.utils import logger, load_config, MigrationConfig, MigrationException
from src.adx import ADXClient, MetadataExtractor
from src.fabric import FabricClient, MetadataDeployer
from src.data import DataMigrator, StreamingMigrator


class MigrationOrchestrator:
    """Orchestrate the end-to-end migration process."""
    
    def __init__(self, config: MigrationConfig):
        """
        Initialize migration orchestrator.
        
        Args:
            config: MigrationConfig instance
        """
        self.config = config
        self.start_time = datetime.now()
        self.adx_client: Optional[ADXClient] = None
        self.fabric_client: Optional[FabricClient] = None
        self.migration_report = {
            "start_time": self.start_time.isoformat(),
            "config": {
                "migrate_tables": config.migrate_tables,
                "migrate_functions": config.migrate_functions,
                "migrate_materialized_views": config.migrate_materialized_views,
                "migrate_policies": config.migrate_policies,
                "migrate_historical_data": config.migrate_historical_data,
                "migrate_streaming_connections": config.migrate_streaming_connections,
                "dry_run": config.dry_run,
            },
            "results": {},
        }
    
    def initialize_clients(self) -> bool:
        """
        Initialize ADX and Fabric clients.
        
        Returns:
            True if successful
        """
        try:
            logger.info("Initializing Azure Data Explorer client...")
            self.adx_client = ADXClient(
                cluster_uri=self.config.adx.cluster_uri,
                database=self.config.adx.database,
                tenant_id=self.config.adx.tenant_id,
                client_id=self.config.adx.client_id,
                client_secret=self.config.adx.client_secret,
            )
            
            logger.info("Initializing Fabric Eventhouse client...")
            self.fabric_client = FabricClient(
                cluster_uri=self.config.fabric.cluster_uri,
                database=self.config.fabric.database or "eventhouse",
                workspace_id=self.config.fabric.workspace_id,
                tenant_id=self.config.fabric.tenant_id,
            )
            
            logger.info("Clients initialized successfully")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to initialize clients: {exc}")
            self.migration_report["error"] = str(exc)
            return False
    
    def migrate_metadata(self) -> bool:
        """
        Migrate metadata from ADX to Fabric.
        
        Returns:
            True if successful
        """
        if not self.adx_client or not self.fabric_client:
            logger.error("Clients not initialized")
            return False
        
        try:
            logger.info("=" * 60)
            logger.info("Starting metadata migration")
            logger.info("=" * 60)
            
            # Extract metadata from ADX
            extractor = MetadataExtractor(self.adx_client)
            
            metadata_results = {}
            
            # Migrate tables
            if self.config.migrate_tables:
                logger.info("Migrating tables...")
                tables = extractor.extract_tables()
                deployer = MetadataDeployer(self.fabric_client)
                table_results = deployer.deploy_tables(tables, self.config.dry_run)
                metadata_results["tables"] = table_results
                logger.info(f"Table migration results: {table_results}")
            
            # Migrate functions
            if self.config.migrate_functions:
                logger.info("Migrating functions...")
                functions = extractor.extract_functions()
                deployer = MetadataDeployer(self.fabric_client)
                function_results = deployer.deploy_functions(functions, self.config.dry_run)
                metadata_results["functions"] = function_results
                logger.info(f"Function migration results: {function_results}")
            
            # Migrate materialized views
            if self.config.migrate_materialized_views:
                logger.info("Migrating materialized views...")
                views = extractor.extract_materialized_views()
                deployer = MetadataDeployer(self.fabric_client)
                view_results = deployer.deploy_materialized_views(views, self.config.dry_run)
                metadata_results["materialized_views"] = view_results
                logger.info(f"Materialized view migration results: {view_results}")
            
            # Migrate policies
            if self.config.migrate_policies:
                logger.info("Migrating policies...")
                
                # Retention policies
                retention_policies = extractor.extract_retention_policies()
                caching_policies = extractor.extract_caching_policies()
                
                # Update policies (must be after tables and functions are created)
                logger.info("Migrating update policies (requires tables and functions to exist)...")
                update_policies = extractor.extract_update_policies()
                
                deployer = MetadataDeployer(self.fabric_client)
                retention_results = deployer.deploy_policies(retention_policies, self.config.dry_run)
                caching_results = deployer.deploy_policies(caching_policies, self.config.dry_run)
                update_results = deployer.deploy_policies(update_policies, self.config.dry_run)
                
                metadata_results["retention_policies"] = retention_results
                metadata_results["caching_policies"] = caching_results
                metadata_results["update_policies"] = update_results
                logger.info(f"Retention policy results: {retention_results}")
                logger.info(f"Caching policy results: {caching_results}")
                logger.info(f"Update policy results: {update_results}")
            
            self.migration_report["results"]["metadata"] = metadata_results
            logger.info("Metadata migration completed")
            return True
        
        except Exception as exc:
            logger.error(f"Metadata migration failed: {exc}")
            self.migration_report["results"]["metadata_error"] = str(exc)
            return False
    
    def migrate_data(self) -> bool:
        """
        Migrate historical data from ADX to Fabric.
        
        Returns:
            True if successful
        """
        if not self.adx_client or not self.fabric_client:
            logger.error("Clients not initialized")
            return False
        
        if not self.config.migrate_historical_data:
            logger.info("Historical data migration is disabled")
            return True
        
        try:
            logger.info("=" * 60)
            logger.info("Starting data migration")
            logger.info("=" * 60)
            
            migrator = DataMigrator(
                adx_client=self.adx_client,
                fabric_client=self.fabric_client,
                batch_size=self.config.data_migration.batch_size,
                max_parallel_uploads=self.config.data_migration.max_parallel_uploads,
            )
            
            # Get list of tables from ADX
            extractor = MetadataExtractor(self.adx_client)
            tables = extractor.extract_tables()
            table_names = [t.name for t in tables]
            
            # Migrate data
            data_results = migrator.migrate_all_tables(table_names, self.config.dry_run)
            self.migration_report["results"]["data"] = data_results
            
            logger.info("Data migration completed")
            return True
        
        except Exception as exc:
            logger.error(f"Data migration failed: {exc}")
            self.migration_report["results"]["data_error"] = str(exc)
            return False
    
    def migrate_streaming(self) -> bool:
        """
        Migrate streaming connections from ADX to Fabric.
        
        Returns:
            True if successful
        """
        if not self.fabric_client:
            logger.error("Fabric client not initialized")
            return False
        
        if not self.config.migrate_streaming_connections:
            logger.info("Streaming connection migration is disabled")
            return True
        
        try:
            logger.info("=" * 60)
            logger.info("Starting streaming migration")
            logger.info("=" * 60)
            
            migrator = StreamingMigrator()
            
            # In a real scenario, you would extract streaming connections from
            # actual ADX sources or configuration files
            
            streaming_results = migrator.deploy_to_fabric(
                self.fabric_client,
                self.config.dry_run
            )
            self.migration_report["results"]["streaming"] = streaming_results
            
            logger.info("Streaming migration completed")
            return True
        
        except Exception as exc:
            logger.error(f"Streaming migration failed: {exc}")
            self.migration_report["results"]["streaming_error"] = str(exc)
            return False
    
    def execute_migration(self) -> Dict[str, Any]:
        """
        Execute the complete migration process.
        
        Returns:
            Migration report
        """
        try:
            # Initialize clients
            if not self.initialize_clients():
                return self.migration_report
            
            # Execute migrations
            self.migrate_metadata()
            self.migrate_data()
            self.migrate_streaming()
            
            # Finalize report
            self.migration_report["end_time"] = datetime.now().isoformat()
            duration = (datetime.fromisoformat(self.migration_report["end_time"]) -
                       datetime.fromisoformat(self.migration_report["start_time"]))
            self.migration_report["duration_seconds"] = duration.total_seconds()
            
            # Cleanup
            self.cleanup()
            
            logger.info("=" * 60)
            logger.info("MIGRATION COMPLETED")
            logger.info("=" * 60)
            
            return self.migration_report
        
        except Exception as exc:
            logger.error(f"Migration execution failed: {exc}")
            self.migration_report["error"] = str(exc)
            self.cleanup()
            return self.migration_report
    
    def cleanup(self) -> None:
        """Clean up resources."""
        try:
            if self.adx_client:
                self.adx_client.close()
            if self.fabric_client:
                self.fabric_client.close()
            logger.info("Cleanup completed")
        except Exception as exc:
            logger.warning(f"Error during cleanup: {exc}")
    
    def save_report(self, output_path: Optional[str] = None) -> str:
        """
        Save migration report to file.
        
        Args:
            output_path: Path to save the report (default: reports/migration_<timestamp>.json)
        
        Returns:
            Path where report was saved
        """
        if output_path is None:
            reports_dir = Path("reports")
            reports_dir.mkdir(exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = str(reports_dir / f"migration_{timestamp}.json")
        
        try:
            with open(output_path, "w") as f:
                json.dump(self.migration_report, f, indent=2)
            logger.info(f"Migration report saved to {output_path}")
            return output_path
        except Exception as exc:
            logger.error(f"Failed to save report: {exc}")
            return ""
    
    def __enter__(self):
        """Context manager support."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup."""
        self.cleanup()


def run_migration(
    config: Optional[MigrationConfig] = None,
    save_report_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run the migration process.
    
    Args:
        config: MigrationConfig instance (loads from env if not provided)
        save_report_path: Path to save the migration report
    
    Returns:
        Migration report
    """
    if config is None:
        config = load_config()
    
    with MigrationOrchestrator(config) as orchestrator:
        report = orchestrator.execute_migration()
        
        if save_report_path or not config.dry_run:
            orchestrator.save_report(save_report_path)
        
        return report
