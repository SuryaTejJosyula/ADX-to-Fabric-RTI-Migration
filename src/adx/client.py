"""
Azure Data Explorer (Kusto) client and connection management.
"""
from typing import Any, Dict, List, Optional
from azure.kusto.data import KustoClient, KustoConnectionStringBuilder
from azure.kusto.data.response import KustoResponseDataSet
import pandas as pd
from src.utils import logger, ADXException


class ADXClient:
    """Client for Azure Data Explorer operations."""
    
    def __init__(
        self,
        cluster_uri: str,
        database: str,
        tenant_id: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        """
        Initialize ADX client.
        
        Args:
            cluster_uri: Kusto cluster URI (e.g., https://mycluster.westus.kusto.windows.net)
            database: Database name
            tenant_id: Azure tenant ID (optional, uses DefaultAzureCredential if not provided)
            client_id: Service principal client ID (optional)
            client_secret: Service principal client secret (optional)
        """
        self.cluster_uri = cluster_uri
        self.database = database
        self._client = None
        
        self._init_client()
    
    def _init_client(self) -> None:
        """Initialize Kusto client."""
        try:
            # Use Azure AD interactive login (browser-based authentication)
            kcsb = KustoConnectionStringBuilder.with_interactive_login(
                connection_string=self.cluster_uri
            )
            self._client = KustoClient(kcsb)
            logger.info(f"Connected to ADX cluster using Azure AD: {self.cluster_uri}")
        except Exception as exc:
            raise ADXException(f"Failed to initialize Kusto client: {exc}")
    
    def execute_query(self, query: str, timeout_seconds: int = 300) -> KustoResponseDataSet:
        """
        Execute a KQL query.
        
        Args:
            query: KQL query string
            timeout_seconds: Query timeout
        
        Returns:
            Query response dataset
        """
        try:
            response = self._client.execute(
                self.database,
                query
            )
            return response
        except Exception as exc:
            raise ADXException(f"Query execution failed: {exc}\nQuery: {query}")
    
    def execute_query_to_dataframe(self, query: str) -> pd.DataFrame:
        """
        Execute query and return results as pandas DataFrame.
        
        Args:
            query: KQL query string
        
        Returns:
            Query results as DataFrame
        """
        response = self.execute_query(query)
        
        # Extract data from first result table
        if response.primary_results and len(response.primary_results) > 0:
            result_table = response.primary_results[0]
            # Extract column names from KustoResultColumn objects
            column_names = [col.column_name for col in result_table.columns]
            # Convert rows to list of dictionaries
            rows = [dict(zip(column_names, row)) for row in result_table.rows]
            return pd.DataFrame(rows)
        return pd.DataFrame()
    
    def execute_management_command(self, command: str) -> List[Dict[str, Any]]:
        """
        Execute a Kusto management command (e.g., .show tables).
        
        Args:
            command: Management command string
        
        Returns:
            Command results as list of dictionaries
        """
        if not command.startswith("."):
            command = f".{command}"
        
        response = self.execute_query(command)
        
        if response.primary_results and len(response.primary_results) > 0:
            result_table = response.primary_results[0]
            # Extract column names from KustoResultColumn objects
            columns = result_table.columns
            results = []
            
            for row in result_table.rows:
                # Convert row to dictionary with string keys
                row_dict = {}
                for i, col in enumerate(columns):
                    col_name = col.column_name if hasattr(col, 'column_name') else str(col)
                    row_dict[col_name] = row[i]
                results.append(row_dict)
            
            return results
        return []
    
    def close(self) -> None:
        """Close the client connection."""
        if self._client:
            try:
                self._client.close()
                logger.info("ADX client closed")
            except Exception as exc:
                logger.warning(f"Error closing ADX client: {exc}")
    
    def __enter__(self):
        """Context manager support."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup."""
        self.close()
