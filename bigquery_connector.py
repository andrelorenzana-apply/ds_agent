"""
BigQuery connector for the LangGraph BigQuery agent.
Handles authentication, schema analysis, and query execution.
"""

import os
from typing import Dict, List, Optional
from google.cloud import bigquery
from google.oauth2 import service_account
import json

class BigQueryConnector:
    def __init__(self, project_id: str, credentials_path: Optional[str] = None):
        """
        Initialize BigQuery connector.
        
        Args:
            project_id: Google Cloud project ID
            credentials_path: Path to service account JSON file (optional)
        """
        self.project_id = project_id
        self.client = None
        self._initialize_client(credentials_path)
    
    def _initialize_client(self, credentials_path: Optional[str]):
        """Initialize BigQuery client with authentication"""
        try:
            if credentials_path and credentials_path.strip() and os.path.exists(credentials_path):
                # Use service account credentials
                print(f"🔑 Using service account credentials from: {credentials_path}")
                credentials = service_account.Credentials.from_service_account_file(
                    credentials_path
                )
                self.client = bigquery.Client(
                    credentials=credentials,
                    project=self.project_id
                )
            else:
                # Use Application Default Credentials (ADC) - recommended for gcloud auth
                print(f"🔐 Using Application Default Credentials (gcloud auth)")
                self.client = bigquery.Client(project=self.project_id)
            
            # Print client version info for debugging
            try:
                import google.cloud.bigquery
                print(f"   BigQuery client version: {google.cloud.bigquery.__version__}")
            except:
                print("   BigQuery client version: unknown")
            
            # Test the connection
            try:
                # Try to list datasets to verify connection
                datasets = list(self.client.list_datasets(max_results=1))
                print(f"✅ Connected to BigQuery project: {self.project_id}")
                print(f"   Found {len(datasets)} dataset(s) (showing first 1)")
                
                # Test dataset metadata access
                if datasets:
                    try:
                        test_dataset = self.client.get_dataset(datasets[0].reference)
                        print(f"   ✅ Dataset metadata access: OK")
                    except Exception as meta_error:
                        print(f"   ⚠️  Dataset metadata access limited: {meta_error}")
                
            except Exception as test_error:
                print(f"⚠️  Connection test failed: {test_error}")
                print("   This might be a permissions issue or the project doesn't exist")
                raise test_error
            
        except Exception as e:
            print(f"❌ Failed to connect to BigQuery: {e}")
            print("Using mock schema instead...")
            self.client = None
    
    def get_project_schema(self) -> Dict:
        """Get the complete schema of the BigQuery project"""
        if not self.client:
            return self._get_mock_schema()
        
        try:
            schema = {
                "project_id": self.project_id,
                "datasets": {}
            }
            
            # List all datasets
            try:
                datasets = list(self.client.list_datasets())
                print(f"   📊 Found {len(datasets)} dataset(s)")
            except Exception as e:
                print(f"   ❌ Failed to list datasets: {e}")
                return self._get_mock_schema()
            
            for dataset in datasets:
                dataset_id = dataset.dataset_id
                print(f"   🔍 Processing dataset: {dataset_id}")
                
                # Try to get full dataset info to access description
                try:
                    full_dataset = self.client.get_dataset(dataset.reference)
                    description = full_dataset.description or "No description"
                except Exception as e:
                    # Fallback if we can't get full dataset info
                    print(f"      ⚠️  Limited access to dataset {dataset_id}: {e}")
                    description = "No description (access limited)"
                
                schema["datasets"][dataset_id] = {
                    "tables": {},
                    "description": description,
                    "partitioning_info": None,
                    "sampling_strategy": None
                }
                
                # List all tables in the dataset
                try:
                    tables = list(self.client.list_tables(dataset))
                    print(f"      📋 Found {len(tables)} table(s) in {dataset_id}")
                except Exception as e:
                    print(f"      ❌ Failed to list tables in {dataset_id}: {e}")
                    continue
                
                # Analyze table patterns and apply sampling strategy
                sampling_result = self._analyze_table_sampling_strategy(dataset_id, tables)
                schema["datasets"][dataset_id]["partitioning_info"] = sampling_result["partitioning_info"]
                schema["datasets"][dataset_id]["sampling_strategy"] = sampling_result["sampling_strategy"]
                
                # Process tables based on sampling strategy
                if sampling_result["should_sample"]:
                    print(f"      🎯 Applying sampling strategy: {sampling_result['sampling_strategy']}")
                    tables_to_process = sampling_result["representative_tables"]
                else:
                    tables_to_process = tables
                
                for table in tables_to_process:
                    table_id = table.table_id
                    
                    try:
                        # Get table schema
                        table_obj = self.client.get_table(table.reference)
                        columns = []
                        
                        for field in table_obj.schema:
                            columns.append({
                                "name": field.name,
                                "type": field.field_type,
                                "mode": field.mode,
                                "description": field.description or "No description"
                            })
                        
                        # Add sampling metadata for partitioned tables
                        table_info = {
                            "columns": columns,
                            "description": table_obj.description or "No description",
                            "row_count": table_obj.num_rows or 0,
                            "size_bytes": table_obj.num_bytes or 0,
                            "created": str(table_obj.created) if table_obj.created else None,
                            "modified": str(table_obj.modified) if table_obj.modified else None
                        }
                        
                        if sampling_result["should_sample"] and table_id in sampling_result["representative_tables"]:
                            table_info["is_representative"] = True
                            table_info["sampling_note"] = f"Representative table for {sampling_result['sampling_strategy']} pattern"
                        
                        schema["datasets"][dataset_id]["tables"][table_id] = table_info
                        
                    except Exception as e:
                        print(f"         ⚠️  Limited access to table {table_id}: {e}")
                        # Add basic table info even if we can't get full details
                        schema["datasets"][dataset_id]["tables"][table_id] = {
                            "columns": [],
                            "description": "Access limited",
                            "row_count": 0,
                            "size_bytes": 0,
                            "created": None,
                            "modified": None
                        }
                
                # Add summary information for sampled datasets
                if sampling_result["should_sample"]:
                    schema["datasets"][dataset_id]["sampling_summary"] = {
                        "total_tables": len(tables),
                        "sampled_tables": len(tables_to_process),
                        "query_pattern": sampling_result["query_pattern"],
                        "note": f"Dataset sampled using {sampling_result['sampling_strategy']}. Use wildcard queries for full data access."
                    }
            
            return schema
            
        except Exception as e:
            print(f"❌ Error getting BigQuery schema: {e}")
            print(f"   Error type: {type(e).__name__}")
            print(f"   This might be due to:")
            print(f"   - API version compatibility issues")
            print(f"   - Permission restrictions")
            print(f"   - Network connectivity problems")
            print(f"   Using mock schema instead...")
            return self._get_mock_schema()
    
    def _analyze_table_sampling_strategy(self, dataset_id: str, tables: list) -> Dict:
        """Analyze table patterns and determine sampling strategy"""
        table_names = [table.table_id for table in tables]
        
        # Check for GA4 patterns (daily event tables)
        if self._is_ga4_dataset(table_names):
            return self._create_ga4_sampling_strategy(dataset_id, tables)
        
        # Check for other common partitioning patterns
        elif self._is_date_partitioned_dataset(table_names):
            return self._create_date_partitioned_sampling_strategy(dataset_id, tables)
        
        # Check for sharded tables (common in data pipelines)
        elif self._is_sharded_dataset(table_names):
            return self._create_sharded_sampling_strategy(dataset_id, tables)
        
        # No special pattern detected
        else:
            return {
                "should_sample": False,
                "sampling_strategy": "none",
                "representative_tables": tables,
                "partitioning_info": None,
                "query_pattern": None
            }
    
    def _is_ga4_dataset(self, table_names: list) -> bool:
        """Check if dataset follows GA4 pattern (daily event tables)"""
        # GA4 typically has tables like: events_20231201, events_20231202, etc.
        ga4_patterns = [
            any(name.startswith('events_') and len(name) == 16 and name[7:].isdigit() for name in table_names),
            any(name.startswith('events_intraday_') and len(name) > 16 for name in table_names),
            any(name.startswith('sessions_') and len(name) == 18 and name[8:].isdigit() for name in table_names)
        ]
        return any(ga4_patterns)
    
    def _is_date_partitioned_dataset(self, table_names: list) -> bool:
        """Check if dataset has date-based partitioning"""
        # Look for common date patterns: YYYYMMDD, YYYY-MM-DD, etc.
        date_patterns = [
            any(name.endswith('_') and len(name) > 8 and name[-8:].replace('-', '').isdigit() for name in table_names),
            any(name.endswith('_') and len(name) > 8 and name[-8:].replace('_', '').isdigit() for name in table_names)
        ]
        return any(date_patterns)
    
    def _is_sharded_dataset(self, table_names: list) -> bool:
        """Check if dataset has sharded tables"""
        # Look for tables with numeric suffixes
        sharded_patterns = [
            any(name.endswith('_') and name.split('_')[-1].isdigit() for name in table_names),
            any(name.endswith('_') and name.split('_')[-1].isdigit() and len(name.split('_')[-1]) <= 4 for name in table_names)
        ]
        return any(sharded_patterns)
    
    def _create_ga4_sampling_strategy(self, dataset_id: str, tables: list) -> Dict:
        """Create sampling strategy for GA4 datasets"""
        # Find the most recent events table
        events_tables = [t for t in tables if t.table_id.startswith('events_')]
        if not events_tables:
            events_tables = [t for t in tables if 'event' in t.table_id.lower()]
        
        if events_tables:
            # Sort by table name (assuming date format) and take the most recent
            events_tables.sort(key=lambda x: x.table_id, reverse=True)
            representative_table = events_tables[0]
            
            return {
                "should_sample": True,
                "sampling_strategy": "GA4_daily_events",
                "representative_tables": [representative_table],
                "partitioning_info": {
                    "type": "daily_partitioned",
                    "pattern": "events_YYYYMMDD",
                    "total_partitions": len(events_tables),
                    "date_range": self._extract_date_range(events_tables)
                },
                "query_pattern": f"`{self.project_id}.{dataset_id}.events_*`"
            }
        
        # Fallback to general GA4 pattern
        return {
            "should_sample": True,
            "sampling_strategy": "GA4_general",
            "representative_tables": tables[:3],  # Take first 3 tables
            "partitioning_info": {
                "type": "daily_partitioned",
                "pattern": "daily_tables",
                "total_partitions": len(tables)
            },
            "query_pattern": f"`{self.project_id}.{dataset_id}.*`"
        }
    
    def _create_date_partitioned_sampling_strategy(self, dataset_id: str, tables: list) -> Dict:
        """Create sampling strategy for date-partitioned datasets"""
        # Take a few representative tables from different time periods
        sorted_tables = sorted(tables, key=lambda x: x.table_id, reverse=True)
        representative_tables = sorted_tables[:3]  # Take 3 most recent
        
        return {
            "should_sample": True,
            "sampling_strategy": "date_partitioned",
            "representative_tables": representative_tables,
            "partitioning_info": {
                "type": "date_partitioned",
                "total_partitions": len(tables),
                "pattern": "daily_partitioned_tables"
            },
            "query_pattern": f"`{self.project_id}.{dataset_id}.*`"
        }
    
    def _create_sharded_sampling_strategy(self, dataset_id: str, tables: list) -> Dict:
        """Create sampling strategy for sharded datasets"""
        # Take a few representative shards
        representative_tables = tables[:3]
        
        return {
            "should_sample": True,
            "sampling_strategy": "sharded",
            "representative_tables": representative_tables,
            "partitioning_info": {
                "type": "sharded",
                "total_shards": len(tables),
                "pattern": "sharded_tables"
            },
            "query_pattern": f"`{self.project_id}.{dataset_id}.*`"
        }
    
    def _extract_date_range(self, tables: list) -> Dict:
        """Extract date range from table names"""
        try:
            dates = []
            for table in tables:
                table_name = table.table_id
                # Try to extract date from table name
                if '_' in table_name:
                    date_part = table_name.split('_')[-1]
                    if len(date_part) == 8 and date_part.isdigit():
                        dates.append(date_part)
            
            if dates:
                dates.sort()
                return {
                    "earliest": dates[0],
                    "latest": dates[-1],
                    "total_days": len(dates)
                }
        except:
            pass
        
        return {"earliest": "unknown", "latest": "unknown", "total_days": len(tables)}
    
    def _get_mock_schema(self) -> Dict:
        """Return a mock schema when BigQuery connection fails"""
        return {
            "project_id": self.project_id,
            "datasets": {
                "customer_data": {
                    "tables": {
                        "customer_transactions": {
                            "columns": [
                                {"name": "customer_id", "type": "STRING", "mode": "REQUIRED"},
                                {"name": "transaction_date", "type": "DATE", "mode": "REQUIRED"},
                                {"name": "amount", "type": "NUMERIC", "mode": "REQUIRED"},
                                {"name": "product_category", "type": "STRING", "mode": "NULLABLE"}
                            ],
                            "description": "Customer transaction history",
                            "row_count": 1000000,
                            "size_bytes": 50000000
                        },
                        "customer_profiles": {
                            "columns": [
                                {"name": "customer_id", "type": "STRING", "mode": "REQUIRED"},
                                {"name": "name", "type": "STRING", "mode": "REQUIRED"},
                                {"name": "email", "type": "STRING", "mode": "NULLABLE"},
                                {"name": "signup_date", "type": "DATE", "mode": "REQUIRED"},
                                {"name": "segment", "type": "STRING", "mode": "NULLABLE"}
                            ],
                            "description": "Customer profile information",
                            "row_count": 50000,
                            "size_bytes": 2000000
                        }
                    }
                },
                "analytics": {
                    "tables": {
                        "daily_metrics": {
                            "columns": [
                                {"name": "date", "type": "DATE", "mode": "REQUIRED"},
                                {"name": "metric_name", "type": "STRING", "mode": "REQUIRED"},
                                {"name": "metric_value", "type": "NUMERIC", "mode": "REQUIRED"},
                                {"name": "dimension", "type": "STRING", "mode": "NULLABLE"}
                            ],
                            "description": "Daily business metrics",
                            "row_count": 10000,
                            "size_bytes": 1000000
                        }
                    }
                }
            }
        }
    
    def execute_query(self, query: str) -> Dict:
        """Execute a BigQuery SQL query"""
        if not self.client:
            return {"error": "BigQuery client not initialized"}
        
        try:
            query_job = self.client.query(query)
            results = query_job.result()
            
            # Convert results to a list of dictionaries
            rows = []
            for row in results:
                rows.append(dict(row.items()))
            
            return {
                "success": True,
                "rows": rows,
                "total_rows": len(rows),
                "schema": [{"name": field.name, "type": field.field_type} for field in results.schema]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "rows": [],
                "total_rows": 0
            }
    
    def get_table_preview(self, dataset_id: str, table_id: str, limit: int = 10) -> Dict:
        """Get a preview of a specific table"""
        query = f"""
        SELECT * FROM `{self.project_id}.{dataset_id}.{table_id}`
        LIMIT {limit}
        """
        return self.execute_query(query)
    
    def analyze_table_stats(self, dataset_id: str, table_id: str) -> Dict:
        """Get statistics about a specific table"""
        query = f"""
        SELECT 
            COUNT(*) as total_rows,
            COUNT(DISTINCT *) as unique_rows,
            MIN(_PARTITIONTIME) as earliest_partition,
            MAX(_PARTITIONTIME) as latest_partition
        FROM `{self.project_id}.{dataset_id}.{table_id}`
        """
        return self.execute_query(query)
    
    def format_schema_for_display(self, schema: Dict) -> str:
        """Format the schema into a readable string"""
        output = f"BigQuery Project: {schema['project_id']}\n"
        output += "=" * 50 + "\n\n"
        
        for dataset_name, dataset in schema["datasets"].items():
            output += f"Dataset: {dataset_name}\n"
            if dataset.get("description"):
                output += f"Description: {dataset['description']}\n"
            output += "-" * 30 + "\n"
            
            for table_name, table in dataset["tables"].items():
                output += f"  Table: {table_name}\n"
                if table.get("description"):
                    output += f"    Description: {table['description']}\n"
                if table.get("row_count"):
                    output += f"    Rows: {table['row_count']:,}\n"
                if table.get("size_bytes"):
                    output += f"    Size: {table['size_bytes'] / (1024*1024):.2f} MB\n"
                
                output += "    Columns:\n"
                for col in table["columns"]:
                    col_info = f"      - {col['name']}: {col['type']}"
                    if col.get("mode") and col["mode"] != "NULLABLE":
                        col_info += f" ({col['mode']})"
                    if col.get("description"):
                        col_info += f" - {col['description']}"
                    output += col_info + "\n"
                output += "\n"
        
        return output


# Example usage and testing
if __name__ == "__main__":
    # Test the connector
    connector = BigQueryConnector("your-project-id")
    schema = connector.get_project_schema()
    print(connector.format_schema_for_display(schema))
