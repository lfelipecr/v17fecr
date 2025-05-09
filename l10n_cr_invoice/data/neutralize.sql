-- update environment
UPDATE cr_ce_setting
   SET environment = 'api-stag';

UPDATE res_company
   SET l10n_cr_test_env = true;
