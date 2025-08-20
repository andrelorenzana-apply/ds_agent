from dotenv import load_dotenv
from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, AIMessage
from pydantic import BaseModel, Field
from typing_extensions import TypedDict
import os
import json
from pathlib import Path
import pickle
from datetime import datetime

load_dotenv()

# Initialize the LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash",
    google_api_key=os.getenv("GEMINI_API_KEY")
)

class MessageClassifier(BaseModel):
    message_type: Literal["Data Engineering", "Data Science"] = Field(
        ...,
        description="Classify the message into a category"
    )

class State(TypedDict):
    messages: Annotated[list, add_messages]
    message_type: str | None
    bigquery_schema: dict | None
    data_engineering_plan: str | None
    data_science_notebook: str | None
    final_response: str | None

class BigQueryProjectAnalyzer:
    """Handles automatic BigQuery project analysis and caching"""
    
    def __init__(self, cache_file: str = "bigquery_schema_cache.pkl"):
        self.cache_file = Path(cache_file)
        self.cache_dir = Path("cache")
        self.cache_dir.mkdir(exist_ok=True)
        self.cache_file = self.cache_dir / cache_file
    
    def load_cached_schema(self) -> dict | None:
        """Load cached BigQuery schema if it exists and is recent"""
        if not self.cache_file.exists():
            return None
        
        try:
            # Check if cache is less than 24 hours old
            cache_age = datetime.now().timestamp() - self.cache_file.stat().st_mtime
            if cache_age > 86400:  # 24 hours in seconds
                print("   ⏰ Cache is older than 24 hours, refreshing...")
                return None
            
            with open(self.cache_file, 'rb') as f:
                cached_data = pickle.load(f)
                print(f"   📁 Loaded cached schema from {self.cache_file}")
                print(f"   📊 Cached schema contains {len(cached_data.get('datasets', {}))} datasets")
                return cached_data
                
        except Exception as e:
            print(f"   ⚠️  Failed to load cached schema: {e}")
            return None
    
    def save_schema_cache(self, schema: dict):
        """Save BigQuery schema to cache file"""
        try:
            cache_data = {
                'schema': schema,
                'cached_at': datetime.now().isoformat(),
                'project_id': schema.get('project_id', 'unknown')
            }
            
            with open(self.cache_file, 'wb') as f:
                pickle.dump(cache_data, f)
            
            print(f"   💾 Schema cached to {self.cache_file}")
            
        except Exception as e:
            print(f"   ⚠️  Failed to cache schema: {e}")
    
    def analyze_project_structure(self) -> dict:
        """Analyze BigQuery project structure with caching"""
        print("\n🔍 Analyzing BigQuery Project Structure...")
        
        # Try to load from cache first
        cached_schema = self.load_cached_schema()
        if cached_schema:
            return cached_schema['schema']
        
        # If no cache, analyze the project
        from bigquery_connector import BigQueryConnector
        
        # Get BigQuery project ID from environment
        project_id = os.getenv("BIGQUERY_PROJECT_ID")
        
        if not project_id:
            error_msg = """
❌ BIGQUERY_PROJECT_ID environment variable is not set!

To fix this, please:

1. Set your BigQuery project ID:
   export BIGQUERY_PROJECT_ID="your-actual-project-id"

2. Or add it to your .env file:
   BIGQUERY_PROJECT_ID=your-actual-project-id

3. Make sure you're authenticated with gcloud:
   gcloud auth application-default login
   gcloud config set project your-actual-project-id
            """
            print(error_msg)
            return None
        
        print(f"   🔍 Connecting to BigQuery project: {project_id}")
        
        # Initialize BigQuery connector
        connector = BigQueryConnector(project_id)
        
        # Get the actual schema
        schema = connector.get_project_schema()
        
        if schema:
            # Cache the schema for future use
            self.save_schema_cache(schema)
            
            # Display schema summary
            print("\n📊 BigQuery Project Structure Summary:")
            print("=" * 60)
            
            total_tables = 0
            total_sampled = 0
            
            for dataset_name, dataset in schema["datasets"].items():
                table_count = len(dataset["tables"])
                total_tables += table_count
                
                print(f"📁 Dataset: {dataset_name}")
                print(f"   📋 Tables: {table_count}")
                
                if dataset.get("description"):
                    print(f"   📝 Description: {dataset['description']}")
                
                # Show sampling information if applicable
                if dataset.get("sampling_strategy") and dataset.get("sampling_strategy") != "none":
                    sampling_info = dataset.get("sampling_summary", {})
                    print(f"   🎯 Sampling: {dataset['sampling_strategy']}")
                    print(f"      📊 Total tables: {sampling_info.get('total_tables', 'unknown')}")
                    print(f"      🗃️  Sampled tables: {sampling_info.get('sampled_tables', 'unknown')}")
                    print(f"      🔍 Query pattern: {sampling_info.get('query_pattern', 'unknown')}")
                    print(f"      💡 Note: {sampling_info.get('note', 'Use wildcard queries for full data access')}")
                    total_sampled += 1
                
                # Show first few tables
                for i, (table_name, table) in enumerate(dataset["tables"].items()):
                    if i < 3:  # Show first 3 tables per dataset
                        col_count = len(table.get("columns", []))
                        table_display = f"      🗃️  {table_name} ({col_count} columns)"
                        
                        # Add sampling indicator
                        if table.get("is_representative"):
                            table_display += " [REPRESENTATIVE]"
                        
                        print(table_display)
                    elif i == 3:
                        print(f"      ... and {table_count - 3} more tables")
                        break
                print()
            
            print(f"📊 Total: {len(schema['datasets'])} datasets, {total_tables} tables")
            if total_sampled > 0:
                print(f"🎯 Sampling applied to {total_sampled} dataset(s) for performance")
            print("=" * 60)
            
            return schema
        else:
            print("❌ Failed to retrieve BigQuery schema. Check your authentication and permissions.")
            return None

