import json
import pandas as pd
from pathlib import Path
from anthropic import Anthropic
from config import *

class QueryConverterAgent:
    def __init__(self):
        self.client = Anthropic(api_key=ANTHROPIC_API_KEY)
        self.df = None
        self.load_extracted_data()
    
    def load_extracted_data(self):
        """Load the extracted data from Agent 1 and convert to DataFrame"""
        output_file = Path(OUTPUT_DIR) / "extracted_data.json"
        
        if not output_file.exists():
            print("No extracted data found. Please run Agent 1 first.")
            return
        
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not data:
                print("No data found in extracted_data.json")
                return
            
            # Convert to DataFrame
            self.df = pd.DataFrame(data)
            
            # Clean and standardize the data
            self.clean_dataframe()
            
            print(f"Loaded {len(self.df)} records into DataFrame")
            print(f"Columns: {list(self.df.columns)}")
            
        except Exception as e:
            print(f"Error loading extracted data: {str(e)}")
    
    def clean_dataframe(self):
        """Clean and standardize the DataFrame"""
        if self.df is None:
            return
        
        # Convert date columns to datetime
        date_columns = ['quote_date', 'quote_valid_till_date']
        for col in date_columns:
            if col in self.df.columns:
                self.df[col] = pd.to_datetime(self.df[col], errors='coerce')
        
        # Clean text columns
        text_columns = ['origin', 'destination', 'size_of_container', 
                       'person_who_received_email', 'agency_that_gave_quote']
        for col in text_columns:
            if col in self.df.columns:
                self.df[col] = self.df[col].astype(str).str.strip()
                self.df[col] = self.df[col].replace('Not Found', None)
        
        # Add some useful derived columns
        if 'quote_date' in self.df.columns and 'quote_valid_till_date' in self.df.columns:
            self.df['quote_validity_days'] = (self.df['quote_valid_till_date'] - self.df['quote_date']).dt.days
        
        print("DataFrame cleaned and standardized")
    
    def create_query_conversion_prompt(self, natural_language_query):
        """Create a prompt to convert natural language to pandas query"""
        
        if self.df is None:
            return "No data available. Please run Agent 1 first to extract data from documents."
        
        # Get sample data for context
        sample_data = self.df.head(3).to_string()
        columns_info = list(self.df.columns)
        data_types = self.df.dtypes.to_dict()
        
        prompt = f"""
You are an expert data analyst. Your task is to convert natural language queries into pandas DataFrame operations.

DATAFRAME INFORMATION:
Columns: {columns_info}
Data Types: {data_types}
Sample Data:
{sample_data}

NATURAL LANGUAGE QUERY: "{natural_language_query}"

INSTRUCTIONS:
1. Analyze the natural language query
2. Convert it to a pandas operation that can be executed on the DataFrame
3. Use appropriate pandas methods like .query(), .filter(), .groupby(), etc.
4. Handle date comparisons properly
5. Use string operations for text searches
6. Return the pandas code that can be executed directly

AVAILABLE PANDAS METHODS:
- df.query() for filtering
- df.groupby() for grouping
- df.sort_values() for sorting
- df.agg() for aggregations
- df[df['column'].str.contains()] for text search
- df[df['column'].between()] for range queries
- df[df['column'].isin()] for multiple values

EXAMPLES:
Query: "Show me all quotes from China"
Code: df[df['origin'].str.contains('China', case=False, na=False)]

Query: "Find quotes valid for more than 30 days"
Code: df[df['quote_validity_days'] > 30]

Query: "Group by agency and count quotes"
Code: df.groupby('agency_that_gave_quote').size()

Return ONLY the pandas code that can be executed directly. No explanations, no markdown formatting, just the executable code.
"""
        return prompt
    
    def convert_query(self, natural_language_query):
        """Convert natural language query to pandas code"""
        if self.df is None:
            return None, "No data available. Please run Agent 1 first."
        
        prompt = self.create_query_conversion_prompt(natural_language_query)
        
        try:
            response = self.client.messages.create(
                model=MODEL_NAME,
                max_tokens=1000,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            
            pandas_code = response.content[0].text.strip()
            
            # Clean the code (remove markdown formatting if present)
            if pandas_code.startswith('```'):
                lines = pandas_code.split('\n')
                pandas_code = '\n'.join(lines[1:-1]) if lines[-1].strip() == '```' else '\n'.join(lines[1:])
            
            return pandas_code, None
            
        except Exception as e:
            return None, f"Error converting query: {str(e)}"
    
    def execute_query(self, pandas_code):
        """Execute the pandas code and return results"""
        if self.df is None:
            return None, "No data available"
        
        try:
            # Create a safe execution environment
            safe_globals = {
                'df': self.df,
                'pd': pd,
                'pandas': pd
            }
            
            # Execute the code
            result = eval(pandas_code, safe_globals)
            
            return result, None
            
        except Exception as e:
            return None, f"Error executing query: {str(e)}"
    
    def chat_with_data(self, natural_language_query):
        """Main method to process natural language queries"""
        print(f"Processing query: {natural_language_query}")
        
        # Convert to pandas code
        pandas_code, error = self.convert_query(natural_language_query)
        if error:
            return None, error
        
        print(f"Generated pandas code: {pandas_code}")
        
        # Execute the code
        result, error = self.execute_query(pandas_code)
        if error:
            return None, error
        
        return result, None
    
    def get_dataframe_info(self):
        """Get information about the current DataFrame"""
        if self.df is None:
            return "No data available"
        
        info = {
            "shape": self.df.shape,
            "columns": list(self.df.columns),
            "data_types": self.df.dtypes.to_dict(),
            "sample_data": self.df.head().to_dict('records')
        }
        
        return info

if __name__ == "__main__":
    agent = QueryConverterAgent()
    
    if agent.df is not None:
        print("Query Converter Agent ready!")
        print("Sample queries you can try:")
        print("- 'Show me all quotes from China'")
        print("- 'Find quotes valid for more than 30 days'")
        print("- 'Group by agency and count quotes'")
        print("- 'Show quotes from the last month'")
        
        # Interactive mode
        while True:
            query = input("\nEnter your query (or 'quit' to exit): ")
            if query.lower() in ['quit', 'exit', 'q']:
                break
            
            result, error = agent.chat_with_data(query)
            if error:
                print(f"Error: {error}")
            else:
                print("Result:")
                print(result)
    else:
        print("No data available. Please run Agent 1 first to extract data from documents.")
