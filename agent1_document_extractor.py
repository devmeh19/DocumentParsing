import os
import json
import base64
from pathlib import Path
from anthropic import Anthropic
from config import *

class DocumentExtractorAgent:
    def __init__(self):
        self.client = Anthropic(api_key=ANTHROPIC_API_KEY)
        self.required_fields = REQUIRED_FIELDS
        self.field_synonyms = FIELD_SYNONYMS
        
    def read_file_as_text(self, file_path):
        """Read various file formats and convert to text for LLM processing"""
        file_extension = Path(file_path).suffix.lower()
        
        try:
            if file_extension in ['.txt', '.csv']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    return self.chunk_content_if_needed(content, file_path)
            
            elif file_extension in ['.json']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    content = json.dumps(data, indent=2)
                    return self.chunk_content_if_needed(content, file_path)
            
            elif file_extension in ['.pdf']:
                return self.send_pdf_directly_to_claude(file_path)
            elif file_extension in ['.docx', '.doc', '.xlsx', '.xls']:
                return f"EXCEL_FILE:{file_path}"
            
            elif file_extension in ['.eml', '.msg']:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    return self.chunk_content_if_needed(content, file_path)
            
            else:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    return self.chunk_content_if_needed(content, file_path)
                    
        except Exception as e:
            print(f"Error reading file {file_path}: {str(e)}")
            return None
    
    def chunk_content_if_needed(self, content, file_path):
        """Chunk content if it's too large for Claude's token limit"""
        estimated_tokens = len(content) // 4
        
        if estimated_tokens > 150000:
            print(f"File {file_path} is too large ({estimated_tokens} tokens). Using chunking strategy.")
            return self.chunk_content(content)
        else:
            return content
    
    def chunk_content(self, content):
        """Split large content into manageable chunks"""
        chunks = content.split('\n\n')
        
        if len(chunks) > 1:
            chunk_size = 100000
            result = ""
            for chunk in chunks:
                if len(result) + len(chunk) < chunk_size:
                    result += chunk + "\n\n"
                else:
                    break
            return result
        else:
            return content[:100000]
    
    def send_pdf_directly_to_claude(self, file_path):
        """Send PDF file directly to Claude - simple approach"""
        try:
            return f"PDF_FILE:{file_path}"
        except Exception as e:
            print(f"Error processing PDF {file_path}: {str(e)}")
            return None
    
    
    def create_extraction_prompt(self, file_content, file_name):
        """Create a comprehensive prompt for field extraction"""
        
        synonyms_text = "\n".join([f"- {field}: {', '.join(synonyms)}" 
                                 for field, synonyms in self.field_synonyms.items()])
        
        # Check if file_content is a file path or actual content
        if isinstance(file_content, str) and file_content.startswith("PDF_FILE:"):
            file_path = file_content.replace("PDF_FILE:", "")
            content_section = f"Please analyze this PDF document and extract the following specific fields:\n\n- Origin: Look for origin ports, cities, countries (e.g., Colombo, Sri Lanka; Tuticorin, India)\n- Destination: Look for destination ports, cities, countries (e.g., Felixstowe, UK; Rotterdam, Netherlands)\n- Container Size: Look for container specifications (e.g., 40DV/HC, 40ft High Cube, 20ft Standard)\n- Container Volume: Look for volume information (e.g., TEU, CBM, cubic meters)\n- Quote Validity Date: Look for validity periods, effective dates, expiration dates\n\nRead all text, tables, charts, and visual content from the PDF to find these specific shipping information fields."
        elif isinstance(file_content, str) and file_content.startswith("EXCEL_FILE:"):
            file_path = file_content.replace("EXCEL_FILE:", "")
            content_section = f"Please analyze this Excel/Word document and extract the following specific fields:\n\n- Origin: Look for origin ports, cities, countries\n- Destination: Look for destination ports, cities, countries\n- Container Size: Look for container specifications (e.g., 40DV/HC, 40ft High Cube, 20ft Standard)\n- Container Volume: Look for volume information (e.g., TEU, CBM, cubic meters)\n- Quote Validity Date: Look for validity periods, effective dates, expiration dates\n\nRead all data, tables, and information from the file to find these specific shipping information fields."
        else:
            content_section = f"DOCUMENT CONTENT:\n{file_content}"
        
        prompt = f"""
You are an expert document analysis agent. Your task is to extract specific information from the provided document.

DOCUMENT: {file_name}

REQUIRED FIELDS TO EXTRACT:
{chr(10).join([f"- {field}" for field in self.required_fields])}

FIELD SYNONYMS AND VARIATIONS:
{synonyms_text}

INSTRUCTIONS:
1. Carefully analyze the ACTUAL DOCUMENT CONTENT (not filename metadata)
2. Look for the required fields using both exact names and synonyms
3. Extract the most relevant information for each field from the content
4. If a field is not found in the content, return "Not Found"
5. For dates, use YYYY-MM-DD format if possible
6. Be thorough and check all sections of the document content
7. Consider context clues and related information within the content
8. Focus on extracting data from the actual file content, not from filenames
9. For PDF files, read all text, tables, headers, and any visible information as if you're looking at the document
10. For binary files (Excel, Word), decode and extract information from the actual content
11. Use your knowledge of shipping companies and common patterns to interpret the content

{content_section}

Please extract the information and return it in the following JSON format:
{{
    "origin": "extracted value or 'Not Found'",
    "destination": "extracted value or 'Not Found'",
    "quote_date": "extracted value or 'Not Found'",
    "quote_valid_till_date": "extracted value or 'Not Found'",
    "size_of_container": "extracted value or 'Not Found'",
    "person_who_received_email": "extracted value or 'Not Found'",
    "agency_that_gave_quote": "extracted value or 'Not Found'",
    "extraction_confidence": "High/Medium/Low",
    "additional_notes": "Any relevant context or observations"
}}

Return ONLY the JSON response, no additional text.
"""
        return prompt
    
    def extract_fields_from_document(self, file_path):
        """Extract required fields from a single document"""
        print(f"Processing document: {file_path}")
        
        # Read file content
        file_content = self.read_file_as_text(file_path)
        if file_content is None:
            return None
        
        file_name = Path(file_path).name
        file_extension = Path(file_path).suffix.lower()
        
        # Create extraction prompt
        prompt = self.create_extraction_prompt(file_content, file_name)
        
        try:
            # Prepare message content
            message_content = [{"type": "text", "text": prompt}]
            
            # Handle different file types
            if file_extension == '.pdf':
                # Use Claude's native PDF support
                with open(file_path, 'rb') as f:
                    file_data = f.read()
                
                import base64
                file_base64 = base64.b64encode(file_data).decode('utf-8')
                
                message_content.append({
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": file_base64
                    }
                })
                
                # Regular API call for PDF
                response = self.client.messages.create(
                    model=MODEL_NAME,
                    max_tokens=2000,
                    messages=[{
                        "role": "user",
                        "content": message_content
                    }]
                )
                
            elif file_extension in ['.xlsx', '.xls', '.docx', '.doc']:
                # Use Code Execution tool for Excel/Word files
                return self.extract_from_excel_with_code_execution(file_path, file_name)
                
            else:
                # Regular text files
                response = self.client.messages.create(
                    model=MODEL_NAME,
                    max_tokens=2000,
                    messages=[{
                        "role": "user",
                        "content": message_content
                    }]
                )
            
            # Parse response for non-Excel files
            if file_extension != '.xlsx' and file_extension != '.xls' and file_extension != '.docx' and file_extension != '.doc':
                response_text = response.content[0].text.strip()
                
                # Try to extract JSON from response
                try:
                    # Find JSON in response
                    start_idx = response_text.find('{')
                    end_idx = response_text.rfind('}') + 1
                    if start_idx != -1 and end_idx != 0:
                        json_str = response_text[start_idx:end_idx]
                        extracted_data = json.loads(json_str)
                        
                        # Add metadata
                        extracted_data['source_file'] = file_name
                        extracted_data['file_path'] = str(file_path)
                        
                        return extracted_data
                    else:
                        print(f"Could not find JSON in response for {file_name}")
                        return None
                        
                except json.JSONDecodeError as e:
                    print(f"JSON parsing error for {file_name}: {str(e)}")
                    print(f"Response was: {response_text}")
                    return None
                
        except Exception as e:
            print(f"Error processing {file_name}: {str(e)}")
            return None
    
    def extract_from_excel_with_code_execution(self, file_path, file_name):
        """Extract fields from Excel/Word files by reading data and submitting row by row to Claude"""
        try:
            # Read Excel file using pandas
            import pandas as pd
            
            # Read all sheets from the Excel file
            excel_data = pd.read_excel(file_path, sheet_name=None)
            
            print(f"Found {len(excel_data)} sheets in {file_name}")
            
            # Create directory for storing Excel data
            excel_data_dir = Path(OUTPUT_DIR) / "excel_raw_data"
            excel_data_dir.mkdir(exist_ok=True)
            
            # Combine all sheets data into a single string for analysis
            all_data = []
            for sheet_name, df in excel_data.items():
                print(f"Processing sheet: {sheet_name} with {len(df)} rows")
                
                # Convert DataFrame to string representation with better formatting
                sheet_data = f"SHEET: {sheet_name}\n"
                sheet_data += f"COLUMNS: {', '.join(df.columns.tolist())}\n"
                sheet_data += f"ROWS: {len(df)}\n"
                sheet_data += f"DATA:\n"
                
                # Create a more readable format that preserves relationships
                # Convert each row to a key-value format
                for idx, row in df.iterrows():
                    sheet_data += f"\nROW {idx + 1}:\n"
                    for col, value in row.items():
                        if pd.notna(value) and str(value).strip() != '':
                            sheet_data += f"  {col}: {value}\n"
                
                sheet_data += "\n" + "="*50 + "\n"
                
                all_data.append(sheet_data)
                
                # Save individual sheet data to file
                sheet_filename = f"{Path(file_name).stem}_{sheet_name.replace(' ', '_')}.txt"
                sheet_file_path = excel_data_dir / sheet_filename
                with open(sheet_file_path, 'w', encoding='utf-8') as f:
                    f.write(sheet_data)
                print(f"Saved sheet data to: {sheet_file_path}")
            
            # Combine all sheet data
            combined_data = "\n".join(all_data)
            
            # Save combined Excel data to file
            combined_filename = f"{Path(file_name).stem}_combined_data.txt"
            combined_file_path = excel_data_dir / combined_filename
            with open(combined_file_path, 'w', encoding='utf-8') as f:
                f.write(combined_data)
            print(f"Saved combined Excel data to: {combined_file_path}")
            
            # Create extraction prompt
            extraction_prompt = f"""
Please analyze this Excel file data and extract the following shipping information fields:

REQUIRED FIELDS:
- origin: Origin ports, cities, countries
- destination: Destination ports, cities, countries  
- quote_date: Date when quote was issued
- quote_valid_till_date: Quote validity/expiration date
- size_of_container: Container specifications (e.g., 40DV/HC, 40ft High Cube, 20ft Standard)
- person_who_received_email: Person who received the email/quote
- agency_that_gave_quote: Shipping company or agency that provided the quote

EXCEL FILE DATA:
{combined_data}

INSTRUCTIONS:
1. Look through all the data in all sheets for the required fields
2. Check for synonyms and variations of field names
3. Extract the most relevant information for each field
4. If a field is not found, return "Not Found"
5. For dates, use YYYY-MM-DD format if possible
6. Consider the context and relationships between different data points

Please return the extracted information in this exact JSON format:
{{
    "origin": "extracted value or 'Not Found'",
    "destination": "extracted value or 'Not Found'", 
    "quote_date": "extracted value or 'Not Found'",
    "quote_valid_till_date": "extracted value or 'Not Found'",
    "size_of_container": "extracted value or 'Not Found'",
    "person_who_received_email": "extracted value or 'Not Found'",
    "agency_that_gave_quote": "extracted value or 'Not Found'",
    "extraction_confidence": "High/Medium/Low",
    "additional_notes": "Any relevant context or observations"
}}

Return ONLY the JSON response, no additional text.
"""
            
            # Save the prompt that was sent to Claude
            prompt_filename = f"{Path(file_name).stem}_prompt_sent_to_claude.txt"
            prompt_file_path = excel_data_dir / prompt_filename
            with open(prompt_file_path, 'w', encoding='utf-8') as f:
                f.write(extraction_prompt)
            print(f"Saved prompt to: {prompt_file_path}")
            
            # Use regular API call
            response = self.client.messages.create(
                model=MODEL_NAME,
                max_tokens=2000,
                messages=[{
                    "role": "user",
                    "content": [{"type": "text", "text": extraction_prompt}]
                }]
            )
            
            # Parse response
            response_text = response.content[0].text.strip()
            
            # Save the response from Claude
            response_filename = f"{Path(file_name).stem}_claude_response.txt"
            response_file_path = excel_data_dir / response_filename
            with open(response_file_path, 'w', encoding='utf-8') as f:
                f.write(response_text)
            print(f"Saved Claude response to: {response_file_path}")
            
            # Try to extract JSON from response
            try:
                # Find JSON in response
                start_idx = response_text.find('{')
                end_idx = response_text.rfind('}') + 1
                if start_idx != -1 and end_idx != 0:
                    json_str = response_text[start_idx:end_idx]
                    extracted_data = json.loads(json_str)
                    
                    # Add metadata
                    extracted_data['source_file'] = file_name
                    extracted_data['file_path'] = str(file_path)
                    
                    return extracted_data
                else:
                    print(f"Could not find JSON in response for {file_name}")
                    return None
                    
            except json.JSONDecodeError as e:
                print(f"JSON parsing error for {file_name}: {str(e)}")
                print(f"Response was: {response_text}")
                return None
                
        except Exception as e:
            print(f"Error processing Excel/Word file {file_name}: {str(e)}")
            return None
    
    def extract_readable_content_from_binary(self, file_data, file_path):
        """Extract readable content from Excel/Word binary files"""
        try:
            import re
            
            # Extract all readable strings from binary data
            readable_strings = re.findall(b'[\x20-\x7E]{4,}', file_data)
            
            # Also try to decode as UTF-8 and extract meaningful content
            try:
                utf8_content = file_data.decode('utf-8', errors='ignore')
                # Extract meaningful patterns
                meaningful_patterns = [
                    r'[A-Za-z]{3,}',  # Words
                    r'\d{1,2}[./-]\d{1,2}[./-]\d{2,4}',  # Dates
                    r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',  # Emails
                    r'\$[\d,]+\.?\d*',  # Currency
                    r'[A-Z][a-z]+\s+[A-Z][a-z]+',  # Names
                    r'\d+[A-Za-z]+',  # Numbers with units
                    r'Container|container|CONTAINER',  # Container references
                    r'Origin|origin|ORIGIN',  # Origin references
                    r'Destination|destination|DESTINATION',  # Destination references
                    r'Quote|quote|QUOTE',  # Quote references
                    r'Valid|valid|VALID',  # Validity references
                    r'Size|size|SIZE',  # Size references
                    r'ft|FT|feet|FEET',  # Container size units
                    r'High|high|HIGH',  # High cube containers
                    r'Standard|standard|STANDARD',  # Standard containers
                ]
                
                extracted_content = []
                for pattern in meaningful_patterns:
                    matches = re.findall(pattern, utf8_content, re.IGNORECASE)
                    extracted_content.extend(matches)
                
                # Add readable strings
                for string_bytes in readable_strings:
                    try:
                        text = string_bytes.decode('utf-8', errors='ignore')
                        if len(text) > 3 and not text.isdigit():
                            extracted_content.append(text)
                    except:
                        continue
                
                # Remove duplicates and filter
                unique_content = list(set(extracted_content))
                meaningful_content = [c for c in unique_content if len(c.strip()) > 2]
                
                if meaningful_content:
                    return '\n'.join(meaningful_content[:200])  # Limit to first 200 items
                
            except:
                pass
            
            # Fallback: just extract readable strings
            extracted_strings = []
            for string_bytes in readable_strings:
                try:
                    text = string_bytes.decode('utf-8', errors='ignore')
                    if len(text) > 3 and not text.isdigit():
                        extracted_strings.append(text)
                except:
                    continue
            
            if extracted_strings:
                return '\n'.join(extracted_strings[:100])
            
            return None
            
        except Exception as e:
            print(f"Error extracting readable content from {file_path}: {str(e)}")
            return None
    
    def process_all_documents(self):
        """Process all documents in the input directory"""
        input_path = Path(INPUT_DIR)
        output_path = Path(OUTPUT_DIR)
        
        # Create directories if they don't exist
        input_path.mkdir(exist_ok=True)
        output_path.mkdir(exist_ok=True)
        
        # Get all files in input directory
        supported_extensions = ['.txt', '.pdf', '.docx', '.doc', '.xlsx', '.xls', '.json', '.csv', '.eml', '.msg']
        files_to_process = []
        
        for ext in supported_extensions:
            files_to_process.extend(input_path.glob(f"*{ext}"))
        
        if not files_to_process:
            print(f"No supported files found in {INPUT_DIR}")
            return []
        
        print(f"Found {len(files_to_process)} files to process")
        
        extracted_data = []
        
        for file_path in files_to_process:
            result = self.extract_fields_from_document(file_path)
            if result:
                extracted_data.append(result)
        
        # Save results
        output_file = output_path / "extracted_data.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, indent=2, ensure_ascii=False)
        
        print(f"Extracted data from {len(extracted_data)} documents")
        print(f"Results saved to: {output_file}")
        
        return extracted_data

if __name__ == "__main__":
    agent = DocumentExtractorAgent()
    results = agent.process_all_documents()
    print(f"Processing complete. Extracted {len(results)} documents.")