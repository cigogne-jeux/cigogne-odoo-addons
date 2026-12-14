# Copyright 2026 La cigogne - Bar à jeux
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0)

{
    "name": "Google Opening Hours",
    "summary": "Publish the effective opening hours on Google Business Profile",
    "version": "18.0.1.0.0",
    "development_status": "Alpha",
    "category": "Uncategorized",
    "website": "https://github.com/cigogne-jeux/cigogne-odoo-addons",
    "author": "La Cigogne - Bar à jeux",
    "maintainers": ["jguenat", "i0np"],
    "license": "AGPL-3",
    "depends": [
        "cigogne_planning",
        "resource",
    ],
    "external_dependencies": {"python": ["pytz", "requests"]},
    "data": [
        "data/ir_cron.xml",
        "views/res_config_settings.xml",
    ],
}
