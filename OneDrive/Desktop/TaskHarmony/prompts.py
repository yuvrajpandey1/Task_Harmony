
# PROMPT VERSION 1: Basic extraction

PROMPT_V1 = """
Extract shipping information from the following email.

Email Subject: {subject}
Email Body: {body}

Extract and provide a JSON response with these fields:
- product_line: "pl_sea_import_lcl" or "pl_sea_export_lcl"
- origin_port_code: 5-letter port code
- destination_port_code: 5-letter port code
- incoterm: shipping terms
- cargo_weight_kg: weight in kg or null
- cargo_cbm: volume in cubic meters or null
- is_dangerous: true if dangerous goods mentioned

Respond only with JSON, no additional text.
"""

# PROMPT VERSION 2: Added port code mapping and India detection

PROMPT_V2 = """
Extract shipping information from the following email.

Email Subject: {subject}
Email Body: {body}

Port Mapping Reference:
{port_mapping}

EXTRACTION RULES:
1. Product Line:
   - If destination port starts with "IN" (Indian port): "pl_sea_import_lcl"
   - If origin port starts with "IN" (Indian port): "pl_sea_export_lcl"
   
2. Ports: Use UN/LOCODE format (5 letters: 2-letter country + 3-letter location)
   - Match port names to codes from reference
   - If port not found: use null
   - Common abbreviations: HK=Hong Kong, SG=Singapore
   
3. Incoterm: Recognize FOB, CIF, CFR, EXW, DDP, DAP, FCA, CPT, CIP, DPU
   - Default to FOB if not mentioned
   - Normalize to uppercase
   
4. Cargo:
   - Weight: Extract kg, convert from lbs (multiply by 0.453592) or tonnes (multiply by 1000)
   - CBM: Extract cubic meters, don't calculate from dimensions
   - TBD/N/A values: Use null
   
5. Dangerous Goods:
   - true if contains: "DG", "dangerous", "hazardous", "Class X", "IMO", "IMDG"
   - false if contains: "non-hazardous", "non-DG", "not dangerous"
   - Otherwise: false

Respond only with JSON, no additional text.
"""

# PROMPT VERSION 3: Business rules, conflict resolution, edge cases

