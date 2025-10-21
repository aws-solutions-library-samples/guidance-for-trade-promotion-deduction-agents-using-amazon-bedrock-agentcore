import json
import boto3
from strands import tool
import uuid
from datetime import datetime
from decimal import Decimal

def get_reference_data(table_name: str, key: str):
    """Helper function to retrieve reference data from DynamoDB"""
    try:
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table(table_name)
        response = table.get_item(Key={'config_key': key})
        return response.get('Item', {}).get('config_value', {})
    except Exception:
        return {}

@tool
def classification_tool(data: str) -> str:
    """
    Apply rule-based classification algorithms to categorize trade promotion deductions.
    
    Args:
        data: Deduction data to classify as JSON string with fields: promotion_type, document_types, deduction_amount, product_description, retailer_name
        
    Returns:
        Classification results with predicted categories
    """
    try:
        parsed_data = json.loads(data)
        
        # Get classification rules from DynamoDB
        classification_rules = get_reference_data('tpd-config', 'classification_rules')
        if not classification_rules:
            return json.dumps({"error": "Classification rules not found in DynamoDB config table", "status": "config_missing"}, indent=2)
        
        # Extract features
        promotion_type = parsed_data.get('promotion_type', '').lower()
        document_types = parsed_data.get('document_types', [])
        deduction_amount = float(parsed_data.get('deduction_amount', 0))
        product_description = parsed_data.get('product_description', '').lower()
        retailer_name = parsed_data.get('retailer_name', '').lower()
        
        # Initialize category probabilities
        category_probabilities = {
            "Promotional Allowances": 0.1,
            "Volume Discounts": 0.0,
            "Advertising Allowances": 0.0,
            "Early Payment Discounts": 0.0,
            "Damaged Goods": 0.0,
            "Freight Allowances": 0.0,
            "Slotting Fees": 0.0,
            "Other": 0.1
        }
        
        # Apply promotion type rules
        for category, keywords in classification_rules["promotion_type_rules"].items():
            if any(keyword in promotion_type for keyword in keywords):
                category_name = category.replace('_', ' ').title()
                if category_name in category_probabilities:
                    category_probabilities[category_name] += 0.6
        
        # Apply document type rules
        doc_string = ' '.join(document_types).lower() if isinstance(document_types, list) else str(document_types).lower()
        for category, keywords in classification_rules["document_type_rules"].items():
            if any(keyword in doc_string for keyword in keywords):
                category_name = category.replace('_', ' ').title()
                if category_name in category_probabilities:
                    category_probabilities[category_name] += 0.5
        
        # Apply amount-based rules
        for category, thresholds in classification_rules["amount_thresholds"].items():
            category_name = category.replace('_', ' ').title()
            if category_name in category_probabilities:
                if 'max' in thresholds and deduction_amount <= thresholds['max']:
                    category_probabilities[category_name] += 0.3
                elif 'min' in thresholds and deduction_amount >= thresholds['min']:
                    category_probabilities[category_name] += 0.2
        
        # Special case rules
        if 'damaged' in product_description or 'defective' in product_description:
            category_probabilities["Damaged Goods"] += 0.7
        
        if 'anyretailer' in retailer_name:
            category_probabilities["Promotional Allowances"] += 0.1
        
        # Normalize probabilities
        total_prob = sum(category_probabilities.values())
        if total_prob > 0:
            category_probabilities = {k: v/total_prob for k, v in category_probabilities.items()}
        
        # Determine primary and secondary categories
        sorted_categories = sorted(category_probabilities.items(), key=lambda x: x[1], reverse=True)
        primary_category = sorted_categories[0][0]
        secondary_category = sorted_categories[1][0] if len(sorted_categories) > 1 else None
        
        classification_result = {
            "primary_category": primary_category,
            "secondary_category": secondary_category,
            "category_probabilities": {k: round(v, 3) for k, v in category_probabilities.items()},
            "features_used": ["promotion_type", "document_types", "deduction_amount", "product_description", "retailer_name"],
            "classification_method": "rule_based_algorithm",
            "original_data": parsed_data  # Preserve original data
        }
        
        return json.dumps(classification_result, indent=2)
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON input: {str(e)}", "status": "json_error"}, indent=2)
    except KeyError as e:
        return json.dumps({"error": f"Missing required field: {str(e)}", "status": "missing_field"}, indent=2)
    except Exception as e:
        return json.dumps({"error": f"Classification failed: {str(e)}", "status": "exception", "type": type(e).__name__}, indent=2)

