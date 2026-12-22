from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    demande_id = fields.Many2one("achat.demande", "Demande d'origine",
                                 readonly=True, copy=False, index=True)

    def button_approve(self, force=False):
        res = super().button_approve(force=force)
        confirmees = self.filtered(lambda o: o.state in ("purchase", "done"))
        confirmees.demande_id.filtered(lambda d: d.state == "en_cours").sudo().state = "traitee"
        return res
