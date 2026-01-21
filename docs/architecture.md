# GCP Error Triage System - Architecture Deep Dive

## System Architecture

### High-Level Component View

**Note**: This system has been generalized from a Vertex AI pipeline-specific monitor to a universal GCP error triage system supporting Cloud Run, Cloud Functions, GKE, Vertex AI, and more.
![high_level_component_view.png](../images/high_level_component_view.png)
```mermaid
C4Context
    title System Context Diagram - GCP Error Triage System

    Person(user, "SRE / Developer", "Runs GCP applications")
    System_Ext(gcp_services, "GCP Services", "Cloud Run, Cloud Functions, GKE, Vertex AI, etc.")
    System_Ext(logging, "Cloud Logging", "Centralized logging")
    System_Ext(pubsub, "Pub/Sub", "Event Queue")
    System(triage, "Error Triage System", "Automated error diagnosis & remediation")
    System_Ext(slack, "Slack", "Team notifications")

    Rel(user, gcp_services, "Deploys applications")
    Rel(gcp_services, logging, "Sends logs")
    Rel(logging, pubsub, "Routes ERROR logs", "Log Router")
    Rel(pubsub, triage, "Triggers workflow")
    Rel(triage, gcp_services, "Auto-remediates", "API")
    Rel(triage, slack, "Sends alerts", "Webhook")
```

### Component Diagram
![component_diagram.png](../images/component_diagram.png)

```mermaid
C4Component
    title Component Diagram - GCP Error Triage System

    Container_Boundary(triage, "Error Triage System") {
        Component(analyzer, "Log Analyzer", "Python, Gemini", "Categorizes errors")
        Component(retriever, "Knowledge Retriever", "Python, pgvector", "Searches runbook")
        Component(executor, "Remediation Executor", "Python", "Applies fixes")
        Component(notifier, "Notification Generator", "Python", "Creates alerts")
        
        Component(workflow, "LangGraph Workflow", "Python, LangGraph", "Orchestrates agents")
        Component(state, "State Manager", "TypedDict", "Manages workflow state")
    }
    
    ContainerDb(vectordb, "Vector Store", "PostgreSQL, pgvector", "Runbook knowledge base")
    Container_Ext(llm, "Gemini 2.0 Flash", "Google AI", "Analysis & planning")
    
    Rel(workflow, analyzer, "invokes")
    Rel(analyzer, llm, "analyzes logs")
    Rel(workflow, retriever, "invokes")
    Rel(retriever, vectordb, "searches")
    Rel(retriever, llm, "generates plan")
    Rel(workflow, executor, "invokes")
    Rel(workflow, notifier, "invokes")
    Rel(workflow, state, "reads/writes")
```

---

## Data Flow

### Sequence Diagram - Auto-Fix Flow
![auto_fix_flow.png](../images/auto_fix_flow.png)

```mermaid
sequenceDiagram
    participant GCP as GCP Service
    participant CL as Cloud Logging
    participant PS as Pub/Sub
    participant WF as Workflow
    participant LA as Log Analyzer
    participant KR as Knowledge Retriever
    participant RE as Remediation Executor
    participant API as GCP API
    participant BQ as BigQuery

    GCP->>CL: Error log (ERROR/CRITICAL)
    CL->>PS: Route via Log Router
    PS->>WF: Trigger workflow
    
    WF->>LA: analyze_logs()
    LA->>LA: Pattern matching
    LA->>LA: LLM analysis
    LA-->>WF: error_category, root_cause
    
    WF->>KR: retrieve_knowledge()
    KR->>KR: Vector search
    KR->>KR: Generate plan
    KR-->>WF: similar_issues, remediation_plan
    
    WF->>RE: execute_fix()
    alt Auto-fixable & high confidence
        RE->>API: Update service config
        API-->>RE: Success
        RE-->>WF: auto_fix_applied=True
        WF->>BQ: Log success
    else Manual intervention needed
        RE-->>WF: auto_fix_applied=False
        WF->>BQ: Log for manual review
    end
```

### Sequence Diagram - Manual Escalation Flow
![manual_escalation_flow.png](../images/manual_escalation_flow.png)

```mermaid
sequenceDiagram
    participant WF as Workflow
    participant RE as Remediation Executor
    participant NG as Notification Generator
    participant SL as Slack
    participant BQ as BigQuery
    
    WF->>RE: execute_fix()
    RE->>RE: Check if auto-fixable
    RE-->>WF: is_auto_fixable=False
    
    WF->>NG: generate_notification()
    NG->>NG: Determine severity
    NG->>NG: Create Slack payload
    NG->>SL: POST webhook
    SL-->>NG: 200 OK
    NG-->>WF: notification sent
    
    WF->>BQ: Log event
    Note over WF,BQ: notification_sent=True
```

