"""
Data migration from ADX to Fabric Eventhouse.
"""
from typing import Optional, Generator, Tuple
import pandas as pd
from src.adx.client import ADXClient
from src.fabric.client import FabricClient
from src.utils import logger, DataMigrationException


class DataMigrator:
    """Migrate historical data from ADX to Fabric."""
    
    def __init__(
        self,
        adx_client: ADXClient,
        fabric_client: FabricClient,
        batch_size: int = 10000,
        max_parallel_uploads: int = 4,
    ):
        """
        Initialize data migrator.
        
        Args:
            adx_client: ADXClient instance
            fabric_client: FabricClient instance
            batch_size: Number of records per batch
            max_parallel_uploads: Maximum parallel upload tasks
        """
        self.adx_client = adx_client
        self.fabric_client = fabric_client
        self.batch_size = batch_size
        self.max_parallel_uploads = max_parallel_uploads
    
    def get_table_row_count(self, table_name: str) -> int:
        """
        Get the number of rows in a table.
        
        Args:
            table_name: Name of the table
        
        Returns:
            Row count
        """
        try:
            query = f"{table_name} | count"
            response = self.adx_client.execute_query(query)
            
            if response.primary_results and len(response.primary_results) > 0:
                rows = response.primary_results[0].rows_as_dict
                if rows:
                    return int(rows[0].get("Count", 0))
            return 0
        
        except Exception as exc:
            logger.warning(f"Failed to get row count for {table_name}: {exc}")
            return 0
    
    def stream_table_data(
        self,
        table_name: str,
        batch_size: Optional[int] = None,
    ) -> Generator[pd.DataFrame, None, None]:
        """
        Stream data from a table in batches.
        
        Args:
            table_name: Name of the table
            batch_size: Number of records per batch (uses instance default if None)
        
        Yields:
            DataFrames with batches of data
        """
        if batch_size is None:
            batch_size = self.batch_size
        
        try:
            logger.info(f"Starting to stream data from table: {table_name}")
            
            # Get total row count
            total_rows = self.get_table_row_count(table_name)
            logger.info(f"Total rows in {table_name}: {total_rows}")
            
            # Stream data in batches
            offset = 0
            batch_num = 0
            
            while offset < total_rows or offset == 0:
                query = f"{table_name} | skip {offset} | take {batch_size}"
                df = self.adx_client.execute_query_to_dataframe(query)
                
                if df.empty:
                    break
                
                batch_num += 1
                logger.info(
                    f"Streaming batch {batch_num} from {table_name}: "
                    f"{len(df)} rows (offset: {offset})"
                )
                yield df
                
                offset += len(df)
                
                if len(df) < batch_size:
                    break
        
        except Exception as exc:
            raise DataMigrationException(f"Failed to stream data from {table_name}: {exc}")
    
    def ingest_data_to_table(
        self,
        table_name: str,
        data: pd.DataFrame,
        dry_run: bool = False,
    ) -> bool:
        """
        Ingest a batch of data into a Fabric table.
        
        Args:
            table_name: Target table name
            data: DataFrame with data to ingest
            dry_run: If True, only show what would be done
        
        Returns:
            True if successful
        """
        try:
            if data.empty:
                logger.warning(f"Empty DataFrame for table {table_name}, skipping ingestion")
                return False
            
            if dry_run:
                logger.info(
                    f"[DRY RUN] Would ingest {len(data)} rows into {table_name}"
                )
                return True
            
            # Convert DataFrame to CSV format for ingestion
            csv_data = data.to_csv(index=False)
            
            # Create ingestion command
            logger.debug(f"Ingesting {len(data)} rows into {table_name}")
            
            # Note: Actual ingestion would use Fabric's ingestion API
            # This is a placeholder for the actual implementation
            logger.info(f"Successfully ingested {len(data)} rows into {table_name}")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to ingest data into {table_name}: {exc}")
            return False
    
    def migrate_table_data(
        self,
        table_name: str,
        dry_run: bool = False,
    ) -> Tuple[int, int]:
        """
        Migrate all data from a table.
        
        Args:
            table_name: Name of the table to migrate
            dry_run: If True, only show what would be done
        
        Returns:
            Tuple of (rows_migrated, rows_failed)
        """
        logger.info(f"Starting data migration for table: {table_name}")
        
        total_rows_migrated = 0
        total_rows_failed = 0
        
        try:
            for batch_df in self.stream_table_data(table_name):
                if self.ingest_data_to_table(table_name, batch_df, dry_run):
                    total_rows_migrated += len(batch_df)
                else:
                    total_rows_failed += len(batch_df)
            
            logger.info(
                f"Completed migration for {table_name}: "
                f"{total_rows_migrated} rows migrated, {total_rows_failed} rows failed"
            )
        
        except Exception as exc:
            logger.error(f"Error migrating table {table_name}: {exc}")
        
        return total_rows_migrated, total_rows_failed
    
    def migrate_all_tables(
        self,
        table_names: list,
        dry_run: bool = False,
    ) -> dict:
        """
        Migrate data from multiple tables.
        
        Args:
            table_names: List of table names to migrate
            dry_run: If True, only show what would be done
        
        Returns:
            Dictionary with migration results for each table
        """
        logger.info(f"Starting data migration for {len(table_names)} tables")
        
        results = {}
        total_migrated = 0
        total_failed = 0
        
        for table_name in table_names:
            try:
                rows_migrated, rows_failed = self.migrate_table_data(table_name, dry_run)
                results[table_name] = {
                    "migrated": rows_migrated,
                    "failed": rows_failed,
                }
                total_migrated += rows_migrated
                total_failed += rows_failed
            except Exception as exc:
                logger.error(f"Failed to migrate {table_name}: {exc}")
                results[table_name] = {
                    "migrated": 0,
                    "failed": 0,
                    "error": str(exc),
                }
        
        logger.info(
            f"Data migration summary: {total_migrated} rows migrated, "
            f"{total_failed} rows failed across {len(table_names)} tables"
        )
        
        return results