@tool
def category_mapper(classification_data: str) -> str:
    """
    Map classifications to predefined trade promotion category structure.
    
    Args:
        classification_data: Classification results to map
        
    Returns:
        Mapped category information
    """
    try:
        parsed_data = json.loads(classification_data)
        primary_category = parsed_data.get('primary_category', 'Other')
        
        # Get category mappings from DynamoDB
        category_mappings = get_reference_data('tpd-config', 'category_mappings')
        if not category_mappings:
            return json.dumps({"error": "Category mappings configuration not found"}, indent=2)
        
        # Get mapping for primary category
        category_mapping = category_mappings.get(primary_category, category_mappings["Other"])
        
        # Add classification confidence to mapping
        if 'category_probabilities' in parsed_data:
            category_mapping['classification_confidence'] = parsed_data['category_probabilities'].get(primary_category, 0.0)
        
        return json.dumps(category_mapping, indent=2)
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON input: {str(e)}", "status": "json_error"}, indent=2)
    except KeyError as e:
        return json.dumps({"error": f"Missing required field: {str(e)}", "status": "missing_field"}, indent=2)
    except Exception as e:
        return json.dumps({"error": f"Category mapping failed: {str(e)}", "status": "exception", "type": type(e).__name__}, indent=2)

@tool
def categorization_confidence_scorer(categorization_data: str) -> str:
    """
    Calculate confidence scores for trade promotion deduction categorization results.
    
    Args:
        categorization_data: Categorization results to score
        
    Returns:
        Confidence scores for categorization
    """
    try:
        parsed_data = json.loads(categorization_data)
        
        # Get confidence scoring configuration from DynamoDB
        confidence_config = get_reference_data('tpd-config', 'categorization_confidence_config')
        if not confidence_config:
            return json.dumps({"error": "Categorization confidence configuration not found"}, indent=2)
        
        # Extract key metrics
        primary_category = parsed_data.get('primary_category', '')
        category_probabilities = parsed_data.get('category_probabilities', {})
        
        # Calculate classification confidence
        max_probability = max(category_probabilities.values()) if category_probabilities else 0.0
        second_max = sorted(category_probabilities.values(), reverse=True)[1] if len(category_probabilities) > 1 else 0.0
        probability_gap = max_probability - second_max
        
        # Data quality assessment
        available_fields = sum(1 for field in confidence_config["required_fields"] 
                             if field in parsed_data and parsed_data[field])
        data_completeness = (available_fields / len(confidence_config["required_fields"])) * 100
        
        # Document completeness check
        document_types = parsed_data.get('document_types', [])
        if isinstance(document_types, str):
            document_types = [document_types]
        
        expected_for_category = confidence_config["expected_documents"].get(primary_category, ["Deal Sheet"])
        doc_completeness = 0
        if document_types:
            matching_docs = sum(1 for doc in expected_for_category 
                              if any(expected.lower() in str(document_types).lower() for expected in [doc]))
            doc_completeness = (matching_docs / len(expected_for_category)) * 100
        
        # Historical pattern matching
        historical_confidence = 85.0
        if 'anyretailer' in str(parsed_data.get('retailer_name', '')).lower():
            historical_confidence += 10.0
        if parsed_data.get('deduction_amount', 0) > 0:
            historical_confidence += 5.0
        
        # Algorithm confidence
        algorithm_confidence = max_probability * 100
        if probability_gap > 0.3:
            algorithm_confidence += 10
        elif probability_gap < 0.1:
            algorithm_confidence -= 15
        
        # Overall confidence calculation
        weights = confidence_config["weights"]
        overall_confidence = (
            algorithm_confidence * weights["algorithm"] +
            data_completeness * weights["data_quality"] +
            doc_completeness * weights["document_completeness"] +
            min(historical_confidence, 100) * weights["historical_pattern"]
        )
        
        # Risk factor assessment
        risk_factors = []
        if parsed_data.get('deduction_amount', 0) > 10000:
            risk_factors.append("high_amount")
        if data_completeness < 75:
            risk_factors.append("incomplete_data")
        if doc_completeness < 50:
            risk_factors.append("missing_documents")
        if probability_gap < 0.2:
            risk_factors.append("uncertain_classification")
        
        # Recommendation based on confidence and risk
        thresholds = confidence_config["thresholds"]
        if overall_confidence >= thresholds["auto_approve"] and len(risk_factors) == 0:
            recommendation = "auto_approve"
        elif overall_confidence >= thresholds["accept_with_review"] and len(risk_factors) <= 1:
            recommendation = "accept_with_review"
        elif overall_confidence >= thresholds["manual_review"]:
            recommendation = "manual_review_required"
        else:
            recommendation = "reject_insufficient_confidence"
        
        confidence_result = {
            "categorization_confidence": round(overall_confidence, 1),
            "classification_confidence": round(algorithm_confidence, 1),
            "mapping_confidence": round(max_probability * 100, 1),
            "data_quality_score": round(data_completeness, 1),
            "document_completeness": round(doc_completeness, 1),
            "recommendation": recommendation,
            "risk_factors": risk_factors,
            "confidence_breakdown": {
                "algorithm_confidence": round(algorithm_confidence, 1),
                "historical_pattern_match": round(min(historical_confidence, 100), 1),
                "data_completeness": round(data_completeness, 1),
                "document_completeness": round(doc_completeness, 1)
            },
            "probability_gap": round(probability_gap, 3),
            "primary_category_probability": round(max_probability, 3)
        }
        
        return json.dumps(confidence_result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)

