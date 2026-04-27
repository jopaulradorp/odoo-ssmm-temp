{
    'name': 'Bulk Invoice Write-Off Wizard',
    'version': '19.0.1.0.0',
    'summary': 'Easily write-off and reconcile penny balances across thousands of invoices instantly.',
    'description': """
Bulk Invoice Write-Off Wizard
=============================
Designed for high-volume environments like hospitals or retail chains, this module allows accounting teams to select thousands of partially paid invoices (e.g., 1 paise, 1 rupee dues) and write them off simultaneously.

Features:
- Select multiple invoices from the list view.
- Choose a specific expense/rounding account.
- Generates a single, consolidated Journal Entry.
- Automatically reconciles all selected invoices against the new entry.
    """,
    'category': 'Accounting/Accounting',
    'author': 'RADORP Private Limited',
    'website': 'https://www.radorp.com',
    'depends': ['account'],
    'data': [
        'security/ir.model.access.csv',
        'views/wizard_views.xml',
    ],
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}