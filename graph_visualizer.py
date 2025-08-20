"""
Graph visualization utilities for LangGraph projects.
Provides multiple ways to visualize and export graph structures.
"""

from typing import Optional
import os


def visualize_graph(graph, output_file: Optional[str] = None, show_text: bool = True):
    """
    Visualize a LangGraph graph using multiple methods.
    
    Args:
        graph: Compiled LangGraph graph
        output_file: Optional file path to save the Mermaid diagram (without extension)
        show_text: Whether to print the Mermaid diagram to console
    """
    try:
        # Get the Mermaid diagram representation
        mermaid_diagram = graph.get_graph().draw_mermaid()
        
        if show_text:
            print("Graph structure as Mermaid diagram:")
            print(mermaid_diagram)
            print("-" * 50)
        
        # Method 1: Save as Markdown file with Mermaid code
        if output_file:
            md_file = f"{output_file}.md"
            with open(md_file, "w") as f:
                f.write(f"# Graph Visualization\n\n```mermaid\n{mermaid_diagram}\n```")
            print(f"Graph diagram saved to '{md_file}'")
        
        # Method 2: Save as standalone Mermaid file
        if output_file:
            mmd_file = f"{output_file}.mmd"
            with open(mmd_file, "w") as f:
                f.write(mermaid_diagram)
            print(f"Raw Mermaid code saved to '{mmd_file}'")
        
        # Method 3: Try to render in Jupyter/IPython environment
        try:
            from IPython.display import HTML, display
            html_content = f"""
            <div class="mermaid">
            {mermaid_diagram}
            </div>
            <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
            <script>mermaid.initialize({{startOnLoad: true}});</script>
            """
            display(HTML(html_content))
            print("Graph rendered as HTML visualization")
            
        except ImportError:
            print("IPython not available - HTML rendering skipped")
        
        return mermaid_diagram
        
    except Exception as e:
        print(f'Error visualizing graph: {e}')
        import traceback
        traceback.print_exc()
        return None


def save_graph_as_mermaid(graph, filename: str = "graph_diagram"):
    """
    Save the graph as a Mermaid diagram file.
    
    Args:
        graph: Compiled LangGraph graph
        filename: Base filename (without extension)
    """
    try:
        mermaid_diagram = graph.get_graph().draw_mermaid()
        
        # Save as .mmd file
        mmd_file = f"{filename}.mmd"
        with open(mmd_file, "w") as f:
            f.write(mermaid_diagram)
        print(f"Mermaid diagram saved to '{mmd_file}'")
        
        # Save as .md file with Mermaid code block
        md_file = f"{filename}.md"
        with open(md_file, "w") as f:
            f.write(f"# Graph Visualization\n\n```mermaid\n{mermaid_diagram}\n```")
        print(f"Markdown file with Mermaid saved to '{md_file}'")
        
        return mermaid_diagram
        
    except Exception as e:
        print(f'Error saving graph: {e}')
        return None


def print_graph_structure(graph):
    """
    Print the graph structure as text to console.
    
    Args:
        graph: Compiled LangGraph graph
    """
    try:
        mermaid_diagram = graph.get_graph().draw_mermaid()
        print("Graph Structure:")
        print("=" * 50)
        print(mermaid_diagram)
        print("=" * 50)
        return mermaid_diagram
        
    except Exception as e:
        print(f'Error printing graph structure: {e}')
        return None


def create_graph_summary(graph, include_edges: bool = True):
    """
    Create a human-readable summary of the graph structure.
    
    Args:
        graph: Compiled LangGraph graph
        include_edges: Whether to include edge information
    """
    try:
        graph_obj = graph.get_graph()
        
        print("Graph Summary:")
        print("=" * 50)
        print(f"Nodes: {list(graph_obj.nodes.keys())}")
        
        if include_edges:
            print(f"Edges: {list(graph_obj.edges.keys())}")
        
        print(f"Entry point: {graph_obj.entry_point}")
        print("=" * 50)
        
    except Exception as e:
        print(f'Error creating graph summary: {e}')


# Example usage functions
def quick_visualize(graph, name: str = "my_graph"):
    """
    Quick visualization with default settings.
    
    Args:
        graph: Compiled LangGraph graph
        name: Name for output files
    """
    print(f"Quick visualization of graph: {name}")
    print("-" * 30)
    
    # Show text representation
    print_graph_structure(graph)
    
    # Save files
    save_graph_as_mermaid(graph, name)
    
    # Try HTML rendering
    try:
        from IPython.display import HTML, display
        mermaid_diagram = graph.get_graph().draw_mermaid()
        html_content = f"""
        <div class="mermaid">
        {mermaid_diagram}
        </div>
        <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
        <script>mermaid.initialize({{startOnLoad: true}});</script>
        """
        display(HTML(html_content))
        
    except ImportError:
        print("HTML rendering not available in this environment")
