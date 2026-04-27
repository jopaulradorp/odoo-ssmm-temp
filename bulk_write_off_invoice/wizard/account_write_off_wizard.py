from odoo import api, fields, models, _
from odoo.exceptions import UserError


class AccountMoveWriteOffWizard(models.TransientModel):
    _name = 'account.move.write.off.wizard'
    _description = 'Bulk Invoice Write-Off Wizard'

    write_off_account_id = fields.Many2one(
        'account.account',
        string='Write-Off Account',
        required=True,
        domain="[('account_type', 'in', ['expense', 'income_other', 'expense_direct_cost'])]"
    )
    journal_id = fields.Many2one(
        'account.journal',
        string='Journal',
        required=True,
        domain="[('type', '=', 'general')]"
    )
    write_off_date = fields.Date(
        string='Write-Off Date',
        default=fields.Date.context_today,
        required=True
    )

    def action_write_off(self):
        # Fetch selected invoices from the list view
        active_ids = self._context.get('active_ids', [])
        invoices = self.env['account.move'].browse(active_ids).filtered(
            lambda m: m.state == 'posted' and m.payment_state in ['not_paid', 'partial'] and m.is_invoice(
                include_receipts=True)
        )

        if not invoices:
            raise UserError(_("No valid open invoices selected for write-off."))

        move_lines = []
        total_write_off = 0.0
        invoice_line_mapping = []

        # 1. Build the credit lines for each invoice
        for invoice in invoices:
            residual = invoice.amount_residual
            if residual <= 0:
                continue

            receivable_line = invoice.line_ids.filtered(lambda l: l.account_id.account_type == 'asset_receivable')
            if not receivable_line:
                continue

            receivable_account = receivable_line[0].account_id
            total_write_off += residual
            line_name = f'Write-off for {invoice.name}'

            move_lines.append((0, 0, {
                'account_id': receivable_account.id,
                'partner_id': invoice.partner_id.id,
                'name': line_name,
                'credit': residual if invoice.move_type in ['out_invoice', 'out_receipt'] else 0.0,
                'debit': residual if invoice.move_type in ['in_invoice', 'in_receipt'] else 0.0,
            }))

            # Store mapping to reconcile easily after posting
            invoice_line_mapping.append({
                'invoice': invoice,
                'partner_id': invoice.partner_id.id,
                'name': line_name
            })

        if total_write_off == 0:
            raise UserError(_("Total write-off amount is zero. Check selected invoices."))

        # 2. Add the single consolidated debit line for the expense account
        move_lines.append((0, 0, {
            'account_id': self.write_off_account_id.id,
            'name': 'Bulk Hospital Write-Off Expense',
            'debit': total_write_off,
            'credit': 0.0,
        }))

        # 3. Create and post the Journal Entry
        # 3. Create and post the Journal Entry
        je_vals = {
            'move_type': 'entry',  # <--- Add this line
            'journal_id': self.journal_id.id,
            'date': self.write_off_date,
            'ref': 'Bulk Invoices Write-Off',
            'line_ids': move_lines,
        }

        write_off_move = self.env['account.move'].create(je_vals)
        write_off_move.action_post()

        # 4. Reconcile the new JE lines with the original invoices
        for mapping in invoice_line_mapping:
            invoice = mapping['invoice']

            # Find the specific line we just created in the new JE
            je_line = write_off_move.line_ids.filtered(
                lambda l: l.name == mapping['name'] and l.partner_id.id == mapping['partner_id'] and not l.reconciled
            )

            # Find the unreconciled AR line from the original invoice
            inv_ar_line = invoice.line_ids.filtered(
                lambda l: l.account_id.account_type == 'asset_receivable' and not l.reconciled
            )

            if je_line and inv_ar_line:
                (je_line[0] + inv_ar_line[0]).reconcile()

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Selected invoices successfully written off and reconciled.'),
                'sticky': False,
                'type': 'success',
            }
        }