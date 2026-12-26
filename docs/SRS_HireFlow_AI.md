
# SOFTWARE REQUIREMENTS SPECIFICATION (SRS)

# HIREFLOW AI
## AI-Powered Agentic Recruitment & Hiring Automation

**Document Version:** 1.0  
**Document Status:** Academic Project Draft  
**Project Type:** B.Tech Project-1  
**Department:** Computer Science & Engineering  
**Institution:** Medicaps University, Indore  

**Prepared By:** [Student Name]  
**University Roll Number:** [Roll Number]  
**Project Guide:** [Guide Name]  
**Date:** [Submission Date]

---

# Document Control

| Field | Details |
|---|---|
| Project Name | HireFlow AI |
| Document Title | Software Requirements Specification |
| Version | 1.0 |
| Document Status | Draft for Academic Review |
| Application Type | AI-assisted Recruitment Management System |
| Primary Interface | Streamlit Web Application |
| Backend Language | Python |
| Database | SQLite |
| AI Provider | Azure OpenAI |
| Authentication | Google OpenID Connect |
| Orchestration | LangGraph |

---

# 1. INTRODUCTION

## 1.1 Purpose

This Software Requirements Specification defines the functional and non-functional requirements of HireFlow AI, an AI-powered agentic recruitment and hiring automation system.

The document describes the system's objectives, intended users, functional capabilities, technology environment, external interfaces, data requirements, security constraints and acceptance criteria.

It provides a common reference for development, testing, maintenance and academic evaluation.

The SRS describes the current implemented application and distinguishes verified functionality from limitations and proposed future enhancements.

## 1.2 Project Overview

HireFlow AI is an AI-assisted recruitment platform designed to support recruiters throughout important stages of the recruitment process.

The system combines job management, resume intake, structured resume parsing, evidence-based candidate-job matching, interview preparation and interview scheduling within a single recruiter-facing application.

Specialized AI agents perform bounded recruitment-related tasks. LangGraph coordinates the screening workflow, Pydantic validates structured outputs, SQLite stores application information, and Azure OpenAI provides language-model and embedding capabilities.

The application retains human oversight. AI-generated assessments are intended to assist recruiters rather than replace their professional decisions.

## 1.3 Problem Statement

Recruitment involves several connected activities, including creating job descriptions, reviewing resumes, extracting candidate information, evaluating qualifications, preparing interviews and coordinating interview schedules.

When these activities are performed manually or through disconnected systems, recruiters may spend significant time on repetitive work, inconsistent information extraction and coordination.

Traditional keyword-based screening can also overlook contextual evidence and relationships between job requirements and candidate experience.

HireFlow AI addresses these problems by providing an integrated application that supports structured candidate information extraction, evidence-grounded assessment and recruiter-controlled recruitment workflows.

## 1.4 Objectives

The primary objectives are:

1. Provide a centralized recruiter-facing recruitment workspace.
2. Support job description creation and job management.
3. Allow secure PDF and DOCX resume uploads.
4. Extract structured candidate information from resumes.
5. Validate extracted information against original resume evidence.
6. Compare candidate qualifications with job-specific criteria.
7. Explain AI assessments using source references.
8. Support human review and approval.
9. Generate job-related interview questions.
10. Support interview scheduling and Google Calendar integration.
11. Maintain persistent application and workflow records.
12. Evaluate the reliability of resume parsing and candidate matching.

## 1.5 Scope

### Included in the current application

- Google-based recruiter authentication.
- Recruiter workspace.
- Job creation and management.
- Resume upload and validation.
- PDF and DOCX text extraction.
- Structured resume parsing.
- Evidence-grounded candidate matching.
- Source citation validation.
- Human review.
- Interview preparation.
- Interview scheduling.
- Google Calendar integration.
- Workflow status persistence.
- Automated testing and evaluation scripts.

### Outside the current implemented scope

- A separate candidate-facing portal.
- Full enterprise multi-tenant architecture.
- Production-grade record-level authorization.
- Autonomous candidate rejection or hiring.
- Automated outbound recruitment communication without approval.
- Fully operational OCR for scanned resumes.
- Enterprise-scale distributed processing.
- Production deployment certification.

---

# 2. SYSTEM DESCRIPTION

## 2.1 Product Perspective

HireFlow AI is implemented as a modular Python application using Streamlit as its primary user interface.

