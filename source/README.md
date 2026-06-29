# Trade Promotion Deduction Agents

Multi-agent application for processing trade promotion deduction documents using the Strands Agents SDK.

## Architecture

The application consists of 4 specialized agents:

1. **Orchestrator Agent** - Coordinates the workflow between agents
2. **Data Agent** - Processes documents, cleans and stores data
3. **Matching Agent** - Performs pattern matching and validation
4. **Categorization Agent** - Classifies deductions into categories

## Usage

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py s3://your-bucket/document-package/
```

## Agent Tools

Each agent uses specialized tools:

### Data Agent Tools
- `document_processor` - Extract and identify document types
- `data_cleaner` - Clean and standardize data formats
- `data_validator` - Validate data integrity
- `dynamodb_storage` - Store processed data

### Matching Agent Tools
- `pattern_matcher` - Apply pattern matching algorithms
- `fuzzy_matcher` - Perform fuzzy string matching
- `rule_processor` - Apply validation rules
- `cross_reference_tool` - Cross-reference with external data
- `amount_verifier` - Verify monetary amounts
- `confidence_scorer` - Calculate match confidence scores

### Categorization Agent Tools
- `classification_tool` - Apply ML-based classification
- `category_mapper` - Map to predefined categories
- `categorization_confidence_scorer` - Calculate categorization confidence

## Document Types Supported

- Deal Sheets
- Scan Back Data Reports
- Billback Invoices
- Proof of Delivery
- Ad Copy Proofs
- Purchase Orders
- Deduction Summaries
