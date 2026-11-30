{
    'name': 'HR Training Management',
    'version': '1.0.0',
    'category': 'Human Resources',
    'summary': 'Training Nomination, Post-Training Evaluation & Performance Cycle Integration',
    'description': """
        HR Training Management — Phase 2 of Taghini / ZGIL HR Extension.

        Full Training Lifecycle (Sections A–G):
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        Section A: Auto-retrieve employee information from HR record
        Section B: Training nomination / request (supervisor or employee initiated)
                   — Categories, objectives, provider, schedule, budget
        Section C: Supervisor review and recommendation
        Section D: HR and management approval (approved / rejected / deferred)
        Section E: Training attendance and evidence submission
                   — Certificates, attendance proof, training report
        Section F: Supervisor post-training validation
                   — Was knowledge applied? Did it improve performance?
        Section G: Final HR training record (master history)

        Three independent statuses (spec requirement):
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        1. Training Approved   — Management has authorised
        2. Training Completed  — Employee submitted evidence
        3. Training Validated  — Supervisor confirmed effectiveness

        Performance Cycle Integration:
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        - Skills gaps from technical/behavioral evaluations trigger nominations
        - Training history visible on Final Scorecard
        - Cycle dashboard shows training completion rate
        - Supervisor cannot ignore previously approved-but-unvalidated training
          when writing the next appraisal
    """,
    'author': 'Taghini / ZGIL',
    'depends': ['base', 'hr', 'mail', 'hr_performance_management', 'hr_staff_management'],
    'data': [
        # Security
        'security/hr_training_security.xml',
        'security/ir.model.access.csv',

        # Sequences
        'data/ir_sequence_data.xml',

        # Core training views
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
