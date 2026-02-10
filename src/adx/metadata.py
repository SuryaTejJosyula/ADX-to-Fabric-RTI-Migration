"""
Metadata extraction from Azure Data Explorer.
"""
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, asdict, field
from src.adx.client import ADXClient
from src.utils import logger, ADXException


@dataclass
class TableMetadata:
    """Table metadata."""
    name: str
    database: str
    folder: Optional[str] = None
    docstring: Optional[str] = None
    create_script: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)
    columns: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class FunctionMetadata:
    """Function metadata."""
    name: str
    database: str
    parameters: List[Dict[str, str]] = field(default_factory=list)
    body: str = ""
    folder: Optional[str] = None
    docstring: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class MaterializedViewMetadata:
    """Materialized view metadata."""
    name: str
    database: str
    source_table: str
    query: str
    folder: Optional[str] = None
    docstring: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class PolicyMetadata:
    """Policy metadata."""
    name: str
    database: str
    policy_type: str  # retention, caching, ingestion, etc.
    scope: str  # table, database, entity type
    scope_name: Optional[str]  # table/entity name if applicable
    policy_definition: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class MetadataExtractor:
    """Extract metadata from Azure Data Explorer."""
    
    def __init__(self, client: ADXClient):
        """
        Initialize metadata extractor.
        
        Args:
            client: ADXClient instance
        """
        self.client = client
        self.database = client.database
    
    def extract_tables(self) -> List[TableMetadata]:
        """
        Extract table metadata.
        
        Returns:
            List of TableMetadata objects
        """
        try:
            logger.info("Extracting table metadata...")
            
            # Get table list
            tables_cmd = ".show tables"
            tables_list = self.client.execute_management_command(tables_cmd)
            
            logger.info(f"Found {len(tables_list)} tables in response")
            if tables_list and len(tables_list) > 0:
                logger.debug(f"Sample table row keys: {list(tables_list[0].keys())}")
            
            tables_metadata = []
            for table_info in tables_list:
                # Try different column name variations
                table_name = (table_info.get("TableName") or 
                            table_info.get("Name") or 
                            table_info.get("tableName"))
                if not table_name:
                    logger.warning(f"Could not find table name in row: {table_info.keys()}")
                    continue
                
                try:
                    # Get table details for folder and docstring
                    details_cmd = f".show table {table_name} details"
                    details_info = self.client.execute_management_command(details_cmd)
                    
                    folder = None
                    docstring = None
                    if details_info and len(details_info) > 0:
                        folder = details_info[0].get("Folder")
                        docstring = details_info[0].get("DocString") or details_info[0].get("DocString")
                    
                    # Get CREATE script for the table
                    create_script = None
                    try:
                        csl_cmd = f".show table {table_name} csl"
                        csl_info = self.client.execute_management_command(csl_cmd)
                        if csl_info and len(csl_info) > 0:
                            create_script = csl_info[0].get("CslScript") or csl_info[0].get("Script") or csl_info[0].get("csl")
                    except Exception as csl_exc:
                        logger.debug(f"Could not get CSL script for {table_name}: {csl_exc}")
                    
                    # Get table schema using cslschema command for column info
                    schema_cmd = f".show table {table_name} cslschema"
                    schema_info = self.client.execute_management_command(schema_cmd)
                    
                    logger.info(f"Schema info for {table_name}: {schema_info}")
                    
                    # Extract columns from schema string
                    columns = []
                    if schema_info and len(schema_info) > 0:
                        # Schema is returned as a single response with 'Schema' field
                        schema_str = schema_info[0].get("Schema") or schema_info[0].get("schema")
                        
                        logger.info(f"Schema string for {table_name}: '{schema_str}'")
                        
                        if schema_str:
                            # Parse schema string: "col1:type1,col2:type2,col3:type3"
                            column_pairs = schema_str.split(",")
                            logger.info(f"Parsed {len(column_pairs)} column pairs for {table_name}")
                            
                            for pair in column_pairs:
                                pair = pair.strip()
                                if ":" in pair:
                                    col_name, col_type = pair.split(":", 1)
                                    col_name = col_name.strip()
                                    col_type = col_type.strip()
                                    
                                    if col_name and col_type:
                                        columns.append({
                                            "name": col_name,
                                            "type": col_type,
                                        })
                                        logger.info(f"Extracted column: {col_name}:{col_type}")
                    
                    if not columns:
                        logger.warning(f"No columns extracted for table {table_name}. Raw schema info: {schema_info}")
                    
                    # Create metadata object with all information
                    metadata = TableMetadata(
                        name=table_name,
                        database=self.database,
                        folder=folder,
                        docstring=docstring,
                        create_script=create_script,
                        columns=columns,
                        properties=table_info,
                    )
                    tables_metadata.append(metadata)
                    
                    if create_script:
                        logger.info(f"[TABLE SCHEMA] {table_name}:\n{create_script}")
                    
                except Exception as exc:
                    logger.warning(f"Failed to extract metadata for table {table_name}: {exc}")
            
            logger.info(f"Extracted metadata for {len(tables_metadata)} tables")
            return tables_metadata
        
        except Exception as exc:
            raise ADXException(f"Failed to extract table metadata: {exc}")
    
    def extract_functions(self) -> List[FunctionMetadata]:
        """
        Extract function metadata.
        
        Returns:
            List of FunctionMetadata objects
        """
        try:
            logger.info("Extracting function metadata...")
            
            # Get function list
            functions_cmd = ".show functions"
            functions_list = self.client.execute_management_command(functions_cmd)
            
            functions_metadata = []
            for func_info in functions_list:
                func_name = func_info.get("Name")
                if not func_name:
                    continue
                
                try:
                    # Get function definition
                    show_cmd = f".show function {func_name}"
                    func_def = self.client.execute_management_command(show_cmd)
                    
                    func_body = ""
                    parameters = []
                    if func_def:
                        func_body = func_def[0].get("Body", "")
                        # Parse parameters from body if needed
                    
                    metadata = FunctionMetadata(
                        name=func_name,
                        database=self.database,
                        body=func_body,
                        parameters=parameters,
                        properties=func_info,
                    )
                    functions_metadata.append(metadata)
                
                except Exception as exc:
                    logger.warning(f"Failed to extract metadata for function {func_name}: {exc}")
            
            logger.info(f"Extracted metadata for {len(functions_metadata)} functions")
            return functions_metadata
        
        except Exception as exc:
            raise ADXException(f"Failed to extract function metadata: {exc}")
    
    def extract_materialized_views(self) -> List[MaterializedViewMetadata]:
        """
        Extract materialized view metadata.
        
        Returns:
            List of MaterializedViewMetadata objects
        """
        try:
            logger.info("Extracting materialized view metadata...")
            
            # Get materialized views
            mv_cmd = ".show materialized-views"
            mvc_list = self.client.execute_management_command(mv_cmd)
            
            logger.info(f"Found {len(mvc_list)} materialized views in response")
            
            mvc_metadata = []
            for mv_info in mvc_list:
                mv_name = mv_info.get("Name")
                if not mv_name:
                    logger.warning(f"Could not find view name in row: {mv_info.keys()}")
                    continue
                
                try:
                    # Extract basic info from .show materialized-views
                    source_table = mv_info.get("SourceTable", "")
                    query = mv_info.get("Query", "")
                    folder = mv_info.get("Folder")
                    docstring = mv_info.get("DocString")
                    
                    if query:
                        logger.info(f"Extracted materialized view: {mv_name} on table {source_table}")
                        logger.debug(f"MV Query: {query}")
                    else:
                        logger.warning(f"No query found for materialized view {mv_name}")
                    
                    metadata = MaterializedViewMetadata(
                        name=mv_name,
                        database=self.database,
                        source_table=source_table,
                        query=query,
                        folder=folder,
                        docstring=docstring,
                        properties=mv_info,
                    )
                    mvc_metadata.append(metadata)
                
                except Exception as exc:
                    logger.warning(f"Failed to extract metadata for MV {mv_name}: {exc}")
            
            logger.info(f"Extracted metadata for {len(mvc_metadata)} materialized views")
            return mvc_metadata
        
        except Exception as exc:
            raise ADXException(f"Failed to extract materialized view metadata: {exc}")
    
    def extract_retention_policies(self) -> List[PolicyMetadata]:
        """
        Extract retention policy metadata.
        
        Returns:
            List of PolicyMetadata objects
        """
        try:
            logger.info("Extracting retention policies...")
            
            policies = []
            
            # Database-level retention policy
            try:
                db_policy_cmd = ".show database retention policy"
                db_policy = self.client.execute_management_command(db_policy_cmd)
                if db_policy:
                    policies.append(PolicyMetadata(
                        name="Database Retention",
                        database=self.database,
                        policy_type="retention",
                        scope="database",
                        scope_name=self.database,
                        policy_definition=db_policy[0] if db_policy else {},
                    ))
            except Exception as exc:
                logger.warning(f"Failed to get database retention policy: {exc}")
            
            # Table-level retention policies
            tables = self.extract_tables()
            for table in tables:
                try:
                    table_policy_cmd = f".show table {table.name} policy retention"
                    table_policy = self.client.execute_management_command(table_policy_cmd)
                    if table_policy:
                        policies.append(PolicyMetadata(
                            name=f"{table.name} Retention",
                            database=self.database,
                            policy_type="retention",
                            scope="table",
                            scope_name=table.name,
                            policy_definition=table_policy[0] if table_policy else {},
                        ))
                except Exception as exc:
                    logger.warning(f"Failed to get retention policy for table {table.name}: {exc}")
            
            logger.info(f"Extracted {len(policies)} retention policies")
            return policies
        
        except Exception as exc:
            raise ADXException(f"Failed to extract retention policies: {exc}")
    
    def extract_caching_policies(self) -> List[PolicyMetadata]:
        """Extract caching policy metadata."""
        try:
            logger.info("Extracting caching policies...")
            
            policies = []
            
            # Database-level caching policy
            try:
                db_policy_cmd = ".show database caching policy"
                db_policy = self.client.execute_management_command(db_policy_cmd)
                if db_policy:
                    policies.append(PolicyMetadata(
                        name="Database Caching",
                        database=self.database,
                        policy_type="caching",
                        scope="database",
                        scope_name=self.database,
                        policy_definition=db_policy[0] if db_policy else {},
                    ))
            except Exception as exc:
                logger.warning(f"Failed to get database caching policy: {exc}")
            
            # Table-level caching policies
            tables = self.extract_tables()
            for table in tables:
                try:
                    table_policy_cmd = f".show table {table.name} policy caching"
                    table_policy = self.client.execute_management_command(table_policy_cmd)
                    if table_policy:
                        policies.append(PolicyMetadata(
                            name=f"{table.name} Caching",
                            database=self.database,
                            policy_type="caching",
                            scope="table",
                            scope_name=table.name,
                            policy_definition=table_policy[0] if table_policy else {},
                        ))
                except Exception as exc:
                    logger.warning(f"Failed to get caching policy for table {table.name}: {exc}")
            
            logger.info(f"Extracted {len(policies)} caching policies")
            return policies
        
        except Exception as exc:
            raise ADXException(f"Failed to extract caching policies: {exc}")
    
    def extract_update_policies(self) -> List[PolicyMetadata]:
        """Extract update policy metadata."""
        try:
            logger.info("Extracting update policies...")
            
            policies = []
            
            # Get all table update policies
            try:
                update_policy_cmd = ".show table * policy update"
                update_policies = self.client.execute_management_command(update_policy_cmd)
                
                for policy_info in update_policies:
                    table_name = policy_info.get("TableName") or policy_info.get("EntityName")
                    policy_value = policy_info.get("Policy")
                    
                    if table_name and policy_value:
                        policies.append(PolicyMetadata(
                            name=f"{table_name} Update",
                            database=self.database,
                            policy_type="update",
                            scope="table",
                            scope_name=table_name,
                            policy_definition={"Policy": policy_value},
                        ))
            
            except Exception as exc:
                logger.warning(f"Failed to extract update policies: {exc}")
            
            logger.info(f"Extracted {len(policies)} update policies")
            return policies
        
        except Exception as exc:
            raise ADXException(f"Failed to extract update policies: {exc}")
    
    def extract_all_metadata(self) -> Dict[str, Any]:
        """
        Extract all metadata from the database.
        
        Returns:
            Dictionary containing all metadata
        """
        logger.info(f"Starting full metadata extraction for database: {self.database}")
        
        metadata = {
            "database": self.database,
            "tables": [t.to_dict() for t in self.extract_tables()],
            "functions": [f.to_dict() for f in self.extract_functions()],
            "materialized_views": [m.to_dict() for m in self.extract_materialized_views()],
            "retention_policies": [p.to_dict() for p in self.extract_retention_policies()],
            "caching_policies": [p.to_dict() for p in self.extract_caching_policies()],
            "update_policies": [p.to_dict() for p in self.extract_update_policies()],
        }
        
        logger.info("Metadata extraction completed successfully")
        return metadata
