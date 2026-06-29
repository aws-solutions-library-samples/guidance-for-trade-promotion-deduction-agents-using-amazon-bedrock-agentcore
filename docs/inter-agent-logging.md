# Inter-Agent Logging Design Pattern for Amazon Bedrock AgentCore

## Overview

This document describes a design pattern for implementing clean, structured logging in multi-agent workflows using Amazon Bedrock AgentCore. The pattern ensures proper log attribution and prevents log message contamination between agents in complex orchestration scenarios.

## Problem Statement

In multi-agent workflows, log messages can become intermingled when:
- Multiple agents write to the same log stream
- Agent responses contain embedded log messages from sub-agents
- Frontend log parsing cannot distinguish between agent sources
- Single log lines contain multiple agent identifiers

**Example of problematic logging:**
```
[MATCHING_AGENT] ✅ SUCCESS: Deduction approved[ORCHESTRATOR] ✅ SUCCESS: Matching complete
```

## Solution: Single-Line Summary Pattern

### Design Principles

1. **Agent Isolation**: Each agent produces exactly one summary line upon completion
2. **Structured Format**: Consistent message format across all agents
3. **Clean Attribution**: No mixed agent tags in single log lines
4. **Actionable Information**: Summary contains key metrics and status

### Implementation Pattern

#### 1. Agent Summary Format
```
[AGENT_NAME] ✅ ACTION_COMPLETE: key_metric=value | status=result | additional_context
```

#### 2. Agent Implementation
Each agent should:
- Process its workflow internally with detailed logging
- Extract key metrics from the workflow results
- Output a single structured summary line
- Return the full response to the orchestrator

**Example Implementation:**
```python
def matching_agent(deduction_data: str) -> str:
    # Internal processing with detailed logging
    query = f"Perform three-way matching validation on: {deduction_data}"
    response = matcher(query)
    
    # Extract key metrics for single-line summary
    result_text = str(response.message)
    if "criteria_passed=4/4" in result_text and "AUTO_MATCHED" in result_text:
        print(f"[MATCHING_AGENT] ✅ MATCH_COMPLETE: criteria=4/4 | confidence=high | status=auto_matched")
    elif "criteria_passed" in result_text:
        criteria = extract_criteria(result_text)
        print(f"[MATCHING_AGENT] ⚠️ MATCH_COMPLETE: criteria={criteria} | status=manual_review")
    
    return result_text
```

#### 3. Orchestrator Implementation
The orchestrator should:
- Coordinate agent execution
- Parse agent responses for workflow decisions
- Provide its own summary without duplicating agent information

```python
def orchestrator_handler(payload: dict) -> str:
    # Process workflow through agents
    response = orchestrator(query)
    result_text = str(response.message)
    
    # Extract workflow summary
    if "DEDUCTION_ID:" in result_text:
        deduction_id = result_text.split("DEDUCTION_ID:")[1].split()[0]
        print(f"[ORCHESTRATOR] ✅ WORKFLOW_COMPLETE: {deduction_id} | status=processed | agents=3")
    
    return result_text
```

## Agent-Specific Summary Formats

### Data Agent
```
[DATA_AGENT] ✅ EXTRACTION_COMPLETE: {deduction_id} | documents=processed | status=stored
```

### Matching Agent
```
[MATCHING_AGENT] ✅ MATCH_COMPLETE: criteria=4/4 | confidence=high | status=auto_matched
[MATCHING_AGENT] ⚠️ MATCH_COMPLETE: criteria=2/4 | status=manual_review
```

### Categorization Agent
```
[CATEGORIZATION_AGENT] ✅ CATEGORY_COMPLETE: type=Promotional_Allowances | confidence=70%
```

### Orchestrator Agent
```
[ORCHESTRATOR] ✅ WORKFLOW_COMPLETE: {deduction_id} | status=processed | agents=3
```

## Frontend Log Parsing

### Parsing Logic
```javascript
// Clean log parsing - each line belongs to exactly one agent
const parseLogLine = (logLine) => {
  if (logLine.includes('[DATA_AGENT]')) {
    return { agent: 'data', message: logLine.replace('[DATA_AGENT]', '').trim() };
  } else if (logLine.includes('[MATCHING_AGENT]')) {
    return { agent: 'matching', message: logLine.replace('[MATCHING_AGENT]', '').trim() };
  } else if (logLine.includes('[CATEGORIZATION_AGENT]')) {
    return { agent: 'categorization', message: logLine.replace('[CATEGORIZATION_AGENT]', '').trim() };
  } else if (logLine.includes('[ORCHESTRATOR]')) {
    return { agent: 'orchestrator', message: logLine.replace('[ORCHESTRATOR]', '').trim() };
  }
  return null; // Skip untagged messages
};
```

## Benefits

### 1. Clean Log Attribution
- Each log line belongs to exactly one agent
- No mixed agent identifiers in single lines
- Clear separation of concerns

### 2. Improved Debugging
- Easy to trace agent-specific issues
- Clear workflow progression visibility
- Structured metric extraction

### 3. Better User Experience
- Clean UI log display
- Proper agent tab organization
- Actionable status information

### 4. Scalable Architecture
- Pattern scales to any number of agents
- Consistent across different workflow types
- Easy to extend with new agents

## Best Practices

### 1. Summary Timing
- Output summary only after agent completion
- Include all critical metrics in single line
- Use consistent status indicators (✅, ⚠️, ❌)

### 2. Message Structure
- Start with agent identifier in brackets
- Use consistent action verbs (COMPLETE, PROCESSED, MATCHED)
- Separate metrics with pipe (|) delimiter
- Use key=value format for structured data

### 3. Error Handling
```python
try:
    # Agent processing
    result = process_data()
    print(f"[AGENT_NAME] ✅ ACTION_COMPLETE: status=success")
except Exception as e:
    print(f"[AGENT_NAME] ❌ ACTION_FAILED: error={str(e)}")
    raise
```

### 4. Metric Selection
Include only the most critical metrics:
- **Status**: success/failure/warning state
- **Key Performance Indicators**: confidence scores, criteria passed
- **Business Context**: IDs, amounts, types

## Implementation Checklist

- [ ] Each agent outputs exactly one summary line
- [ ] Summary format follows structured pattern
- [ ] No mixed agent tags in single lines
- [ ] Frontend parsing handles clean attribution
- [ ] Error cases include appropriate summaries
- [ ] Metrics are actionable and relevant
- [ ] Status indicators are consistent

## Conclusion

The Single-Line Summary Pattern provides a clean, scalable approach to inter-agent logging in Amazon Bedrock AgentCore workflows. By implementing structured summaries and clean log attribution, teams can build more maintainable and debuggable multi-agent systems while providing better user experiences through clear workflow visibility.
