from odoo import api, models
from odoo.exceptions import AccessError


class HrStateGuardMixin(models.AbstractModel):
    """Model-level guard for workflow and approval fields.

    Fields listed in ``_guarded_fields`` may only be written through the
    module's own actions, which call :meth:`_approval_write` after checking
    that the acting user holds the right role. Direct writes (form edits,
    ``write()`` calls, RPC/XML-RPC) are refused, so an approval gate or a
    closure gate cannot be bypassed by writing the field directly.
    """

    _name = 'hr.state.guard.mixin'
    _description = 'HR workflow and approval field write guard'

    _guarded_fields = ()
    # Set on models where creating a record directly in a later stage would
    # skip a gate. Child lines seeded by the parent model are not affected.
    _guard_on_create = False

    def _check_guarded_fields(self, vals):
        if self.env.su or not self._guarded_fields:
            return
        blocked = sorted(set(self._guarded_fields) & set(vals))
        if blocked:
            raise AccessError(
                'The following fields can only be changed through their '
                'workflow actions: %s.' % ', '.join(blocked)
            )

    def write(self, vals):
        self._check_guarded_fields(vals)
        return super().write(vals)

    @api.model_create_multi
    def create(self, vals_list):
        if self._guard_on_create:
            for vals in vals_list:
                self._check_guarded_fields(vals)
        return super().create(vals_list)

    def _approval_write(self, vals):
        """Write guarded fields after the calling action has checked rights."""
        return self.sudo().write(vals)