---

## State Machine

### Workflow State Transitions
![workflow_state_machine_1.png](../images/workflow_state_machine_1.png)

![workflow_state_machine_2.png](../images/workflow_state_machine_2.png)

![workflow_state_machine_3.png](../images/workflow_state_machine_3.png)

![workflow_state_machine_4.png](../images/workflow_state_machine_4.png)

```mermaid
stateDiagram-v2
    [*] --> Initializing: create_initial_state()
    
    Initializing --> AnalyzingLogs
    state AnalyzingLogs {
        [*] --> PatternMatching
        PatternMatching --> LLMAnalysis
        LLMAnalysis --> [*]
    }
    
    AnalyzingLogs --> RetrievingKnowledge
    state RetrievingKnowledge {
        [*] --> VectorSearch
        VectorSearch --> PlanGeneration
        PlanGeneration --> [*]
    }
    
    RetrievingKnowledge --> CheckingFixability
    state CheckingFixability {
        [*] --> ConfidenceCheck
        ConfidenceCheck --> CategoryCheck
        CategoryCheck --> [*]
    }
    
    CheckingFixability --> Remediating: auto_fixable=True
    CheckingFixability --> Notifying: auto_fixable=False
    
    state Remediating {
        [*] --> ApplyFix
        ApplyFix --> VerifyFix
        VerifyFix --> [*]
    }
    
    state Notifying {
        [*] --> DetermineSeverity
        DetermineSeverity --> CreateMessage
        CreateMessage --> SendAlert
        SendAlert --> [*]
    }
    
    Remediating --> Finalizing
    Notifying --> Finalizing
    
    state Finalizing {
        [*] --> CalculateMetrics
        CalculateMetrics --> LogToBigQuery
        LogToBigQuery --> [*]
    }
    
    Finalizing --> [*]
```

---

## Data Models

### State Schema
```python
class ErrorTriageState(TypedDict):
    """Complete workflow state for any GCP service"""

    # Input
    resource_id: str
    service_name: str
    resource_type: str
    error_timestamp: str
    project_id: str
    severity: str
    log_filter: Optional[str]
    
    # Log Analysis
    error_logs: List[str]
    error_type: str
    error_category: str
    root_cause: Dict[str, Any]  # {category, details, confidence, evidence}
    
    # Knowledge Retrieval
    similar_issues: List[Dict]  # [{issue, solution, similarity_score}]
    remediation_plan: Dict  # {solution_summary, steps, prevention, time, manual}
    
    # Remediation
    is_auto_fixable: bool
    auto_fix_applied: bool
    fix_result: Optional[Dict]  # {status, message, action_taken, new_config}
    
    # Notification
    notification: Optional[Dict]  # Slack payload
    
    # Metadata
    workflow_start_time: str
    workflow_end_time: str
    total_processing_time_seconds: float
```

### Error Categories
```python
ERROR_CATEGORIES = {
    "resource_exhaustion": {
        "auto_fixable": True,
        "fix_action": "increase_resources",
        "severity": "medium"
    },
    "dependency_error": {
        "auto_fixable": True,
        "fix_action": "update_dependencies",
        "severity": "medium"
    },
    "timeout": {
        "auto_fixable": True,
        "fix_action": "extend_timeout",
        "severity": "high"
    },
    "permission_error": {
        "auto_fixable": False,
        "fix_action": "manual_review",
        "severity": "critical"
    },
    "data_error": {
        "auto_fixable": False,
        "fix_action": "manual_review",
        "severity": "high"
    }
}
```

---

## Infrastructure Architecture

Infrastructure is managed with Terraform using a modular structure. See the [Terraform README](../deploy/terraform/README.md) for complete deployment details.

### GCP Deployment Diagram
![gcp_deployment.png](../images/gcp_deployment.png)

