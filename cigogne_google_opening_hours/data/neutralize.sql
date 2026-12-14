-- Prevent a restored database from overwriting the live Google listing.
UPDATE ir_config_parameter
   SET value = 'off'
 WHERE key = 'cigogne_google_opening_hours.mode';

DELETE FROM ir_config_parameter
 WHERE key IN (
    'cigogne_google_opening_hours.client_secret',
    'cigogne_google_opening_hours.refresh_token',
    'cigogne_google_opening_hours.payload_hash'
 );
