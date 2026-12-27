-- La clé de l'application d'authentification d'un compte, chiffrée (https://github.com/dascritch/machincast/issues/1156)
-- par pgcrypto avec la clé parameters.key de machincast.toml, puis mise en texte ASCII (armor).
--
-- Une migration n'a pas parameters.key : elle ne peut pas chiffrer les clés déjà en base, et les efface. Les comptes
-- restent ; leur application se règle de nouveau dans l'onglet « API ».

ALTER TABLE api_users DROP CONSTRAINT api_users_totp_secret_check;
UPDATE api_users SET totp_secret = NULL WHERE totp_secret IS NOT NULL;
ALTER TABLE api_users ADD CONSTRAINT api_users_totp_secret_encrypted
	CHECK (totp_secret LIKE '-----BEGIN PGP MESSAGE-----%');
