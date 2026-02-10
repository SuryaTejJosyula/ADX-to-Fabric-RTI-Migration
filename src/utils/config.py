"""
Configuration management for ADX to Fabric migration.
"""
import os
from typing import Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class ADXConfig(BaseModel):
    """Azure Data Explorer configuration."""
    cluster_uri: str = Field(default_factory=lambda: os.getenv("ADX_CLUSTER_URI", ""))
    database: str = Field(default_factory=lambda: os.getenv("ADX_DATABASE", ""))
    tenant_id: Optional[str] = Field(default_factory=lambda: os.getenv("AZURE_TENANT_ID"))
    client_id: Optional[str] = Field(default_factory=lambda: os.getenv("AZURE_CLIENT_ID"))
    client_secret: Optional[str] = Field(default_factory=lambda: os.getenv("AZURE_CLIENT_SECRET"))
    
    class Config:
        extra = "allow"
    
    def validate(self) -> None:
        """Validate required configuration."""
        if not self.cluster_uri:
            raise ValueError("ADX_CLUSTER_URI environment variable is required")
        if not self.database:
            raise ValueError("ADX_DATABASE environment variable is required")


class FabricConfig(BaseModel):
    """Fabric Eventhouse configuration."""
    workspace_id: str = Field(default_factory=lambda: os.getenv("FABRIC_WORKSPACE_ID", ""))
    cluster_uri: str = Field(default_factory=lambda: os.getenv("FABRIC_CLUSTER_URI", ""))
    database: Optional[str] = Field(default_factory=lambda: os.getenv("FABRIC_DATABASE"))
    tenant_id: Optional[str] = Field(default_factory=lambda: os.getenv("AZURE_TENANT_ID"))
    
    class Config:
        extra = "allow"
    
    def validate(self) -> None:
        """Validate required configuration."""
        if not self.workspace_id:
            raise ValueError("FABRIC_WORKSPACE_ID environment variable is required")
        if not self.cluster_uri:
            raise ValueError("FABRIC_CLUSTER_URI environment variable is required")


class DataMigrationConfig(BaseModel):
    """Data migration configuration."""
    batch_size: int = Field(default=10000, description="Number of records per batch")
    max_parallel_uploads: int = Field(default=4, description="Maximum parallel upload tasks")
    timeout_seconds: int = Field(default=3600, description="Operation timeout in seconds")
    retry_attempts: int = Field(default=3, description="Number of retry attempts")
    
    class Config:
        extra = "allow"


class StreamingConfig(BaseModel):
    """Streaming connection configuration."""
    event_hub_connection_string: Optional[str] = Field(
        default_factory=lambda: os.getenv("EVENTHUB_CONNECTION_STRING")
    )
    managed_identity_enabled: bool = Field(
        default_factory=lambda: os.getenv("USE_MANAGED_IDENTITY", "false").lower() == "true"
    )
    
    class Config:
        extra = "allow"


class MigrationConfig(BaseModel):
    """Main migration configuration."""
    adx: ADXConfig = Field(default_factory=ADXConfig)
    fabric: FabricConfig = Field(default_factory=FabricConfig)
    data_migration: DataMigrationConfig = Field(default_factory=DataMigrationConfig)
    streaming: StreamingConfig = Field(default_factory=StreamingConfig)
    
    # Migration options
    migrate_tables: bool = True
    migrate_functions: bool = True
    migrate_materialized_views: bool = True
    migrate_policies: bool = True
    migrate_historical_data: bool = True
    migrate_streaming_connections: bool = True
    
    # Execution options
    dry_run: bool = False
    log_level: str = "INFO"
    
    class Config:
        extra = "allow"
    
    def validate(self) -> None:
        """Validate all sub-configurations."""
        self.adx.validate()
        self.fabric.validate()


def load_config() -> MigrationConfig:
    """Load and validate configuration from environment."""
    config = MigrationConfig()
    config.validate()
    return config