The system is divided into the following logical components:

| Component | Responsibility |
|---|---|
| Streamlit UI | Recruiter-facing application |
| Agents | Specialized recruitment tasks |
| Workflows | Coordinate multi-step processing |
| Schemas | Validate structured data |
| Services | AI integration, retrieval and document processing |
| Repositories | Database reads and writes |
| SQLite | Local application persistence |
| External integrations | Azure OpenAI and Google services |

The application does not use a separate React frontend or FastAPI backend in its current implementation.

## 2.2 Intended Users

### Recruiter

The primary user of the application.

The recruiter can create jobs, upload resumes, inspect candidate profiles, review AI assessments, prepare interviews and manage scheduling.

### Project Administrator

Responsible for local application configuration, Google authentication allow-list management, Azure model settings and application maintenance.

The current implementation does not provide a complete enterprise administrator role-management system.

### Project Evaluator

Can access the demonstration environment using an authorized Google account and inspect the implemented recruitment workflow.

### Candidate

A candidate-facing portal is outside the current implementation scope.

## 2.3 Operating Environment

The current development environment is:

| Item | Technology |
|---|---|
| Operating System | Windows 10/11 |
| Programming Language | Python |
| IDE | Visual Studio Code |
| Web Framework | Streamlit |
| AI Orchestration | LangGraph |
| AI Provider | Azure OpenAI |
| Data Validation | Pydantic |
| Database | SQLite |
| Authentication | Streamlit OIDC / Google |
| Document Processing | pypdf and python-docx |
| Version Control | Git |
| Testing Framework | Python unittest |

The application is currently verified for local development and controlled demonstration.

Production hosting requirements must be evaluated separately.

---

# 3. FUNCTIONAL REQUIREMENTS

Functional requirements describe the operations that the system must perform.

Priority definitions:

- High: Essential to the core recruitment workflow.
- Medium: Important supporting functionality.
- Low: Optional or future functionality.

Status definitions:

- Implemented: Functionality exists in the current application.
- Verified: Functionality has supporting test or user verification.
- Partial: Some functionality exists, but additional controls remain necessary.
- Future: Not part of the current implemented scope.

## 3.1 Authentication and Access Control

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-01 | The system shall allow recruiters to sign in using Google OpenID Connect. | High | Verified |
| FR-02 | The system shall verify the authenticated email identity. | High | Implemented |
| FR-03 | The system shall compare the authenticated email against an authorized recruiter allow-list. | High | Implemented |
| FR-04 | The system shall deny access to unauthorized accounts. | High | Implemented |
| FR-05 | The system shall provide a logout operation. | Medium | Implemented |

Authentication does not by itself provide tenant isolation or record-level authorization.

## 3.2 Job Management

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-06 | The system shall allow recruiters to create job openings. | High | Implemented |
| FR-07 | The system shall store job titles, descriptions and evaluation criteria. | High | Implemented |
| FR-08 | The system shall support required and preferred skills. | High | Implemented |
| FR-09 | The system shall support job editing and revision tracking. | High | Implemented |
| FR-10 | The system shall allow recruiters to manage and archive jobs. | Medium | Implemented |

Job descriptions can be assisted by the Job Description Agent and reviewed by the recruiter before saving.

## 3.3 Resume Upload and Extraction

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-11 | The system shall accept supported PDF resumes. | High | Implemented |
| FR-12 | The system shall accept supported DOCX resumes. | High | Implemented |
| FR-13 | The system shall validate the uploaded file type and size. | High | Implemented |
| FR-14 | The system shall extract text from supported documents. | High | Implemented |
| FR-15 | The system shall preserve source information for extracted text. | High | Implemented |
| FR-16 | The system shall reject invalid and unsupported documents. | High | Verified |
| FR-17 | The system shall handle duplicate applications according to the configured deduplication rules. | Medium | Implemented |

Scanned PDF OCR is not part of the current supported parsing workflow.

## 3.4 Resume Parsing Agent

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-18 | The system shall extract candidate-related facts from resume text. | High | Implemented |
| FR-19 | The system shall classify facts into supported categories. | High | Implemented |
| FR-20 | The system shall associate extracted facts with source references. | High | Implemented |
| FR-21 | The system shall validate structured output using Pydantic. | High | Implemented |
| FR-22 | The system shall reject invalid or unsupported evidence references. | High | Verified |
| FR-23 | The system shall preserve uncertainty and missing information. | High | Implemented |

