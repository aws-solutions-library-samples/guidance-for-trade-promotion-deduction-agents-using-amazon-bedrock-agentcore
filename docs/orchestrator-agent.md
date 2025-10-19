# Orchestrator Agent

## Overview

The Orchestrator Agent is the central coordinator of the trade promotion deduction workflow. It manages the execution sequence of specialized agents (Data, Matching, Categorization), handles error recovery, and provides real-time progress updates to users.

## Purpose

Complex workflows require intelligent coordination. The Orchestrator Agent ensures that each processing stage executes in the correct order, passes data between agents, handles failures gracefully, and provides visibility into the entire process from start to finish.

## Key Capabilities

### 1. Workflow Coordination

Manages the three-stage processing pipeline:
```
Stage 1: Data Extraction (Data Agent)
   ↓
Stage 2: Validation & Matching (Matching Agent)
   ↓
Stage 3: Classification & Routing (Categorization Agent)
```

### 2. Agent Invocation

- Invokes sub-agents as Python modules (not separate runtimes)
- Passes context and data between agents
- Monitors agent execution status
- Captures agent outputs and errors

### 3. Error Handling

- Detects agent failures and timeouts
- Implements retry logic with exponential backoff
- Routes failures to manual review queue
- Maintains detailed error logs

### 4. Progress Tracking

- Emits real-time status updates
- Tracks processing time per stage
- Provides live metrics (documents processed, confidence scores)
- Logs all agent activities to CloudWatch

### 5. State Management

- Maintains workflow state in DynamoDB
- Enables resume after failures
- Supports idempotent operations
- Tracks deduction through entire lifecycle

## Technical Architecture

### Input
- **S3 URI**: Location of deduction document package
- **User Context**: Authentication and authorization details
- **Configuration**: Workflow parameters and thresholds

### Processing Flow
```
1. Validate input parameters
2. Initialize workflow state in DynamoDB
3. Invoke Data Agent with S3 URI
4. Wait for data extraction completion
5. Retrieve deduction ID from Data Agent
6. Invoke Matching Agent with deduction ID
7. Wait for validation completion
8. Retrieve matching results
9. Invoke Categorization Agent with results
10. Wait for final decision
11. Update workflow state to "complete"
12. Return final results to user
```

### Output
```json
{
  "workflow_id": "WF-2025-001234",
  "status": "completed",
  "deduction_id": "DED-2025-001234",
  "processing_time_seconds": 45,
  "stages": {
    "data_extraction": {
      "status": "completed",
      "duration_seconds": 18,
      "documents_processed": 3
    },
    "matching_validation": {
      "status": "completed",
      "duration_seconds": 22,
      "confidence_score": 91.5
    },
    "categorization": {
      "status": "completed",
      "duration_seconds": 5,
      "final_decision": "auto_matched"
    }
  },
  "final_result": {
    "status": "auto_matched",
    "criteria_passed": "4/4",
    "confidence_level": "high"
  }
}
```

## Agent Communication

### Data Agent Invocation
```python
# Orchestrator calls Data Agent
result = data_agent.invoke({
    "s3_uri": "s3://bucket/path/to/documents/",
    "user_context": user_info
})

# Extract deduction ID from response
deduction_id = extract_deduction_id(result)
```

### Matching Agent Invocation
```python
# Orchestrator calls Matching Agent
result = matching_agent.invoke({
    "deduction_id": deduction_id,
    "validation_rules": threshold_config
})

# Extract matching results
matching_results = result["matching_results"]
```

### Categorization Agent Invocation
```python
# Orchestrator calls Categorization Agent
result = categorization_agent.invoke({
    "deduction_id": deduction_id,
    "matching_results": matching_results,
    "business_rules": categorization_config
})

# Extract final decision
final_decision = result["final_decision"]
```

## Error Handling Strategies

### Agent Failure
```python
try:
    result = agent.invoke(params)
except AgentException as e:
    log_error(e)
    if retries < MAX_RETRIES:
        retry_with_backoff()
    else:
        route_to_manual_review()
        notify_operations_team()
```

### Timeout Handling
```python
with timeout(AGENT_TIMEOUT_SECONDS):
    result = agent.invoke(params)
except TimeoutError:
    log_timeout()
    cancel_agent_execution()
    route_to_manual_review()
```

### Partial Failure
```python
if data_agent.status == "partial_success":
    log_warning("Incomplete data extraction")
    flag_for_review = True
    continue_with_available_data()
```

## Performance Characteristics

- **Total Processing Time**: 45-55 seconds (end-to-end)
  - Data Extraction: 15-20 seconds
  - Matching Validation: 20-25 seconds
  - Categorization: 8-10 seconds
  - Overhead: 2-5 seconds
- **Throughput**: Hundreds of concurrent workflows
- **Success Rate**: 99%+ successful completions
- **Retry Rate**: <2% require retries
- **Cost**: ~$0.06 per workflow (all agents + orchestration)

## Logging and Observability

### CloudWatch Logs
Structured logging with agent prefixes:
```
[ORCHESTRATOR] Starting workflow for deduction package
[DATA_AGENT] Retrieving documents from S3
[DATA_AGENT] Extracted 3 documents successfully
[MATCHING_AGENT] Searching for promotion agreement
[MATCHING_AGENT] Agreement match confidence: 91.5%
[CATEGORIZATION_AGENT] Final decision: auto_matched
[ORCHESTRATOR] Workflow completed in 45 seconds
```

