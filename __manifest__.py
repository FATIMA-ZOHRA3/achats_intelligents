{
    "name": "Achats intelligents",
    "version": "16.0.1.0.0",
    "category": "Inventory/Purchase",
    "summary": "Demandes d'achat internes et demandes de prix",
    "depends": ["purchase_stock", "account"],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "security/rules.xml",
        "data/sequence.xml",
        "views/demande_views.xml",
        "views/purchase_views.xml",
    ],
    "application": True,
    "license": "LGPL-3",
}