Supported fact categories include:

- Skills.
- Experience.
- Education.
- Projects.
- Certifications.

The parser must not fabricate candidate qualifications.

## 3.5 Candidate-Job Matching Agent

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-24 | The system shall compare candidate evidence with job criteria. | High | Implemented |
| FR-25 | The system shall build numbered job-specific evaluation criteria. | High | Implemented |
| FR-26 | The system shall retrieve relevant resume evidence. | High | Implemented |
| FR-27 | The system shall classify each criterion into an assessment status. | High | Implemented |
| FR-28 | The system shall validate evidence citations. | High | Implemented |
| FR-29 | The system shall disclose missing or uncertain information. | High | Implemented |
| FR-30 | The system shall avoid using protected characteristics for candidate assessment. | High | Implemented |

Matching statuses:

- Supported.
- Partial.
- Unverified.
- Contradicted.

A missing resume entry must not automatically be treated as proof that the candidate lacks a qualification.

The Matching Agent does not make final hiring or rejection decisions.

## 3.6 Human Review

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-31 | The system shall allow recruiters to inspect AI evaluation results. | High | Implemented |
| FR-32 | The system shall allow recruiters to record review decisions. | High | Implemented |
| FR-33 | The system shall allow recruiters to record review notes. | Medium | Implemented |
| FR-34 | The system shall preserve evaluation versions and review context. | High | Implemented |
| FR-35 | The system shall require appropriate human review before consequential workflow transitions. | High | Implemented |

AI assessments are advisory. The recruiter remains responsible for hiring decisions.

## 3.7 Interview Preparation

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-36 | The system shall prepare role-specific interview questions. | High | Implemented |
| FR-37 | The system shall map questions to job-related competencies. | High | Implemented |
| FR-38 | The system shall support recruiter review and approval of interview plans. | High | Implemented |
| FR-39 | The system shall reject stale or invalid evaluation context when required. | High | Verified |

Interview questions must be relevant to the job and must not infer personality or protected characteristics.

## 3.8 Interview Scheduling

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-40 | The system shall validate interview scheduling details. | High | Implemented |
| FR-41 | The system shall support timezone-aware scheduling. | High | Implemented |
| FR-42 | The system shall check calendar availability through the configured integration. | High | Implemented |
| FR-43 | The system shall identify conflicting time slots. | High | Implemented |
| FR-44 | The system shall require explicit approval before calendar booking. | High | Implemented |
| FR-45 | The system shall preserve scheduling proposal states. | High | Implemented |

The scheduling logic combines deterministic validation with approved Google Calendar operations.

## 3.9 Dashboard and Workflow Management

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-46 | The system shall display recruitment overview information. | High | Implemented |
| FR-47 | The system shall show job and application information. | High | Implemented |
| FR-48 | The system shall display workflow and processing status. | High | Implemented |
| FR-49 | The system shall persist relevant workflow execution records. | High | Implemented |
| FR-50 | The system shall expose system and model configuration information. | Medium | Implemented |

Dashboard information should be derived from actual application data.

---

# 4. NON-FUNCTIONAL REQUIREMENTS

## 4.1 Security

| ID | Requirement |
|---|---|
| NFR-01 | Secrets must be stored outside tracked source code. |
| NFR-02 | Uploaded files must be validated before processing. |
| NFR-03 | Resume contents must be treated as untrusted input. |
| NFR-04 | External model errors must not expose API keys or authorization headers. |
| NFR-05 | Access to recruiter functions must require an authenticated and authorized identity. |
| NFR-06 | Original candidate documents must not be exposed through public file paths. |
| NFR-07 | The application must preserve human approval for consequential recruitment actions. |

## 4.2 Reliability

| ID | Requirement |
|---|---|
| NFR-08 | Invalid input must fail with an explicit and safe error. |
| NFR-09 | Failed AI processing must not create an invalid successful evaluation. |
| NFR-10 | Duplicate processing must be controlled where supported by the workflow. |
| NFR-11 | Previous evaluation information must remain traceable. |
| NFR-12 | External model failures must be handled safely. |

## 4.3 Performance and Resource Usage