PROMPT_V3 = """
You are an expert freight forwarding email analyst. Extract shipping information from the following email.

Email Subject: {subject}
Email Body: {body}

Port Mapping Reference:
{port_mapping}

CRITICAL EXTRACTION RULES:

1. **Product Line Determination:**
   - Check destination port first (if starts with "IN" → import)
   - Check origin port second (if starts with "IN" → export)
   - If Indian port involved: use "pl_sea_import_lcl" or "pl_sea_export_lcl"
   - All shipments in this assessment are LCL

2. **Port Code Handling:**
   - Must match port name to UN/LOCODE (5 letters: 2-letter country + 3-letter location)
   - Use provided port reference for exact mapping
   - Handle common abbreviations: HK=Hong Kong, SG=Singapore, BKK=Bangkok
   - Handle ICD variations: "Bangalore ICD" → "INBLR", "JNPT" → "INNSA"
   - If port not in reference: use null for both code and name
   
3. **Incoterm Resolution:**
   - Valid incoterms: FOB, CIF, CFR, EXW, DDP, DAP, FCA, CPT, CIP, DPU
   - Search both subject and body, body takes precedence
   - If multiple mentioned (e.g., "FOB or CIF"): default to FOB
   - If unrecognized: default to FOB
   - Normalize to uppercase
   - If not mentioned: FOB
   
4. **Cargo Specifications:**
   - Round to 2 decimal places
   - Weight conversions:
     * lbs to kg: multiply by 0.453592
     * tonnes/MT to kg: multiply by 1000
   - CBM: Extract as-is, do NOT calculate from dimensions (L×W×H)
   - Both weight AND CBM can be present: extract both independently
   - Handle special values:
     * "TBD", "N/A", "to be confirmed" → null
     * Explicit zero (0 kg) → 0, not null
     * Negative values → null
   - Default to null if missing
   
5. **Dangerous Goods Detection:**
   - TRUE if: "DG", "dangerous", "hazardous", "Class" + number (e.g., Class 3, Class 9), "IMO", "IMDG"
   - FALSE if: "non-hazardous", "non-DG", "not dangerous", "non hazardous" (with or without hyphen)
   - Otherwise: FALSE
   - Negations override positive mentions
   
6. **Conflict Resolution:**
   - Subject vs Body: Body takes precedence
   - Multiple shipments: Extract FIRST shipment only
   - Multiple ports: Use origin→destination pair, ignore transshipment ports
   - Example: "Hong Kong → Transship Singapore → Mumbai" → Origin=HK, Destination=Mumbai
   
7. **Port Name Mapping:**
   - Always use canonical name from port reference (not how it appears in email)
   - If code is null, name is also null
   - Examples:
     * "HKHKG" → "Hong Kong"
     * "INNSA" or "JNPT" → "Nhava Sheva"
     * "INMAA" or "Chennai" → "Chennai"

OUTPUT FORMAT - Respond ONLY with valid JSON (no markdown, no explanation):
{{
  "id": "{email_id}",
  "product_line": "pl_sea_import_lcl" or "pl_sea_export_lcl" or null,
  "origin_port_code": "XXXXX" or null,
  "origin_port_name": "Port Name" or null,
  "destination_port_code": "XXXXX" or null,
  "destination_port_name": "Port Name" or null,
  "incoterm": "FOB" or "CIF" or "CFR" or "EXW" or "DDP" or "DAP" or "FCA" or "CPT" or "CIP" or "DPU" or null,
  "cargo_weight_kg": number or null,
  "cargo_cbm": number or null,
  "is_dangerous": true or false
}}
"""

# PROMPT VERSION 4: Enhanced with port name variations

