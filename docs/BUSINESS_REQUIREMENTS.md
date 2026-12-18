# Business Requirements

## 1. Business Overview

NovaCart is a fictional B2C e-commerce store operating
in Saudi Arabia.

- Currency: SAR
- Time zone: Asia/Riyadh
- Primary language: English
- Product categories: Electronics, clothing, home accessories
- Payment methods: Card, Mada, cash on delivery
- Support channels: Website and email

## 2. Project Objective

Build an AI-assisted customer support system that retrieves
verified business information, answers policy-related
questions, and generates grounded responses for human approval.

## 3. Supported Use Cases

- Customer order history
- Order status tracking
- Late delivery inquiries
- Shipping policy questions
- Return policy questions
- Refund policy questions
- Cancellation eligibility questions
- Multiple intents within a single message
- Customer clarification
- Human escalation

## 4. System Boundaries

The AI system must not:

- Modify or cancel orders.
- Process refunds or payments.
- Automatically approve returns.
- Access unauthorized customer information.
- Invent business policies or order information.
- Send responses without human approval.

## 5. Business Principles

- Customer identity must be verified before private data access.
- Order ownership must be enforced by the backend.
- Business rules must be deterministic wherever possible.
- Policy-related answers must use approved knowledge sources.
- Unsupported or sensitive requests must be escalated.
- All AI-generated responses require human approval.

## 6. Business Policies

Detailed policies will be defined separately:

- Order lifecycle
- Shipping and delivery
- Cancellation
- Returns
- Refunds
- Customer verification
- Human escalation