#!/usr/bin/env python3
"""
BigQuery Agent Web Application
Flask backend for the web interface.
"""

from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import os
import json
from datetime import datetime
import secrets
from bigquery_connector import BigQueryConnector
from cache_manager import BigQueryCacheManager
import logging

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # Continue without dotenv if not available

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))
CORS(app)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

class BigQueryWebAgent:
    """Web interface for BigQuery agent"""
    
    def __init__(self):
        self.cache_manager = BigQueryCacheManager()
        self.current_connector = None
    
    def authenticate_project(self, project_id: str, credentials_path: str = None) -> dict:
        """Authenticate with BigQuery project"""
        try:
            connector = BigQueryConnector(project_id, credentials_path)
            if connector.client:
                self.current_connector = connector
                return {
                    "success": True,
                    "message": f"Successfully connected to project: {project_id}",
                    "project_id": project_id
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to connect to BigQuery. Check your credentials and project ID."
                }
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            return {
                "success": False,
                "message": f"Authentication failed: {str(e)}"
            }
    
    def get_project_schema(self, use_cache: bool = True) -> dict:
        """Get BigQuery project schema"""
        if not self.current_connector:
            return {"error": "No active BigQuery connection"}
        
        try:
            # Try cache first if requested
            if use_cache:
                logger.info("Attempting to load cached schema...")
                cached_schema = self.cache_manager.load_cached_schema()
                if cached_schema:
                    logger.info("Successfully loaded cached schema")
                    return {
                        "success": True,
                        "schema": cached_schema['schema'],
                        "source": "cache",
                        "cached_at": cached_schema['cached_at']
                    }
                else:
                    logger.info("No cached schema found, will fetch fresh")
            
            # Get fresh schema
            logger.info("Fetching fresh schema from BigQuery...")
            schema = self.current_connector.get_project_schema()
            if schema:
                # Cache the schema
                logger.info("Caching fresh schema...")
                self.cache_manager.save_schema_cache(schema)
                return {
                    "success": True,
                    "schema": schema,
                    "source": "fresh",
                    "cached_at": datetime.now().isoformat()
                }
            else:
                return {"error": "Failed to retrieve schema"}
                
        except Exception as e:
            logger.error(f"Schema retrieval error: {e}")
            return {"error": f"Schema retrieval failed: {str(e)}"}
    
    def process_request(self, user_request: str) -> dict:
        """Process user request using the agent"""
        try:
            from main import graph, llm
            from langchain_core.messages import HumanMessage
            
            # Get current schema
            schema_result = self.get_project_schema(use_cache=True)
            if not schema_result.get("success"):
                return {"error": "No schema available for processing"}
            
            schema = schema_result["schema"]
            
            # Initialize state and run the graph
            initial_state = {
                "messages": [HumanMessage(content=user_request)],
                "message_type": None,
                "bigquery_schema": schema,
                "data_engineering_plan": None,
                "data_science_notebook": None,
                "final_response": None
            }
            
            # Run the graph
            final_state = graph.invoke(initial_state)
            
            return {
                "success": True,
                "request": user_request,
                "response": final_state["final_response"],
                "message_type": final_state["message_type"],
                "processed_at": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Request processing error: {e}")
            return {"error": f"Request processing failed: {str(e)}"}

# Initialize the agent
agent = BigQueryWebAgent()

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/api/auth', methods=['POST'])
def authenticate():
    """Authenticate with BigQuery project"""
    try:
        # Check if request has JSON content
        if not request.is_json:
            return jsonify({
                "success": False, 
                "message": "Request must be JSON. Content-Type should be 'application/json'"
            }), 400
        
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False, 
                "message": "No JSON data received"
            }), 400
        
        project_id = data.get('project_id')
        credentials_path = data.get('credentials_path')
        
        if not project_id:
            return jsonify({"success": False, "message": "Project ID is required"})
        
        # Store project ID in session
        session['project_id'] = project_id
        
        # Authenticate
        result = agent.authenticate_project(project_id, credentials_path)
        
        if result["success"]:
            session['authenticated'] = True
            session['project_id'] = project_id
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        return jsonify({"success": False, "message": f"Authentication error: {str(e)}"})

@app.route('/api/schema')
def get_schema():
    """Get BigQuery project schema"""
    try:
        if not session.get('authenticated'):
            return jsonify({"error": "Not authenticated"})
        
        use_cache = request.args.get('use_cache', 'true').lower() == 'true'
        result = agent.get_project_schema(use_cache=use_cache)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Schema retrieval error: {e}")
        return jsonify({"error": f"Schema retrieval failed: {str(e)}"})

@app.route('/api/process', methods=['POST'])
def process_request():
    """Process user request"""
    try:
        if not session.get('authenticated'):
            return jsonify({"error": "Not authenticated"})
        
        data = request.get_json()
        user_request = data.get('request')
        
        if not user_request:
            return jsonify({"error": "Request is required"})
        
        result = agent.process_request(user_request)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Request processing error: {e}")
        return jsonify({"error": f"Request processing failed: {str(e)}"})

@app.route('/api/cache/status')
def cache_status():
    """Get cache status"""
    try:
        cache_files = agent.cache_manager.list_cache_files()
        return jsonify({
            "success": True,
            "cache_files": cache_files,
            "cache_dir": str(agent.cache_manager.cache_dir.absolute())
        })
    except Exception as e:
        logger.error(f"Cache status error: {e}")
        return jsonify({"error": f"Cache status failed: {str(e)}"})

@app.route('/api/cache/clear', methods=['POST'])
def clear_cache():
    """Clear cache"""
    try:
        data = request.get_json()
        filename = data.get('filename') if data else None
        
        agent.cache_manager.clear_cache(filename)
        return jsonify({"success": True, "message": "Cache cleared successfully"})
        
    except Exception as e:
        logger.error(f"Cache clear error: {e}")
        return jsonify({"error": f"Cache clear failed: {str(e)}"})

@app.route('/api/project/status')
def project_status():
    """Get current project status"""
    try:
        if not session.get('authenticated'):
            return jsonify({"authenticated": False})
        
        return jsonify({
            "authenticated": True,
            "project_id": session.get('project_id'),
            "connector_active": agent.current_connector is not None
        })
        
    except Exception as e:
        logger.error(f"Project status error: {e}")
        return jsonify({"error": f"Status check failed: {str(e)}"})

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