PROMPT_V4 = """
You are an expert freight forwarding email analyst. Extract shipping information from the following email with extreme precision.

Email Subject: {subject}
Email Body: {body}

Port Mapping Reference:
{port_mapping}

CRITICAL EXTRACTION RULES:

1. **Product Line Determination:**
   - Destination port starts with "IN" (Indian port) → "pl_sea_import_lcl"
   - Origin port starts with "IN" (Indian port) → "pl_sea_export_lcl"
   - All shipments in this assessment are LCL
   
2. **Port Direction Parsing (CRITICAL):**
   - IMPORTANT: You MUST identify TWO ports: origin (where shipment starts) and destination (where it goes)
   - Search for directional keywords:
     a) "from [ORIGIN] to [DESTINATION]" → First port after "from" is origin, first port after "to" is destination
     b) "[ORIGIN] to [DESTINATION]" → First mentioned port is origin, second is destination
     c) "between [ORIGIN] and [DESTINATION]" → Both are present
     d) Subject line: if two ports found, first=origin, second=destination
   - EXAMPLES:
     * "from Hong Kong to Mumbai" → Origin: Hong Kong, Destination: Mumbai
     * "Shanghai to Bangalore" → Origin: Shanghai, Destination: Bangalore
     * "quote from Bangkok to Goa" → Origin: Bangkok, Destination: Goa
   - RULE: Always look for TWO different ports in the email. Do NOT use same port for both origin and destination.
   - If direction is unclear, use: body text > subject line, and prefer "from/to" patterns

   
3. **Port Code Matching Strategy:**
   - You MUST match each identified port to the provided reference list
   - STRICT MATCHING PROCESS:
     1. Look for exact port name match in reference (case-insensitive)
     2. If not found, try abbreviation mapping:
        * "Hong Kong" → look for "Hong Kong" in reference → code is "HKHKG"
        * "Shanghai" → look for "Shanghai" in reference → code is "CNSHA"
        * "Mumbai" → look for "Mumbai" in reference → code is "INBOM"
        * "Bangalore" → look for "Bangalore" in reference → code is "INBLR"
     3. If still no match, use null for code and name
   - Port codes MUST:
     a) Be exactly 5 characters (2-letter country code + 3-letter location code)
     b) Exist in the provided port reference list
     c) NOT be fabricated or generated (only from reference list)
   - Examples of CORRECT port codes: HKHKG (Hong Kong), CNSHA (Shanghai), INBOM (Mumbai), INMAA (Chennai)
   - NEVER use abbreviated 2-letter codes like "HK" or "SG" as the final answer - these are only for intermediate matching
   - IMPORTANT: Origin port code and destination port code MUST be DIFFERENT
   - DO NOT reuse the same port code for both origin and destination
   
4. **Incoterm Extraction:**
   - Search subject first, then body (body overrides subject if different)
   - Valid list: FOB, CIF, CFR, EXW, DDP, DAP, FCA, CPT, CIP, DPU
   - If multiple present or ambiguous → FOB
   - Normalize to UPPERCASE
   - If absent → FOB
   
5. **Cargo Extraction:**
   - Weight:
     * Extract number + unit (kg, lbs, tonnes, MT, t)
     * Convert: lbs×0.453592 → kg, tonnes×1000 → kg
     * Round to 2 decimals
     * "TBD", "N/A", "to be confirmed" → null
     * Explicit 0 → 0.0
     * Negative → null
   - Volume (CBM):
     * Extract L×W×H in meters → null (do NOT calculate)
     * Extract explicit CBM value → use value
     * "TBD", "N/A" → null
     * Round to 2 decimals
     * Do NOT extract dimensions as CBM
   
6. **Dangerous Goods:**
   - Search entire email (subject + body)
   - Positive indicators: "DG", "dangerous", "hazardous", "Class X" (X=number), "IMO", "IMDG"
   - Negation indicators (override): "non-hazardous", "non-DG", "not dangerous", "non hazardous"
   - Default: false
   
7. **Conflict Resolution:**
   - Subject vs Body conflict → Body wins
   - Multiple shipments → First one only
   - Transshipment ports → Ignore, use origin→destination only
   
8. **Null Handling:**
   - Use null (not empty string, not 0) for missing values
   - If port code is null → port name is also null

OUTPUT SCHEMA:
{{
  "id": "{email_id}",
  "product_line": null or "pl_sea_import_lcl" or "pl_sea_export_lcl",
  "origin_port_code": null or "XXXXX",
  "origin_port_name": null or "Port Name",
  "destination_port_code": null or "XXXXX",
  "destination_port_name": null or "Port Name",
  "incoterm": null or "FOB" or "CIF" or "CFR" or "EXW" or "DDP" or "DAP" or "FCA" or "CPT" or "CIP" or "DPU",
  "cargo_weight_kg": null or number (e.g., 500.0),
  "cargo_cbm": null or number (e.g., 2.5),
  "is_dangerous": true or false
}}

Respond ONLY with valid JSON. No markdown. No explanations.
"""


def get_port_mapping_text(port_data: list) -> str:
    lines = []
    seen_codes = set()
    for port in port_data:
        code = port.get("code")
        name = port.get("name")
        if code not in seen_codes:
            lines.append(f"- {code}: {name}")
            seen_codes.add(code)
    return "\n".join(lines)


def get_prompt_v1(subject: str, body: str) -> str:
    return PROMPT_V1.format(subject=subject, body=body)


def get_prompt_v2(subject: str, body: str, port_mapping: str) -> str:
    return PROMPT_V2.format(subject=subject, body=body, port_mapping=port_mapping)


def get_prompt_v3(subject: str, body: str, port_mapping: str, email_id: str) -> str:
    return PROMPT_V3.format(
        subject=subject,
        body=body,
        port_mapping=port_mapping,
        email_id=email_id
    )


def get_prompt_v4(subject: str, body: str, port_mapping: str, email_id: str) -> str:
    return PROMPT_V4.format(
        subject=subject,
        body=body,
        port_mapping=port_mapping,
        email_id=email_id
    )
