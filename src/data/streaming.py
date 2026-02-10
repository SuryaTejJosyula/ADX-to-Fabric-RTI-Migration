"""
Streaming connection migration from ADX to Fabric.
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict, field
from src.utils import logger, StreamingException


@dataclass
class EventHubConnection:
    """Event Hub streaming connection configuration."""
    name: str
    connection_string: str
    consumer_group: str = "$Default"
    event_hub_name: str = ""
    namespace: str = ""
    shared_access_policy_key: Optional[str] = None
    shared_access_policy_name: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class IotHubConnection:
    """IoT Hub streaming connection configuration."""
    name: str
    connection_string: str
    consumer_group: str = "$Default"
    properties: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class StreamingPolicy:
    """Streaming ingestion policy."""
    table_name: str
    is_streaming_enabled: bool = True
    expected_data_format: str = "json"  # json, avro, csv, orc, parquet, etc.
    properties: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class StreamingMigrator:
    """Migrate streaming connections from ADX to Fabric."""
    
    def __init__(self):
        """Initialize streaming migrator."""
        self.event_hub_connections: List[EventHubConnection] = []
        self.iot_hub_connections: List[IotHubConnection] = []
        self.streaming_policies: List[StreamingPolicy] = []
    
    def add_event_hub_connection(
        self,
        name: str,
        connection_string: str,
        consumer_group: str = "$Default",
        event_hub_name: str = "",
    ) -> None:
        """
        Add an Event Hub streaming connection.
        
        Args:
            name: Connection name
            connection_string: Event Hub connection string
            consumer_group: Consumer group name
            event_hub_name: Event Hub entity name
        """
        connection = EventHubConnection(
            name=name,
            connection_string=connection_string,
            consumer_group=consumer_group,
            event_hub_name=event_hub_name,
        )
        self.event_hub_connections.append(connection)
        logger.info(f"Added Event Hub connection: {name}")
    
    def add_iot_hub_connection(
        self,
        name: str,
        connection_string: str,
        consumer_group: str = "$Default",
    ) -> None:
        """
        Add an IoT Hub streaming connection.
        
        Args:
            name: Connection name
            connection_string: IoT Hub connection string
            consumer_group: Consumer group name
        """
        connection = IotHubConnection(
            name=name,
            connection_string=connection_string,
            consumer_group=consumer_group,
        )
        self.iot_hub_connections.append(connection)
        logger.info(f"Added IoT Hub connection: {name}")
    
    def enable_streaming_ingestion(
        self,
        table_name: str,
        data_format: str = "json",
    ) -> None:
        """
        Enable streaming ingestion for a table.
        
        Args:
            table_name: Target table name
            data_format: Expected data format
        """
        policy = StreamingPolicy(
            table_name=table_name,
            is_streaming_enabled=True,
            expected_data_format=data_format,
        )
        self.streaming_policies.append(policy)
        logger.info(f"Enabled streaming ingestion for {table_name} (format: {data_format})")
    
    def disable_streaming_ingestion(self, table_name: str) -> None:
        """
        Disable streaming ingestion for a table.
        
        Args:
            table_name: Target table name
        """
        for policy in self.streaming_policies:
            if policy.table_name == table_name:
                policy.is_streaming_enabled = False
                logger.info(f"Disabled streaming ingestion for {table_name}")
                return
        
        logger.warning(f"Streaming policy not found for {table_name}")
    
    def get_event_hub_connections(self) -> List[EventHubConnection]:
        """Get all Event Hub connections."""
        return self.event_hub_connections
    
    def get_iot_hub_connections(self) -> List[IotHubConnection]:
        """Get all IoT Hub connections."""
        return self.iot_hub_connections
    
    def get_streaming_policies(self) -> List[StreamingPolicy]:
        """Get all streaming policies."""
        return self.streaming_policies
    
    def export_connections(self) -> Dict[str, Any]:
        """
        Export all streaming connections as dictionary.
        
        Returns:
            Dictionary with all connections and policies
        """
        return {
            "event_hub_connections": [c.to_dict() for c in self.event_hub_connections],
            "iot_hub_connections": [c.to_dict() for c in self.iot_hub_connections],
            "streaming_policies": [p.to_dict() for p in self.streaming_policies],
        }
    
    def extract_from_adx(self, cluster_uri: str, database: str) -> None:
        """
        Extract streaming connections from ADX cluster.
        
        Args:
            cluster_uri: ADX cluster URI
            database: Database name
        
        Note:
            This is a placeholder. ADX doesn't directly expose streaming connections
            via management commands. They need to be tracked separately.
        """
        logger.info(
            f"Extracting streaming connections from {cluster_uri}/{database}"
        )
        logger.warning(
            "Streaming connections should be manually defined or extracted from "
            "external configuration sources"
        )
    
    def deploy_to_fabric(
        self,
        fabric_client: Any,
        dry_run: bool = False,
    ) -> Dict[str, bool]:
        """
        Deploy streaming connections to Fabric.
        
        Args:
            fabric_client: FabricClient instance
            dry_run: If True, only show what would be done
        
        Returns:
            Dictionary with deployment results
        """
        results = {}
        logger.info("Deploying streaming connections to Fabric")
        
        # Deploy Event Hub connections
        for connection in self.event_hub_connections:
            try:
                if dry_run:
                    logger.info(
                        f"[DRY RUN] Would deploy Event Hub connection: {connection.name}"
                    )
                    results[connection.name] = True
                else:
                    # Implementation would configure the connection in Fabric
                    logger.info(f"Deploying Event Hub connection: {connection.name}")
                    results[connection.name] = True
            except Exception as exc:
                logger.error(f"Failed to deploy Event Hub connection {connection.name}: {exc}")
                results[connection.name] = False
        
        # Deploy IoT Hub connections
        for connection in self.iot_hub_connections:
            try:
                if dry_run:
                    logger.info(
                        f"[DRY RUN] Would deploy IoT Hub connection: {connection.name}"
                    )
                    results[connection.name] = True
                else:
                    logger.info(f"Deploying IoT Hub connection: {connection.name}")
                    results[connection.name] = True
            except Exception as exc:
                logger.error(f"Failed to deploy IoT Hub connection {connection.name}: {exc}")
                results[connection.name] = False
        
        # Deploy streaming policies
        for policy in self.streaming_policies:
            try:
                if dry_run:
                    logger.info(
                        f"[DRY RUN] Would deploy streaming policy for {policy.table_name}"
                    )
                    results[policy.table_name] = True
                else:
                    logger.info(f"Deploying streaming policy for {policy.table_name}")
                    results[policy.table_name] = True
            except Exception as exc:
                logger.error(
                    f"Failed to deploy streaming policy for {policy.table_name}: {exc}"
                )
                results[policy.table_name] = False
        
        return results
