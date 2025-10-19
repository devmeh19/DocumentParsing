#!/usr/bin/env python3
"""
Demo script to showcase the Document Processing and Query System
"""

import os
import json
from pathlib import Path
from agent1_document_extractor import DocumentExtractorAgent
from agent2_query_converter import QueryConverterAgent

def run_demo():
    print("🚀 Document Processing and Query System Demo")
    print("=" * 50)
    
    # Check if API key is set
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ Please set your ANTHROPIC_API_KEY in the .env file")
        print("Copy env_example.txt to .env and add your API key")
        return
    
    print("✅ API key found")
    
    # Step 1: Document Extraction
    print("\n📄 Step 1: Extracting data from sample documents...")
    extractor = DocumentExtractorAgent()
    extracted_data = extractor.process_all_documents()
    
    if not extracted_data:
        print("❌ No data extracted. Please check your documents.")
        return
    
    print(f"✅ Successfully extracted data from {len(extracted_data)} documents")
    
    # Step 2: Initialize Query System
    print("\n🔍 Step 2: Initializing query system...")
    query_agent = QueryConverterAgent()
    
    if query_agent.df is None:
        print("❌ Query system initialization failed")
        return
    
    print(f"✅ Query system ready with {len(query_agent.df)} records")
    
    # Step 3: Demo Queries
    print("\n💬 Step 3: Running demo queries...")
    
    demo_queries = [
        "Show me all quotes from China",
        "Find quotes valid for more than 30 days",
        "Group by agency and count quotes",
        "Show the most recent quotes",
        "Find all quotes to USA"
    ]
    
    for i, query in enumerate(demo_queries, 1):
        print(f"\n📝 Query {i}: {query}")
        result, error = query_agent.chat_with_data(query)
        
        if error:
            print(f"❌ Error: {error}")
        else:
            print("✅ Result:")
            if hasattr(result, 'to_string'):
                print(result.to_string())
            else:
                print(result)
    
    print("\n🎉 Demo completed successfully!")
    print("\nYou can now run the full system with:")
    print("python main_orchestrator.py")

if __name__ == "__main__":
    run_demo()
