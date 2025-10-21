import json
import boto3
from strands import tool
import uuid
from datetime import datetime
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def get_reference_data(table_name: str, key: str):
    """Helper function to retrieve reference data from DynamoDB"""
    try:
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        table = dynamodb.Table(table_name)
        response = table.get_item(Key={'config_key': key})
        item = response.get('Item', {})
        config_value = item.get('config_value', {})
        logger.info(f"✓ get_reference_data: key={key}, response_keys={list(response.keys())}, item_keys={list(item.keys()) if item else 'None'}, config_type={type(config_value).__name__}")
        return config_value
    except Exception as e:
        logger.error(f"✗ get_reference_data ERROR: key={key}, error={str(e)}, type={type(e).__name__}")
        return {}

@tool
def amount_verifier(data: str) -> str:
    """
    Verify trade promotion deduction amounts with variance analysis against campaign agreements.
    
    Args:
        data: Data containing amounts to verify
        
    Returns:
        Amount verification results with variance analysis
    """
    logger.info(f"🔍 amount_verifier START: data length={len(data)}")
    try:
        parsed_data = json.loads(data)
        logger.info(f"🔍 amount_verifier: parsed_data keys={list(parsed_data.keys())}")
        
        # Get verification rules from DynamoDB
        logger.info("🔍 amount_verifier: calling get_reference_data")
        verification_rules = get_reference_data('tpd-config', 'amount_verification_rules')
        logger.info(f"🔍 amount_verifier: verification_rules={verification_rules}")
        
        if not verification_rules or 'retailer_limits' not in verification_rules:
            error_msg = {
                "error": "Amount verification rules configuration not found",
                "debug": {
                    "verification_rules_type": str(type(verification_rules)),
                    "verification_rules_value": str(verification_rules),
                    "has_retailer_limits": 'retailer_limits' in verification_rules if isinstance(verification_rules, dict) else False
                }
            }
            logger.error(f"🔍 amount_verifier: FAILED - {error_msg}")
            return json.dumps(error_msg, indent=2)
        
        # Extract financial data
        actual_deduction = Decimal(str(parsed_data.get('total_deduction_amount', 0)))
        units_sold = int(parsed_data.get('units_sold', 0))
        deal_sheet_id = parsed_data.get('deal_sheet_reference') or parsed_data.get('deal_sheet_id')
        
        # Get campaign data for comparison
        campaign_data = {}
        estimated_deduction = Decimal('0')
        expected_volume = 0
        
        if deal_sheet_id:
            try:
                dynamodb = boto3.resource('dynamodb')
                campaigns_table = dynamodb.Table('trade-promotion-campaigns')
                response = campaigns_table.scan(
                    FilterExpression='deal_sheet_id = :deal_sheet_id',
                    ExpressionAttributeValues={':deal_sheet_id': deal_sheet_id}
                )
                
                if response.get('Items'):
                    campaign_data = response['Items'][0]
                    expected_volume = int(campaign_data.get('expected_volume', Decimal('0')))
                    
                    # Calculate expected deduction based on campaign promotion type
                    promotion_type = campaign_data.get('promotion_type', '')
                    unit_cost = Decimal(str(campaign_data.get('unit_cost', 0)))
                    
                    if "Buy 3, Get 1 Free" in promotion_type:
                        free_units = units_sold // 4
                        estimated_deduction = Decimal(str(free_units)) * unit_cost
                    elif "20% Off" in promotion_type:
                        estimated_deduction = Decimal(str(units_sold)) * unit_cost * Decimal('0.20')
                    elif "Buy 2, Get 1 at 50% Off" in promotion_type:
                        discounted_units = units_sold // 3
                        estimated_deduction = Decimal(str(discounted_units)) * unit_cost * Decimal('0.50')
                    elif "$1.00 Off When You Buy 3" in promotion_type:
                        qualifying_sets = units_sold // 3
                        estimated_deduction = Decimal(str(qualifying_sets)) * Decimal('1.00')
                        
            except Exception as e:
                campaign_data = {"error": str(e)}
        
        # Calculate variances
        volume_variance_pct = ((units_sold - expected_volume) / expected_volume * 100) if expected_volume > 0 else 0
        deduction_variance_pct = (float((actual_deduction - estimated_deduction) / estimated_deduction * 100)) if estimated_deduction > 0 else 0
        
        # Get retailer-specific limits
        retailer_name = parsed_data.get('retailer_name', '').lower()
        retailer_config = verification_rules["retailer_limits"]["default"]
        for retailer_key, config in verification_rules["retailer_limits"].items():
            if retailer_key != "default" and retailer_key in retailer_name:
                retailer_config = config
                break
        
        # Verification logic
        verification_status = "approved"
        notes = []
        
        if actual_deduction <= 0:
            verification_status = "rejected"
            notes.append("Invalid deduction amount")
        elif actual_deduction > Decimal(str(retailer_config["amount_limit"])):
            verification_status = "requires_approval"
            notes.append(f"Amount exceeds limit of ${float(retailer_config['amount_limit']):,.2f}")
        
        if abs(deduction_variance_pct) > float(retailer_config["variance_threshold"]):
            if verification_status == "approved":
                verification_status = "requires_review"
            notes.append(f"Variance {deduction_variance_pct:.1f}% exceeds threshold")
        
        verification_result = {
            "requested_amount": float(actual_deduction),
            "estimated_amount": float(estimated_deduction),
            "campaign_expected_volume": expected_volume,
            "actual_volume": units_sold,
            "volume_variance_pct": round(volume_variance_pct, 1),
            "deduction_variance_pct": round(deduction_variance_pct, 1),
            "amount_limit": float(retailer_config["amount_limit"]),
            "variance_threshold": float(retailer_config["variance_threshold"]),
            "verification_status": verification_status,
            "campaign_verified": bool(campaign_data and "error" not in campaign_data),
            "notes": "; ".join(notes) if notes else "Amount verified successfully"
        }
        
        return json.dumps(verification_result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)



