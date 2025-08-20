#!/usr/bin/env python3
"""
BigQuery Schema Cache Manager
Utilities for managing cached BigQuery project schemas.
"""

import os
import pickle
from pathlib import Path
from datetime import datetime
import json

class BigQueryCacheManager:
    """Manages BigQuery schema cache files"""
    
    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
    
    def list_cache_files(self) -> list:
        """List all cache files with their details"""
        cache_files = []
        
        if not self.cache_dir.exists():
            return cache_files
        
        for cache_file in self.cache_dir.glob("*.pkl"):
            try:
                file_info = cache_file.stat()
                cache_age = datetime.now().timestamp() - file_info.st_mtime
                
                # Try to load cache metadata
                try:
                    with open(cache_file, 'rb') as f:
                        cached_data = pickle.load(f)
                    
                    cache_info = {
                        'filename': cache_file.name,
                        'size_mb': round(file_info.st_size / (1024 * 1024), 2),
                        'age_hours': round(cache_age / 3600, 1),
                        'project_id': cached_data.get('project_id', 'unknown'),
                        'cached_at': cached_data.get('cached_at', 'unknown'),
                        'dataset_count': len(cached_data.get('schema', {}).get('datasets', {})),
                        'table_count': sum(len(d.get('tables', {})) for d in cached_data.get('schema', {}).get('datasets', {}).values())
                    }
                except Exception:
                    # If we can't load the cache, just show file info
                    cache_info = {
                        'filename': cache_file.name,
                        'size_mb': round(file_info.st_size / (1024 * 1024), 2),
                        'age_hours': round(cache_age / 3600, 1),
                        'project_id': 'corrupted',
                        'cached_at': 'unknown',
                        'dataset_count': 0,
                        'table_count': 0
                    }
                
                cache_files.append(cache_info)
                
            except Exception as e:
                print(f"⚠️  Error reading cache file {cache_file.name}: {e}")
        
        return sorted(cache_files, key=lambda x: x['age_hours'])
    
    def display_cache_info(self):
        """Display information about all cache files"""
        cache_files = self.list_cache_files()
        
        if not cache_files:
            print("📁 No cache files found.")
            return
        
        print(f"📁 Cache Directory: {self.cache_dir.absolute()}")
        print("=" * 80)
        print(f"{'Filename':<25} {'Project':<20} {'Datasets':<8} {'Tables':<8} {'Size':<8} {'Age':<8}")
        print("-" * 80)
        
        for cache in cache_files:
            age_str = f"{cache['age_hours']:.1f}h"
            if cache['age_hours'] > 24:
                age_str = f"{cache['age_hours']/24:.1f}d"
            
            print(f"{cache['filename']:<25} {cache['project_id']:<20} {cache['dataset_count']:<8} {cache['table_count']:<8} {cache['size_mb']:<8} {age_str:<8}")
        
        print("-" * 80)
        print(f"Total cache files: {len(cache_files)}")
    
    def clear_cache(self, filename: str = None):
        """Clear specific cache file or all cache files"""
        if filename:
            # Clear specific file
            cache_file = self.cache_dir / filename
            if cache_file.exists():
                try:
                    cache_file.unlink()
                    print(f"🗑️  Deleted cache file: {filename}")
                except Exception as e:
                    print(f"❌ Failed to delete {filename}: {e}")
            else:
                print(f"❌ Cache file not found: {filename}")
        else:
            # Clear all cache files
            cache_files = list(self.cache_dir.glob("*.pkl"))
            if not cache_files:
                print("📁 No cache files to clear.")
                return
            
            deleted_count = 0
            for cache_file in cache_files:
                try:
                    cache_file.unlink()
                    deleted_count += 1
                except Exception as e:
                    print(f"⚠️  Failed to delete {cache_file.name}: {e}")
            
            print(f"🗑️  Deleted {deleted_count} cache file(s)")
    
    def load_cached_schema(self) -> dict | None:
        """Load cached BigQuery schema if it exists and is recent"""
        try:
            # Ensure cache directory exists
            if not self.cache_dir.exists():
                return None
            
            # Look for any .pkl file in the cache directory
            cache_files = list(self.cache_dir.glob("*.pkl"))
            
            if not cache_files:
                return None
            
            # Use the most recent cache file
            cache_file = max(cache_files, key=lambda f: f.stat().st_mtime)
            
            # Check if cache is less than 24 hours old
            cache_age = datetime.now().timestamp() - cache_file.stat().st_mtime
            if cache_age > 86400:  # 24 hours in seconds
                print(f"   ⏰ Cache is older than 24 hours, refreshing...")
                return None
            
            with open(cache_file, 'rb') as f:
                cached_data = pickle.load(f)
                print(f"   📁 Loaded cached schema from {cache_file.name}")
                print(f"   📊 Cached schema contains {len(cached_data.get('datasets', {}))} datasets")
                return cached_data
                
        except Exception as e:
            print(f"   ⚠️  Failed to load cached schema: {e}")
            return None
    
    def save_schema_cache(self, schema: dict):
        """Save BigQuery schema to cache file"""
        try:
            # Create a filename based on project ID and timestamp
            project_id = schema.get('project_id', 'unknown')
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            cache_filename = f"bigquery_schema_{project_id}_{timestamp}.pkl"
            cache_file = self.cache_dir / cache_filename
            
            cache_data = {
                'schema': schema,
                'cached_at': datetime.now().isoformat(),
                'project_id': project_id
            }
            
            with open(cache_file, 'wb') as f:
                pickle.dump(cache_data, f)
            
            print(f"   💾 Schema cached to {cache_file.name}")
            
            # Clean up old cache files (keep only the 5 most recent)
            self._cleanup_old_cache_files(project_id, keep_count=5)
            
        except Exception as e:
            print(f"   ⚠️  Failed to cache schema: {e}")
    
    def _cleanup_old_cache_files(self, project_id: str, keep_count: int = 5):
        """Clean up old cache files for a specific project"""
        try:
            # Find all cache files for this project
            project_cache_files = []
            for cache_file in self.cache_dir.glob(f"bigquery_schema_{project_id}_*.pkl"):
                project_cache_files.append(cache_file)
            
            # Sort by modification time (newest first)
            project_cache_files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
            
            # Remove old files beyond the keep count
            for old_file in project_cache_files[keep_count:]:
                try:
                    old_file.unlink()
                    print(f"   🗑️  Cleaned up old cache file: {old_file.name}")
                except Exception as e:
                    print(f"   ⚠️  Failed to clean up {old_file.name}: {e}")
                    
        except Exception as e:
            print(f"   ⚠️  Cache cleanup failed: {e}")
    
    def export_cache_info(self, filename: str = None):
        """Export cache information to JSON file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"cache_info_{timestamp}.json"
        
        cache_files = self.list_cache_files()
        
        export_data = {
            'exported_at': datetime.now().isoformat(),
            'cache_directory': str(self.cache_dir.absolute()),
            'cache_files': cache_files
        }
        
        try:
            with open(filename, 'w') as f:
                json.dump(export_data, f, indent=2)
            print(f"💾 Cache information exported to: {filename}")
        except Exception as e:
            print(f"❌ Failed to export cache info: {e}")
    
    def validate_cache(self, filename: str):
        """Validate a specific cache file"""
        cache_file = self.cache_dir / filename
        
        if not cache_file.exists():
            print(f"❌ Cache file not found: {filename}")
            return False
        
        try:
            with open(cache_file, 'rb') as f:
                cached_data = pickle.load(f)
            
            # Check required fields
            required_fields = ['schema', 'cached_at', 'project_id']
            missing_fields = [field for field in required_fields if field not in cached_data]
            
            if missing_fields:
                print(f"❌ Cache file {filename} is corrupted (missing: {missing_fields})")
                return False
            
            schema = cached_data['schema']
            if 'datasets' not in schema:
                print(f"❌ Cache file {filename} has invalid schema structure")
                return False
            
            print(f"✅ Cache file {filename} is valid")
            print(f"   Project: {cached_data['project_id']}")
            print(f"   Cached: {cached_data['cached_at']}")
            print(f"   Datasets: {len(schema['datasets'])}")
            
            return True
            
        except Exception as e:
            print(f"❌ Cache file {filename} is corrupted: {e}")
            return False
    
    def refresh_cache(self, project_id: str = None):
        """Force refresh of cache by deleting old cache files"""
        if not project_id:
            project_id = os.getenv("BIGQUERY_PROJECT_ID")
        
        if not project_id:
            print("❌ No project ID specified. Set BIGQUERY_PROJECT_ID environment variable.")
            return
        
        # Find and delete cache files for this project
        cache_files = self.list_cache_files()
        project_caches = [c for c in cache_files if c['project_id'] == project_id]
        
        if not project_caches:
            print(f"📁 No cache files found for project: {project_id}")
            return
        
        print(f"🔄 Refreshing cache for project: {project_id}")
        for cache in project_caches:
            cache_file = self.cache_dir / cache['filename']
            try:
                cache_file.unlink()
                print(f"   🗑️  Deleted: {cache['filename']}")
            except Exception as e:
                print(f"   ⚠️  Failed to delete {cache['filename']}: {e}")
        
        print(f"✅ Cache refreshed. Run the agent again to rebuild cache.")

def main():
    """Main function for cache management CLI"""
    import argparse
    
    parser = argparse.ArgumentParser(description="BigQuery Schema Cache Manager")
    parser.add_argument("--list", "-l", action="store_true", help="List all cache files")
    parser.add_argument("--clear", "-c", metavar="FILENAME", help="Clear specific cache file or all if no filename")
    parser.add_argument("--export", "-e", metavar="FILENAME", help="Export cache information to JSON file")
    parser.add_argument("--validate", "-v", metavar="FILENAME", help="Validate a specific cache file")
    parser.add_argument("--refresh", "-r", metavar="PROJECT_ID", help="Refresh cache for specific project")
    
    args = parser.parse_args()
    
    manager = BigQueryCacheManager()
    
    if args.list:
        manager.display_cache_info()
    elif args.clear is not None:
        manager.clear_cache(args.clear if args.clear else None)
    elif args.export:
        manager.export_cache_info(args.export)
    elif args.validate:
        manager.validate_cache(args.validate)
    elif args.refresh:
        manager.refresh_cache(args.refresh)
    else:
        # Default: show cache info
        manager.display_cache_info()
        print("\n💡 Use --help for more options")

if __name__ == "__main__":
    main()
