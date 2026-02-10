# ADX to Fabric Eventhouse Migration Tool

A comprehensive Python application for migrating Azure Data Explorer (ADX/Kusto) metadata to Microsoft Fabric Eventhouse, including tables, functions, materialized views, and policies.

## 🚀 Quick Start - GUI Application

**The easiest way to migrate metadata is through the graphical interface:**

### Windows Users
1. Double-click `launch.bat` (or `launch.ps1`)
2. The application will automatically install dependencies and launch
3. Fill in your cluster details in the blue interface
4. Click "Start Migration"
5. Watch the metadata migration progress in real-time!

**The GUI uses conflict-free commands:**
- `.create-merge` for tables (safe to re-run)
- `.create-or-alter` for functions and materialized views (safe to re-run)

**See [GUI_README.md](GUI_README.md) for detailed GUI instructions.**

### Command-Line Interface
For metadata migration via CLI:
```bash
python main.py --metadata-only  # Migrate metadata only (recommended)
```

## Features

### Metadata Migration
- **Tables**: Full table schema with columns and data types
- **Functions**: Kusto Query Language (KQL) functions
- **Materialized Views**: Pre-aggregated data views
- **Policies**: 
  - Retention policies (soft delete and archive)
  - Caching policies (hot/warm storage)

### Data Migration
- **Streaming Data Export**: Batch-based historical data migration
- **Batch Processing**: Configurable batch sizes for optimal performance
- **Error Handling**: Retry logic and comprehensive error tracking
- **Progress Tracking**: Real-time migration status updates

### Streaming Connections
- **Event Hub Integration**: Migrate Event Hub streaming connections
- **IoT Hub Integration**: Migrate IoT Hub streaming connections
- **Streaming Ingestion Policies**: Configure streaming for target tables

## Project Structure

```
.
├── main.py                      # Main entry point
├── requirements.txt             # Python dependencies
├── config/                      # Configuration files
├── logs/                        # Application logs
├── reports/                     # Migration reports
└── src/
    ├── adx/                     # Azure Data Explorer client
    │   ├── client.py           # ADX Kusto client
    │   ├── metadata.py         # Metadata extraction
    │   └── __init__.py
    ├── fabric/                  # Fabric Eventhouse client
    │   ├── client.py           # Fabric client
    │   ├── metadata.py         # Metadata deployment
    │   └── __init__.py
    ├── data/                    # Data and streaming migration
    │   ├── migration.py        # Data migration logic
    │   ├── streaming.py        # Streaming configuration
    │   └── __init__.py
    ├── migration/               # Migration orchestration
    │   ├── orchestrator.py     # Main migration logic
    │   └── __init__.py
    └── utils/                   # Utilities
        ├── config.py           # Configuration management
        ├── logger.py           # Logging setup
        ├── exceptions.py       # Custom exceptions
        └── __init__.py
```

## Installation

### Prerequisites
- Python 3.8 or higher
- Azure CLI configured with appropriate credentials
- Access to both ADX cluster and Fabric workspace

### Setup

1. Clone the repository:
```bash
git clone <repo-url>
cd Migration
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/Scripts/activate  # On Windows
# or
source venv/bin/activate      # On Linux/Mac
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your Azure credentials
```

## Configuration

### Environment Variables

```bash
# Azure Data Explorer (Source)
ADX_CLUSTER_URI=https://mycluster.westus.kusto.windows.net    # ADX cluster URI
ADX_DATABASE=mydb                                               # Database name

# Fabric Eventhouse (Destination)
FABRIC_WORKSPACE_ID=<workspace-uuid>                            # Fabric workspace ID
FABRIC_CLUSTER_URI=https://fabric-cluster.kusto.windows.net    # Fabric cluster URI
FABRIC_DATABASE=eventhouse_name                                 # Optional: defaults to first eventhouse

# Authentication
AZURE_TENANT_ID=<tenant-id>                                    # Azure tenant ID
AZURE_CLIENT_ID=<client-id>                                    # Service principal ID (optional)
AZURE_CLIENT_SECRET=<client-secret>                            # Service principal secret (optional)

# Streaming Configuration
EVENTHUB_CONNECTION_STRING=<connection-string>                # Event Hub connection (optional)
USE_MANAGED_IDENTITY=false                                     # Use managed identity for auth

# Migration Settings
MIGRATION_BATCH_SIZE=10000                                      # Records per batch
MIGRATION_MAX_PARALLEL=4                                        # Parallel upload threads
```

## Usage

### Basic Migration
```bash
python main.py
```

### Dry Run (Preview Changes)
```bash
python main.py --dry-run
```

### Metadata Only
```bash
python main.py --metadata-only
```

### Data Only
```bash
python main.py --data-only
```