```mermaid
graph TB
    subgraph "Event Ingestion"
        A[GCP Services] -->|Error Logs| CL[Cloud Logging]
        CL -->|Log Router| B[Pub/Sub Topic]
    end
    
    subgraph "Compute"
        B --> C[Cloud Function Gen2]
        C -->|Process| D[LangGraph Workflow]
    end
    
    subgraph "AI/ML Services"
        D -->|Analyze| E[Vertex AI - Gemini]
        D -->|Embed| F[Vertex AI - Embeddings]
    end
    
    subgraph "Data Layer"
        D <-->|Search| G[(Cloud SQL PostgreSQL<br/>+ pgvector)]
        D -->|Log| H[(BigQuery<br/>Analytics)]
        D -->|Read| I[Cloud Storage<br/>Runbooks]
    end
    
    subgraph "Integrations"
        D -->|Update| A
        D -->|Notify| J[Slack]
        D -->|Read/Write| CL
    end
    
    subgraph "Monitoring"
        C -->|Metrics| K[Cloud Monitoring]
        C -->|Logs| L[Cloud Logging]
    end
    
    style C fill:#4285f4
    style D fill:#34a853
    style G fill:#fbbc04
    style H fill:#ea4335
```

### Network Architecture
![network_architecture.png](../images/network_architecture.png)

```mermaid
graph TB
    subgraph "GCP Services (Multi-Region)"
        CR[Cloud Run]
        CF[Cloud Functions]
        GKE[GKE]
        VA[Vertex AI]
        CE[Compute Engine]
    end

    subgraph "Cloud Logging (Regional)"
        CL[Cloud Logging API]
        LR[Log Router]
    end

    subgraph "VPC - us-central1"
        subgraph "Pub/Sub"
            PS[(error-triage-events)]
        end

        subgraph "Cloud Function (Serverless)"
            WF[Error Triage Workflow]
        end

        subgraph "Private IP Range"
            DB[(PostgreSQL + pgvector)]
        end

        WF -->|Private IP| DB
    end

    subgraph "External Services"
        BQ[(BigQuery)]
        GM[Gemini API]
        SL[Slack Webhook]
    end

    CR -->|ERROR Logs| CL
    CF -->|ERROR Logs| CL
    GKE -->|ERROR Logs| CL
    VA -->|ERROR Logs| CL
    CE -->|ERROR Logs| CL

    CL --> LR
    LR -->|Filter & Route| PS
    PS -->|Trigger| WF

    WF -->|Query| CL
    WF -->|Analyze| GM
    WF -->|Log Results| BQ
    WF -->|Alert| SL

    subgraph "Security Controls"
        IAM[IAM Roles & Policies]
        SM[Secret Manager]
        DLP[Cloud DLP]
        VPC[VPC-SC]
    end

    WF -.->|Authenticate| IAM
    WF -.->|API Keys| SM
    WF -.->|PII Redaction| DLP
    DB -.->|Network Isolation| VPC

    style WF fill:#4285f4
    style CL fill:#34a853
    style PS fill:#fbbc04
    style BQ fill:#ea4335
```

---

## Scalability & Performance

### Auto-Scaling Configuration
```yaml
Cloud Function:
  min_instances: 1 (prod), 0 (dev)
  max_instances: 10
  memory: 2Gi
  timeout: 540s
  concurrency: 80

Cloud SQL:
  tier: db-n1-standard-2 (prod), db-f1-micro (dev)
  max_connections: 100
  read_replicas: 1 (prod only)
  
BigQuery:
  partitioning: DAY (failure_timestamp)
  clustering: [error_category, auto_fix_applied]
  retention: 90 days
```

### Performance Targets

| Component | Latency | Throughput |
|-----------|---------|------------|
| Log Analysis | <10s | 100 events/min |
| Vector Search | <2s | 1000 queries/min |
| Auto-Fix Execution | <30s | 50 fixes/min |
| End-to-End | <60s | 60 workflows/min |

---

## Security Architecture

### Authentication & Authorization
![authentication.png](../images/authentication.png)

```mermaid
graph TB
    subgraph "Identity"
        SA[Error Triage Service Account]
        WI[Workload Identity]
    end

    subgraph "IAM Roles Required"
        R1[logging.viewer]
        R2[bigquery.dataEditor]
        R3[aiplatform.user]
        R4[pubsub.subscriber]
        R5[cloudsql.client]
        R6[secretmanager.secretAccessor]
    end

    subgraph "GCP Resources Accessed"
        CL[Cloud Logging]
        BQ[BigQuery]
        GM[Gemini/Vertex AI]
        PS[Pub/Sub]
        DB[PostgreSQL]
        SM[Secret Manager]
    end

    subgraph "Target Services for Remediation"
        CR[Cloud Run]
        CF[Cloud Functions]
        GKE[GKE]
        VA[Vertex AI Pipelines]
        CE[Compute Engine]
    end

    SA --> R1
    SA --> R2
    SA --> R3
    SA --> R4
    SA --> R5
    SA --> R6

    R1 --> CL
    R2 --> BQ
    R3 --> GM
    R4 --> PS
    R5 --> DB
    R6 --> SM

    SA -.->|Auto-Remediate| CR
    SA -.->|Auto-Remediate| CF
    SA -.->|Auto-Remediate| GKE
    SA -.->|Auto-Remediate| VA
    SA -.->|Auto-Remediate| CE

    subgraph "Security Controls"
        VPC[VPC Service Controls]
        RBP[Resource-based Policies]
        OPA[Organization Policies]
    end

    VPC -.->|Restrict| DB
    VPC -.->|Restrict| BQ
    RBP -.->|Enforce| BQ
    OPA -.->|Govern| SA

    style SA fill:#4285f4
    style CL fill:#34a853
    style BQ fill:#ea4335
```