### Metrics Emitted
- `workflow.started` - Workflow initiation
- `workflow.stage.completed` - Each stage completion
- `workflow.completed` - Successful completion
- `workflow.failed` - Workflow failure
- `agent.invocation.duration` - Agent execution time
- `agent.invocation.error` - Agent errors

### Tracing
- AWS X-Ray integration for distributed tracing
- Trace ID propagated through all agents
- End-to-end latency visualization
- Bottleneck identification

## Configuration

### Workflow Parameters
```python
WORKFLOW_CONFIG = {
    "max_retries": 3,
    "retry_backoff_seconds": [5, 15, 45],
    "agent_timeout_seconds": 120,
    "enable_parallel_execution": False,  # Sequential for now
    "log_level": "INFO",
    "emit_progress_updates": True
}
```

### Agent Configuration
```python
AGENT_CONFIG = {
    "data_agent": {
        "model": "anthropic.claude-sonnet-4",
        "max_tokens": 4096,
        "temperature": 0.0
    },
    "matching_agent": {
        "model": "anthropic.claude-sonnet-4",
        "max_tokens": 4096,
        "temperature": 0.0
    },
    "categorization_agent": {
        "model": "anthropic.claude-sonnet-4",
        "max_tokens": 2048,
        "temperature": 0.0
    }
}
```

### IAM Permissions Required
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:UpdateItem",
        "dynamodb:Query"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/TradePromotionDeductions"
    },
    {
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.claude-*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:log-group:/aws/agentcore/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "xray:PutTraceSegments",
        "xray:PutTelemetryRecords"
      ],
      "Resource": "*"
    }
  ]
}
```

## Best Practices

### Workflow Design
- Keep workflows simple and linear
- Avoid complex branching logic
- Use clear stage boundaries
- Document workflow state transitions

### Error Recovery
- Implement idempotent operations
- Store intermediate results
- Enable workflow resume after failures
- Provide clear error messages

### Performance Optimization
- Minimize data passed between agents
- Use DynamoDB for state, not in-memory
- Implement caching where appropriate
- Monitor and optimize slow stages

### Monitoring
- Set up CloudWatch alarms for failures
- Track workflow duration trends
- Monitor agent success rates
- Alert on unusual patterns

## Deployment Architecture

### AgentCore Runtime
The Orchestrator runs as an AgentCore runtime that:
- Imports sub-agents as Python modules
- Executes in a single container
- Scales automatically based on load
- Provides built-in observability

### Container Structure
```
orchestrator-runtime/
├── orchestrator_agent.py      # Main orchestration logic
├── agents/
│   ├── data_agent/
│   │   └── data_agent.py      # Data extraction agent
│   ├── matching_agent/
│   │   └── matching_agent.py  # Validation agent
│   └── categorization_agent/
│       └── categorization_agent.py  # Classification agent
└── requirements.txt
```

### Scaling Behavior
- **Cold Start**: ~2-3 seconds for first invocation
- **Warm Invocations**: <100ms overhead
- **Concurrent Executions**: Auto-scales to demand
- **Max Concurrency**: Configurable (default: 100)

## Monitoring and Alerting

### Key Metrics
- **Workflow Success Rate**: Percentage of successful completions
- **Average Processing Time**: End-to-end duration
- **Stage Duration**: Time per agent
- **Error Rate**: Failed workflows per hour
- **Retry Rate**: Workflows requiring retries

### CloudWatch Alarms
```yaml
WorkflowFailureRate:
  Threshold: > 5%
  Period: 5 minutes
  Action: SNS notification to ops team

WorkflowDuration:
  Threshold: > 120 seconds (P95)
  Period: 10 minutes
  Action: SNS notification to ops team

AgentErrorRate:
  Threshold: > 10 errors/hour
  Period: 1 hour
  Action: SNS notification to ops team
```

### Dashboards
- Real-time workflow status
- Stage duration breakdown
- Error rate trends
- Throughput metrics
- Cost per workflow

## Troubleshooting

### Common Issues

#### Workflow Stuck in "Processing"
- **Cause**: Agent timeout or infinite loop
- **Solution**: Check CloudWatch logs for last agent activity
- **Prevention**: Implement agent timeouts

#### High Failure Rate
- **Cause**: Data quality issues or configuration errors
- **Solution**: Review recent failures, check input data
- **Prevention**: Validate inputs before processing

#### Slow Performance
- **Cause**: Large documents, complex matching, or cold starts
- **Solution**: Optimize agent prompts, increase concurrency
- **Prevention**: Monitor P95 latency, set performance budgets

## Integration Points

### Upstream
- **Frontend UI**: Receives S3 URI from user
- **API Gateway**: REST API for programmatic invocations
- **EventBridge**: Scheduled or event-driven triggers

### Downstream
- **Sub-Agents**: Data, Matching, Categorization
- **DynamoDB**: Workflow state and deduction data
- **CloudWatch**: Logs and metrics
- **X-Ray**: Distributed tracing

## Future Enhancements

1. **Parallel Agent Execution**: Run independent agents concurrently
2. **Dynamic Workflow Routing**: Conditional paths based on data
3. **Human-in-the-Loop**: Pause for manual approval at checkpoints
4. **Workflow Versioning**: Support multiple workflow versions
5. **Advanced Retry Logic**: Intelligent retry with circuit breakers
6. **Cost Optimization**: Route simple cases to faster/cheaper models

## Related Documentation

- [Data Agent](data-agent.md)
- [Matching Agent](matching-agent.md)
- [Categorization Agent](categorization-agent.md)
- [System Architecture](architecture.md)
- [Deployment Guide](deployment.md)
- [Monitoring Guide](monitoring.md)