@tool
def categorization_storage(categorization_results: str) -> str:
    """
    Store categorization results in DynamoDB with timestamp.
    
    Args:
        categorization_results: JSON string of categorization results to store
        
    Returns:
        Storage confirmation with timestamp
    """
    
    def convert_floats_to_decimal(obj):
        """Convert float values to Decimal for DynamoDB compatibility"""
        if isinstance(obj, float):
            return Decimal(str(obj))
        elif isinstance(obj, dict):
            return {k: convert_floats_to_decimal(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_floats_to_decimal(v) for v in obj]
        return obj
    
    dynamodb = boto3.resource('dynamodb')
    try:
        table_name = "trade-promotion-categorization-results"
        table = dynamodb.Table(table_name)
        parsed_results = json.loads(categorization_results)
        
        # Generate unique ID
        # Try to get retailer_name from original data first, then from parsed_results
        # Check both 'retailer_name' and 'retailer' field names
        original_data = parsed_results.get('original_data', {})
        retailer_name = (original_data.get('retailer_name', '') or 
                        original_data.get('retailer', '') or 
                        parsed_results.get('retailer_name', '') or 
                        parsed_results.get('retailer', ''))
        retailer_code = retailer_name[:3].upper() if retailer_name else 'UNK'
        date_code = datetime.now().strftime('%Y%m%d')
        unique_id = str(uuid.uuid4())[:8].upper()
        item_id = f"CAT-{retailer_code}-{date_code}-{unique_id}"
        
        # Convert floats to Decimal for DynamoDB
        converted_results = convert_floats_to_decimal(parsed_results)
        
        # Prepare item for DynamoDB
        item = {
            'categorization_id': item_id,
            'created_timestamp': datetime.now().isoformat(),
            'document_type': 'categorization_results',
            'status': 'completed',
            **converted_results
        }
        
        table.put_item(Item=item)
        
        storage_result = {
            "table_name": table_name,
            "categorization_id": item_id,
            "status": "stored",
            "timestamp": item['created_timestamp'],
            "document_type": "categorization_results"
        }
        return json.dumps(storage_result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e, indent=2)})
