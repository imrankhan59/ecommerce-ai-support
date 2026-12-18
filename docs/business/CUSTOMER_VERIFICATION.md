# Customer Verification and Authorization

## 1. Purpose

Prevent unauthorized access to private customer
and order information.

## 2. Authentication

Customer identity must be verified before accessing
private business information.

Customer identity must not be established using
information supplied in an AI prompt.

## 3. Website Verification

- Validate the customer's authentication credentials.
- Obtain customer identity from trusted backend context.
- Do not trust customer IDs supplied in request messages.

## 4. Email Verification

- Email sender addresses alone are not proof of identity.
- Send verification challenges to registered customer emails.
- Verification challenges must expire.
- Verification challenges must be single-use.
- Verification attempts must be rate-limited.
- Verification must be associated with the relevant
  customer and support ticket.
- Verification secrets must never be exposed to the LLM
  or application logs.

## 5. Public Information

Unverified customers may receive general information
from approved public business policies.

## 6. Private Information

Verification is required before accessing:

- Customer order history.
- Individual order information.
- Private tracking information.
- Payment-related information.
- Customer-specific delivery information.

## 7. Order Ownership

Every order retrieval operation must enforce ownership
using trusted customer identity.

The backend must not rely on the LLM to enforce
authorization.

Unauthorized and nonexistent orders must not expose
information about other customers.

## 8. AI Tool Restrictions

- Tools must use trusted backend identity.
- The LLM must not select or override customer identity.
- Tools must return only necessary information.
- Tools must enforce authorization on every invocation.
- Business tools must be read-only.

## 9. Sensitive Information

Passwords, verification codes, full payment card
numbers, and other unnecessary sensitive information
must not be sent to the LLM or recorded in logs.

## 10. Verification Failure

If verification cannot be completed, private information
must remain inaccessible.

The system may provide public policy information or
escalate the request without exposing private data.