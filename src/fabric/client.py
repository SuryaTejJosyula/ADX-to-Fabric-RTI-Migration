"""
Fabric Eventhouse client for deploying metadata and managing connections.
"""
from typing import Any, Dict, List, Optional
from azure.kusto.data import KustoClient, KustoConnectionStringBuilder
from src.utils import logger, FabricException


class FabricClient:
    """Client for Fabric Eventhouse operations."""
    
    def __init__(
        self,
        cluster_uri: str,
        database: str,
        workspace_id: str,
        tenant_id: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
    ):
        """
        Initialize Fabric Eventhouse client.
        
        Args:
            cluster_uri: Fabric cluster URI
            database: Database/Eventhouse name
            workspace_id: Fabric workspace ID
            tenant_id: Azure tenant ID (optional)
            client_id: Service principal client ID (optional)
            client_secret: Service principal client secret (optional)
        """
        self.cluster_uri = cluster_uri
        self.database = database
        self.workspace_id = workspace_id
        self._client = None
        
        self._init_client()
    
    def _init_client(self) -> None:
        """Initialize Fabric Kusto client."""
        try:
            # Use Azure AD interactive login (browser-based authentication)
            kcsb = KustoConnectionStringBuilder.with_interactive_login(
                connection_string=self.cluster_uri
            )
            self._client = KustoClient(kcsb)
            logger.info(f"Connected to Fabric cluster using Azure AD: {self.cluster_uri}, Workspace: {self.workspace_id}")
        except Exception as exc:
            raise FabricException(f"Failed to initialize Fabric client: {exc}")
    
    def execute_command(self, command: str, timeout_seconds: int = 300) -> List[Dict[str, Any]]:
        """
        Execute a management command.
        
        Args:
            command: Management command string
            timeout_seconds: Command timeout
        
        Returns:
            Command results
        """
        try:
            response = self._client.execute(
                self.database,
                command
            )
            
            if response.primary_results and len(response.primary_results) > 0:
                result_table = response.primary_results[0]
                # Extract column names and convert rows to dictionaries
                columns = result_table.columns
                results = []
                
                for row in result_table.rows:
                    #Convert row to dictionary with string keys
                    row_dict = {}
                    for i, col in enumerate(columns):
                        col_name = col.column_name if hasattr(col, 'column_name') else str(col)
                        row_dict[col_name] = row[i]
                    results.append(row_dict)
                
                return results
            return []
        
        except Exception as exc:
            raise FabricException(f"Command execution failed: {exc}\nCommand: {command}")
    
    def close(self) -> None:
        """Close the client connection."""
        if self._client:
            try:
                self._client.close()
                logger.info("Fabric client closed")
            except Exception as exc:
                logger.warning(f"Error closing Fabric client: {exc}")
    
    def __enter__(self):
        """Context manager support."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup."""
        self.close()
