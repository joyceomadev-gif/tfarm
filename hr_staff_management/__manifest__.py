{
    'name': 'HR Staff Management',
    'version': '1.0.0',
    'category': 'Human Resources',
    'summary': 'Employee Personal Data, Onboarding & Full Offboarding Workflow',
    'description': """
        HR Staff Management — Phase 1 of Taghini / ZGIL HR Extension.

        Employee Personal Data (Sections A–O):
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        - Extended personal information (surname/firstname split, maiden name,
          place of birth, state of origin, LGA, ethnic group, religion,
          dependants, residential & permanent addresses)
        - Statutory & identification numbers (NIN, BVN, TIN, RSA PIN, PFA) — masked
        - Bank account details
        - Education history (table)
        - Professional qualifications & memberships (table)
        - Previous work experience (table)
        - Next of kin
        - Spouse & dependant information
        - Emergency contacts
        - Personal & professional references
        - Medical information (restricted)
        - Guarantor information (minimum two)
        - Employee declaration & onboarding document checklist (HR use)

        Full Offboarding Workflow (10-stage):
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        - Exit initiation (10 exit types, last working day ≠ effective exit date)
        - HR review (notice, leave, garden leave, restricted duties)
        - Handover & knowledge transfer checklist
        - Company asset recovery register
        - IT & physical access revocation register
        - Multi-department clearance (independent per-dept workflows)
        - Confidentiality reaffirmation & exit interview
        - Finance recoveries & final settlement
        - Outstanding item / exception management
        - Exit documentation register & final approval
    """,
    'author': 'Taghini / ZGIL',
    'depends': ['base', 'hr', 'mail'],
    'data': [
        # Security
        'security/hr_staff_security.xml',
        'security/ir.model.access.csv',

        # Sequences
        'data/ir_sequence_data.xml',

        # Employee extension views
        'views/hr_employee_views.xml',

        # Offboarding views
        'views/hr_offboarding_record_views.xml',
        'views/hr_offboarding_dept_clearance_views.xml',

        # Menus
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
