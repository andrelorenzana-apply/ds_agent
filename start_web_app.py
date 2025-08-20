#!/usr/bin/env python3
"""
BigQuery Agent Web Application Startup Script
Handles configuration and startup of the web interface.
"""

import os
import sys
import logging
from pathlib import Path
import subprocess

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ Loaded environment variables from .env file")
except ImportError:
    print("⚠️  python-dotenv not installed, using system environment variables")
    print("   Install with: pip install python-dotenv")

def check_dependencies():
    """Check if required dependencies are installed"""
    required_packages = ['flask', 'flask_cors']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n💡 Install them with:")
        print(f"   pip install {' '.join(missing_packages)}")
        return False
    
    return True

def check_environment():
    """Check environment configuration"""
    print("🔍 Checking environment configuration...")
    
    # Check for required environment variables
    required_vars = ['GEMINI_API_KEY']
    missing_vars = []
    
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            missing_vars.append(var)
        else:
            # Show first few characters of the API key for verification
            display_value = value[:8] + "..." if len(value) > 8 else value
            print(f"✅ {var}: {display_value}")
    
    if missing_vars:
        print("❌ Missing environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\n💡 Set them in your .env file or environment:")
        print("   export GEMINI_API_KEY='your-api-key'")
        
        # Debug: Show what's in the .env file
        env_file = Path('.env')
        if env_file.exists():
            print(f"\n🔍 Found .env file at: {env_file.absolute()}")
            try:
                with open(env_file, 'r') as f:
                    content = f.read()
                    print("📄 .env file contents:")
                    for line in content.split('\n'):
                        if line.strip() and not line.startswith('#'):
                            print(f"   {line}")
            except Exception as e:
                print(f"⚠️  Could not read .env file: {e}")
        else:
            print(f"\n❌ No .env file found at: {Path.cwd()}")
        
        return False
    
    # Check for BigQuery project ID
    project_id = os.getenv('BIGQUERY_PROJECT_ID')
    if not project_id:
        print("⚠️  BIGQUERY_PROJECT_ID not set")
        print("   Users will need to enter it in the web interface")
    else:
        print(f"✅ BIGQUERY_PROJECT_ID: {project_id}")
    
    print("✅ Environment check completed")
    return True

def create_templates_directory():
    """Create templates directory if it doesn't exist"""
    templates_dir = Path("templates")
    if not templates_dir.exists():
        print("📁 Creating templates directory...")
        templates_dir.mkdir(exist_ok=True)
        print("✅ Templates directory created")
    else:
        print("✅ Templates directory exists")

def start_web_app():
    """Start the web application"""
    print("🚀 Starting BigQuery Agent Web Application...")
    
    # Set Flask environment
    os.environ['FLASK_ENV'] = 'development'
    os.environ['FLASK_DEBUG'] = '1'
    
    try:
        # Import and run the app
        from app import app
        
        print("✅ Web application loaded successfully")
        print("🌐 Access the application at: http://localhost:5000")
        print("📱 Press Ctrl+C to stop the server")
        print("-" * 50)
        
        app.run(debug=True, host='0.0.0.0', port=5000)
        
    except ImportError as e:
        print(f"❌ Failed to import web application: {e}")
        print("💡 Make sure all dependencies are installed")
        return False
    except Exception as e:
        print(f"❌ Failed to start web application: {e}")
        return False

def main():
    """Main startup function"""
    print("🚀 BigQuery Agent Web Application")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        print("\n❌ Cannot start web application due to missing dependencies")
        sys.exit(1)
    
    # Check environment
    if not check_environment():
        print("\n❌ Environment configuration issues found")
        print("   Please fix them before starting the web application")
        sys.exit(1)
    
    # Create necessary directories
    create_templates_directory()
    
    print("\n🎯 Starting web application...")
    print("=" * 50)
    
    # Start the application
    if not start_web_app():
        print("\n❌ Failed to start web application")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Web application stopped by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
