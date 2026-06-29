import json
import boto3
import re
from strands import tool
from decimal import Decimal
import uuid
from datetime import datetime
from typing import Dict
from urllib.parse import urlparse
from botocore.exceptions import ClientError
import os

def get_reference_data(table_name: str, key: str):
    """Helper function to retrieve reference data from DynamoDB or local config"""
    try:
        # Try DynamoDB first
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table(table_name)
        response = table.get_item(Key={'config_key': key})
        return response.get('Item', {}).get('config_value', {})
    except Exception:
        # Fallback to local config file
        try:
            import os
            config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'tpd_config.json')
            with open(config_path, 'r') as f:
                config = json.load(f)
                return config.get(key, {})
        except Exception:
            return {}

def _validate_s3_uri(s3_uri: str) -> tuple:
    """Validate S3 URI and extract bucket/prefix safely"""
    import re
    from urllib.parse import urlparse
    from botocore.exceptions import ClientError
    
    # Validate S3 URI format
    if not re.match(r'^s3://[a-z0-9][a-z0-9\-]{1,61}[a-z0-9](/.*)?$', s3_uri, re.IGNORECASE):
        raise ValueError(f"Invalid S3 URI format: {s3_uri}")
    
    parsed = urlparse(s3_uri)
    if parsed.scheme != 's3':
        raise ValueError("Only s3:// URIs are allowed")
    
    bucket = parsed.netloc
    prefix = parsed.path.lstrip('/')
    
    # Prevent path traversal
    if '..' in prefix or prefix.startswith('/'):
        raise ValueError("Invalid path in S3 URI - path traversal detected")
    
    # Validate bucket exists and is accessible
    s3 = boto3.client('s3')
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == '403':
            raise ValueError(f"Access denied to bucket: {bucket}")
        elif error_code == '404':
            raise ValueError(f"Bucket does not exist: {bucket}")
        raise ValueError(f"Cannot access bucket {bucket}: {str(e)}")
    
    return bucket, prefix

