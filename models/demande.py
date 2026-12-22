from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class AchatDemande(models.Model):
    _name = "achat.demande"
    _description = "Demande d'achat"
    _inherit = ["mail.thread"]
    _order = "id desc"

    name = fields.Char("Référence", default="Nouveau", readonly=True, copy=False)
    objet = fields.Char("Objet", required=True)
    user_id = fields.Many2one("res.users", "Demandeur", readonly=True, copy=False,
                              default=lambda self: self.env.user)
    company_id = fields.Many2one("res.company", "Société", required=True,
                                 default=lambda self: self.env.company)
    date_souhaitee = fields.Date("Date souhaitée")
    line_ids = fields.One2many("achat.demande.ligne", "demande_id", "Articles", copy=True)
    fournisseur_ids = fields.Many2many("res.partner", string="Fournisseurs à consulter")
    motif_refus = fields.Text("Motif du refus", copy=False, tracking=True)
    state = fields.Selection([
        ("brouillon", "Brouillon"),
        ("envoyee", "Envoyée"),
        ("en_cours", "En traitement"),
        ("traitee", "Traitée"),
        ("refusee", "Refusée"),
    ], "État", default="brouillon", copy=False, tracking=True)
    order_ids = fields.One2many("purchase.order", "demande_id", "Demandes de prix",
                                groups="purchase.group_purchase_user")
    order_count = fields.Integer(compute="_compute_order_count",
                                 groups="purchase.group_purchase_user")

    @api.depends("order_ids")
    def _compute_order_count(self):
        for demande in self:
            demande.order_count = len(demande.order_ids)

    def _est_acheteur(self):
        return self.env.su or self.env.user.has_group("purchase.group_purchase_user")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not self._est_acheteur():
                vals.update(state="brouillon", user_id=self.env.uid)
            vals["name"] = self.env["ir.sequence"].next_by_code("achat.demande") or "Nouveau"
        return super().create(vals_list)

    def write(self, vals):
        # Un demandeur peut seulement envoyer sa demande.
        if not self._est_acheteur():
            if vals.get("state", "envoyee") != "envoyee" or "user_id" in vals:
                raise AccessError(_("Seul un acheteur peut effectuer cette action."))
        return super().write(vals)

    def action_envoyer(self):
        for demande in self:
            if demande.state != "brouillon":
                raise UserError(_("Cette demande a déjà été envoyée."))
            if not demande.line_ids:
                raise UserError(_("Ajoutez au moins un article."))
        self.write({"state": "envoyee"})

    def action_creer_demandes_prix(self):
        self.ensure_one()
        if not self._est_acheteur():
            raise AccessError(_("Seul un acheteur peut consulter les fournisseurs."))
        if self.state not in ("envoyee", "en_cours"):
            raise UserError(_("La demande doit d'abord être envoyée."))
        deja = self.order_ids.filtered(lambda o: o.state != "cancel").partner_id
        nouveaux = self.fournisseur_ids - deja
        if not nouveaux:
            raise UserError(_("Ajoutez un fournisseur pas encore consulté."))
        for fournisseur in nouveaux:
            self.env["purchase.order"].create({
                "partner_id": fournisseur.id,
                "demande_id": self.id,
                "company_id": self.company_id.id,
                "origin": self.name,
                "order_line": [(0, 0, {
                    "product_id": ligne.product_id.id,
                    "product_qty": ligne.quantite,
                    "product_uom": ligne.uom_id.id,
                }) for ligne in self.line_ids],
            })
        self.state = "en_cours"

    def action_refuser(self):
        for demande in self:
            if demande.state not in ("envoyee", "en_cours"):
                raise UserError(_("Cette demande ne peut pas être refusée."))
            if not demande.motif_refus:
                raise UserError(_("Saisissez le motif du refus."))
        self.write({"state": "refusee"})

    def action_voir_commandes(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Demandes de prix"),
            "res_model": "purchase.order",
            "view_mode": "tree,form",
            "domain": [("demande_id", "=", self.id)],
        }


class AchatDemandeLigne(models.Model):
    _name = "achat.demande.ligne"
    _description = "Ligne de demande d'achat"

    demande_id = fields.Many2one("achat.demande", required=True, ondelete="cascade")
    product_id = fields.Many2one("product.product", "Article", required=True,
                                 domain=[("purchase_ok", "=", True)])
    quantite = fields.Float("Quantité", default=1.0, required=True)
    uom_id = fields.Many2one("uom.uom", "Unité", related="product_id.uom_po_id")

    _sql_constraints = [
        ("quantite_positive", "CHECK(quantite > 0)", "La quantité doit être positive."),
    ]
