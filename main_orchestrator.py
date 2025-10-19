import os
import json
from pathlib import Path
from agent1_document_extractor import DocumentExtractorAgent
from agent2_query_converter import QueryConverterAgent
from config import *

class MainOrchestrator:
    def __init__(self):
        self.extractor_agent = DocumentExtractorAgent()
        self.query_agent = None
        self.setup_directories()
    
    def setup_directories(self):
        """Create necessary directories"""
        Path(INPUT_DIR).mkdir(exist_ok=True)
        Path(OUTPUT_DIR).mkdir(exist_ok=True)
        Path(QUERIES_DIR).mkdir(exist_ok=True)
        print(f"Created directories: {INPUT_DIR}, {OUTPUT_DIR}, {QUERIES_DIR}")
    
    def run_extraction_phase(self):
        """Run the document extraction phase"""
        print("=" * 50)
        print("PHASE 1: DOCUMENT EXTRACTION")
        print("=" * 50)
        
        # Check if there are files to process
        input_path = Path(INPUT_DIR)
        files = list(input_path.glob("*"))
        
        if not files:
            print(f"No files found in {INPUT_DIR}")
            print("Please add your documents (PDF, Word, Excel, etc.) to the input_documents folder")
            return False
        
        print(f"Found {len(files)} files to process")
        
        # Run extraction
        extracted_data = self.extractor_agent.process_all_documents()
        
        if extracted_data:
            print(f"Successfully extracted data from {len(extracted_data)} documents")
            return True
        else:
            print("No data was extracted. Please check your documents and try again.")
            return False
    
    def run_query_phase(self):
        """Run the query conversion phase"""
        print("=" * 50)
        print("PHASE 2: QUERY CONVERSION")
        print("=" * 50)
        
        # Initialize query agent
        self.query_agent = QueryConverterAgent()
        
        if self.query_agent.df is None:
            print("No data available for querying. Please run extraction phase first.")
            return False
        
        print("Query agent initialized successfully!")
        print(f"DataFrame shape: {self.query_agent.df.shape}")
        print(f"Available columns: {list(self.query_agent.df.columns)}")
        
        return True
    
    def interactive_query_mode(self):
        """Run interactive query mode"""
        if self.query_agent is None or self.query_agent.df is None:
            print("Query agent not available. Please run extraction phase first.")
            return
        
        print("=" * 50)
        print("INTERACTIVE QUERY MODE")
        print("=" * 50)
        print("You can now ask questions about your data in natural language!")
        print("Examples:")
        print("- 'Show me all quotes from China'")
        print("- 'Find quotes valid for more than 30 days'")
        print("- 'Group by agency and count quotes'")
        print("- 'Show quotes from the last month'")
        print("- 'Find all quotes to New York'")
        print("\nType 'quit' to exit, 'info' for DataFrame info, 'help' for examples")
        
        while True:
            try:
                query = input("\nYour query: ").strip()
                
                if query.lower() in ['quit', 'exit', 'q']:
                    print("Goodbye!")
                    break
                
                elif query.lower() == 'info':
                    info = self.query_agent.get_dataframe_info()
                    print(json.dumps(info, indent=2, default=str))
                    continue
                
                elif query.lower() == 'help':
                    print("\nExample queries:")
                    print("- 'Show me all quotes from China'")
                    print("- 'Find quotes valid for more than 30 days'")
                    print("- 'Group by agency and count quotes'")
                    print("- 'Show quotes from the last month'")
                    print("- 'Find all quotes to New York'")
                    print("- 'Count quotes by destination'")
                    print("- 'Show the most recent quotes'")
                    continue
                
                if not query:
                    continue
                
                # Process the query
                result, error = self.query_agent.chat_with_data(query)
                
                if error:
                    print(f"Error: {error}")
                else:
                    print("\nResult:")
                    if hasattr(result, 'to_string'):
                        print(result.to_string())
                    else:
                        print(result)
                        
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Unexpected error: {str(e)}")
    
    def run_predefined_queries(self):
        """Run a set of predefined queries to demonstrate functionality"""
        if self.query_agent is None or self.query_agent.df is None:
            print("Query agent not available. Please run extraction phase first.")
            return
        
        predefined_queries = [
            "Show me all quotes from China",
            "Find quotes valid for more than 30 days",
            "Group by agency and count quotes",
            "Show the most recent 5 quotes",
            "Find all quotes to New York"
        ]
        
        print("=" * 50)
        print("RUNNING PREDEFINED QUERIES")
        print("=" * 50)
        
        for i, query in enumerate(predefined_queries, 1):
            print(f"\nQuery {i}: {query}")
            result, error = self.query_agent.chat_with_data(query)
            
            if error:
                print(f"Error: {error}")
            else:
                print("Result:")
                if hasattr(result, 'to_string'):
                    print(result.to_string())
                else:
                    print(result)
    
    def run_full_pipeline(self):
        """Run the complete pipeline"""
        print("Starting Document Processing and Query Pipeline")
        print("=" * 60)
        
        # Phase 1: Extract data from documents
        extraction_success = self.run_extraction_phase()
        
        if not extraction_success:
            print("Extraction phase failed. Cannot proceed to query phase.")
            return
        
        # Phase 2: Initialize query system
        query_success = self.run_query_phase()
        
        if not query_success:
            print("Query phase initialization failed.")
            return
        
        # Phase 3: Run predefined queries
        self.run_predefined_queries()
        
        # Phase 4: Interactive mode
        self.interactive_query_mode()
    
    def run_extraction_only(self):
        """Run only the extraction phase"""
        self.run_extraction_phase()
    
    def run_query_only(self):
        """Run only the query phase (assumes extraction was already done)"""
        if self.run_query_phase():
            self.interactive_query_mode()

def main():
    orchestrator = MainOrchestrator()
    
    print("Document Processing and Query System")
    print("=" * 40)
    print("1. Run full pipeline (extraction + query)")
    print("2. Run extraction only")
    print("3. Run query only (assumes extraction done)")
    print("4. Interactive query mode (assumes extraction done)")
    
    choice = input("\nSelect option (1-4): ").strip()
    
    if choice == "1":
        orchestrator.run_full_pipeline()
    elif choice == "2":
        orchestrator.run_extraction_only()
    elif choice == "3":
        orchestrator.run_query_only()
    elif choice == "4":
        orchestrator.run_query_only()
    else:
        print("Invalid choice. Running full pipeline...")
        orchestrator.run_full_pipeline()

if __name__ == "__main__":
    main()