### Streaming Only
```bash
python main.py --streaming-only
```

### Custom Log Level
```bash
python main.py --log-level DEBUG
```

### Custom Report Path
```bash
python main.py --report-path ./custom_report.json
```

## API Usage

You can also use the migration tool programmatically:

```python
from src.utils import load_config
from src.migration import run_migration

# Load configuration from environment
config = load_config()

# Run migration
report = run_migration(config)

# Access results
print(report["results"])
```

### Custom Configuration

```python
from src.utils import MigrationConfig, ADXConfig, FabricConfig
from src.migration import MigrationOrchestrator

# Create custom configuration
config = MigrationConfig(
    adx=ADXConfig(
        cluster_uri="https://cluster.kusto.windows.net",
        database="mydb"
    ),
    fabric=FabricConfig(
        workspace_id="<workspace-id>",
        cluster_uri="https://fabric-cluster.kusto.windows.net"
    ),
    migrate_tables=True,
    migrate_functions=True,
    migrate_materialized_views=True,
    migrate_policies=True,
    migrate_historical_data=True,
    migrate_streaming_connections=True,
    dry_run=False
)

# Execute migration
orchestrator = MigrationOrchestrator(config)
report = orchestrator.execute_migration()
orchestrator.save_report()
```

## Migration Report

After each migration, a detailed JSON report is generated in the `reports/` directory:

```json
{
  "start_time": "2024-01-15T10:30:00.000000",
  "end_time": "2024-01-15T10:45:30.123456",
  "duration_seconds": 930.123,
  "config": {
    "migrate_tables": true,
    "migrate_functions": true,
    "migrate_materialized_views": true,
    "migrate_policies": true,
    "migrate_historical_data": true,
    "migrate_streaming_connections": true,
    "dry_run": false
  },
  "results": {
    "metadata": {
      "tables": { "table1": true, "table2": false },
      "functions": { "func1": true },
      "materialized_views": { "mv1": true },
      "retention_policies": { ... },
      "caching_policies": { ... }
    },
    "data": {
      "table1": { "migrated": 1000000, "failed": 0 },
      "table2": { "migrated": 500000, "failed": 100 }
    },
    "streaming": {
      "eventhub_connection_1": true,
      "iot_hub_connection_1": true
    }
  }
}
```

## Logging

Application logs are written to:
- **Console**: Colored output for easy monitoring
- **File**: Detailed logs in `logs/` directory with rotation

Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL

## Error Handling

The tool includes comprehensive error handling:
- Graceful failure recovery with retry logic
- Detailed error messages in logs and reports
- Continuation on partial failures
- Transaction safety with dry-run mode

## Advanced Features

### Batch Configuration
Customize migration behavior:

```python
config.data_migration.batch_size = 50000
config.data_migration.max_parallel_uploads = 8
config.data_migration.timeout_seconds = 7200
config.data_migration.retry_attempts = 5
```

### Streaming Connections
```python
from src.data import StreamingMigrator

migrator = StreamingMigrator()
migrator.add_event_hub_connection(
    name="my_eventhub",
    connection_string="Endpoint=...",
    consumer_group="$Default"
)
migrator.enable_streaming_ingestion("MyTable", data_format="json")
```

### Custom Metadata Extraction
```python
from src.adx import ADXClient, MetadataExtractor

with ADXClient(cluster_uri="...", database="...") as client:
    extractor = MetadataExtractor(client)
    tables = extractor.extract_tables()
    functions = extractor.extract_functions()
    policies = extractor.extract_retention_policies()
```

## Troubleshooting

### Authentication Errors
- Verify Azure credentials: `az login`
- Check tenant ID: `az account show --query tenantId`
- Ensure service principal has required permissions

### Connection Errors
- Verify cluster URIs are correct and accessible
- Check firewall rules allow access
- Confirm workspace ID is valid

### Migration Failures
- Run with `--dry-run` first to identify issues
- Check logs in `logs/` directory
- Review migration report for detailed error messages
- Ensure ADX and Fabric databases have compatible schema

## Performance Tuning

For large datasets:

```python
# Increase batch size for faster migration
config.data_migration.batch_size = 100000

# Increase parallel uploads
config.data_migration.max_parallel_uploads = 8

# Increase timeout for long-running operations
config.data_migration.timeout_seconds = 7200
```

## Security

- Credentials are read from environment variables (not hardcoded)
- Supports Azure Managed Identity for credential-less authentication
- Connection strings are not logged or exposed
- Use service principals with minimal required permissions

## Support

For issues or questions:
1. Check logs in `logs/` directory
2. Review migration reports
3. Consult troubleshooting section above
4. Check Azure Data Explorer and Fabric documentation

## License

[Add license information]

## Contributing

[Add contribution guidelines]
