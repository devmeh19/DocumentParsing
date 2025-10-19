import os
from dotenv import load_dotenv

load_dotenv()

# Configuration settings
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
MODEL_NAME = "claude-3-5-sonnet-20241022"  # Using Claude 3.5 Sonnet for best performance

# Directory paths
INPUT_DIR = "input_documents"
OUTPUT_DIR = "output_results"
QUERIES_DIR = "queries"
IMAGES_DIR = "generated_images"

# Required fields to extract from documents
REQUIRED_FIELDS = [
    "origin",
    "destination", 
    "quote_date",
    "quote_valid_till_date",
    "size_of_container",
    "person_who_received_email",
    "agency_that_gave_quote"
]

# Field synonyms and variations for better extraction
FIELD_SYNONYMS = {
    "origin": ["from", "source", "departure", "origin city", "origin country", "shipping from"],
    "destination": ["to", "delivery", "arrival", "destination city", "destination country", "shipping to"],
    "quote_date": ["quotation date", "quote issued", "date of quote", "quoted on", "quote created"],
    "quote_valid_till_date": ["valid until", "expiry date", "valid till", "expires on", "quote expires"],
    "size_of_container": ["container size", "container type", "box size", "cargo size", "container dimensions"],
    "person_who_received_email": ["recipient", "contact person", "received by", "addressed to", "email recipient"],
    "agency_that_gave_quote": ["quoted by", "agency", "company", "supplier", "vendor", "quotation from"]
}
