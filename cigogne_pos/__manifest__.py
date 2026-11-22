# Copyright 2026 La cigogne - Bar à jeux
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0)

{
    "name": "Point of Sale",
    "summary": "Small improvements to the point of sale",
    "version": "18.0.1.0.1",
    "development_status": "Beta",
    "category": "Point of Sale",
    "website": "https://github.com/cigogne-jeux/cigogne-odoo-addons",
    "author": "La Cigogne - Bar à jeux",
    "maintainers": ["jguenat"],
    "license": "AGPL-3",
    "depends": [
        "point_of_sale",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "cigogne_pos/static/src/js/**/*",
            "cigogne_pos/static/src/xml/**/*",
        ],
    },
}