# Create the graph
graph_builder = StateGraph(State)

def classify_message(state: State):
    """Classify the user's request as Data Engineering or Data Science"""
    user_message = state["messages"][-1].content
    
    classification_prompt = f"""
    Analyze the following user request and classify it as either "Data Engineering" or "Data Science":
    
    User Request: {user_message}
    
    Classification rules:
    - Data Engineering: Requests involving data pipeline changes, ETL processes, schema modifications, data transformations, data quality improvements, or infrastructure changes
    - Data Science: Requests involving data analysis, exploration, modeling, insights, visualizations, or research questions
    
    Respond with ONLY the classification: "Data Engineering" or "Data Science"
    """
    
    response = llm.invoke([HumanMessage(content=classification_prompt)])
    message_type = response.content.strip()
    
    return {
        "messages": [AIMessage(content=f"Request classified as: {message_type}")],
        "message_type": message_type
    }

def analyze_bigquery_schema(state: State):
    """This function is now handled by the analyzer class"""
    # The schema is already loaded, just return it
    return {
        "messages": [AIMessage(content="Using pre-loaded BigQuery schema")],
        "bigquery_schema": state["bigquery_schema"]
    }

def handle_data_engineering_request(state: State):
    """Handle Data Engineering requests by creating an execution plan"""
    user_message = state["messages"][0].content  # Original user request
    schema = state["bigquery_schema"]
    
    engineering_prompt = f"""
    As a Data Engineer, analyze the following request and create a detailed execution plan:
    
    User Request: {user_message}
    
    Available BigQuery Schema:
    {json.dumps(schema, indent=2)}
    
    Create a comprehensive plan that includes:
    1. Required changes to tables/schemas
    2. SQL scripts for data transformations
    3. ETL pipeline modifications
    4. Data quality checks
    5. Testing steps
    6. Deployment considerations
    
    Format your response as a structured plan with clear steps.
    """
    
    response = llm.invoke([HumanMessage(content=engineering_prompt)])
    
    return {
        "messages": [AIMessage(content=response.content)],
        "data_engineering_plan": response.content
    }

def handle_data_science_request(state: State):
    """Handle Data Science requests by creating a Jupyter notebook"""
    user_message = state["messages"][0].content  # Original user request
    schema = state["bigquery_schema"]
    
    notebook_prompt = f"""
    As a Data Scientist, create a comprehensive Jupyter notebook for the following request:
    
    User Request: {user_message}
    
    Available BigQuery Schema:
    {json.dumps(schema, indent=2)}
    
    Create a complete Jupyter notebook that includes:
    1. Problem statement and objectives
    2. Data exploration and understanding
    3. Data preprocessing steps
    4. Analysis methodology
    5. Visualizations and insights
    6. Conclusions and recommendations
    
    Format as a proper Jupyter notebook with markdown cells and code cells.
    Include BigQuery connection code and sample queries.
    """
    
    response = llm.invoke([HumanMessage(content=notebook_prompt)])
    
    return {
        "messages": [AIMessage(content=response.content)],
        "data_science_notebook": response.content
    }

