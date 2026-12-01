{
    'name': 'HR Background Screening and Due Diligence',
    'version': '19.0.1.1.0',
    'category': 'Human Resources',
    'summary': 'Standalone Employee Background Check, Source Document Verification & Due Diligence Register',
    'description': """
HR Background Screening: employee checks, document verification, due diligence.

Confidentiality and access control

- Dedicated roles: Authorized Screening Officer and Managing Director.
- Access is granted and withdrawn through a role-assignment record.
- Isolated from standard HR users and employees.
- Full audit trail on every check and source document validation.

Screening categories

- Identity and personal information.
- Guarantor and reference.
- Employment history.
- Educational qualifications.
- Professional qualifications and licensing.
- Character and security.
- Financial integrity and credit.
- Corporate directorship and conflict of interest.
- Regulatory, sanctions and watchlist.
- Digital footprint and social media.
- Medical, health and fitness where the role requires it.
- Substance and drug screening where the role requires it.
- Legal and litigation.
- Psychometric and competency.
- Source document verification register and document summary.

Design controls

- Check templates selected by job, department and employment type.
- Baseline template excludes medical and drug screening.
- Sensitive categories need consent, lawful basis and justification.
- Document submission is separate from document verification.
- Periodic re-screening with a next-review date and linked case.
""",
    'author': 'Taghini / ZGIL',
    'depends': ['base', 'hr', 'mail', 'hr_staff_management'],
    'data': [
        # Security
        'security/hr_screening_security.xml',
        'security/ir.model.access.csv',

        # Data & Sequences
        'data/ir_sequence_data.xml',
        'data/ir_cron_data.xml',
        'data/hr_screening_template_data.xml',

        # Views
        'views/hr_screening_role_assignment_views.xml',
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
