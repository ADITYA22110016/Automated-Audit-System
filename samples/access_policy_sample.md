# User Access Management Policy (sample document)

*Fictional "Northwind Bank" policy written for the Compliance Audit Copilot demo. Not a real bank's policy.*

## 1. Purpose and scope
This policy sets the rules for granting, reviewing and removing access to Northwind Bank's information systems, including core banking, payments, the data warehouse and all cloud consoles. It applies to employees, contractors and vendor staff.

## 2. Access requests and approval
- Every access request is raised through the IAM portal and approved by the requester's line manager **and** the application owner.
- Access is granted on the principle of least privilege. Standing administrator rights are not allowed on production systems; privileged access is issued just-in-time for a maximum of **8 hours** through the PAM tool.
- Segregation of duties: no single user may both create and approve a payment, or both develop and deploy code to production.

## 3. Authentication
- Multi-factor authentication is mandatory for remote access, all privileged accounts and every internet-facing application.
- Passwords must be at least **12 characters**, are checked against a breached-password list, and accounts lock after **5 failed attempts**.
- Shared or generic accounts are prohibited except approved service accounts, which must have a named owner and a vaulted password rotated every **90 days**.

## 4. Periodic access review
- Application owners review all user access **quarterly** and privileged access **monthly**.
- Reviews must be completed within **15 working days** of the review window opening; evidence of sign-off is retained for 5 years.
- Access not confirmed in a review is revoked automatically.

## 5. Joiners, movers and leavers
- HR triggers joiner and leaver events in the HR system; IAM provisions or de-provisions access from these events.
- Leavers' access to all systems must be removed **on the last working day**; for involuntary exits, within **2 hours** of notice.
- Movers lose access tied to their old role within **5 working days** of the move.

## 6. Logging and monitoring
- Privileged sessions are recorded and logs are retained for at least **1 year** in the SIEM.
- Failed-login spikes and access outside business hours on production systems raise alerts to the Security Operations Centre.

## 7. Exceptions
Exceptions need approval from the CISO, must have a compensating control, and expire after **3 months**.
