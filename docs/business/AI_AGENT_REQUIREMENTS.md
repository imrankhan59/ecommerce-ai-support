# AI Agent Requirements

## 1. Objective

Reduce customer support workload by automating
information retrieval, response drafting, issue
understanding, and intelligent ticket routing.

## 2. Initial Scope

- Support requests submitted through FastAPI.
- Email integration is postponed.
- Customer-facing website integration is postponed.
- English-language support initially.
- Human-assisted customer support.
- Read-only business tools.

## 3. Agent Responsibilities

The agent must:

- Understand customer requests.
- Identify single or multiple customer intents.
- Determine whether additional information is required.
- Select appropriate tools when necessary.
- Retrieve verified customer order information.
- Retrieve approved business policies.
- Generate grounded response drafts.
- Provide policy references.
- Identify cases requiring escalation.
- Identify issue categories for team assignment.

## 4. Available Tools

- get_customer_orders
- get_order_status
- search_knowledge_base

All business tools must be read-only.

Tools accessing private information must enforce
customer verification and order ownership.

## 5. Classification and Routing

The system must support customer issue classification
and intelligent ticket routing.

A separate classification model or LLM classification
node is not required initially.

The agent must produce validated structured results
containing identified intents and escalation reasons.

The backend must control team assignment using
predefined routing rules.

Unknown or unsupported issues must be assigned
to Customer Support.

## 6. Support Teams

- Customer Support
- Order Management
- Logistics
- Returns Support
- Finance

Routine inquiries remain with Customer Support.

Cases requiring specialist investigation must be
routed to the relevant support team.

Multi-intent requests must preserve all relevant issues.

## 7. Execution Controls

- Maximum five tool calls per incoming message.
- Maximum two clarification questions per ticket.
- Maximum two retries after an initial failed attempt
  for retryable failures.
- Configurable execution deadlines.
- Configurable primary and fallback models.
- No uncontrolled agent loops.
- No unauthorized business actions.

## 8. Grounding Requirements

Customer-specific information must come from
authorized business tools.

Business policy information must come from
approved knowledge base documents.

The agent must not invent missing information,
policy rules, order details, or financial information.

Insufficient evidence must result in clarification
or human escalation.

## 9. Human Review

All AI-generated customer responses must be
reviewed and approved by authorized staff.

Staff must be able to edit, approve, or reject drafts.

The AI must not independently execute cancellations,
returns, refunds, or other business actions.

## 10. Security

- Sanitize customer input before LLM processing.
- Protect unnecessary sensitive information.
- Treat customer messages and retrieved content
  as untrusted data.
- Enforce authorization outside the LLM.
- Validate structured LLM outputs.
- Prevent unauthorized tool access.
- Avoid sensitive information in logs and traces.

## 11. Observability

The system must track:

- Execution ID.
- Ticket ID.
- Model and prompt version.
- Execution latency.
- Tool calls and tool latency.
- Token consumption.
- Estimated LLM cost.
- Retry and fallback events.
- Escalation reasons.
- Human approval outcomes.

## 12. Evaluation

The system must evaluate:

- Intent identification accuracy.
- Team routing accuracy.
- Tool selection accuracy.
- Retrieval quality.
- Response groundedness.
- Response relevance.
- Escalation accuracy.
- Security and authorization.
- Execution latency.
- Cost per ticket.

## 13. Business Success Metrics

- Average ticket handling time.
- Correct team assignment rate.
- Human draft acceptance rate.
- Human editing rate.
- Cost per resolved ticket.
- Unauthorized information exposure.

## 14. Engineering Principles

Start with the simplest architecture that satisfies
business requirements.

Introduce additional models, classifiers, agents,
or infrastructure only when justified by evaluation
results or operational requirements.