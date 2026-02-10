# Testing Guide for ADX to Fabric Migration

## Unit Tests

### Setup Test Environment

```bash
# Create test virtual environment
python -m venv test_venv
source test_venv/Scripts/activate  # Windows
source test_venv/bin/activate      # Linux/Mac

# Install test dependencies
pip install -r requirements.txt
pip install pytest pytest-cov pytest-mock
```

### Test Configuration

Save as `tests/conftest.py`:

```python
import pytest
from src.utils import ADXConfig, FabricConfig, MigrationConfig


@pytest.fixture
def mock_adx_config():
    return ADXConfig(
        cluster_uri="https://test-cluster.kusto.windows.net",
        database="test_db"
    )


@pytest.fixture
def mock_fabric_config():
    return FabricConfig(
        workspace_id="test-workspace-id",
        cluster_uri="https://test-fabric.kusto.windows.net"
    )


@pytest.fixture
def mock_migration_config(mock_adx_config, mock_fabric_config):
    return MigrationConfig(
        adx=mock_adx_config,
        fabric=mock_fabric_config,
        dry_run=True
    )
```

### Test Examples

#### Test Configuration Loading

```python
# tests/test_config.py
import pytest
from src.utils import load_config, ConfigurationException


def test_config_loads_from_env():
    config = load_config()
    assert config.adx.cluster_uri is not None
    assert config.fabric.workspace_id is not None


def test_config_validates_required_fields():
    from src.utils import ADXConfig
    
    with pytest.raises(ValueError):
        config = ADXConfig(cluster_uri="", database="")
        config.validate()
```

#### Test ADX Client

```python
# tests/test_adx_client.py
from unittest.mock import Mock, patch
from src.adx import ADXClient


@patch("src.adx.client.KustoClient")
def test_adx_client_initialization(mock_kusto):
    client = ADXClient(
        cluster_uri="https://test.kusto.windows.net",
        database="test_db"
    )
    assert client.cluster_uri == "https://test.kusto.windows.net"
    assert client.database == "test_db"
    mock_kusto.assert_called_once()


@patch("src.adx.client.KustoClient")
def test_execute_query(mock_kusto):
    client = ADXClient(
        cluster_uri="https://test.kusto.windows.net",
        database="test_db"
    )
    
    # Mock response
    mock_response = Mock()
    mock_client = Mock()
    mock_client.execute.return_value = mock_response
    
    # Execute query
    result = client.execute_query("TestTable")
    
    # Assertions
    mock_client.execute.assert_called_once()
```

#### Test Metadata Extraction

```python
# tests/test_metadata_extraction.py
from unittest.mock import Mock
from src.adx import MetadataExtractor, TableMetadata


def test_extract_tables(mock_adx_client):
    """Test table metadata extraction"""
    # Mock response
    tables_data = [
        {"TableName": "Table1"},
        {"TableName": "Table2"}
    ]
    schema_data = [
        {"ColumnName": "col1", "ColumnType": "string"},
        {"ColumnName": "col2", "ColumnType": "long"}
    ]
    
    mock_adx_client.execute_management_command.side_effect = [
        tables_data,
        schema_data,
        schema_data
    ]
    
    extractor = MetadataExtractor(mock_adx_client)
    tables = extractor.extract_tables()
    
    assert len(tables) >= 1
    assert all(isinstance(t, TableMetadata) for t in tables)
```

#### Test Data Migration

```python
# tests/test_data_migration.py
import pandas as pd
from unittest.mock import Mock
from src.data import DataMigrator


def test_stream_table_data(mock_adx_client, mock_fabric_client):
    """Test data streaming"""
    # Mock ADX response
    test_data = pd.DataFrame({
        'col1': [1, 2, 3],
        'col2': ['a', 'b', 'c']
    })
    
    mock_adx_client.execute_query_to_dataframe.return_value = test_data
    
    migrator = DataMigrator(
        adx_client=mock_adx_client,
        fabric_client=mock_fabric_client,
        batch_size=100
    )
    
    batches = list(migrator.stream_table_data("TestTable"))
    
    assert len(batches) > 0
    assert all(isinstance(b, pd.DataFrame) for b in batches)
```

## Integration Tests

### Test Against Test Cluster