def create_final_response(state: State):
    """Create the final response based on the request type and results"""
    message_type = state["message_type"]
    
    if message_type == "Data Engineering":
        plan = state["data_engineering_plan"]
        final_response = f"""
# Data Engineering Execution Plan

{plan}

## Next Steps:
1. Review the proposed changes
2. Validate the SQL scripts in a test environment
3. Execute the changes in development first
4. Run data quality checks
5. Deploy to production
        """
    else:  # Data Science
        notebook = state["data_science_notebook"]
        final_response = f"""
# Data Science Analysis Notebook

{notebook}

## How to Use:
1. Copy this notebook to your Jupyter environment
2. Install required packages: `pip install google-cloud-bigquery pandas numpy matplotlib seaborn`
3. Set up BigQuery authentication
4. Run the analysis cells step by step
        """
    
    return {
        "messages": [AIMessage(content=final_response)],
        "final_response": final_response
    }

# Add nodes to the graph
graph_builder.add_node("classify_message", classify_message)
graph_builder.add_node("analyze_schema", analyze_bigquery_schema)
graph_builder.add_node("handle_data_engineering", handle_data_engineering_request)
graph_builder.add_node("handle_data_science", handle_data_science_request)
graph_builder.add_node("create_final_response", create_final_response)

# Add edges
graph_builder.add_edge(START, "classify_message")
graph_builder.add_edge("classify_message", "analyze_schema")
graph_builder.add_edge("analyze_schema", "handle_data_engineering")
graph_builder.add_edge("analyze_schema", "handle_data_science")
graph_builder.add_edge("handle_data_engineering", "create_final_response")
graph_builder.add_edge("handle_data_science", "create_final_response")
graph_builder.add_edge("create_final_response", END)

# Compile the graph
graph = graph_builder.compile()

def main():
    """Main function to run the BigQuery agent"""
    print("🚀 BigQuery Agent - Data Engineering & Data Science Assistant")
    print("=" * 70)
    
    # Import the graph visualization utility
    from graph_visualizer import quick_visualize
    
    # Visualize the graph
    print("\n📊 Agent Workflow Structure:")
    quick_visualize(graph, "bigquery_agent_graph")
    
    # Initialize the project analyzer
    analyzer = BigQueryProjectAnalyzer()
    
    # Analyze BigQuery project structure first
    schema = analyzer.analyze_project_structure()
    
    if not schema:
        print("\n❌ Cannot proceed without BigQuery schema. Please fix the connection issues.")
        return
    
    # Interactive request loop
    print("\n🎯 Ready to process requests! Type 'quit' to exit.")
    print("=" * 70)
    
    while True:
        try:
            # Get user input
            user_input = input("\n💬 Enter your request: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Goodbye!")
                break
            
            if not user_input:
                print("⚠️  Please enter a request.")
                continue
            
            print(f"\n🔄 Processing request: {user_input}")
            print("-" * 50)
            
            # Initialize the state and run the graph
            initial_state = {
                "messages": [HumanMessage(content=user_input)],
                "message_type": None,
                "bigquery_schema": schema,  # Use the pre-loaded schema
                "data_engineering_plan": None,
                "data_science_notebook": None,
                "final_response": None
            }
            
            # Run the graph
            final_state = graph.invoke(initial_state)
            
            # Display the final response
            print("\n" + "=" * 70)
            print("🤖 AGENT RESPONSE")
            print("=" * 70)
            print(final_state["final_response"])
            print("=" * 70)
            
            # Ask if user wants to continue
            continue_response = input("\n🔄 Process another request? (y/n): ").lower().strip()
            if continue_response not in ['y', 'yes']:
                print("\n👋 Goodbye!")
                break
                
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error processing request: {e}")
            print("Please try again or type 'quit' to exit.")

if __name__ == "__main__":
    main()