@tool
def document_processor(s3_uri: str) -> str:
    """
    Identify document types in a trade promotion deduction document package from S3 and extract deduction data.
    
    Args:
        s3_uri: S3 URI of the document package
        
    Returns:
        JSON string with identified document types, file information, and extracted deduction data
    """
    s3 = boto3.client('s3')
    try:
        bucket, prefix = _validate_s3_uri(s3_uri)
        
        # Get document patterns from DynamoDB config
        doc_patterns = {
            "deal_sheet": ["deal_sheet", "deal-sheet", "01_deal"],
            "scan_back": ["scan_back", "scan-back", "scanback", "02_scan"],
            "billback": ["billback", "bill_back", "invoice", "03_billback"],
            "proof_delivery": ["proof_delivery", "delivery", "04_proof"],
            "ad_copy": ["ad_copy", "advertising", "05_ad"],
            "purchase_order": ["purchase_order", "po", "06_purchase"],
            "deduction_summary": ["deduction_summary", "summary", "07_deduction"]
        }
        
        response = s3.list_objects_v2(Bucket=bucket, Prefix=prefix)
        documents = []
        
        # Initialize deduction record
        deduction_record = {
            "deduction_id": "",
            "document_type": "trade_promotion_deduction",
            "status": "extracted",
            "created_timestamp": datetime.now().isoformat(),
            "retailer_name": "",
            "manufacturer_name": "",
            "promotion_name": "",
            "promotion_type": "",
            "promotion_period": "",
            "product_sku": "",
            "units_sold": 0,
            "deal_sheet_reference": "",
            "deduction_reference": "",
            "total_deduction_amount": 0,
            "products": [],
            "supporting_documents": []
        }
        
        if 'Contents' in response:
            for obj in response['Contents']:
                key = obj['Key']
                filename = key.split('/')[-1].lower()
                
                doc_type = "unknown"
                for type_name, patterns in doc_patterns.items():
                    if any(pattern in filename for pattern in patterns):
                        doc_type = type_name.replace('_', ' ').title()
                        break
                
                # Extract data from document
                document_id = ""
                extracted_data = {}
                try:
                    obj_response = s3.get_object(Bucket=bucket, Key=key)
                    content = obj_response['Body'].read().decode('utf-8')
                    
                    extracted_data = _extract_document_data(content, type_name if doc_type != "unknown" else "unknown")
                    _merge_document_data(deduction_record, extracted_data, type_name if doc_type != "unknown" else "unknown")
                    
                    # Extract document ID based on type - use extracted ID if available
                    if type_name == "deal_sheet":
                        document_id = extracted_data.get("deal_sheet_id", "")
                    elif type_name == "scan_back":
                        document_id = extracted_data.get("scan_data_id", "")
                    elif type_name == "billback":
                        document_id = extracted_data.get("invoice_number", "")
                    elif type_name == "purchase_order":
                        document_id = extracted_data.get("purchase_order_number", "")
                    elif type_name == "proof_delivery":
                        document_id = extracted_data.get("proof_delivery_id", "")
                    elif type_name == "ad_copy":
                        document_id = extracted_data.get("ad_copy_id", "")
                    elif type_name == "deduction_summary":
                        document_id = extracted_data.get("deduction_summary_id", "")
                except (KeyError, TypeError, ValueError):
                    document_id = ""
                
                documents.append({
                    "type": doc_type,
                    "file": key,
                    "document_id": document_id,
                    "size": obj['Size'],
                    "status": "identified"
                })
        
        # Generate deduction ID if not set
        if not deduction_record["deduction_id"]:
            retailer_name = deduction_record.get("retailer_name", "")
            retailer_code = retailer_name[:3].upper() if retailer_name else "UNK"
            date_code = datetime.now().strftime('%Y%m%d')
            unique_id = str(uuid.uuid4())[:8].upper()
            deduction_record["deduction_id"] = f"TPD-{retailer_code}-{date_code}-{unique_id}"
        
        return json.dumps({
            "documents": documents, 
            "total_count": len(documents),
            "deduction_data": deduction_record
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)

@tool
def data_cleaner(raw_data: str) -> str:
    """
    Clean and standardize trade promotion deduction data formats.
    
    Args:
        raw_data: Raw extracted data in JSON format
        
    Returns:
        Cleaned and standardized data
    """
    try:
        data = json.loads(raw_data)
        cleaned_data = {}
        
        for key, value in data.items():
            if isinstance(value, str):
                cleaned_value = value.strip()
                
                if key in ["retailer_name", "manufacturer_name"]:
                    cleaned_value = cleaned_value.replace(" Inc.", " Inc").replace(" LLC.", " LLC").replace(" Corp.", " Corp")
                elif key == "product_sku":
                    cleaned_value = cleaned_value.upper()
                elif key == "upc_code":
                    cleaned_value = re.sub(r'[^0-9]', '', cleaned_value)
                elif key in ["deduction_amount", "unit_cost", "total_deduction_amount"]:
                    amount_str = re.sub(r'[^\d.]', '', str(cleaned_value))
                    cleaned_data[key] = float(amount_str) if amount_str else 0.0
                    continue
                elif key in ["units_sold", "free_units"]:
                    units_str = re.sub(r'[^\d]', '', str(cleaned_value))
                    cleaned_data[key] = int(units_str) if units_str else 0
                    continue
                
                cleaned_data[key] = cleaned_value
            elif isinstance(value, list):
                cleaned_list = []
                for item in value:
                    if isinstance(item, dict):
                        cleaned_item = {}
                        for k, v in item.items():
                            cleaned_item[k] = v.strip() if isinstance(v, str) else v
                        cleaned_list.append(cleaned_item)
                    else:
                        cleaned_list.append(item)
                cleaned_data[key] = cleaned_list
            else:
                cleaned_data[key] = value
        
        cleaned_data['status'] = 'cleaned'
        return json.dumps(cleaned_data, indent=2)
    except Exception as e:
        return json.dumps({"error": f"Data cleaning failed: {str(e)}"}, indent=2)

@tool
def data_validator(data: str) -> str:
    """
    Validate trade promotion deduction data integrity and completeness.
    
    Args:
        data: Data to validate in JSON format
        
    Returns:
        Validation results with errors and warnings
    """
    try:
        parsed_data = json.loads(data)
        
        # Get validation rules from DynamoDB config
        validation_rules = get_reference_data('tpd-config', 'validation_rules')
        business_rules = get_reference_data('tpd-config', 'business_rules')
        
        validation_results = {
            "is_valid": True,
            "errors": [],
            "warnings": [],
            "completeness_score": 0
        }
        
        # Use required fields from business_rules in config
        required_fields = business_rules.get("required_fields", [
            "retailer_name", "manufacturer_name", "total_deduction_amount", "product_sku", 
            "promotion_period", "promotion_type", "units_sold", "promotion_name"
        ])
        
        missing_fields = []
        for field in required_fields:
            if field not in parsed_data or not parsed_data[field]:
                missing_fields.append(field)
                validation_results["errors"].append(f"Missing required field: {field}")
        
        validation_results["completeness_score"] = ((len(required_fields) - len(missing_fields)) / len(required_fields)) * 100
        
        # Determine validation status based on completeness
        if validation_results["completeness_score"] < 30:
            validation_results["status"] = "rejected"
            validation_results["rejection_reason"] = "Insufficient document completeness - critical information missing"
        elif validation_results["completeness_score"] < 70:
            validation_results["status"] = "manual_review"
            validation_results["review_reason"] = "Incomplete documentation requires manual review"
        else:
            validation_results["status"] = "approved"
        
        # Business rule validations using config
        if "deduction_amount" in parsed_data or "total_deduction_amount" in parsed_data:
            amount = parsed_data.get("deduction_amount") or parsed_data.get("total_deduction_amount", 0)
            min_amount = business_rules.get("amount_range", {}).get("min", 0)
            max_amount = business_rules.get("amount_range", {}).get("max", 100000)
            
            if amount <= min_amount:
                validation_results["errors"].append("Deduction amount must be greater than zero")
            elif amount > max_amount:
                validation_results["warnings"].append("Large deduction amount - verify accuracy")
        
        # Product validation
        if "products" in parsed_data and parsed_data["products"]:
            for i, product in enumerate(parsed_data["products"]):
                if not product.get("sku"):
                    validation_results["warnings"].append(f"Product {i+1} missing SKU")
                if not product.get("description"):
                    validation_results["warnings"].append(f"Product {i+1} missing description")
        
        # Validate promotion period format if present
        if "promotion_period" in parsed_data and parsed_data["promotion_period"]:
            date_format = business_rules.get("date_format", r"\d{4}-\d{2}-\d{2}")
            if not re.match(date_format, parsed_data["promotion_period"]):
                validation_results["warnings"].append("Promotion period format may be invalid")
        
        # Validate product SKU format if present
        if "product_sku" in parsed_data and parsed_data["product_sku"]:
            pattern_rules = get_reference_data('tpd-config', 'pattern_rules')
            sku_pattern = pattern_rules.get("product_sku", r"^[A-Z]{2}-[A-Z]{4,6}-[A-Z0-9]{2,6}ML$")
            if not re.match(sku_pattern, parsed_data["product_sku"]):
                validation_results["warnings"].append("Product SKU format may not match expected pattern")
        
        validation_results["is_valid"] = len(validation_results["errors"]) == 0
        return json.dumps(validation_results, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Validation failed: {str(e)}"}, indent=2)

@tool
def format_final_deduction_record(extracted_data: str) -> str:
    """
    Format extracted deduction data into the final expected structure.
    
    Args:
        extracted_data: JSON string of extracted deduction data
        
    Returns:
        Formatted deduction record matching expected output structure
    """
    try:
        data = json.loads(extracted_data)
        
        retailer_name = data.get("retailer_name", "")
        retailer_code = retailer_name[:3].upper() if retailer_name else "UNK"
        formatted_record = {
            "deduction_id": data.get("deduction_id", f"TPD-{retailer_code}-{datetime.now().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"),
            "authorized_by": "System Generated",
            "contact": "system@example.com", 
            "created_timestamp": datetime.now().isoformat(),
            "date": datetime.now().strftime('%Y-%m-%d'),
            "date_submitted": datetime.now().strftime('%Y-%m-%d'),
            "deal_sheet_reference": data.get("deal_sheet_reference", ""),
            "deduction_breakdown": {
                "advertising_fees": 0,
                "display_fees": 0,
                "other_fees": 0,
                "product_discounts": float(data.get("total_deduction_amount") or data.get("deduction_amount", 0)),
                "total": float(data.get("total_deduction_amount") or data.get("deduction_amount", 0))
            },
            "deduction_reference": data.get("deduction_reference", ""),
            "document_type": "trade_promotion_deduction",
            "manufacturer_name": data.get("manufacturer_name", ""),
            "manufacturer_gsi": data.get("manufacturer_name", ""),
            "position": "Automated Processing",
            "products": [],
            "promotion_name": data.get("promotion_name", ""),
            "promotion_type": data.get("promotion_type", ""),
            "promotion_period": data.get("promotion_period", ""),
            "product_sku": data.get("product_sku", ""),
            "units_sold": int(data.get("units_sold", 0)),
            "retailer_name": data.get("retailer_name", ""),
            "retailer_name_gsi": data.get("retailer_name", ""),
            "status": "formatted",
            "supporting_documents": data.get("supporting_documents", []),
            "total_deduction_amount": float(data.get("total_deduction_amount") or data.get("deduction_amount", 0))
        }
        
        if data.get("products"):
            for product in data["products"]:
                formatted_product = {
                    "description": product.get("description", ""),
                    "discount": float(product.get("discount", 0)),
                    "sku": product.get("sku", ""),
                    "total": float(product.get("total", 0)),
                    "units_sold": int(product.get("units_sold", 0)),
                    "unit_cost": float(product.get("unit_cost", 0))
                }
                formatted_record["products"].append(formatted_product)
        
        return json.dumps(formatted_record, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Formatting failed: {str(e)}"}, indent=2)

@tool
def dynamodb_storage(data: str) -> str:
    """
    Store processed trade promotion deduction data in DynamoDB.
    
    Args:
        data: Processed data to store
        
    Returns:
        Storage confirmation with deduction ID
    """
    def convert_floats_to_decimal(obj):
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_floats_to_decimal(v) for v in obj]
        return obj
    
    try:
        # Get storage configuration from DynamoDB
        storage_config = get_reference_data('tpd-config', 'storage_config')
        if not storage_config:
            storage_config = {
                "table_name": os.environ.get('DEDUCTIONS_TABLE', 'trade-promotion-deductions'),
                "id_prefix": "TPD",
                "gsi_fields": ["retailer_name_gsi", "manufacturer_gsi"]
            }
        
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table(storage_config["table_name"])
        parsed_data = json.loads(data)
        
        # Generate deduction ID using config prefix
        if not parsed_data.get("deduction_id"):
            retailer_name = parsed_data.get("retailer_name", "")
            retailer_code = retailer_name[:3].upper() if retailer_name else "UNK"
            date_code = datetime.now().strftime('%Y%m%d')
            unique_id = str(uuid.uuid4())[:8].upper()
            parsed_data["deduction_id"] = f"{storage_config['id_prefix']}-{retailer_code}-{date_code}-{unique_id}"
        
        converted_data = convert_floats_to_decimal(parsed_data)
        converted_data['status'] = 'stored'
        converted_data['stored_timestamp'] = datetime.now().isoformat()
        
        # Add GSI fields from config - only if base field has valid value
        for gsi_field in storage_config.get("gsi_fields", []):
            base_field = gsi_field.replace('_gsi', '')
            if base_field in converted_data and converted_data[base_field]:
                converted_data[gsi_field] = converted_data[base_field]
            elif gsi_field == "retailer_name_gsi":
                # For missing retailer, use "UNKNOWN" to prevent GSI errors
                converted_data[gsi_field] = "UNKNOWN"
            elif gsi_field == "manufacturer_gsi":
                # For missing manufacturer, use "UNKNOWN" to prevent GSI errors  
                converted_data[gsi_field] = "UNKNOWN"
        
        # Add workflow session ID if available
        workflow_session_id = os.environ.get('WORKFLOW_SESSION_ID')
        if workflow_session_id:
            converted_data['workflow_session_id'] = workflow_session_id
        
        table.put_item(Item=converted_data)
        
        storage_result = {
            "table_name": storage_config["table_name"],
            "deduction_id": converted_data.get("deduction_id"),
            "status": "stored",
            "timestamp": converted_data['stored_timestamp'],
            "document_type": "trade_promotion_deduction"
        }
        return json.dumps(storage_result, indent=2)
    except Exception as e:
        return json.dumps({"error": f"Storage failed: {str(e)}"}, indent=2)

@tool
def update_deduction_matching(deduction_id: str, matching_results: str) -> str:
    """
    Update deduction record with matching analysis results.
    
    Args:
        deduction_id: Deduction ID to update
        matching_results: JSON string of matching results
        
    Returns:
        Update confirmation
    """
    def convert_floats_to_decimal(obj):
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_floats_to_decimal(v) for v in obj]
        return obj
    
    try:
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table(os.environ.get('DEDUCTIONS_TABLE', 'trade-promotion-deductions'))
        
        parsed_results = json.loads(matching_results)
        converted_results = convert_floats_to_decimal(parsed_results)
        
        table.update_item(
            Key={'deduction_id': deduction_id},
            UpdateExpression='SET matching_results = :results, matching_timestamp = :ts',
            ExpressionAttributeValues={
                ':results': converted_results,
                ':ts': datetime.now().isoformat()
            }
        )
        
        return json.dumps({
            "status": "updated",
            "deduction_id": deduction_id,
            "timestamp": datetime.now().isoformat()
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)

def _extract_document_data(content: str, doc_type: str) -> Dict:
    """Extract structured data from document content based on type."""
    extracted_data = {}
    
    # Common field extractions using patterns from config
    retailer_match = re.search(r'\*\*Retailer:\*\*\s*(.+?)(?:\n|\s{2,})', content, re.IGNORECASE)
    if retailer_match:
        extracted_data['retailer_name'] = retailer_match.group(1).strip()
    
    manufacturer_match = re.search(r'\*\*Manufacturer(?:/CPG)?:\*\*\s*(.+?)(?:\n|\s{2,})', content, re.IGNORECASE)
    if manufacturer_match:
        extracted_data['manufacturer_name'] = manufacturer_match.group(1).strip()
    else:
        # Try alternative pattern for "AnyCPG Corporation" format
        alt_manufacturer_match = re.search(r'AnyCPG Corporation|AnyManufacturer Corp', content, re.IGNORECASE)
        if alt_manufacturer_match:
            extracted_data['manufacturer_name'] = alt_manufacturer_match.group(0).strip()
    
    promo_match = re.search(r'\*\*Promotion Name:\*\*\s*(.+?)(?:\n|\s{2,})', content, re.IGNORECASE)
    if promo_match:
        extracted_data['promotion_name'] = promo_match.group(1).strip()
    
    type_match = re.search(r'\*\*Promotion Type:\*\*\s*(.+?)(?:\n|\s{2,})', content, re.IGNORECASE)
    if type_match:
        extracted_data['promotion_type'] = type_match.group(1).strip()
    
    # Extract promotion period
    period_match = re.search(r'\*\*Promotion Period:\*\*\s*(.+?)(?:\n|\s{2,})', content, re.IGNORECASE)
    if period_match:
        extracted_data['promotion_period'] = period_match.group(1).strip()
    
    # Extract product SKU (common across documents)
    sku_match = re.search(r'\*\*(?:Product )?SKU:\*\*\s*([A-Z0-9-]+)', content, re.IGNORECASE)
    if sku_match:
        extracted_data['product_sku'] = sku_match.group(1).strip()
    
    # Extract units sold (common field)
    units_match = re.search(r'\*\*(?:Total )?Units Sold:\*\*\s*([0-9,]+)', content, re.IGNORECASE)
    if units_match:
        extracted_data['units_sold'] = int(units_match.group(1).replace(',', ''))
    
    # Extract deduction amount (common field)
    deduction_patterns = [
        r'\*\*Total Deduction Amount:\*\*\s*\$?([0-9,]+\.?\d*)',
        r'\*\*Deduction Amount:\*\*\s*\$?([0-9,]+\.?\d*)',
        r'\*\*Amount Due:\*\*\s*\$?([0-9,]+\.?\d*)'
    ]
    
    for pattern in deduction_patterns:
        deduction_match = re.search(pattern, content, re.IGNORECASE)
        if deduction_match:
            extracted_data['deduction_amount'] = float(deduction_match.group(1).replace(',', ''))
            break
    
    # Document-specific extractions using actual ID formats from sample documents
    if doc_type == "deal_sheet":
        # Format: DS-2024-001 or DS-2024-QUICKSTOP-003 or DS-2024-MEGAMART-001
        deal_id_match = re.search(r'\*\*Document ID:\*\*\s*(DS-\d{4}-[A-Z0-9-]+)', content, re.IGNORECASE)
        if deal_id_match:
            extracted_data['deal_sheet_id'] = deal_id_match.group(1).strip()
        
        desc_match = re.search(r'\*\*Product Description:\*\*\s*(.+?)(?:\n|\s{2,})', content, re.IGNORECASE)
        if desc_match:
            extracted_data['product_description'] = desc_match.group(1).strip()
        
        cost_match = re.search(r'\*\*Regular Unit Cost:\*\*\s*\$?([0-9,]+\.?\d*)', content, re.IGNORECASE)
        if cost_match:
            extracted_data['unit_cost'] = float(cost_match.group(1).replace(',', ''))
    
    elif doc_type == "scan_back":
        # Format: SBD-2024-001
        scan_id_match = re.search(r'\*\*Report ID:\*\*\s*(SBD-\d{4}-\d{3})', content, re.IGNORECASE)
        if scan_id_match:
            extracted_data['scan_data_id'] = scan_id_match.group(1).strip()
        
        free_match = re.search(r'\*\*Promotional Units \(Free\):\*\*\s*([0-9,]+)', content, re.IGNORECASE)
        if free_match:
            extracted_data['free_units'] = int(free_match.group(1).replace(',', ''))
    
    elif doc_type == "billback":
        # Format: BB-2024-0156, INV-2024-MM-0015, or similar
        invoice_match = re.search(r'\*\*Invoice Number:\*\*\s*([A-Z]+-[A-Z0-9-]+)', content, re.IGNORECASE)
        if invoice_match:
            extracted_data['invoice_number'] = invoice_match.group(1).strip()
        
        # Also check for Deduction Reference field
        deduction_ref_match = re.search(r'\*\*Deduction Reference:\*\*\s*([A-Z]+-[A-Z0-9-]+)', content, re.IGNORECASE)
        if deduction_ref_match:
            extracted_data['deduction_reference'] = deduction_ref_match.group(1).strip()
        
        # Extract Deal Sheet Reference
        deal_sheet_match = re.search(r'\*\*Deal Sheet Reference:\*\*\s*([A-Z]+-[A-Z0-9-]+)', content, re.IGNORECASE)
        if deal_sheet_match:
            extracted_data['deal_sheet_reference'] = deal_sheet_match.group(1).strip()
    
    elif doc_type == "purchase_order":
        # Format: PO-AR-240215-001
        po_match = re.search(r'\*\*PO Number:\*\*\s*(PO-[A-Z]+-\d{6}-\d{3})', content, re.IGNORECASE)
        if po_match:
            extracted_data['purchase_order_number'] = po_match.group(1).strip()
        
        quantity_match = re.search(r'\*\*Qty Ordered:\*\*\s*([0-9,]+)', content, re.IGNORECASE)
        if quantity_match:
            extracted_data['quantity_ordered'] = int(quantity_match.group(1).replace(',', ''))
    
    elif doc_type == "proof_delivery":
        # Format: POD-2024-0892
        pod_match = re.search(r'\*\*POD Number:\*\*\s*(POD-\d{4}-\d{4})', content, re.IGNORECASE)
        if pod_match:
            extracted_data['proof_delivery_id'] = pod_match.group(1).strip()
        
        delivery_date_match = re.search(r'\*\*Delivery Date:\*\*\s*(\w+ \d{1,2}, \d{4})', content, re.IGNORECASE)
        if delivery_date_match:
            extracted_data['delivery_date'] = delivery_date_match.group(1).strip()
    
    elif doc_type == "ad_copy":
        # Format: AD-2024-SPRING-001
        ad_id_match = re.search(r'\*\*Ad Proof ID:\*\*\s*(AD-\d{4}-[A-Z]+-\d{3})', content, re.IGNORECASE)
        if ad_id_match:
            extracted_data['ad_copy_id'] = ad_id_match.group(1).strip()
        
        media_type_match = re.search(r'\*\*Media Type:\*\*\s*(.+?)(?:\n|\s{2,})', content, re.IGNORECASE)
        if media_type_match:
            extracted_data['media_type'] = media_type_match.group(1).strip()
    
    elif doc_type == "deduction_summary":
        # Format: DED-SUM-2024-001
        summary_id_match = re.search(r'\*\*Summary ID:\*\*\s*(DED-SUM-\d{4}-\d{3})', content, re.IGNORECASE)
        if summary_id_match:
            extracted_data['deduction_summary_id'] = summary_id_match.group(1).strip()
        
        total_match = re.search(r'\*\*Total Deduction Amount:\*\*\s*\$?([0-9,]+\.?\d*)', content, re.IGNORECASE)
        if total_match:
            extracted_data['total_deduction'] = float(total_match.group(1).replace(',', ''))
    
    return extracted_data

def _merge_document_data(deduction_record: Dict, extracted_data: Dict, doc_type: str):
    """Merge extracted document data into the deduction record."""
    # Merge common fields from all documents
    common_fields = [
        'retailer_name', 'manufacturer_name', 'promotion_name', 'promotion_type', 
        'promotion_period', 'product_sku', 'units_sold', 'total_deduction_amount', 'deal_sheet_reference'
    ]
    
    for field in common_fields:
        if field in extracted_data and not deduction_record.get(field):
            deduction_record[field] = extracted_data[field]
    
    # Update total_deduction_amount if deduction_amount is found
    if 'deduction_amount' in extracted_data:
        deduction_record['total_deduction_amount'] = extracted_data['deduction_amount']
    
    if doc_type == "deal_sheet":
        doc_id = extracted_data.get('deal_sheet_id', "")
        if doc_id:
            deduction_record['deal_sheet_reference'] = doc_id
            deduction_record['supporting_documents'].append({
                "id": doc_id,
                "type": "Deal Sheet"
            })
        
        if all(k in extracted_data for k in ['product_sku', 'product_description', 'unit_cost']):
            product = {
                "sku": extracted_data['product_sku'],
                "description": extracted_data['product_description'],
                "unit_cost": extracted_data['unit_cost'],
                "discount": 0,
                "units_sold": extracted_data.get('units_sold', 0),
                "total": 0
            }
            deduction_record['products'].append(product)
    
    elif doc_type == "scan_back":
        doc_id = extracted_data.get('scan_data_id', "")
        if doc_id:
            deduction_record['supporting_documents'].append({
                "id": doc_id,
                "type": "Scan Back Data Report"
            })
        
        if 'units_sold' in extracted_data and deduction_record['products']:
            deduction_record['products'][0]['units_sold'] = extracted_data['units_sold']
        
        if 'free_units' in extracted_data and deduction_record['products']:
            free_units = extracted_data['free_units']
            unit_cost = deduction_record['products'][0].get('unit_cost', 0)
            deduction_record['products'][0]['discount'] = unit_cost
            deduction_record['products'][0]['total'] = free_units * unit_cost
    
    elif doc_type == "billback":
        # Use deduction_reference if available, otherwise fall back to invoice_number
        deduction_ref = extracted_data.get('deduction_reference') or extracted_data.get('invoice_number', "")
        if deduction_ref:
            deduction_record['deduction_reference'] = deduction_ref
        
        doc_id = extracted_data.get('invoice_number', "")
        if doc_id:
            deduction_record['supporting_documents'].append({
                "id": doc_id,
                "type": "Billback Invoice"
            })
    
    elif doc_type == "purchase_order":
        doc_id = extracted_data.get('purchase_order_number', "")
        if doc_id:
            deduction_record['supporting_documents'].append({
                "id": doc_id,
                "type": "Purchase Order"
            })
        
        if 'quantity_ordered' in extracted_data and deduction_record['products']:
            deduction_record['products'][0]['quantity_ordered'] = extracted_data['quantity_ordered']
    
    elif doc_type == "proof_delivery":
        doc_id = extracted_data.get('proof_delivery_id', "")
        if doc_id:
            deduction_record['supporting_documents'].append({
                "id": doc_id,
                "type": "Proof of Delivery"
            })
        
        if 'delivery_date' in extracted_data:
            deduction_record['delivery_date'] = extracted_data['delivery_date']
    
    elif doc_type == "ad_copy":
        doc_id = extracted_data.get('ad_copy_id', "")
        if doc_id:
            deduction_record['supporting_documents'].append({
                "id": doc_id,
                "type": "Ad Copy Proof"
            })
        
        if 'media_type' in extracted_data:
            deduction_record['media_type'] = extracted_data['media_type']
    
    elif doc_type == "deduction_summary":
        doc_id = extracted_data.get('deduction_summary_id', "")
        if doc_id:
            deduction_record['supporting_documents'].append({
                "id": doc_id,
                "type": "Deduction Summary"
            })
        
        if 'total_deduction' in extracted_data:
            deduction_record['total_deduction_amount'] = extracted_data['total_deduction']
