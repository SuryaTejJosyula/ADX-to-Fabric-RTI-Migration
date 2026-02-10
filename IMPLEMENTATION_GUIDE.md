# ADX to Fabric Migration - Implementation Guide

## Overview

This guide provides detailed information about implementing a comprehensive Azure Data Explorer (ADX) to Microsoft Fabric Eventhouse migration solution.

## Architecture

The migration tool is built with a modular architecture:

### Core Components

```
┌─────────────────────────────────────────────────────────┐
│           Migration Orchestrator                          │
│  (Coordinates all stages of the migration)              │
└─────────────┬───────────────────────────────────────────┘
              │
    ┌─────────┼──────────┬──────────────┐
    │         │          │              │
    ▼         ▼          ▼              ▼
┌────────┐ ┌──────┐ ┌────────┐ ┌────────────┐
│Content │ │Data  │ │Metadata│ │ Streaming  │
│Manager │ │Extraction          │ Migration  │
│        │ │      │ │Deploy   │ │            │
└────┬───┘ └──┬───┘ └───┬────┘ └────┬───────┘
     │        │         │            │
     └────────┼─────────┼────────────┘
              │         │
          ┌───▼─────────▼────┐
          │   ADX Client     │
          │  Fabric Client   │
          └──────────────────┘
```

### Module Responsibilities

#### `src/adx/` - Azure Data Explorer
- **client.py**: KustoClient wrapper with authentication
- **metadata.py**: Metadata extraction (tables, functions, views, policies)

#### `src/fabric/` - Fabric Eventhouse
- **client.py**: Fabric cluster client
- **metadata.py**: Metadata deployment to Fabric

#### `src/data/` - Data Migration
- **migration.py**: Historical data migration with batching
- **streaming.py**: Streaming connection configuration

#### `src/migration/` - Orchestration
- **orchestrator.py**: Main migration coordination and reporting

#### `src/utils/` - Utilities
- **config.py**: Configuration management
- **logger.py**: Logging setup
- **exceptions.py**: Custom exceptions

## Implementation Details

### Metadata Extraction

#### Tables
```python
# Extracts:
# - Table names and schemas
# - Column definitions with data types
# - Table properties

query = ".show tables"
schema_query = ".show table [TableName] schema"
```

#### Functions
```python
# Extracts:
# - Function names and parameters
# - Function body (KQL code)
# - Function metadata

query = ".show functions"
show_query = ".show function [FunctionName]"
```

#### Materialized Views
```python
# Extracts:
# - View names and source tables
# - Aggregation queries
# - View metadata

query = ".show materialized-views"
```

#### Policies
```python
# Retention Policies
retention_db = ".show database retention policy"
retention_table = ".show table [TableName] retention policy"

# Caching Policies
caching_db = ".show database caching policy"
caching_table = ".show table [TableName] caching policy"
```

### Data Migration Strategy

#### Batch Processing
```
Total Rows: 1,000,000
Batch Size: 10,000

Create Query: SELECT * | skip 0 | take 10000
Download to DataFrame
Ingest into Fabric
Repeat until all rows processed
```

#### Streaming
```python
# Stream table data in chunks
for batch_df in stream_table_data(table_name):
    ingest_data_to_table(target_table, batch_df)
```

### Streaming Connections

#### Event Hub Setup
```
Event Hub Namespace
  └── Event Hub Entity
        └── Consumer Groups ($Default, custom)
              └── Eventhub Sharing Access Policy
                    └── Connection String
                          └── Shared Key Authentication
```

#### IoT Hub Setup
```
IoT Hub Instance
  └── Shared Access Policy
        └── IoT Hub Hostname & Key
              └── Connection String
                    └── Device Telemetry Ingestion
```

## Migration Phases

### Phase 1: Metadata Migration
**Duration**: Fast (seconds to minutes)

```
Extract from ADX → Deploy to Fabric
├── Tables (schema)
├── Functions (KQL code)
├── Materialized Views
└── Policies (retention, caching)

Output: Table/function definitions in target database
```

### Phase 2: Data Migration
**Duration**: Depends on data volume (hours for large datasets)

```
Extract from ADX → Ingest into Fabric
├── Stream in batches
├── Error handling & retries
├── Progress tracking
└── Row count verification

Output: Historical data in Fabric tables
```

### Phase 3: Streaming Setup
**Duration**: Quick (minutes)

```
Configure Connections → Deploy to Fabric
├── Event Hub connections
├── IoT Hub connections
├── Streaming ingestion policies
└── Data format mappings

Output: Real-time data ingestion pipeline configured
```

## Configuration Management

### Environment Variables

The tool uses a hierarchical configuration system:

```python
MigrationConfig
├── ADXConfig (source)
│   ├── cluster_uri
│   ├── database
│   └── authentication credentials
├── FabricConfig (destination)
│   ├── workspace_id
│   ├── cluster_uri
│   └── database
├── DataMigrationConfig
│   ├── batch_size
│   ├── max_parallel_uploads
│   └── retry_attempts
├── StreamingConfig
│   ├── event_hub_connection_string
│   └── managed_identity_enabled
└── Migration Options
    ├── migrate_tables
    ├── migrate_functions
    ├── migrate_materialized_views
    ├── migrate_policies
    ├── migrate_historical_data
    ├── migrate_streaming_connections
    ├── dry_run
    └── log_level
```

### Configuration Loading Priority

1. Environment variables (.env file)
2. System environment
3. Default values
4. CLI argument overrides

## Authentication

### Supported Methods

