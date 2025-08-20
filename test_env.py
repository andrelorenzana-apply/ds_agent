#!/usr/bin/env python3
"""
Test script to verify environment variable loading
"""

import os
from pathlib import Path

def test_env_loading():
    """Test environment variable loading"""
    print("🔍 Testing Environment Variable Loading")
    print("=" * 50)
    
    # Check if .env file exists
    env_file = Path('.env')
    print(f"📁 Current working directory: {Path.cwd()}")
    print(f"📄 .env file exists: {env_file.exists()}")
    
    if env_file.exists():
        print(f"📄 .env file path: {env_file.absolute()}")
        print(f"📄 .env file size: {env_file.stat().st_size} bytes")
        
        # Read and display .env contents
        try:
            with open(env_file, 'r') as f:
                content = f.read()
                print(f"\n📄 .env file contents:")
                print("-" * 30)
                for i, line in enumerate(content.split('\n'), 1):
                    if line.strip():
                        if line.startswith('#'):
                            print(f"{i:2d}: {line}")
                        else:
                            # Mask sensitive values
                            if '=' in line:
                                key, value = line.split('=', 1)
                                if 'KEY' in key.upper() or 'SECRET' in key.upper():
                                    masked_value = value[:8] + "..." if len(value) > 8 else value
                                    print(f"{i:2d}: {key}={masked_value}")
                                else:
                                    print(f"{i:2d}: {line}")
                            else:
                                print(f"{i:2d}: {line}")
                print("-" * 30)
        except Exception as e:
            print(f"❌ Error reading .env file: {e}")
    else:
        print("❌ No .env file found!")
        print("💡 Create a .env file with your configuration")
    
    print("\n🔍 Environment Variables Check")
    print("-" * 30)
    
    # Check specific variables
    env_vars = {
        'GEMINI_API_KEY': 'Gemini API Key',
        'BIGQUERY_PROJECT_ID': 'BigQuery Project ID',
        'GOOGLE_APPLICATION_CREDENTIALS': 'Google Credentials Path'
    }
    
    for var, description in env_vars.items():
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            if 'KEY' in var or 'SECRET' in var or 'CREDENTIALS' in var:
                display_value = value[:8] + "..." if len(value) > 8 else value
            else:
                display_value = value
            print(f"✅ {var}: {display_value}")
        else:
            print(f"❌ {var}: Not set")
    
    print("\n🔍 Testing dotenv loading")
    print("-" * 30)
    
    # Try to load dotenv
    try:
        from dotenv import load_dotenv
        print("✅ python-dotenv imported successfully")
        
        # Load .env file
        load_dotenv()
        print("✅ load_dotenv() called successfully")
        
        # Check if variables are now loaded
        print("\n🔍 After load_dotenv() - Environment Variables Check")
        print("-" * 50)
        
        for var, description in env_vars.items():
            value = os.getenv(var)
            if value:
                # Mask sensitive values
                if 'KEY' in var or 'SECRET' in var or 'CREDENTIALS' in var:
                    display_value = value[:8] + "..." if len(value) > 8 else value
                else:
                    display_value = value
                print(f"✅ {var}: {display_value}")
            else:
                print(f"❌ {var}: Still not set")
                
    except ImportError:
        print("❌ python-dotenv not installed")
        print("💡 Install with: pip install python-dotenv")
    except Exception as e:
        print(f"❌ Error with dotenv: {e}")

if __name__ == "__main__":
    test_env_loading()