```python
# tests/integration/test_with_test_cluster.py
import pytest
from src.adx import ADXClient, MetadataExtractor


@pytest.mark.integration
def test_real_cluster_connection(adx_config):
    """Test connection to real test cluster"""
    with ADXClient(
        cluster_uri=adx_config.cluster_uri,
        database=adx_config.database
    ) as client:
        # Simple diagnostic query
        response = client.execute_query(".show version")
        assert response is not None


@pytest.mark.integration
def test_metadata_extraction_smoke(adx_config):
    """Smoke test of metadata extraction"""
    with ADXClient(
        cluster_uri=adx_config.cluster_uri,
        database=adx_config.database
    ) as client:
        extractor = MetadataExtractor(client)
        
        # Should not raise
        tables = extractor.extract_tables()
        
        # Should return list
        assert isinstance(tables, list)
```

## Performance Tests

```python
# tests/perf/test_performance.py
import pytest
import time
from src.data import DataMigrator


@pytest.mark.perf
def test_batch_processing_speed(large_dataframe):
    """Test data migration throughput"""
    migrator = DataMigrator(
        adx_client=mock_adx_client,
        fabric_client=mock_fabric_client
    )
    
    start = time.time()
    
    # Process 1M rows in batches of 10K
    for batch in range(100):
        migrator.ingest_data_to_table("TestTable", large_dataframe)
    
    elapsed = time.time() - start
    
    # Assert minimum throughput (adjust based on requirements)
    assert elapsed < 60, f"Batch processing took {elapsed}s (expected < 60s)"


@pytest.mark.perf
def test_memory_usage(large_dataframe):
    """Test memory efficiency"""
    import tracemalloc
    
    tracemalloc.start()
    
    # Process data
    # ...
    
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    # Assert memory stays under limit
    assert peak / 1024 / 1024 < 500, f"Peak memory: {peak/1024/1024}MB (expected < 500MB)"
```

## End-to-End Tests

```bash
# tests/e2e/README.md

# End-to-End Migration Test

## Prerequisites
- Both test ADX and Fabric clusters available
- Test data set up in ADX
- Network access to both clusters

## Test Data Setup
1. Create test tables in ADX
2. Populate with sample data
3. Create sample functions and policies

## Test Execution
python -m pytest tests/e2e/ -v -s --tb=short

## Validation
- Verify tables created in Fabric
- Validate row counts match
- Check functions deployed
- Verify policies applied
```

## Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_config.py

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test class
pytest tests/test_adx_client.py::TestADXClient

# Run with markers
pytest -m integration
pytest -m perf
pytest -m "not slow"

# Run with verbose output
pytest -v -s

# Run and stop on first failure
pytest -x

# Run last N failed tests
pytest --lf
pytest --ff

# Run in parallel
pytest -n auto
```

## Continuous Integration

### GitHub Actions Example

```yaml
# .github/workflows/tests.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    strategy:
      matrix:
        python-version: [3.8, 3.9, '3.10', 3.11]
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: Run tests
      run: pytest --cov=src
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

## Test Coverage

```bash
# Generate coverage report
pytest --cov=src --cov-report=html

# View report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows

# Check minimum coverage
pytest --cov=src --cov-fail-under=80
```

## Test Troubleshooting

### Test Timeouts
```bash
# Increase timeout
pytest --timeout=300

# Mark specific test as slow
@pytest.mark.slow
def test_long_migration():
    # ...
```

### Mock Issues
```python
# Proper mock path
@patch('src.adx.client.KustoClient')  # Patch where it's USED
# NOT where it's DEFINED
```

### Test Data
```python
# Use fixtures for test data
@pytest.fixture
def sample_table():
    return TableMetadata(
        name="TestTable",
        database="test_db",
        columns=[...],
        properties={...}
    )

def test_deployment(sample_table):
    # Use sample_table
```

## Manual Testing Checklist

- [ ] Can authenticate with ADX
- [ ] Can authenticate with Fabric
- [ ] Can extract metadata
- [ ] Can deploy metadata
- [ ] Can stream table data
- [ ] Dry-run produces no changes
- [ ] Logs appear in logs/ directory
- [ ] Report generated after migration
- [ ] Configuration validation works
- [ ] Error handling graceful
- [ ] Retry logic functions
- [ ] Parallel uploads work
- [ ] Large datasets handled
- [ ] Streaming connections deploy
- [ ] All policies applied correctly
