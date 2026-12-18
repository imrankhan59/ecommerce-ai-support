# Order Lifecycle

## 1. Purpose

Define the order lifecycle and deterministic business rules
for the NovaCart customer support system.

## 2. Order Statuses

- pending
- confirmed
- processing
- shipped
- out_for_delivery
- delivered
- cancelled

## 3. Valid Status Transitions

| Current Status | Allowed Next Status |
|---|---|
| pending | confirmed, cancelled |
| confirmed | processing, cancelled |
| processing | shipped, cancelled |
| shipped | out_for_delivery |
| out_for_delivery | delivered |
| delivered | None |
| cancelled | None |

Delivered and cancelled are terminal order statuses.

Returns and refunds are separate business processes
and do not replace the original order status.

## 4. Late Delivery Rule

An order is considered late when:

- The current date in Asia/Riyadh is later than the
  expected delivery date.
- The order status is not delivered or cancelled.

If the expected delivery date is unavailable, the system
must report that the delivery delay cannot be determined.

Late delivery must be calculated using deterministic
business logic, not an LLM.

## 5. Required Order Information

- Order ID
- Customer ID
- Order status
- Order date
- Expected delivery date
- Actual delivery date
- Tracking number
- Total amount
- Payment status
- Shipping city

## 6. Security Rules

- Customer identity must be verified before retrieving orders.
- Customers can only access their own orders.
- Order ownership must be enforced by the backend.
- AI tools must have read-only access.
- The AI must not modify order statuses.
- Actual cancellation requests require human intervention.

## 7. AI Agent Responsibilities

The AI agent may:

- Retrieve customer order history.
- Retrieve current order status.
- Explain verified delivery information.
- Communicate calculated delivery delays.
- Explain cancellation eligibility using approved policies.
- Escalate requests requiring business actions.

The AI agent must not invent missing order information.