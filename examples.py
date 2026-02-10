"""
Example usage script for ADX to Fabric migration
"""
from src.utils import setup_logger, MigrationConfig, ADXConfig, FabricConfig
from src.adx import ADXClient, MetadataExtractor
from src.fabric import FabricClient, MetadataDeployer
from src.data import DataMigrator, StreamingMigrator
from src.migration import MigrationOrchestrator

# Setup logging
logger = setup_logger(__name__, log_dir="logs")


def example_basic_migration():
    """Example: Basic migration with default configuration."""
    from src.utils import load_config
    from src.migration import run_migration
    
    logger.info("Starting basic migration example...")
    
    # Load configuration from environment
    config = load_config()
    
    # Run migration
    report = run_migration(config)
    
    logger.info(f"Migration completed. Report: {report}")


def example_metadata_only_extraction():
    """Example: Extract metadata from ADX without migrating."""
    logger.info("Starting metadata extraction example...")
    
    # Create ADX client
    adx_client = ADXClient(
        cluster_uri="https://your-cluster.kusto.windows.net",
        database="your_database"
    )
    
    # Extract metadata
    extractor = MetadataExtractor(adx_client)
    
    tables = extractor.extract_tables()
    logger.info(f"Found {len(tables)} tables")
    
    functions = extractor.extract_functions()
    logger.info(f"Found {len(functions)} functions")
    
    materialized_views = extractor.extract_materialized_views()
    logger.info(f"Found {len(materialized_views)} materialized views")
    
    policies = extractor.extract_retention_policies()
    logger.info(f"Found {len(policies)} retention policies")
    
    adx_client.close()


def example_custom_migration():
    """Example: Custom migration configuration."""
    logger.info("Starting custom migration example...")
    
    # Create custom configuration
    config = MigrationConfig(
        adx=ADXConfig(
            cluster_uri="https://your-adx-cluster.kusto.windows.net",
            database="your_database"
        ),
        fabric=FabricConfig(
            workspace_id="your-workspace-uuid",
            cluster_uri="https://your-fabric-cluster.kusto.windows.net",
            database="your_eventhouse"
        ),
        # Custom migration options
        migrate_tables=True,
        migrate_functions=True,
        migrate_materialized_views=True,
        migrate_policies=True,
        migrate_historical_data=False,  # Skip data migration
        migrate_streaming_connections=True,
        dry_run=True,  # Test mode
    )
    
    # Execute migration
    orchestrator = MigrationOrchestrator(config)
    report = orchestrator.execute_migration()
    orchestrator.save_report("custom_migration_report.json")
    
    logger.info(f"Migration completed: {report}")


def example_streaming_setup():
    """Example: Configure streaming connections."""
    logger.info("Starting streaming configuration example...")
    
    # Create streaming migrator
    migrator = StreamingMigrator()
    
    # Add Event Hub connection
    migrator.add_event_hub_connection(
        name="production_events",
        connection_string="Endpoint=sb://my-namespace.servicebus.windows.net/;...",
        consumer_group="$Default",
        event_hub_name="myeventhub"
    )
    
    # Add IoT Hub connection
    migrator.add_iot_hub_connection(
        name="iot_data",
        connection_string="HostName=my-iothub.azure-devices.net;...",
        consumer_group="$Default"
    )
    
    # Enable streaming ingestion
    migrator.enable_streaming_ingestion("Events", data_format="json")
    migrator.enable_streaming_ingestion("SensorData", data_format="json")
    
    # Export configuration
    config = migrator.export_connections()
    logger.info(f"Streaming configuration: {config}")
    
    # Deploy to Fabric
    fabric_client = FabricClient(
        cluster_uri="https://your-fabric-cluster.kusto.windows.net",
        database="your_eventhouse",
        workspace_id="your-workspace-uuid"
    )
    
    results = migrator.deploy_to_fabric(fabric_client, dry_run=True)
    logger.info(f"Deployment results: {results}")
    
    fabric_client.close()


def example_data_migration():
    """Example: Migrate specific tables with data."""
    logger.info("Starting data migration example...")
    
    # Create clients
    adx_client = ADXClient(
        cluster_uri="https://your-adx-cluster.kusto.windows.net",
        database="your_database"
    )
    
    fabric_client = FabricClient(
        cluster_uri="https://your-fabric-cluster.kusto.windows.net",
        database="your_eventhouse",
        workspace_id="your-workspace-uuid"
    )
    
    # Create data migrator
    migrator = DataMigrator(
        adx_client=adx_client,
        fabric_client=fabric_client,
        batch_size=50000,
        max_parallel_uploads=4
    )
    
    # Migrate specific tables
    tables_to_migrate = ["Events", "Logs", "Metrics"]
    results = migrator.migrate_all_tables(tables_to_migrate, dry_run=True)
    
    logger.info(f"Data migration results: {results}")
    
    # Cleanup
    adx_client.close()
    fabric_client.close()


def example_metadata_deployment():
    """Example: Deploy extracted metadata to Fabric."""
    logger.info("Starting metadata deployment example...")
    
    # Extract from ADX
    adx_client = ADXClient(
        cluster_uri="https://your-adx-cluster.kusto.windows.net",
        database="your_database"
    )
    
    extractor = MetadataExtractor(adx_client)
    tables = extractor.extract_tables()
    functions = extractor.extract_functions()
    materialized_views = extractor.extract_materialized_views()
    retention_policies = extractor.extract_retention_policies()
    
    adx_client.close()
    
    # Deploy to Fabric
    fabric_client = FabricClient(
        cluster_uri="https://your-fabric-cluster.kusto.windows.net",
        database="your_eventhouse",
        workspace_id="your-workspace-uuid"
    )
    
    deployer = MetadataDeployer(fabric_client)
    
    # Deploy each component
    table_results = deployer.deploy_tables(tables, dry_run=True)
    logger.info(f"Tables: {table_results}")
    
    function_results = deployer.deploy_functions(functions, dry_run=True)
    logger.info(f"Functions: {function_results}")
    
    view_results = deployer.deploy_materialized_views(materialized_views, dry_run=True)
    logger.info(f"Materialized views: {view_results}")
    
    policy_results = deployer.deploy_policies(retention_policies, dry_run=True)
    logger.info(f"Policies: {policy_results}")
    
    fabric_client.close()


if __name__ == "__main__":
    import sys
    
    examples = {
        "basic": example_basic_migration,
        "extract": example_metadata_only_extraction,
        "custom": example_custom_migration,
        "streaming": example_streaming_setup,
        "data": example_data_migration,
        "deploy": example_metadata_deployment,
    }
    
    if len(sys.argv) > 1 and sys.argv[1] in examples:
        examples[sys.argv[1]]()
    else:
        logger.info("Available examples:")
        for name in examples.keys():
            logger.info(f"  python examples.py {name}")