### Data Protection
![data_protection.png](../images/data_protection.png)

```mermaid
graph TB
    subgraph "Data Sources (Encrypted at Rest)"
        CL[Cloud Logging<br/>30-day retention]
        PS[Pub/Sub Messages<br/>7-day retention]
    end

    subgraph "Data Storage (CMEK Encrypted)"
        DB[(PostgreSQL/pgvector<br/>Runbook embeddings)]
        BQ[(BigQuery<br/>Error analytics<br/>90-day partitioned)]
        GCS[Cloud Storage<br/>Versioned runbooks]
    end

    subgraph "Data in Transit (TLS 1.3)"
        WF[Cloud Function<br/>Error Triage Workflow]
    end

    CL -->|Encrypted| PS
    PS -->|Encrypted| WF
    WF -->|Encrypted| DB
    WF -->|Encrypted| BQ
    WF -->|Encrypted| GCS
    WF -->|Encrypted| GM[Gemini API]
    WF -->|Encrypted| SL[Slack Webhook]

    subgraph "Secrets Management"
        SM[Secret Manager]
        K1[API Keys]
        K2[Webhook URLs]
        K3[DB Credentials]
    end

    SM -->|Auto-rotation| K1
    SM -->|Auto-rotation| K2
    SM -->|Auto-rotation| K3
    WF -.->|Fetch| SM

    subgraph "Sensitive Data Handling"
        DLP[Cloud DLP]
        LOGS[Error Logs]
        REDACT[Redacted Logs]
    end

    LOGS -->|Scan| DLP
    DLP -->|Sanitize PII| REDACT
    REDACT -->|Store| BQ

    subgraph "Compliance"
        CMEK[Customer-Managed<br/>Encryption Keys]
        AUDIT[Cloud Audit Logs]
        RETENTION[Data Retention<br/>Policies]
    end

    CMEK -.->|Encrypt| DB
    CMEK -.->|Encrypt| BQ
    AUDIT -.->|Track| WF
    RETENTION -.->|Enforce| BQ
    RETENTION -.->|Enforce| CL

    style WF fill:#4285f4
    style SM fill:#34a853
    style DLP fill:#fbbc04
    style BQ fill:#ea4335
```

---

## Disaster Recovery

### Backup Strategy
```yaml
Cloud SQL:
  automated_backups: daily at 3:00 AM UTC
  point_in_time_recovery: 7 days
  backup_retention: 30 days
  
BigQuery:
  time_travel: 7 days
  table_snapshots: daily
  cross_region_replication: enabled (prod)
  
Runbook Data:
  versioned: true (GCS versioning)
  replicated: multi-region bucket (prod)
```

### Recovery Objectives

| Scenario | RTO | RPO |
|----------|-----|-----|
| Cloud Function failure | 5 min | 0 |
| Cloud SQL failure | 15 min | 15 min |
| Regional outage | 1 hour | 1 hour |
| Total disaster | 4 hours | 24 hours |

---

## Cost Optimization

### Cost Breakdown (Monthly - Dev Environment)
```yaml
Cloud Function:
  invocations: 100K @ $0.40/million = $0.04
  compute: 100K * 45s * 2GB = $4.50
  
Cloud SQL:
  instance: db-f1-micro = $7.50
  storage: 20GB = $1.70
  
Vertex AI:
  Gemini: 100K requests * 1000 tokens = $15.00
  Embeddings: 100K requests = $2.00
  
BigQuery:
  storage: 10GB = $0.20
  queries: 1TB scanned = $5.00
  
Total: ~$36/month (dev)
       ~$180/month (prod with traffic)
```

---

<div align="center">

[⬆ Back to Main README](../README.md)

</div>