-- Annulation des clés chiffrées (https://github.com/dascritch/machincast/issues/1156) : une base d'avant ne saurait pas les
-- lire, elles sont effacées, et les comptes restent.

ALTER TABLE api_users DROP CONSTRAINT api_users_totp_secret_encrypted;
UPDATE api_users SET totp_secret = NULL WHERE totp_secret IS NOT NULL;
ALTER TABLE api_users ADD CONSTRAINT api_users_totp_secret_check CHECK (totp_secret ~ '^[A-Z2-7]{32}$');