| ID | Requirement |
|---|---|
| NFR-13 | Document processing must enforce configured file limits. |
| NFR-14 | Model requests must use configured deployments and bounded inputs. |
| NFR-15 | Model usage and associated service cost should be monitored. |
| NFR-16 | Processing should provide meaningful status and failure information. |

No production response-time or concurrent-user service-level guarantee has been established.

## 4.4 Usability

| ID | Requirement |
|---|---|
| NFR-17 | The application shall provide a recruiter-oriented interface. |
| NFR-18 | Workflow states and processing failures shall be understandable. |
| NFR-19 | AI assessments shall provide supporting evidence. |
| NFR-20 | Recruiters shall be able to review important AI outputs before consequential actions. |

## 4.5 Maintainability

| ID | Requirement |
|---|---|
| NFR-21 | Application components shall remain modular. |
| NFR-22 | Schemas shall validate structured model outputs. |
| NFR-23 | Automated tests shall cover important application behaviour. |
| NFR-24 | Configuration shall be separated from application source code. |
| NFR-25 | Evaluation scripts shall produce reproducible machine-readable results. |

## 4.6 Privacy and Fairness

| ID | Requirement |
|---|---|
| NFR-26 | Candidate data shall be collected and processed only as required for recruitment functions. |
| NFR-27 | Protected characteristics shall not be used for candidate matching. |
| NFR-28 | Missing resume information shall not automatically imply lack of qualification. |
| NFR-29 | Candidate evaluations shall remain subject to human review. |
| NFR-30 | Resume data and backups shall be protected against unauthorized access. |

---

# 5. SYSTEM ARCHITECTURE AND MODULE REQUIREMENTS

## 5.1 Architecture Overview

The application uses a modular Streamlit architecture.

Logical architecture:

Recruiter
   |
   v
Streamlit User Interface
   |
   v
Authentication and Access Gate
   |
   v
Application Workflows
   |
   +---- Job Management
   |
   +---- Resume Processing
   |
   +---- Candidate Matching
   |
   +---- Interview Preparation
   |
   +---- Interview Scheduling
   |
   v
Agents, Schemas and Services
   |
   +---- Azure OpenAI
   |
   +---- Evidence Retrieval
   |
   +---- Google Calendar
   |
   v
SQLite Repositories

The architecture uses controlled application functions and repository operations rather than giving agents unrestricted database or external tool access.

## 5.2 Agent Specifications

### Agent 1: Job Description Agent

Purpose:
Assist recruiters in preparing structured job descriptions.

Input:
- Job title.
- Responsibilities.
- Required skills.
- Preferred skills.
- Experience requirements.

Output:
- Structured job draft.
- Relevant job criteria.
- Validation information.

Control:
Recruiter approval is required before the job draft is saved or published.

### Agent 2: Resume Parsing Agent

Purpose:
Extract structured facts from resume evidence.

Input:
- Extracted source blocks.
- Resume content.
- Defined Pydantic schema.

Output:
- Candidate facts.
- Categories.
- Evidence references.
- Uncertainty information.

Control:
Pydantic and source-reference validation.

### Agent 3: Matching Agent

Purpose:
Compare resume evidence with numbered job criteria.

Input:
- Job requirements.
- Structured candidate profile.
- Retrieved source evidence.
- Original source blocks.

Output:
- Criterion-level assessment.
- Evidence quotations.
- Unverified or contradicted findings.
- Limitations.

Control:
Source validation and human review.

### Agent 4: Interview Planning Agent

Purpose:
Prepare role-specific interview questions.

Input:
- Job criteria.
- Approved application context.
- Relevant candidate evidence.

Output:
- Interview plan.
- Competency-linked questions.
- Suggested follow-up questions.

Control:
Human shortlist and separate interview-plan approval.

### Agent 5: Scheduling Agent

Purpose:
Support interview slot discovery and scheduling.

Input:
- Candidate and organiser details.
- Availability data.
- Timezone and scheduling preferences.

Output:
- Slot proposals.
- Conflict information.
- Scheduling state.

Control:
Deterministic validation and explicit approval before calendar booking.

## 5.3 Workflow Orchestration

The core screening workflow is:

1. Select a job.
2. Upload a candidate resume.
3. Validate the document.
4. Extract original text and source blocks.
5. Run the Resume Parsing Agent.
6. Validate the structured profile.
7. Retrieve relevant source evidence.
8. Run the Matching Agent.
9. Validate criterion-level assessments.
10. Persist the evaluation.
11. Display results to the recruiter.
12. Record an authorized human review.

