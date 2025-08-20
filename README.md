# BigQuery Agent with LangGraph

A sophisticated BigQuery agent built with LangGraph that automatically categorizes user requests into Data Engineering or Data Science tasks, analyzes BigQuery schemas, and provides appropriate solutions.

## Features

- **Intelligent Request Classification**: Automatically categorizes requests as Data Engineering or Data Science
- **Real BigQuery Integration**: Connects to actual BigQuery projects and analyzes real schemas
- **Data Engineering Support**: Creates comprehensive execution plans with SQL scripts and ETL pipelines
- **Data Science Support**: Generates complete Jupyter notebooks for analysis and visualization
- **Graph Visualization**: Built-in tools to visualize the agent's workflow
- **Flexible Authentication**: Supports both service account keys and Application Default Credentials

## Architecture

The agent uses a LangGraph workflow with the following nodes:

1. **Message Classification**: Analyzes user input and categorizes the request
2. **Schema Analysis**: Connects to BigQuery and analyzes available tables and datasets
3. **Data Engineering Handler**: Creates execution plans for infrastructure changes
4. **Data Science Handler**: Generates analysis notebooks
5. **Response Generation**: Formats the final output based on request type

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

Copy `config.env.example` to `.env` and configure:

```bash
# BigQuery Configuration
BIGQUERY_PROJECT_ID=your-actual-project-id
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json

# Gemini API Key
GEMINI_API_KEY=your-gemini-api-key
```

### 3. Run the Agent

```bash
python main.py
```

## Configuration Options

### BigQuery Authentication

**Option 1: Service Account Key**
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account-key.json"
export BIGQUERY_PROJECT_ID="your-project-id"
```

**Option 2: Application Default Credentials (Recommended for GCP)**
```bash
gcloud auth application-default login
export BIGQUERY_PROJECT_ID="your-project-id"
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `BIGQUERY_PROJECT_ID` | Your Google Cloud project ID | Required |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to service account JSON | Optional (uses ADC) |
| `GEMINI_API_KEY` | Gemini API key for LLM | Required |
| `AGENT_LOG_LEVEL` | Logging level | INFO |
| `SAVE_OUTPUTS` | Save outputs to files | true |
| `OUTPUT_DIR` | Output directory | ./outputs |

## Usage Examples

### Data Engineering Requests

```
"Create a new table for customer segmentation with daily aggregation"
"Build a data pipeline to transform raw sales data"
"Modify the ETL process to include new data sources"
"Set up data quality monitoring for the customer table"
```

### Data Science Requests

```
"Analyze customer churn patterns and create visualizations"
"Investigate seasonal trends in product performance"
"Create a customer lifetime value analysis"
"Build a predictive model for sales forecasting"
```

## Output Examples

### Data Engineering Output

The agent provides:
- Detailed execution plan
- SQL scripts for schema changes
- ETL pipeline modifications
- Data quality checks
- Testing and deployment steps

### Data Science Output

The agent generates:
- Complete Jupyter notebook
- BigQuery connection code
- Data exploration steps
- Analysis methodology
- Visualization code
- Conclusions and recommendations

## Project Structure

```
langgraph_project_test/
├── main.py                 # Main agent application
├── bigquery_connector.py   # BigQuery integration module
├── graph_visualizer.py     # Graph visualization utilities
├── cache_manager.py        # Cache management utilities
├── app.py                  # Web application backend
├── start_web_app.py        # Web application startup script
├── requirements.txt        # Python dependencies
├── config.env.example      # Environment configuration template
├── README.md              # This file
├── pyproject.toml         # Project configuration
├── templates/              # Web application templates
│   └── index.html         # Main web interface
└── cache/                  # Cached BigQuery schemas (auto-created)
```

## Graph Visualization

The agent includes built-in graph visualization tools:

```python
from graph_visualizer import quick_visualize

# Visualize the agent's workflow
quick_visualize(graph, "bigquery_agent")
```

This will:
- Display the graph structure in the console
- Save Mermaid diagrams to files
- Render HTML visualizations in Jupyter environments

## Web Application

The BigQuery Agent now includes a modern web interface for easy interaction:

### Features
- **Beautiful UI**: Modern, responsive design with Tailwind CSS
- **Authentication**: Secure BigQuery project connection
- **Schema Visualization**: Intuitive exploration of project structure
- **Request Processing**: Easy submission and viewing of agent responses
- **Cache Management**: Built-in cache information and management
- **Responsive Design**: Works on desktop and mobile devices

### Quick Start
```bash
# Install web dependencies
pip install flask flask-cors

# Start the web application
python start_web_app.py
```

### Web Interface Workflow
1. **Connect**: Enter BigQuery project ID and optional credentials
2. **Explore**: View project schema with intelligent sampling for large datasets
3. **Request**: Submit Data Engineering or Data Science requests
4. **Results**: View formatted responses with copy/download options

### Web Application Benefits
- **No Command Line**: Intuitive point-and-click interface
- **Visual Schema**: Easy exploration of BigQuery structure
- **Professional Look**: Modern, enterprise-ready interface
- **Cross-Platform**: Works in any modern web browser
- **Real-time Updates**: Live schema refresh and cache management

## Schema Caching

The agent automatically caches BigQuery project schemas for faster subsequent runs:

### Automatic Caching
- **First Run**: Analyzes and caches the complete BigQuery project structure
- **Subsequent Runs**: Loads cached schema instantly (if less than 24 hours old)
- **Cache Location**: `./cache/bigquery_schema_cache.pkl`

### Cache Management
```bash
# List all cache files
python cache_manager.py --list

# Clear all cache files
python cache_manager.py --clear

# Clear specific cache file
python cache_manager.py --clear bigquery_schema_cache.pkl

# Validate cache file
python cache_manager.py --validate bigquery_schema_cache.pkl

# Export cache information
python cache_manager.py --export cache_report.json

# Force refresh cache for a project
python cache_manager.py --refresh your-project-id
```

### Cache Benefits
- **Faster Startup**: No need to re-analyze BigQuery structure on every run
- **Offline Capability**: Can work with cached schemas even without BigQuery access
- **Reduced API Calls**: Minimizes BigQuery API usage
- **Better Performance**: Instant schema access for request processing

## Advanced Usage

### Custom BigQuery Connector

```python
from bigquery_connector import BigQueryConnector

# Initialize with custom project
connector = BigQueryConnector("my-project-id")

# Get schema
schema = connector.get_project_schema()

# Execute custom queries
result = connector.execute_query("SELECT * FROM dataset.table LIMIT 10")

# Get table previews
preview = connector.get_table_preview("dataset", "table", limit=5)
```

### Extending the Agent

Add new node types by:

1. Creating new functions in `main.py`
2. Adding them to the graph with `graph_builder.add_node()`
3. Connecting them with appropriate edges

## Troubleshooting

### Common Issues

1. **BigQuery Connection Failed**
   - Verify your project ID is correct
   - Check authentication credentials
   - Ensure BigQuery API is enabled

2. **Gemini API Errors**
   - Verify your API key is valid
   - Check API quotas and limits

3. **Schema Analysis Issues**
   - Ensure your service account has BigQuery permissions
   - Check dataset and table access rights

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the code examples
3. Open an issue on GitHub

## Roadmap

- [ ] Add support for more data sources (Snowflake, Redshift)
- [ ] Implement data lineage tracking
- [ ] Add data quality scoring
- [ ] Create web-based interface
- [ ] Add support for custom ML models
- [ ] Implement automated testing for generated code
