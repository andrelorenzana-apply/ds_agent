# Graph Visualization - Enhanced Agentic BigQuery Agent

```mermaid
---
config:
  flowchart:
    curve: linear
    rankSpacing: 50
    nodeSpacing: 30
---
graph TD;
    __start__([<p>🚀 START</p>]):::start
    agentic_decision[agentic_decision_making<br/>🤖 Intelligent Classification<br/>+ Memory + Context]
    create_plan[create_execution_plan<br/>📋 Goal-Oriented Planning<br/>+ Task Decomposition]
    analyze_schema[analyze_schema<br/>🔍 BigQuery Schema Analysis<br/>+ Pre-loaded Context]
    
    %% Conditional routing based on message type and plan
    handle_engineering[handle_data_engineering<br/>⚙️ Data Engineering<br/>+ Pipeline Changes]
    handle_science[handle_data_science<br/>🔬 Data Science<br/>+ Analysis + Notebooks]
    handle_notebook[handle_notebook_modification<br/>📓 Notebook Updates<br/>+ Iterative Changes]
    
    create_response[create_final_response<br/>📤 Response Generation<br/>+ Results Compilation]
    record_learning[record_interaction<br/>📚 Learning & Memory<br/>+ Pattern Recognition]
    __end__([<p>🎯 END</p>]):::end
    
    %% Main flow
    __start__ --> agentic_decision
    agentic_decision --> create_plan
    create_plan --> analyze_schema
    
    %% Conditional routing from analyze_schema
    analyze_schema -->|"Notebook Modification"| handle_notebook
    analyze_schema -->|"Data Engineering"| handle_engineering
    analyze_schema -->|"Data Science"| handle_science
    analyze_schema -->|"Schema Analysis"| create_response
    
    %% All paths converge to final response
    handle_engineering --> create_response
    handle_science --> create_response
    handle_notebook --> create_response
    
    %% Learning and improvement
    create_response --> record_learning
    record_learning --> __end__
    
    %% Styling
    classDef start fill:#e1f5fe,stroke:#01579b,stroke-width:3px,color:#01579b
    classDef end fill:#f3e5f5,stroke:#4a148c,stroke-width:3px,color:#4a148c
    classDef decision fill:#fff3e0,stroke:#e65100,stroke-width:2px,color:#e65100
    classDef planning fill:#e8f5e8,stroke:#1b5e20,stroke-width:2px,color:#1b5e20
    classDef analysis fill:#fce4ec,stroke:#880e4f,stroke-width:2px,color:#880e4f
    classDef handling fill:#f1f8e9,stroke:#33691e,stroke-width:2px,color:#33691e
    classDef response fill:#e0f2f1,stroke:#004d40,stroke-width:2px,color:#004d40
    classDef learning fill:#fff8e1,stroke:#f57f17,stroke-width:2px,color:#f57f17
    
    classDef agentic_decision decision
    classDef create_plan planning
    classDef analyze_schema analysis
    classDef handle_engineering,handle_science,handle_notebook handling
    classDef create_response response
    classDef record_learning learning
```

## 🔄 **Key Changes in the New Agentic Workflow:**

### **1. 🚀 New Entry Point: `agentic_decision_making`**
- **Before**: Simple classification
- **Now**: Intelligent decision making using memory, context, and learning

### **2. 📋 New Planning Layer: `create_execution_plan`**
- **Before**: No planning
- **Now**: Goal-oriented task decomposition with dependencies

### **3. 🔍 Enhanced Schema Analysis**
- **Before**: Basic schema retrieval
- **Now**: Pre-loaded schema with context awareness

### **4. 🎯 Conditional Routing**
- **Before**: Fixed routing
- **Now**: Dynamic routing based on message type AND execution plan

### **5. 📚 New Learning Layer: `record_interaction`**
- **Before**: No learning
- **Now**: Persistent memory and pattern recognition

## 🎨 **Visual Improvements:**

- **Color-coded nodes** by function type
- **Descriptive labels** showing what each node does
- **Clear flow direction** with conditional branches
- **Emoji indicators** for better visual understanding
- **Proper spacing** for readability

## ✅ **This diagram now accurately represents:**

1. **🤖 Agentic Decision Making** - The core intelligence layer
2. **📋 Goal-Oriented Planning** - Task decomposition and management  
3. **🔍 Context-Aware Analysis** - Pre-loaded schema understanding
4. **🎯 Dynamic Routing** - Conditional execution paths
5. **📚 Continuous Learning** - Memory and improvement loop

The updated diagram perfectly captures the transformation from a simple workflow engine to a **truly agentic system**! 🎉
