import json
import os
import time
from typing import Optional
import sys

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not installed. Install with: pip install python-dotenv")

try:
    from groq import Groq
except ImportError:
    print("Error: groq package not installed. Install with: pip install groq")
    sys.exit(1)

from schemas import ShipmentExtraction
from prompts import get_port_mapping_text, get_prompt_v4


class EmailExtractor:
    
    def __init__(self, api_key: Optional[str] = None, model: str = "llama-3.1-8b-instant"):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY environment variable not set")
        
        self.client = Groq(api_key=self.api_key)
        self.model = model
        self.port_mapping = None
        self.port_codes_map = {}
        self.retry_count = 3
        self.retry_delay = 1
        
    def load_port_reference(self, filepath: str) -> list:
        with open(filepath, "r") as f:
            ports = json.load(f)
        
        # Build lookup map
        for port in ports:
            code = port["code"]
            name = port["name"].lower()
            if code not in self.port_codes_map:
                self.port_codes_map[code] = port["name"]
        
        self.port_mapping = get_port_mapping_text(ports)
        return ports
    
    def extract_email(self, email_id: str, subject: str, body: str) -> ShipmentExtraction:
        prompt = get_prompt_v4(subject, body, self.port_mapping, email_id)
        
        for attempt in range(self.retry_count):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=0,  # Required for reproducibility
                    max_tokens=1024
                )
                
                # Parse response
                response_text = response.choices[0].message.content.strip()
                
                # Extract JSON from response
                data = json.loads(response_text)
                
                # Validate and create model
                extraction = ShipmentExtraction(**data)
                return extraction
                
            except json.JSONDecodeError as e:
                print(f"[{email_id}] JSON parse error (attempt {attempt+1}/{self.retry_count}): {e}")
                if attempt < self.retry_count - 1:
                    time.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    # Return null extraction on final failure
                    return ShipmentExtraction(
                        id=email_id,
                        product_line=None,
                        origin_port_code=None,
                        origin_port_name=None,
                        destination_port_code=None,
                        destination_port_name=None,
                        incoterm=None,
                        cargo_weight_kg=None,
                        cargo_cbm=None,
                        is_dangerous=False
                    )
                    
            except Exception as e:
                print(f"[{email_id}] API error (attempt {attempt+1}/{self.retry_count}): {e}")
                if attempt < self.retry_count - 1:
                    time.sleep(self.retry_delay * (2 ** attempt))
                else:
                    return ShipmentExtraction(
                        id=email_id,
                        product_line=None,
                        origin_port_code=None,
                        origin_port_name=None,
                        destination_port_code=None,
                        destination_port_name=None,
                        incoterm=None,
                        cargo_weight_kg=None,
                        cargo_cbm=None,
                        is_dangerous=False
                    )
    
    def extract_batch(self, emails: list, delay_between_requests: float = 2.0) -> list:
        results = []
        
        for i, email in enumerate(emails):
            print(f"[{i+1}/{len(emails)}] Processing {email['id']}...", end=" ", flush=True)
            
            try:
                extraction = self.extract_email(
                    email["id"],
                    email.get("subject", ""),
                    email.get("body", "")
                )
                results.append(extraction.model_dump())
                print("[OK]")
                
                # Rate limiting
                if i < len(emails) - 1:
                    time.sleep(delay_between_requests)
                    
            except Exception as e:
                print(f"[ERROR] {e}")
                results.append({
                    "id": email["id"],
                    "product_line": None,
                    "origin_port_code": None,
                    "origin_port_name": None,
                    "destination_port_code": None,
                    "destination_port_name": None,
                    "incoterm": None,
                    "cargo_weight_kg": None,
                    "cargo_cbm": None,
                    "is_dangerous": False
                })
        
        return results


def main(): 
    emails_file = "emails_input.json"
    port_ref_file = "port_codes_reference.json"
    output_file = "output.json"
    
    if not os.path.exists(emails_file):
        print(f"Error: {emails_file} not found")
        return
    
    if not os.path.exists(port_ref_file):
        print(f"Error: {port_ref_file} not found")
        return
    
    
    print("Initializing extractor...")
    extractor = EmailExtractor()
    
    print(f"Loading port reference from {port_ref_file}...")
    extractor.load_port_reference(port_ref_file)
    
    print(f"Loading emails from {emails_file}...")
    with open(emails_file, "r") as f:
        emails = json.load(f)
    
    print(f"Processing {len(emails)} emails...\n")
    
    
    results = extractor.extract_batch(emails)
    

    print(f"\nSaving results to {output_file}...")
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"[SUCCESS] Extraction complete! Results saved to {output_file}")


if __name__ == "__main__":
    main()