Failed operations must be recorded appropriately and must not silently create successful evaluation records.

---

# 6. DATABASE REQUIREMENTS

## 6.1 Database Overview

SQLite provides the current local persistence layer.

The main database entities are:

| Entity / Table | Purpose |
|---|---|
| jobs | Stores job details and criteria |
| applications | Stores job-linked resume application information |
| evaluations | Stores structured candidate evaluation versions |
| reviews | Stores recruiter review decisions and notes |
| workflow_runs | Tracks processing attempts and execution status |
| interview_plans | Stores interview preparation and approval information |
| schedule_proposals | Stores proposed and approved interview scheduling information |

## 6.2 Entity Relationships

- One job may have multiple applications.
- An application references its selected job.
- An application may have multiple evaluation versions.
- A review references the relevant evaluation.
- Workflow runs track application processing attempts.
- Interview plans reference relevant application and evaluation context.
- Scheduling proposals reference their interview and application context.

## 6.3 Data Integrity

The system shall:

1. Preserve job and evaluation version information.
2. Validate references before persistence.
3. Avoid duplicate processing where idempotency is required.
4. Record workflow status and errors.
5. Avoid unnecessary duplication of candidate information.
6. Protect database files and backups.

The current SQLite database is local and shared by the running application instance. Production multi-user record-level isolation remains a pending requirement.

---

# 7. EXTERNAL INTERFACE REQUIREMENTS

## 7.1 User Interface

The main user interface is provided through Streamlit.

The current navigation includes:

- Overview.
- Hiring Assistant.
- Create Job.
- Manage Jobs.
- Applications.
- Interviews.
- Scheduling.
- System & Models.

The interface must show meaningful status, validation messages and review information.

## 7.2 Azure OpenAI Interface

The system uses configured Azure OpenAI deployments for model inference and embeddings.

Configuration is supplied through environment variables.

Credentials must remain server-side.

The system must validate model output before accepting it into the application workflow.

The exact deployments remain environment-dependent.

## 7.3 Google Authentication Interface

The system uses Google OpenID Connect through Streamlit authentication.

The verified Google email is compared against the configured recruiter allow-list.

Only approved identities may enter the recruiter workspace.

## 7.4 Google Calendar Interface

The calendar integration supports:

- Free/busy lookup.
- Availability validation.
- Timezone-aware proposals.
- Conflict checks.
- Approved event creation.
- Booking reconciliation.

Calendar write operations must follow explicit approval and validation.

---

# 8. DATA AND DOCUMENT REQUIREMENTS

## 8.1 Supported Resume Formats

| Format | Current Support |
|---|---|
| PDF | Supported |
| DOCX | Supported |
| DOC | Not supported |
| Images | Not directly supported |
| Scanned PDF OCR | Not implemented |

## 8.2 Document Validation

The application must:

- Validate filename and file type.
- Enforce file size limits.
- Reject malformed or unsupported content.
- Reject macro-enabled DOCX files.
- Reject password-protected PDFs.
- Enforce configured PDF page limits.
- Validate extracted text before model processing.

Current documented limits:

| Constraint | Limit |
|---|---:|
| Maximum file size | 5 MB |
| Maximum PDF pages | 20 |
| Maximum extracted text | 60,000 characters |

## 8.3 Evidence Requirements

Every extracted fact must refer to valid source evidence.

Evidence must:

- Use a known source identifier.
- Refer to the current resume.
- Contain a valid quotation.
- Be validated before storage or evaluation.

A model-generated explanation must not be treated as proof of a candidate's qualification without source verification.

---

# 9. ASSUMPTIONS AND CONSTRAINTS

## 9.1 Assumptions

1. Recruiters have an authorized Google account.
2. Azure model deployments are configured and accessible.
3. Required environment variables are available.
4. Recruiters use supported resume formats.
5. Recruiters inspect AI assessments before making consequential decisions.
6. Google Calendar access is separately configured when scheduling integration is used.

## 9.2 Constraints

1. The current system uses Streamlit rather than a separate React frontend.
2. SQLite is currently used for local persistence.
3. Azure availability, quota and cost depend on the configured subscription.
4. Scanned document OCR is outside the current parsing workflow.
5. The evaluation dataset is small and synthetic.
6. Google OIDC login does not establish complete multi-user data isolation.
7. Production monitoring and backup/recovery procedures remain to be finalized.