@tool
def auto_match_deductions(deduction_package: str, sales_data: str = None) -> str:
    """
    Comprehensive auto-matching system using three-way matching algorithm.
    Compares deduction details against trade promotion agreements and sales data.
    
    Args:
        deduction_package: Complete deduction package data (JSON string)
        sales_data: Sales/POS data for validation, typically from the Scan Back Data Report
        
    Returns:
        Complete matching results with auto-match decision
    """
    try:
        parsed_package = json.loads(deduction_package)
        
        # Initialize comprehensive matching result
        auto_match_result = {
            "matching_session_id": f"AUTO-{str(uuid.uuid4())[:8].upper()}",
            "timestamp": datetime.now().isoformat(),
            "deduction_id": parsed_package.get("deduction_id"),
            "three_way_match": {},
            "amount_verification": {},
            "confidence_scores": {},
            "final_decision": {
                "status": "pending",
                "auto_match": False,
                "requires_review": True,
                "reason": ""
            }
        }
        
        # Step 1: Three-way matching (core algorithm)
        three_way_result = three_way_matcher(json.dumps(parsed_package), sales_data)
        auto_match_result["three_way_match"] = json.loads(three_way_result)
        
        # Step 2: Amount verification
        amount_result = amount_verifier(json.dumps(parsed_package))
        auto_match_result["amount_verification"] = json.loads(amount_result)
        
        # Step 3: Make final auto-match decision
        final_decision = _make_auto_match_decision(auto_match_result)
        auto_match_result["final_decision"] = final_decision
        
        # Step 4: Store results if auto-matched
        if final_decision["auto_match"]:
            storage_result = matching_storage(json.dumps(auto_match_result))
            auto_match_result["storage_result"] = json.loads(storage_result)
        
        return json.dumps(auto_match_result, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Auto-matching failed: {str(e)}"}, indent=2)

def _make_auto_match_decision(match_results):
    """Make final auto-match decision based on all matching criteria"""
    try:
        # Extract key metrics safely
        three_way_match = match_results.get("three_way_match", {})
        overall_match = three_way_match.get("overall_match", {})
        three_way_confidence = overall_match.get("confidence", 0)
        three_way_status = overall_match.get("status", "failed")
        
        amount_verification = match_results.get("amount_verification", {})
        amount_status = amount_verification.get("verification_status", "rejected")
        campaign_verified = amount_verification.get("campaign_verified", False)
        
        # Auto-match criteria (simplified based on available data)
        criteria = {
            "three_way_match_high": three_way_confidence >= 85,
            "three_way_auto_eligible": three_way_status == "auto_matched",
            "amount_approved": amount_status in ["approved", "requires_review"],
            "campaign_found": campaign_verified
        }
        
        # Count passed criteria
        passed_criteria = sum(criteria.values())
        total_criteria = len(criteria)
        
        # Decision logic
        if passed_criteria == total_criteria:
            return {
                "status": "auto_matched",
                "auto_match": True,
                "requires_review": False,
                "reason": "All matching criteria met - deduction auto-matched and flagged as valid",
                "criteria_passed": f"{passed_criteria}/{total_criteria}",
                "confidence_level": "high"
            }
        elif passed_criteria >= 3 and criteria["three_way_match_high"] and criteria["campaign_found"]:
            return {
                "status": "conditional_match",
                "auto_match": True,
                "requires_review": True,
                "reason": "Core matching criteria met - auto-matched but requires supervisor review",
                "criteria_passed": f"{passed_criteria}/{total_criteria}",
                "confidence_level": "medium"
            }
        elif passed_criteria >= 2:
            return {
                "status": "manual_review",
                "auto_match": False,
                "requires_review": True,
                "reason": "Partial match found - requires manual review and validation",
                "criteria_passed": f"{passed_criteria}/{total_criteria}",
                "confidence_level": "low"
            }
        else:
            return {
                "status": "rejected",
                "auto_match": False,
                "requires_review": True,
                "reason": "Insufficient matching criteria - deduction requires investigation",
                "criteria_passed": f"{passed_criteria}/{total_criteria}",
                "confidence_level": "very_low"
            }
            
    except Exception as e:
        return {
            "status": "error",
            "auto_match": False,
            "requires_review": True,
            "reason": f"Decision processing error: {str(e)}",
            "confidence_level": "unknown"
        }

@tool
def three_way_matcher(deduction_data: str, sales_data: str = None) -> str:
    """
    Perform three-way matching between deduction details, trade promotion agreements, and sales data.
    
    Args:
        deduction_data: Deduction details from customer remittance (JSON string)
        sales_data: Optional sales data (POS/shipment data) for validation
        
    Returns:
        Three-way matching results with validation status
    """
    try:
        parsed_deduction = json.loads(deduction_data)
        
        # Initialize matching result
        match_result = {
            "match_id": str(uuid.uuid4())[:8].upper(),
            "timestamp": datetime.now().isoformat(),
            "deduction_match": {"status": "not_found", "confidence": 0},
            "agreement_match": {"status": "not_found", "confidence": 0},
            "sales_match": {"status": "not_found", "confidence": 0},
            "overall_match": {"status": "failed", "confidence": 0, "auto_match": False},
            "key_identifiers": {},
            "validation_details": {}
        }
        
        # Extract key identifiers for matching
        promotion_id = parsed_deduction.get('promotion_id') or parsed_deduction.get('deal_sheet_reference')
        product_sku = parsed_deduction.get('product_sku')
        retailer_name = parsed_deduction.get('retailer_name', '').lower()
        manufacturer_name = parsed_deduction.get('manufacturer_name', '').lower()
        deduction_amount = float(parsed_deduction.get('total_deduction_amount', 0))
        units_sold = int(parsed_deduction.get('units_sold', 0))
        promotion_dates = {
            'start': parsed_deduction.get('promotion_start_date'),
            'end': parsed_deduction.get('promotion_end_date')
        }
        
        match_result["key_identifiers"] = {
            "promotion_id": promotion_id,
            "product_sku": product_sku,
            "retailer_name": retailer_name,
            "manufacturer_name": manufacturer_name,
            "deduction_amount": deduction_amount,
            "units_sold": units_sold
        }
        
        # Step 1: Match against trade promotion agreements
        agreement_match = _match_trade_agreement(
            promotion_id, product_sku, retailer_name, manufacturer_name, promotion_dates
        )
        match_result["agreement_match"] = agreement_match
        
        if agreement_match["status"] == "found":
            campaign_data = agreement_match["campaign_data"]
            
            # Step 2: Validate deduction calculation
            deduction_validation = _validate_deduction_calculation(
                campaign_data, units_sold, deduction_amount
            )
            match_result["validation_details"]["deduction_calculation"] = deduction_validation
            
            # Step 2.5: Document validation check
            # For now, assume documents are valid if we have the required data
            # This can be enhanced to check actual document completeness
            match_result["validation_details"]["all_documents_valid"] = True
            
            # Step 3: Match against sales data (if provided)
            if sales_data:
                sales_match = _match_sales_data(json.loads(sales_data), campaign_data, units_sold)
                match_result["sales_match"] = sales_match
            else:
                # Use campaign expected volume as fallback
                expected_volume = campaign_data.get('expected_volume', 0)
                # Convert Decimal to int/float for calculations
                if isinstance(expected_volume, Decimal):
                    expected_volume = int(expected_volume)
                
                volume_variance = abs(units_sold - expected_volume)
                variance_pct = (volume_variance / max(expected_volume, 1)) * 100
                
                if variance_pct <= 20:  # Within 20% tolerance
                    match_result["sales_match"] = {"status": "estimated_match", "confidence": 80}
                else:
                    match_result["sales_match"] = {"status": "variance_high", "confidence": 40}
            
            # Calculate overall match confidence
            overall_confidence = _calculate_three_way_confidence(
                agreement_match, match_result["sales_match"], deduction_validation
            )
            
            match_result["overall_match"]["confidence"] = overall_confidence
            
            # Determine auto-match eligibility
            if (overall_confidence >= 85 and 
                deduction_validation["status"] == "valid" and
                agreement_match["confidence"] >= 90):
                match_result["overall_match"]["status"] = "auto_matched"
                match_result["overall_match"]["auto_match"] = True
            elif overall_confidence >= 70:
                match_result["overall_match"]["status"] = "manual_review"
            else:
                match_result["overall_match"]["status"] = "failed"
        else:
            # No agreement found - set document validation to false
            match_result["validation_details"]["all_documents_valid"] = False
        
        # Ensure all_documents_valid is always present
        if "all_documents_valid" not in match_result["validation_details"]:
            match_result["validation_details"]["all_documents_valid"] = False
        
        # Convert any remaining Decimal objects to float for JSON serialization
        def convert_decimals(obj):
            if isinstance(obj, Decimal):
                return float(obj)
            elif isinstance(obj, dict):
                return {k: convert_decimals(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_decimals(v) for v in obj]
            return obj
        
        match_result = convert_decimals(match_result)
        
        return json.dumps(match_result, indent=2)
        
    except Exception as e:
        return json.dumps({"error": f"Three-way matching failed: {str(e)}"}, indent=2)

def _match_trade_agreement(promotion_id, product_sku, retailer_name, manufacturer_name, promotion_dates):
    """Match against trade promotion agreements in campaigns table"""
    try:
        dynamodb = boto3.resource('dynamodb')
        campaigns_table = dynamodb.Table('trade-promotion-campaigns')
        
        # Primary match by promotion/deal sheet ID
        if promotion_id:
            response = campaigns_table.scan(
                FilterExpression='deal_sheet_id = :deal_sheet_id',
                ExpressionAttributeValues={':deal_sheet_id': promotion_id}
            )
            
            if response.get('Items'):
                campaign = response['Items'][0]
                return {
                    "status": "found",
                    "confidence": 95,
                    "match_type": "promotion_id",
                    "campaign_data": campaign
                }
        
        # Secondary match by SKU + retailer + manufacturer
        if product_sku and retailer_name and manufacturer_name:
            response = campaigns_table.scan()
            campaigns = response.get('Items', [])
            
            for campaign in campaigns:
                sku_match = campaign.get('product_sku', '').lower() == product_sku.lower()
                retailer_match = retailer_name in campaign.get('retailer_name', '').lower()
                mfg_match = manufacturer_name in campaign.get('manufacturer_name', '').lower()
                
                if sku_match and retailer_match and mfg_match:
                    # Check date overlap if dates provided
                    date_match = True
                    if promotion_dates.get('start') and promotion_dates.get('end'):
                        campaign_start = campaign.get('start_date')
                        campaign_end = campaign.get('end_date')
                        if campaign_start and campaign_end:
                            date_match = (promotion_dates['start'] <= campaign_end and 
                                        promotion_dates['end'] >= campaign_start)
                    
                    confidence = 85 if date_match else 70
                    return {
                        "status": "found",
                        "confidence": confidence,
                        "match_type": "sku_retailer_manufacturer",
                        "campaign_data": campaign
                    }
        
        return {"status": "not_found", "confidence": 0}
        
    except Exception as e:
        return {"status": "error", "confidence": 0, "error": str(e)}

def _validate_deduction_calculation(campaign_data, units_sold, actual_deduction):
    """Validate deduction amount against campaign promotion type"""
    try:
        promotion_type = campaign_data.get('promotion_type', '')
        unit_cost = campaign_data.get('unit_cost', 0)
        
        # Convert Decimal to float if needed
        if isinstance(unit_cost, Decimal):
            unit_cost = float(unit_cost)
        else:
            unit_cost = float(unit_cost)
        
        expected_deduction = 0
        calculation_method = ""
        
        if "Buy 3, Get 1 Free" in promotion_type:
            free_units = units_sold // 4
            expected_deduction = free_units * unit_cost
            calculation_method = f"{free_units} free units × ${unit_cost}"
            
        elif "20% Off" in promotion_type:
            expected_deduction = units_sold * unit_cost * 0.20
            calculation_method = f"{units_sold} units × ${unit_cost} × 20%"
            
        elif "Buy 2, Get 1 at 50% Off" in promotion_type:
            discounted_units = units_sold // 3
            expected_deduction = discounted_units * unit_cost * 0.50
            calculation_method = f"{discounted_units} discounted units × ${unit_cost} × 50%"
            
        elif "$1.00 Off When You Buy 3" in promotion_type:
            qualifying_sets = units_sold // 3
            expected_deduction = qualifying_sets * 1.00
            calculation_method = f"{qualifying_sets} qualifying sets × $1.00"
        
        variance = abs(actual_deduction - expected_deduction)
        variance_pct = (variance / expected_deduction * 100) if expected_deduction > 0 else 100
        
        status = "valid" if variance_pct <= 5 else "variance" if variance_pct <= 15 else "invalid"
        
        return {
            "status": status,
            "expected_deduction": round(expected_deduction, 2),
            "actual_deduction": actual_deduction,
            "variance_amount": round(variance, 2),
            "variance_percentage": round(variance_pct, 2),
            "calculation_method": calculation_method,
            "promotion_type": promotion_type
        }
        
    except Exception as e:
        return {"status": "error", "error": str(e)}

def _match_sales_data(sales_data, campaign_data, reported_units):
    """Match against sales/POS data"""
    try:
        # Extract sales data fields
        sales_sku = sales_data.get('product_sku', '').lower()
        sales_units = int(sales_data.get('units_sold', 0))
        sales_period = sales_data.get('sales_period', {})
        
        campaign_sku = campaign_data.get('product_sku', '').lower()
        
        # SKU match
        sku_match = sales_sku == campaign_sku
        
        # Units variance
        units_variance = abs(sales_units - reported_units)
        units_variance_pct = (units_variance / max(sales_units, 1)) * 100
        
        # Date validation (if available)
        date_match = True
        if sales_period.get('start') and sales_period.get('end'):
            campaign_start = campaign_data.get('start_date')
            campaign_end = campaign_data.get('end_date')
            if campaign_start and campaign_end:
                date_match = (sales_period['start'] <= campaign_end and 
                            sales_period['end'] >= campaign_start)
        
        # Calculate confidence
        confidence = 0
        if sku_match:
            confidence += 40
        if units_variance_pct <= 5:
            confidence += 40
        elif units_variance_pct <= 15:
            confidence += 25
        if date_match:
            confidence += 20
        
        status = "matched" if confidence >= 80 else "partial" if confidence >= 60 else "no_match"
        
        return {
            "status": status,
            "confidence": confidence,
            "sku_match": sku_match,
            "units_variance_pct": round(units_variance_pct, 2),
            "date_match": date_match,
            "sales_units": sales_units,
            "reported_units": reported_units
        }
        
    except Exception as e:
        return {"status": "error", "confidence": 0, "error": str(e)}

def _calculate_three_way_confidence(agreement_match, sales_match, deduction_validation):
    """Calculate overall three-way match confidence"""
    try:
        # Weight factors
        agreement_weight = 0.5
        sales_weight = 0.3
        deduction_weight = 0.2
        
        # Agreement confidence
        agreement_conf = agreement_match.get("confidence", 0)
        
        # Sales confidence
        sales_conf = sales_match.get("confidence", 0)
        
        # Deduction validation confidence
        deduction_conf = 0
        if deduction_validation.get("status") == "valid":
            deduction_conf = 100
        elif deduction_validation.get("status") == "variance":
            variance_pct = deduction_validation.get("variance_percentage", 100)
            deduction_conf = max(0, 100 - (variance_pct * 2))
        
        # Calculate weighted average
        overall_confidence = (
            agreement_conf * agreement_weight +
            sales_conf * sales_weight +
            deduction_conf * deduction_weight
        )
        
        return round(overall_confidence, 2)
        
    except Exception:
        return 0

@tool
def matching_storage(matching_results: str) -> str:
    """
    Store matching results in DynamoDB with timestamp.
    
    Args:
        matching_results: JSON string of matching results to store
        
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
        table_name = "trade-promotion-matching-results"
        table = dynamodb.Table(table_name)
        parsed_results = json.loads(matching_results)
        
        # Generate unique ID
        retailer_name = parsed_results.get('retailer_name', '')
        retailer_code = retailer_name[:3].upper() if retailer_name else 'UNK'
        date_code = datetime.now().strftime('%Y%m%d')
        unique_id = str(uuid.uuid4())[:8].upper()
        item_id = f"MATCH-{retailer_code}-{date_code}-{unique_id}"
        
        # Convert floats to Decimal for DynamoDB
        converted_results = convert_floats_to_decimal(parsed_results)
        
        # Prepare item for DynamoDB
        item = {
            'matching_id': item_id,
            'created_timestamp': datetime.now().isoformat(),
            'document_type': 'matching_results',
            'status': 'completed',
            **converted_results
        }
        
        table.put_item(Item=item)
        
        storage_result = {
            "table_name": table_name,
            "matching_id": item_id,
            "status": "stored",
            "timestamp": item['created_timestamp'],
            "document_type": "matching_results"
        }
        return json.dumps(storage_result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)
