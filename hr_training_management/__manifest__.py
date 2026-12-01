{
    'name': 'HR Training Management',
    'version': '19.0.1.1.0',
    'category': 'Human Resources',
    'summary': 'Training Nomination, Post-Training Evaluation & Performance Cycle Integration',
    'description': """
HR Training Management: training nomination lifecycle and appraisal links.

Training lifecycle

- Employee information retrieved from the HR record.
- Nomination by supervisor or employee with category and objectives.
- Provider, schedule and budget captured on the nomination.
- Supervisor review and recommendation.
- HR recommendation followed by management approval.
- Approval bounded by the authorised department budget.
- Attendance and evidence submission with the mandatory evidence set.
- Supervisor post-training validation.
- Final HR training record as the master history.

Independent statuses

- Training approved: management has authorised the training.
- Training completed: the employee submitted attendance evidence.
- Training validated: the supervisor confirmed effectiveness.

Performance cycle integration

- A skills gap on a technical evaluation generates a draft nomination.
- Training history is shown on the final scorecard.
- Approved training must be validated or deferred before finalisation.
""",
    'author': 'Taghini / ZGIL',
    'depends': ['base', 'hr', 'mail', 'hr_performance_management', 'hr_staff_management'],
    'data': [
        # Security
        'security/hr_training_security.xml',
        'security/ir.model.access.csv',

        # Sequences & Crons
        'data/ir_sequence_data.xml',
        'data/ir_cron_data.xml',

        # Core training views
        'views/hr_training_budget_views.xml',
        'views/hr_training_nomination_views.xml',
        'views/hr_training_record_views.xml',

        # Extensions to performance module
        'views/hr_performance_ext_views.xml',

        # Menus
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
