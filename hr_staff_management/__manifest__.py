{
    'name': 'HR Staff Management',
    'version': '19.0.1.1.0',
    'category': 'Human Resources',
    'summary': 'Employee Personal Data, Onboarding & Full Offboarding Workflow',
    'description': """
HR Staff Management: employee personal data, onboarding and offboarding.

Employee personal data

- Extended personal information with surname, first name and other names.
- Statutory numbers, bank details, education and professional qualifications.
- Work experience, next of kin, dependants and emergency contacts.
- References, medical data and guarantors.
- Declaration, data-protection consent and onboarding document checklist.

Offboarding workflow

- Exit initiation with 10 exit types and separate exit dates.
- HR review of notice, leave, garden leave and restricted duties.
- Handover and knowledge transfer checklist.
- Company asset recovery register.
- IT and physical access revocation register.
- Multi-department clearance with independent workflows.
- Confidentiality reaffirmation and exit interview.
- Finance recoveries and final settlement within a 30-day target.
- Outstanding item and exception management.
- Exit documents, nine sign-offs and final approval.
    """,
    'author': 'Taghini / ZGIL',
    'depends': ['base', 'hr', 'mail'],
    'data': [
        # Security
        'security/hr_staff_security.xml',
        'security/ir.model.access.csv',

        # Sequences & Crons & Data
        'data/ir_sequence_data.xml',
        'data/ir_cron_data.xml',
        'data/hr_offboarding_catalogue_data.xml',

        # Employee extension views
        'views/hr_employee_views.xml',
        'views/hr_employee_grade_views.xml',

        # Offboarding views
        'views/hr_offboarding_record_views.xml',
        'views/hr_offboarding_dept_clearance_views.xml',
        'views/hr_offboarding_catalogue_views.xml',

        # Reports (DECISION 4)
        'report/hr_exit_reports.xml',

        # Menus
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
