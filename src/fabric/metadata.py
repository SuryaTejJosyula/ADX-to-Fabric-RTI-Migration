"""
Deploy metadata to Fabric Eventhouse.
"""
from typing import Any, Dict, List, Optional
from src.fabric.client import FabricClient
from src.adx import TableMetadata, FunctionMetadata, MaterializedViewMetadata, PolicyMetadata
from src.utils import logger, FabricException


class MetadataDeployer:
    """Deploy metadata objects to Fabric Eventhouse."""
    
    def __init__(self, client: FabricClient):
        """
        Initialize metadata deployer.
        
        Args:
            client: FabricClient instance
        """
        self.client = client
    
    def create_table(
        self,
        table: TableMetadata,
        dry_run: bool = False,
    ) -> bool:
        """
        Create a table in Fabric Eventhouse.
        
        Args:
            table: TableMetadata object
            dry_run: If True, only show what would be done
        
        Returns:
            True if successful
        """
        try:
            # Build column definitions from schema
            column_defs = []
            for col in table.columns:
                col_name = col.get("name", "")
                col_type = col.get("type", "string")
                if col_name:
                    # Use the column type as-is from ADX schema
                    column_defs.append(f"{col_name}:{col_type}")
            
            if not column_defs:
                logger.warning(f"No columns defined for table {table.name}, skipping creation")
                return False
            
            # Build table creation command with columns and properties
            columns_str = ", ".join(column_defs)
            command = f".create table {table.name} ({columns_str})"
            
            # Add properties if specified
            properties = []
            if table.docstring:
                docstring_escaped = table.docstring.replace('"', '\\"')
                properties.append(f'docstring = "{docstring_escaped}"')
            
            if table.folder:
                folder_escaped = table.folder.replace('"', '\\"')
                properties.append(f'folder = "{folder_escaped}"')
            
            if properties:
                command += f" with ({', '.join(properties)})"
            
            if dry_run:
                folder_info = f" [Folder: {table.folder}]" if table.folder else ""
                logger.info(f"[DRY RUN] Would create table: {table.name}{folder_info}")
                logger.debug(f"[DRY RUN] Command: {command}")
                return True
            
            # Create table with all properties in single command
            logger.info(f"Creating table: {table.name} with {len(table.columns)} columns{' [Folder: ' + table.folder + ']' if table.folder else ''}")
            self.client.execute_command(command)
            logger.info(f"Successfully created table: {table.name}")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to create table {table.name}: {exc}")
            return False
    
    def create_function(
        self,
        function: FunctionMetadata,
        dry_run: bool = False,
    ) -> bool:
        """
        Create a function in Fabric.
        
        Args:
            function: FunctionMetadata object
            dry_run: If True, only show what would be done
        
        Returns:
            True if successful
        """
        try:
            if not function.body:
                logger.warning(f"No body defined for function {function.name}, skipping creation")
                return False
            
            command = f".create-or-alter function {function.name} {function.body}"
            
            if dry_run:
                logger.info(f"[DRY RUN] Would create function: {function.name}")
                logger.debug(f"[DRY RUN] Command: {command}")
                return True
            
            logger.info(f"Creating function: {function.name}")
            self.client.execute_command(command)
            logger.info(f"Successfully created function: {function.name}")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to create function {function.name}: {exc}")
            return False
    
    def create_materialized_view(
        self,
        view: MaterializedViewMetadata,
        dry_run: bool = False,
    ) -> bool:
        """
        Create a materialized view in Fabric.
        
        Args:
            view: MaterializedViewMetadata object
            dry_run: If True, only show what would be done
        
        Returns:
            True if successful
        """
        try:
            if not view.query or not view.source_table:
                logger.warning(
                    f"Missing query or source table for MV {view.name}, skipping creation"
                )
                return False
            
            # Build properties if folder or docstring exist
            properties = []
            if view.docstring:
                docstring_escaped = view.docstring.replace('"', '\\"').replace('\n', '\\n')
                # Limit docstring length
                if len(docstring_escaped) > 1000:
                    logger.warning(f"Skipping long docstring for MV {view.name} ({len(docstring_escaped)} chars)")
                else:
                    properties.append(f'docstring = "{docstring_escaped}"')
            
            if view.folder:
                folder_escaped = view.folder.replace('"', '\\"')
                properties.append(f'folder = "{folder_escaped}"')
            
            # Build command
            if properties:
                command = (
                    f".create-or-alter materialized-view with ({', '.join(properties)}) "
                    f"{view.name} on table {view.source_table} \n{{\n{view.query}\n}}"
                )
            else:
                command = (
                    f".create-or-alter materialized-view {view.name} on table {view.source_table} \n"
                    f"{{\n{view.query}\n}}"
                )
            
            if dry_run:
                folder_info = f" [Folder: {view.folder}]" if view.folder else ""
                logger.info(f"[DRY RUN] Would create materialized view: {view.name}{folder_info}")
                logger.debug(f"[DRY RUN] Command: {command}")
                return True
            
            logger.info(f"Creating materialized view: {view.name} on table {view.source_table}{' [Folder: ' + view.folder + ']' if view.folder else ''}")
            logger.debug(f"MV Query: {view.query}")
            self.client.execute_command(command)
            logger.info(f"Successfully created materialized view: {view.name}")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to create materialized view {view.name}: {exc}")
            return False
    
    def apply_retention_policy(
        self,
        policy: PolicyMetadata,
        dry_run: bool = False,
    ) -> bool:
        """
        Apply a retention policy.
        
        Args:
            policy: PolicyMetadata object
            dry_run: If True, only show what would be done
        
        Returns:
            True if successful
        """
        try:
            policy_def = policy.policy_definition
            
            # Extract retention period from policy definition
            # SoftDeletePeriod is in format like "365.00:00:00" (days.hours:minutes:seconds)
            soft_delete_period = policy_def.get("SoftDeletePeriod", "30.00:00:00")
            
            # Parse days from period string
            if isinstance(soft_delete_period, str) and "." in soft_delete_period:
                soft_delete_days = int(soft_delete_period.split(".")[0])
            else:
                soft_delete_days = 30
            
            if policy.scope == "table":
                command = (
                    f".alter-merge table {policy.scope_name} policy retention "
                    f"softdelete = {soft_delete_days}d"
                )
            elif policy.scope == "database":
                command = (
                    f".alter-merge database {policy.scope_name} policy retention "
                    f"softdelete = {soft_delete_days}d"
                )
            else:
                logger.warning(f"Unknown scope for policy {policy.name}: {policy.scope}")
                return False
            
            if dry_run:
                logger.info(f"[DRY RUN] Would apply retention policy: {policy.name}")
                logger.debug(f"[DRY RUN] Command: {command}")
                return True
            
            logger.info(f"Applying retention policy: {policy.name}")
            self.client.execute_command(command)
            logger.info(f"Successfully applied retention policy: {policy.name}")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to apply retention policy {policy.name}: {exc}")
            return False
    
    def apply_caching_policy(
        self,
        policy: PolicyMetadata,
        dry_run: bool = False,
    ) -> bool:
        """
        Apply a caching policy.
        
        Args:
            policy: PolicyMetadata object
            dry_run: If True, only show what would be done
        
        Returns:
            True if successful
        """
        try:
            policy_def = policy.policy_definition
            
            # Extract caching days if available
            cache_days = policy_def.get("IsCacheEnabled", False)
            cache_period = policy_def.get("HotWindowInDays", 7)
            
            if not cache_days:
                command = f".alter table {policy.scope_name} policy caching hot = 0d"
            else:
                command = f".alter table {policy.scope_name} policy caching hot = {cache_period}d"
            
            if dry_run:
                logger.info(f"[DRY RUN] Would apply caching policy: {policy.name}")
                logger.debug(f"[DRY RUN] Command: {command}")
                return True
            
            logger.info(f"Applying caching policy: {policy.name}")
            self.client.execute_command(command)
            logger.info(f"Successfully applied caching policy: {policy.name}")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to apply caching policy {policy.name}: {exc}")
            return False
    
    def apply_update_policy(
        self,
        policy: PolicyMetadata,
        dry_run: bool = False,
    ) -> bool:
        """
        Apply an update policy.
        
        Args:
            policy: PolicyMetadata object
            dry_run: If True, only show what would be done
        
        Returns:
            True if successful
        """
        try:
            policy_def = policy.policy_definition
            policy_value = policy_def.get("Policy")
            
            if not policy_value:
                logger.warning(f"No policy definition for update policy {policy.name}")
                return False
            
            # Build command with policy JSON
            import json
            policy_json = json.dumps(policy_value) if isinstance(policy_value, (dict, list)) else policy_value
            
            command = f".alter-merge table {policy.scope_name} policy update {policy_json}"
            
            if dry_run:
                logger.info(f"[DRY RUN] Would apply update policy: {policy.name}")
                logger.debug(f"[DRY RUN] Command: {command}")
                return True
            
            logger.info(f"Applying update policy: {policy.name}")
            self.client.execute_command(command)
            logger.info(f"Successfully applied update policy: {policy.name}")
            return True
        
        except Exception as exc:
            logger.error(f"Failed to apply update policy {policy.name}: {exc}")
            return False
    
    def deploy_tables(
        self,
        tables: List[TableMetadata],
        dry_run: bool = False,
    ) -> Dict[str, bool]:
        """
        Deploy all tables using database script execution.
        
        Args:
            tables: List of TableMetadata objects
            dry_run: If True, only show what would be done
        
        Returns:
            Dictionary mapping table name to success status
        """
        logger.info(f"Deploying {len(tables)} tables to Fabric")
        
        # Organize tables by folder
        tables_by_folder = {}
        for table in tables:
            folder = table.folder or "Root"
            if folder not in tables_by_folder:
                tables_by_folder[folder] = []
            tables_by_folder[folder].append(table)
        
        # Log folder structure
        logger.info("Folder structure:")
        for folder, folder_tables in sorted(tables_by_folder.items()):
            logger.info(f"  {folder}")
            for table in folder_tables:
                logger.info(f"    └─ {table.name}")
        
        # Build database script with all table creations
        script_lines = []
        results = {}
        
        for table in tables:
            try:
                # Primary: Use extracted CREATE script if available
                if table.create_script:
                    logger.info(f"\n[TABLE CREATION SCRIPT] {table.name}:\n{table.create_script}\n")
                    script_lines.append(table.create_script)
                    results[table.name] = True
                
                # Fallback: Build from extracted schema (columns) + properties
                elif table.columns:
                    logger.debug(f"Building CREATE script for {table.name} from extracted columns")
                    
                    column_defs = []
                    for col in table.columns:
                        col_name = col.get("name", "")
                        col_type = col.get("type", "string")
                        if col_name:
                            column_defs.append(f"{col_name}:{col_type}")
                    
                    if not column_defs:
                        logger.error(f"No valid column definitions for table {table.name}, skipping")
                        results[table.name] = False
                        continue
                    
                    columns_str = ", ".join(column_defs)
                    command = f".create-merge table {table.name} ({columns_str})"
                    
                    # Add folder and docstring properties if extracted
                    properties = []
                    if table.docstring:
                        # Properly escape docstring for KQL: replace backslash first, then quotes, then newlines
                        docstring_escaped = (table.docstring
                            .replace('\\', '\\\\')  # Escape backslashes first
                            .replace('"', '\\"')    # Escape double quotes
                            .replace('\r\n', '\\n') # Replace Windows newlines
                            .replace('\n', '\\n')   # Replace Unix newlines
                            .replace('\r', '\\n'))  # Replace Mac newlines
                        
                        # Skip very long docstrings (>1000 chars) to avoid command length issues
                        if len(docstring_escaped) > 1000:
                            logger.warning(f"Skipping long docstring for {table.name} ({len(docstring_escaped)} chars)")
                        else:
                            properties.append(f'docstring = "{docstring_escaped}"')
                    
                    if table.folder:
                        folder_escaped = table.folder.replace('"', '\\"')
                        properties.append(f'folder = "{folder_escaped}"')
                    
                    if properties:
                        command += f" with ({', '.join(properties)})"
                    
                    logger.info(f"\n[TABLE CREATION SCRIPT] {table.name}:\n{command}\n")
                    script_lines.append(command)
                    results[table.name] = True
                
                # No data available
                else:
                    logger.error(f"No CREATE script or columns available for table {table.name}")
                    results[table.name] = False
            
            except Exception as exc:
                logger.error(f"Error preparing creation script for {table.name}: {exc}")
                results[table.name] = False
        
        if not script_lines:
            logger.warning("No table creation scripts to execute")
            return results
        
        # Execute all table creations as a single script
        database_script = "\n".join(script_lines)
        
        if dry_run:
            logger.info("[DRY RUN] Would execute the following database script:")
            logger.info("=" * 80)
            logger.info(database_script)
            logger.info("=" * 80)
            return results
        
        # Execute the database script
        try:
            logger.info("Executing database script to create all tables...")
            logger.info("=" * 80)
            logger.info(database_script)
            logger.info("=" * 80)
            
            # Use proper .execute database script syntax with <| delimiter
            # ThrowOnErrors=true ensures we fail fast if any table creation fails
            script_command = f".execute database script with (ThrowOnErrors=true) <|\n{database_script}"
            self.client.execute_command(script_command)
            logger.info("Successfully executed database script")
            
        except Exception as exc:
            logger.error(f"Failed to execute database script: {exc}")
            for table_name in results:
                results[table_name] = False
            return results
        
        successful = sum(1 for v in results.values() if v)
        logger.info(f"\nTable deployment summary: {successful}/{len(tables)} successful")
        return results
    
    def deploy_functions(
        self,
        functions: List[FunctionMetadata],
        dry_run: bool = False,
    ) -> Dict[str, bool]:
        """
        Deploy all functions.
        
        Args:
            functions: List of FunctionMetadata objects
            dry_run: If True, only show what would be done
        
        Returns:
            Dictionary mapping function name to success status
        """
        logger.info(f"Deploying {len(functions)} functions to Fabric")
        results = {}
        
        for func in functions:
            results[func.name] = self.create_function(func, dry_run)
        
        successful = sum(1 for v in results.values() if v)
        logger.info(f"Function deployment summary: {successful}/{len(functions)} successful")
        return results
    
    def deploy_materialized_views(
        self,
        views: List[MaterializedViewMetadata],
        dry_run: bool = False,
    ) -> Dict[str, bool]:
        """
        Deploy all materialized views.
        
        Args:
            views: List of MaterializedViewMetadata objects
            dry_run: If True, only show what would be done
        
        Returns:
            Dictionary mapping view name to success status
        """
        logger.info(f"Deploying {len(views)} materialized views to Fabric")
        results = {}
        
        for view in views:
            results[view.name] = self.create_materialized_view(view, dry_run)
        
        successful = sum(1 for v in results.values() if v)
        logger.info(f"Materialized view deployment summary: {successful}/{len(views)} successful")
        return results
    
    def deploy_policies(
        self,
        policies: List[PolicyMetadata],
        dry_run: bool = False,
    ) -> Dict[str, bool]:
        """
        Deploy all policies.
        
        Args:
            policies: List of PolicyMetadata objects
            dry_run: If True, only show what would be done
        
        Returns:
            Dictionary mapping policy name to success status
        """
        logger.info(f"Deploying {len(policies)} policies to Fabric")
        results = {}
        
        for policy in policies:
            if policy.policy_type == "retention":
                results[policy.name] = self.apply_retention_policy(policy, dry_run)
            elif policy.policy_type == "caching":
                results[policy.name] = self.apply_caching_policy(policy, dry_run)
            elif policy.policy_type == "update":
                results[policy.name] = self.apply_update_policy(policy, dry_run)
            else:
                logger.warning(f"Unknown policy type: {policy.policy_type}")
                results[policy.name] = False
        
        successful = sum(1 for v in results.values() if v)
        logger.info(f"Policy deployment summary: {successful}/{len(policies)} successful")
        return results
