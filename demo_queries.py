#!/usr/bin/env python3
"""
Demo script showing how to use the Query Converter Agent
"""

from agent2_query_converter import QueryConverterAgent

def demo_queries():
    """Demonstrate various query capabilities"""
    
    print("🚀 Initializing Query Converter Agent...")
    agent = QueryConverterAgent()
    
    if agent.df is None:
        print("❌ No data available. Please run Agent 1 first to extract data from documents.")
        return
    
    print(f"✅ Loaded {len(agent.df)} records into DataFrame")
    print(f"📊 Columns: {list(agent.df.columns)}")
    print("\n" + "="*60)
    
    # Demo queries
    demo_queries_list = [
        "Show me all agency names",
        "What are the different container sizes available?",
        "Find all quotes from India",
        "Show quotes that are valid for more than 100 days",
        "Group by agency and count the number of quotes",
        "Show me all origins that contain 'Colombo'",
        "What are the destinations for YANG MING quotes?",
        "Show quotes from the last 6 months"
    ]
    
    for i, query in enumerate(demo_queries_list, 1):
        print(f"\n🔍 Query {i}: {query}")
        print("-" * 50)
        
        result, error = agent.chat_with_data(query)
        
        if error:
            print(f"❌ Error: {error}")
        else:
            print("✅ Result:")
            print(result)
        
        print("\n" + "="*60)
    
    print("\n🎉 Demo completed! You can now use the interactive mode:")
    print("Run: python agent2_query_converter.py")

if __name__ == "__main__":
    demo_queries()

