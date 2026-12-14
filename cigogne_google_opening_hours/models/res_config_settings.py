# Copyright 2026 La cigogne - Bar à jeux
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0)

from odoo import fields, models

PARAM_PREFIX = "cigogne_google_opening_hours."


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    google_opening_hours_mode = fields.Selection(
        selection=[
            ("off", "Disabled"),
            ("dry_run", "Dry run (log the payload only)"),
            ("live", "Live"),
        ],
        string="Synchronisation Mode",
        default="off",
        config_parameter=PARAM_PREFIX + "mode",
    )
    google_opening_hours_calendar_id = fields.Many2one(
        comodel_name="resource.calendar",
        string="Reference Calendar",
        config_parameter=PARAM_PREFIX + "calendar_id",
        help="Standard opening hours. Global time off of this calendar are "
        "published as special hours.",
    )
    google_opening_hours_location_id = fields.Char(
        string="Google Location",
        config_parameter=PARAM_PREFIX + "location_id",
        help="Google location identifier, e.g. locations/1234567890.",
    )
    google_opening_hours_client_id = fields.Char(
        string="OAuth Client ID",
        config_parameter=PARAM_PREFIX + "client_id",
    )
    google_opening_hours_client_secret = fields.Char(
        string="OAuth Client Secret",
        config_parameter=PARAM_PREFIX + "client_secret",
    )
    google_opening_hours_refresh_token = fields.Char(
        string="OAuth Refresh Token",
        config_parameter=PARAM_PREFIX + "refresh_token",
    )

    def action_google_opening_hours_sync(self):
        """Run the synchronisation immediately with the saved settings."""
        self.env["google.opening.hours"].cron_sync_opening_hours()
