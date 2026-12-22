from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestDemande(TransactionCase):
    def test_circuit_et_droits(self):
        demandeur = new_test_user(self.env, "t_demandeur",
                                  groups="achats_intelligents.group_demandeur")
        autre = new_test_user(self.env, "t_autre",
                              groups="achats_intelligents.group_demandeur")
        acheteur = new_test_user(self.env, "t_acheteur",
                                 groups="purchase.group_purchase_user")
        article = self.env["product.product"].create({"name": "Huile"})
        fournisseurs = self.env["res.partner"].create([{"name": "A"}, {"name": "B"}])

        demande = self.env["achat.demande"].with_user(demandeur).create({
            "objet": "Huile",
            "line_ids": [(0, 0, {"product_id": article.id, "quantite": 50})],
        })
        with self.assertRaises(AccessError):
            demande.write({"state": "traitee"})
        demande.action_envoyer()
        self.assertEqual(demande.state, "envoyee")
        with self.assertRaises(AccessError):
            demande.write({"objet": "modifié"})
        with self.assertRaises(AccessError):
            demande.line_ids.write({"quantite": 99})
        with self.assertRaises(AccessError):
            demande.action_creer_demandes_prix()
        self.assertFalse(self.env["achat.demande"].with_user(autre).search([]))

        cote_acheteur = demande.with_user(acheteur)
        cote_acheteur.fournisseur_ids = fournisseurs
        cote_acheteur.action_creer_demandes_prix()
        self.assertEqual(cote_acheteur.order_count, 2)
        cote_acheteur.order_ids[0].button_confirm()
        self.assertEqual(demande.state, "traitee")
