{
    'name': 'HR Background Screening and Due Diligence',
    'version': '1.0.0',
    'category': 'Human Resources',
    'summary': 'Standalone Employee Background Check, Source Document Verification & Due Diligence Register',
    'description': """
        HR Background Screening and Due Diligence — Phase 3 of Taghini / ZGIL HR Extension.

        Confidentiality & Access Control:
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        - Strict standalone module with dedicated security roles:
          * Designated HR Screening Officer
          * Managing Director (MD)
        - Completely isolated from standard HR users and employees.
        - Full audit trail on all checks and source document validations.

        Key Features (15 Categories):
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━
        1.  Identity and Personal Information Verification (NIN, Passport, etc.)
        2.  Guarantor and Reference Verification
        3.  Employment History Verification
        4.  Educational Qualification Verification
        5.  Professional Qualification and Licensing Verification
        6.  Character and Security Verification (Police character, etc.)
        7.  Financial Integrity and Credit Verification
        8.  Corporate Directorship and Conflict-of-Interest Verification (CAC, etc.)
        9.  Regulatory, Sanctions and Watchlist Screening (PEP, sanctions)
        10. Digital Footprint and Social Media Verification
        11. Medical, Health and Fitness Verification (Role-dependent)
        12. Substance and Drug Screening
        13. Legal and Litigation Verification
        14. Psychometric and Competency Assessment
        15. Source Document Verification Register & Document Submission Summary

        Design Controls:
        ━━━━━━━━━━━━━━━━
        - Role-dependent check templates (by department/job position).
        - Separation of document submission vs document verification.
        - Independent verification statuses: Not Submitted, Submitted, Pending,
          Verified, Discrepancy Identified, Rejected, Not Applicable, Approved/Closed.
    """,
    'author': 'Taghini / ZGIL',
    'depends': ['base', 'hr', 'mail', 'hr_staff_management'],
    'data': [
        # Security
        'security/hr_screening_security.xml',
        'security/ir.model.access.csv',

        # Data & Sequences
        'data/ir_sequence_data.xml',

        # Views
        'views/hr_screening_check_views.xml',
        'views/hr_screening_template_views.xml',
        'views/hr_screening_case_views.xml',

        # Menus
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