#### 1. DefaultAzureCredential (Recommended)
```python
# Checks credentials in order:
# 1. Environment variables (AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_CLIENT_SECRET)
# 2. Azure CLI (az login)
# 3. Managed Identity (for Azure VMs, App Service, etc.)
# 4. Interactive browser login
```

#### 2. Service Principal
```python
ClientSecretCredential(
    tenant_id=env["AZURE_TENANT_ID"],
    client_id=env["AZURE_CLIENT_ID"],
    client_secret=env["AZURE_CLIENT_SECRET"]
)
```

#### 3. Managed Identity
```python
# Automatically used by DefaultAzureCredential
# when running in Azure services
ManagedIdentityCredential()
```

## Error Handling

### Retry Strategy
```
Attempt 1 → Failure
  └─→ Wait (exponential backoff)
        └─→ Attempt 2 → Failure
              └─→ Wait (longer delay)
                    └─→ Attempt 3 → Failure
                          └─→ LOG ERROR
```

### Graceful Degradation
```
Migration Execution
├── Metadata: If ANY table fails
│   └─→ Log error, continue with next
├── Data: If ANY batch fails
│   └─→ Log error, continue with next table
└── Streaming: If ANY connection fails
    └─→ Log error, continue with next connection

Result: Partial success reported in migration report
```

## Performance Optimization

### Batch Size Tuning
```
Small Batches (1K-5K)
  ✓ Lower memory usage
  ✓ More network calls
  ✗ Slower overall

Large Batches (50K-100K)
  ✓ Faster throughput
  ✗ Higher memory usage
  ✗ Longer timeout risk

Recommended: 10K-50K depending on row width
```

### Parallel Processing
```
Sequential (max_parallel = 1)
  - Simpler, lower resource usage
  - Slower

Parallel (max_parallel = 4-8)
  - Faster migration
  - Higher resource usage
  - Risk of rate limiting

Recommended: 4-8 based on cluster tier
```

## Monitoring & Reporting

### Log Files
```
logs/
├── __name__.log          # Main log file
└── __name__.log.1        # Rotated backup (10MB chunks)
```

### Migration Report
```
reports/
└── migration_YYYYMMDD_HHMMSS.json
    ├── start_time: ISO format
    ├── end_time: ISO format
    ├── duration_seconds: float
    ├── config: migration settings used
    └── results: detailed outcomes
        ├── metadata: table/function results
        ├── data: per-table row counts
        └── streaming: connection status
```

## Common Issues & Solutions

### Issue: Authentication Failures
**Cause**: Invalid credentials or permissions
**Solution**:
```bash
# Verify Azure CLI
az login
az account show

# Check application permissions
az role assignment list --all --query "[?principalName=='<app-id>']"
```

### Issue: Cluster Connection Timeout
**Cause**: Network issues or invalid URI
**Solution**:
```bash
# Verify connectivity
curl https://your-cluster.kusto.windows.net

# Check firewall rules
# Confirm cluster URI format
```

### Issue: Data Migration Stalls
**Cause**: Too large batches or timeout
**Solution**:
```python
# Reduce batch size
config.data_migration.batch_size = 5000

# Increase timeout
config.data_migration.timeout_seconds = 7200

# Increase retry attempts
config.data_migration.retry_attempts = 5
```

### Issue: Out of Memory
**Cause**: Too large batches
**Solution**:
```python
# Reduce batch and parallel settings
config.data_migration.batch_size = 5000
config.data_migration.max_parallel_uploads = 2
```

## Best Practices

### Pre-Migration
1. ✓ Test with small dataset first
2. ✓ Verify cluster connectivity
3. ✓ Check available disk space
4. ✓ Plan maintenance window
5. ✓ Backup ADX database

### During Migration
1. ✓ Monitor logs continuously
2. ✓ Use --dry-run first
3. ✓ Start with metadata only
4. ✓ Then migrate data
5. ✓ Finally configure streaming

### Post-Migration
1. ✓ Verify data completeness
2. ✓ Validate row counts
3. ✓ Test queries and functions
4. ✓ Review migration report
5. ✓ Monitor Fabric cluster

## Advanced Scenarios

### Incremental Migration
```python
# Migrate only new tables
config.migrate_tables = True
config.migrate_historical_data = False

# Run periodically for new tables
```

### Parallel Multi-Database Migration
```python
from concurrent.futures import ThreadPoolExecutor

databases = ["db1", "db2", "db3"]

with ThreadPoolExecutor(max_workers=3) as executor:
    executor.map(migrate_database, databases)
```

### Custom Transformation
```python
# During data migration:
for batch_df in stream_table_data(table_name):
    # Transform data
    batch_df['timestamp'] = pd.to_datetime(batch_df['timestamp'])
    batch_df['normalized_value'] = batch_df['value'] / 100
    
    # Ingest
    ingest_data_to_table(target_table, batch_df)
```

## Security Considerations

1. **Never log credentials**
   - Exception raised if credentials in logs

2. **Use environment variables**
   - Keep secrets in .env (git-ignored)

3. **Manage Identity preferred**
   - Reduces credential management overhead

4. **Least privilege access**
   - Limit service principal permissions

5. **Encrypted connections**
   - All communications over HTTPS/TLS

## References

- [Azure Kusto (Data Explorer) Documentation](https://docs.microsoft.com/azure/data-explorer/)
- [Microsoft Fabric Eventhouse](https://docs.microsoft.com/fabric/onelake/eventhouse/)
- [Azure Identity Python SDK](https://github.com/Azure/azure-sdk-for-python/tree/main/sdk/identity)
- [KQL Query Language](https://docs.microsoft.com/azure/data-explorer/kusto/query/)
