"""Seeded HR/IT policy knowledge base.

In production these chunks would be ingested from the company wiki /
Confluence / SharePoint and stored in Postgres + pgvector. For this
take-home they are seeded in code so the demo is fully deterministic
and needs no paid API or external service.
"""

POLICY_CHUNKS = [
    {"id": "hr-leave-01", "category": "HR", "title": "Annual Leave Policy",
     "text": "Employees receive 24 days of paid annual leave per calendar year, accrued monthly at 2 days per month. Leave requests must be submitted in the HR portal at least 5 working days in advance for leave longer than 3 days. Unused leave up to 10 days can be carried forward to the next year; the rest lapses on 31 December."},
    {"id": "hr-leave-02", "category": "HR", "title": "Sick Leave Policy",
     "text": "Employees receive 12 days of paid sick leave per year. Inform your manager and update the HR portal on the same day. A medical certificate is required for sick leave of 3 or more consecutive days. Sick leave cannot be carried forward or encashed."},
    {"id": "hr-wfh-01", "category": "HR", "title": "Work From Home Policy",
     "text": "Employees may work from home up to 2 days per week with manager approval. Fully remote work for more than 5 consecutive days needs HR approval. Core collaboration hours are 11 AM to 4 PM IST, during which employees must be reachable on Slack and available for meetings."},
    {"id": "hr-payroll-01", "category": "HR", "title": "Payroll and Salary Credit",
     "text": "Salaries are credited on the last working day of each month. Payslips are available in the HR portal under Payroll > Payslips by the 3rd of the following month. For payroll discrepancies, raise a ticket with category Payroll within 15 days of the credit date."},
    {"id": "hr-reimburse-01", "category": "HR", "title": "Expense Reimbursement",
     "text": "Business expenses must be claimed within 30 days with itemised receipts in the expense tool. Claims up to INR 5,000 are approved by your manager; larger claims also need Finance approval. Approved reimbursements are paid with the next payroll cycle. Personal expenses, alcohol, and fines are not reimbursable."},
    {"id": "hr-onboard-01", "category": "HR", "title": "Onboarding and Documents",
     "text": "New joiners must upload PAN, Aadhaar, education certificates, and bank details in the HR portal within the first 3 working days. The laptop and ID card are issued on day 1 by IT. Probation is 6 months unless stated otherwise in the offer letter."},
    {"id": "hr-benefits-01", "category": "HR", "title": "Health Insurance Benefits",
     "text": "The company provides group health insurance of INR 5 lakh per year covering the employee, spouse, and up to two children. Parents can be added at the employee's cost during the annual enrolment window in April. Cashless treatment is available at network hospitals with the insurance e-card from the benefits portal."},
    {"id": "it-password-01", "category": "IT", "title": "Password Reset",
     "text": "To reset your company account password, go to the self-service portal at password.company.internal and verify with your registered mobile number. Passwords must be at least 12 characters with upper case, lower case, a number, and a symbol, and expire every 90 days. Never share your password or OTP with anyone, including IT support."},
    {"id": "it-vpn-01", "category": "IT", "title": "VPN Access",
     "text": "Install the company VPN client from the software centre and sign in with your company account plus MFA. VPN is required to access internal tools such as the HR portal, code repositories, and staging environments from outside the office. If VPN disconnects repeatedly, restart the client and check that your home router allows UDP traffic."},
    {"id": "it-laptop-01", "category": "IT", "title": "Laptop Issues and Replacement",
     "text": "For laptop hardware issues, raise an IT ticket with category Hardware and attach a photo of the error if possible. A loaner laptop is issued within 1 working day for critical failures. Laptops are refreshed every 4 years. Report a lost or stolen laptop to IT and your manager immediately so the device can be locked remotely."},
    {"id": "it-software-01", "category": "IT", "title": "Software Access Requests",
     "text": "Request software access through the IT portal under Access Requests. Standard tools such as Slack, Google Workspace, and the code repository are provisioned automatically. Licensed tools need manager approval and are usually provisioned within 2 working days. Access is reviewed quarterly and removed if unused for 90 days."},
    {"id": "it-mfa-01", "category": "IT", "title": "MFA and Account Lockout",
     "text": "Multi-factor authentication is mandatory for all company accounts using an authenticator app. After 5 failed sign-in attempts the account is locked for 30 minutes. If you lose your MFA device, raise an IT ticket with category Account and verify your identity on a video call with IT support."},
    {"id": "hr-escalation-01", "category": "HR", "title": "Escalation and Grievance",
     "text": "If the helpdesk cannot resolve your issue, it is escalated to a human HR or IT specialist with a response SLA of 1 working day. For grievances, employees can write to the People team or use the anonymous ethics helpline. Retaliation for raising a grievance in good faith is strictly prohibited."},
    {"id": "it-email-01", "category": "IT", "title": "Email and Calendar",
     "text": "Company email is provided on Google Workspace. Shared mailboxes and distribution lists are requested through the IT portal. Calendar working hours should be set to your local timezone, and out-of-office replies must be enabled during leave with an alternate contact."},
]