---

# 10. TESTING AND ACCEPTANCE CRITERIA

## 10.1 Functional Testing

The application must be tested for:

- Job creation, editing and archive operations.
- Resume upload and validation.
- Structured resume extraction.
- Evidence reference validation.
- Candidate-job matching.
- Human review.
- Interview preparation.
- Interview scheduling.
- Calendar approval and duplicate handling.

## 10.2 Authentication Testing

The authentication system must be tested for:

- Successful authorized Google login.
- Unauthorized email rejection.
- Unverified email rejection.
- Missing OIDC configuration.
- Logout behaviour.
- Allow-list normalization.

## 10.3 Security and Reliability Testing

The application must be tested for:

- Invalid files.
- Oversized uploads.
- Encrypted PDFs.
- Macro-enabled DOCX files.
- Malformed documents.
- Prompt injection in resume content.
- Invalid model output.
- Unknown source references.
- Duplicate workflow submissions.
- Calendar conflicts.
- Safe error handling.

## 10.4 Recorded Verification Results

The latest recorded local verification reported:

| Verification Item | Result |
|---|---|
| Complete automated test suite | 67 tests passed |
| Authentication unit tests | 8 tests passed |
| Release security audit | All reported checks passed |
| Google recruiter login | User-confirmed successful |
| Actual AI matching evaluation | Executed on 4 synthetic cases |
| Resume parsing evaluation | Executed on 3 synthetic resumes |

### Matching evaluation

Reported latest result before final reference-label review:

| Metric | Result |
|---|---:|
| Accuracy | 0.9500 |
| Macro Precision | 0.8750 |
| Macro Recall | 0.9643 |
| Macro F1-score | 0.8974 |

### Resume parsing evaluation

| Metric | Result |
|---|---:|
| Precision | 0.9444 |
| Recall | 0.8947 |
| F1-score | 0.9189 |
| Expected facts | 19 |
| Matched facts | 17 |

These are preliminary results from small synthetic datasets. They must not be represented as real-world recruitment accuracy.

## 10.5 Acceptance Criteria

The local implementation is considered acceptable for its current demonstration scope when:

1. Authorized recruiters can sign in.
2. Unauthorized accounts cannot enter the recruiter workspace.
3. Jobs can be created and managed.
4. Supported resumes can be uploaded.
5. Resume facts can be extracted and validated.
6. Matching assessments contain source evidence.
7. Recruiters can inspect and review results.
8. Interview plans can be generated and approved.
9. Scheduling proposals can be validated and approved.
10. Existing automated tests continue to pass.

Production acceptance requires additional security, data isolation, storage and operational verification.

---

# 11. FUTURE ENHANCEMENTS

The following items are proposed future scope and are not claims about current implementation:

1. Candidate-facing application portal.
2. Full role-based administrator functionality.
3. Multi-tenant data isolation.
4. PostgreSQL production deployment.
5. Private cloud document storage.
6. OCR for scanned resumes.
7. Durable background processing.
8. Expanded and independently reviewed evaluation datasets.
9. Fairness and consistency evaluation using appropriate lawful data.
10. Production monitoring and alerting.
11. More comprehensive audit and retention management.
12. Advanced recruitment analytics.

---

# 12. CONCLUSION

HireFlow AI provides an integrated recruiter-facing application that combines job management, document processing, AI-assisted resume parsing, evidence-grounded candidate matching, interview preparation and scheduling.

The application uses bounded AI agents, structured data validation and human-supervised workflows to support recruitment activities.

The current local implementation has been tested through automated tests, security regression checks and preliminary AI evaluation experiments.

The system is suitable for controlled academic demonstration and continued development.

Production deployment requires additional work on multi-user data isolation, record-level authorization, persistent private storage, backup and recovery, monitoring and deployment-specific security.

---

# DOCUMENT APPROVAL

**Prepared By:**  
[Student Name]  
[University Roll Number]

**Project Guide:**  
[Guide Name]

**Department:**  
Computer Science & Engineering

**Institution:**  
Medicaps University, Indore

**Student Signature:** ______________________

**Guide Signature:** ________________________

**Date:** ________________________
