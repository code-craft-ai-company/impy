# Impy: the tables of CPython's Lib/locale.py and Lib/encodings/aliases.py, which lib/locale.py loads when it needs them.

locale_encoding_alias = {
    # Mappings for non-standard encoding names used in locale names
    '437':                          'C',
    'c':                            'C',
    'en':                           'ISO8859-1',
    'jis':                          'JIS7',
    'jis7':                         'JIS7',
    'ajec':                         'eucJP',
    'koi8c':                        'KOI8-C',
    'microsoftcp1251':              'CP1251',
    'microsoftcp1255':              'CP1255',
    'microsoftcp1256':              'CP1256',
    '88591':                        'ISO8859-1',
    '88592':                        'ISO8859-2',
    '88595':                        'ISO8859-5',
    '885915':                       'ISO8859-15',
    # Mappings from Python codec names to C lib encoding names
    'ascii':                        'ISO8859-1',
    'latin_1':                      'ISO8859-1',
    'iso8859_1':                    'ISO8859-1',
    'iso8859_10':                   'ISO8859-10',
    'iso8859_11':                   'ISO8859-11',
    'iso8859_13':                   'ISO8859-13',
    'iso8859_14':                   'ISO8859-14',
    'iso8859_15':                   'ISO8859-15',
    'iso8859_16':                   'ISO8859-16',
    'iso8859_2':                    'ISO8859-2',
    'iso8859_3':                    'ISO8859-3',
    'iso8859_4':                    'ISO8859-4',
    'iso8859_5':                    'ISO8859-5',
    'iso8859_6':                    'ISO8859-6',
    'iso8859_7':                    'ISO8859-7',
    'iso8859_8':                    'ISO8859-8',
    'iso8859_9':                    'ISO8859-9',
    'iso2022_jp':                   'JIS7',
    'shift_jis':                    'SJIS',
    'tactis':                       'TACTIS',
    'euc_jp':                       'eucJP',
    'euc_kr':                       'eucKR',
    'utf_8':                        'UTF-8',
    'koi8_r':                       'KOI8-R',
    'koi8_t':                       'KOI8-T',
    'koi8_u':                       'KOI8-U',
    'kz1048':                       'RK1048',
    'cp1251':                       'CP1251',
    'cp1255':                       'CP1255',
    'cp1256':                       'CP1256',
    # XXX This list is still incomplete. If you know more
    # mappings, please file a bug report. Thanks.
}
for k, v in sorted(locale_encoding_alias.items()):
    k = k.replace('_', '')
    locale_encoding_alias.setdefault(k, v)
del k, v
locale_alias = {
    'a3':                                   'az_AZ.KOI8-C',
    'a3_az':                                'az_AZ.KOI8-C',
    'a3_az.koic':                           'az_AZ.KOI8-C',
    'aa_dj':                                'aa_DJ.ISO8859-1',
    'aa_er':                                'aa_ER.UTF-8',
    'aa_et':                                'aa_ET.UTF-8',
    'af':                                   'af_ZA.ISO8859-1',
    'af_za':                                'af_ZA.ISO8859-1',
    'agr_pe':                               'agr_PE.UTF-8',
    'ak_gh':                                'ak_GH.UTF-8',
    'am':                                   'am_ET.UTF-8',
    'am_et':                                'am_ET.UTF-8',
    'american':                             'en_US.ISO8859-1',
    'an_es':                                'an_ES.ISO8859-15',
    'anp_in':                               'anp_IN.UTF-8',
    'ar':                                   'ar_AA.ISO8859-6',
    'ar_aa':                                'ar_AA.ISO8859-6',
    'ar_ae':                                'ar_AE.ISO8859-6',
    'ar_bh':                                'ar_BH.ISO8859-6',
    'ar_dz':                                'ar_DZ.ISO8859-6',
    'ar_eg':                                'ar_EG.ISO8859-6',
    'ar_in':                                'ar_IN.UTF-8',
    'ar_iq':                                'ar_IQ.ISO8859-6',
    'ar_jo':                                'ar_JO.ISO8859-6',
    'ar_kw':                                'ar_KW.ISO8859-6',
    'ar_lb':                                'ar_LB.ISO8859-6',
    'ar_ly':                                'ar_LY.ISO8859-6',
    'ar_ma':                                'ar_MA.ISO8859-6',
    'ar_om':                                'ar_OM.ISO8859-6',
    'ar_qa':                                'ar_QA.ISO8859-6',
    'ar_sa':                                'ar_SA.ISO8859-6',
    'ar_sd':                                'ar_SD.ISO8859-6',
    'ar_ss':                                'ar_SS.UTF-8',
    'ar_sy':                                'ar_SY.ISO8859-6',
    'ar_tn':                                'ar_TN.ISO8859-6',
    'ar_ye':                                'ar_YE.ISO8859-6',
    'arabic':                               'ar_AA.ISO8859-6',
    'as':                                   'as_IN.UTF-8',
    'as_in':                                'as_IN.UTF-8',
    'ast_es':                               'ast_ES.ISO8859-15',
    'ayc_pe':                               'ayc_PE.UTF-8',
    'az':                                   'az_AZ.ISO8859-9E',
    'az_az':                                'az_AZ.ISO8859-9E',
    'az_az.iso88599e':                      'az_AZ.ISO8859-9E',
    'az_ir':                                'az_IR.UTF-8',
    'be':                                   'be_BY.CP1251',
    'be@latin':                             'be_BY.UTF-8@latin',
    'be_bg.utf8':                           'bg_BG.UTF-8',
    'be_by':                                'be_BY.CP1251',
    'be_by@latin':                          'be_BY.UTF-8@latin',
    'bem_zm':                               'bem_ZM.UTF-8',
    'ber_dz':                               'ber_DZ.UTF-8',
    'ber_ma':                               'ber_MA.UTF-8',
    'bg':                                   'bg_BG.CP1251',
    'bg_bg':                                'bg_BG.CP1251',
    'bhb_in.utf8':                          'bhb_IN.UTF-8',
    'bho_in':                               'bho_IN.UTF-8',
    'bho_np':                               'bho_NP.UTF-8',
    'bi_vu':                                'bi_VU.UTF-8',
    'bn_bd':                                'bn_BD.UTF-8',
    'bn_in':                                'bn_IN.UTF-8',
    'bo_cn':                                'bo_CN.UTF-8',
    'bo_in':                                'bo_IN.UTF-8',
    'bokmal':                               'nb_NO.ISO8859-1',
    'bokm\xe5l':                            'nb_NO.ISO8859-1',
    'br':                                   'br_FR.ISO8859-1',
    'br_fr':                                'br_FR.ISO8859-1',
    'brx_in':                               'brx_IN.UTF-8',
    'bs':                                   'bs_BA.ISO8859-2',
    'bs_ba':                                'bs_BA.ISO8859-2',
    'bulgarian':                            'bg_BG.CP1251',
    'byn_er':                               'byn_ER.UTF-8',
    'c':                                    'C',
    'c-french':                             'fr_CA.ISO8859-1',
    'c.ascii':                              'C',
    'c.en':                                 'C',
    'c.iso88591':                           'en_US.ISO8859-1',
    'c_c':                                  'C',
    'c_c.c':                                'C',
    'ca':                                   'ca_ES.ISO8859-1',
    'ca_ad':                                'ca_AD.ISO8859-1',
    'ca_es':                                'ca_ES.ISO8859-1',
    'ca_es@valencia':                       'ca_ES.UTF-8@valencia',
    'ca_fr':                                'ca_FR.ISO8859-1',
    'ca_it':                                'ca_IT.ISO8859-1',
    'catalan':                              'ca_ES.ISO8859-1',
    'ce_ru':                                'ce_RU.UTF-8',
    'cextend':                              'en_US.ISO8859-1',
    'chinese-s':                            'zh_CN.eucCN',
    'chinese-t':                            'zh_TW.eucTW',
    'chr_us':                               'chr_US.UTF-8',
    'ckb_iq':                               'ckb_IQ.UTF-8',
    'cmn_tw':                               'cmn_TW.UTF-8',
    'crh_ru':                               'crh_RU.UTF-8',
    'crh_ua':                               'crh_UA.UTF-8',
    'croatian':                             'hr_HR.ISO8859-2',
    'cs':                                   'cs_CZ.ISO8859-2',
    'cs_cs':                                'cs_CZ.ISO8859-2',
    'cs_cz':                                'cs_CZ.ISO8859-2',
    'csb_pl':                               'csb_PL.UTF-8',
    'cv_ru':                                'cv_RU.UTF-8',
    'cy':                                   'cy_GB.ISO8859-1',
    'cy_gb':                                'cy_GB.ISO8859-1',
    'cz':                                   'cs_CZ.ISO8859-2',
    'cz_cz':                                'cs_CZ.ISO8859-2',
    'czech':                                'cs_CZ.ISO8859-2',
    'da':                                   'da_DK.ISO8859-1',
    'da_dk':                                'da_DK.ISO8859-1',
    'danish':                               'da_DK.ISO8859-1',
    'dansk':                                'da_DK.ISO8859-1',
    'de':                                   'de_DE.ISO8859-1',
    'de_at':                                'de_AT.ISO8859-1',
    'de_be':                                'de_BE.ISO8859-1',
    'de_ch':                                'de_CH.ISO8859-1',
    'de_de':                                'de_DE.ISO8859-1',
    'de_it':                                'de_IT.UTF-8',
    'de_li':                                'de_LI.ISO8859-1',
    'de_lu':                                'de_LU.ISO8859-1',
    'deutsch':                              'de_DE.ISO8859-1',
    'doi_in':                               'doi_IN.UTF-8',
    'dsb_de':                               'dsb_DE.UTF-8',
    'dutch':                                'nl_NL.ISO8859-1',
    'dutch.iso88591':                       'nl_BE.ISO8859-1',
    'dv_mv':                                'dv_MV.UTF-8',
    'dz_bt':                                'dz_BT.UTF-8',
    'ee':                                   'ee_EE.ISO8859-4',
    'ee_ee':                                'ee_EE.ISO8859-4',
    'eesti':                                'et_EE.ISO8859-1',
    'el':                                   'el_GR.ISO8859-7',
    'el_cy':                                'el_CY.ISO8859-7',
    'el_gr':                                'el_GR.ISO8859-7',
    'en':                                   'en_US.ISO8859-1',
    'en_ag':                                'en_AG.UTF-8',
    'en_au':                                'en_AU.ISO8859-1',
    'en_be':                                'en_BE.ISO8859-1',
    'en_bw':                                'en_BW.ISO8859-1',
    'en_ca':                                'en_CA.ISO8859-1',
    'en_dk':                                'en_DK.ISO8859-1',
    'en_dl.utf8':                           'en_DL.UTF-8',
    'en_gb':                                'en_GB.ISO8859-1',
    'en_hk':                                'en_HK.ISO8859-1',
    'en_ie':                                'en_IE.ISO8859-1',
    'en_il':                                'en_IL.ISO8859-1',
    'en_in':                                'en_IN.ISO8859-1',
    'en_ng':                                'en_NG.UTF-8',
    'en_nz':                                'en_NZ.ISO8859-1',
    'en_ph':                                'en_PH.ISO8859-1',
    'en_sc.utf8':                           'en_SC.UTF-8',
    'en_sg':                                'en_SG.ISO8859-1',
    'en_uk':                                'en_GB.ISO8859-1',
    'en_us':                                'en_US.ISO8859-1',
    'en_us@euro@euro':                      'en_US.ISO8859-15',
    'en_za':                                'en_ZA.ISO8859-1',
    'en_zm':                                'en_ZM.UTF-8',
    'en_zw':                                'en_ZW.ISO8859-1',
    'en_zw.utf8':                           'en_ZS.UTF-8',
    'eng_gb':                               'en_GB.ISO8859-1',
    'english':                              'en_EN.ISO8859-1',
    'english_uk':                           'en_GB.ISO8859-1',
    'english_united-states':                'en_US.ISO8859-1',
    'english_united-states.437':            'C',
    'english_us':                           'en_US.ISO8859-1',
    'eo':                                   'eo_XX.ISO8859-3',
    'eo.utf8':                              'eo.UTF-8',
    'eo_eo':                                'eo_EO.ISO8859-3',
    'eo_us.utf8':                           'eo_US.UTF-8',
    'eo_xx':                                'eo_XX.ISO8859-3',
    'es':                                   'es_ES.ISO8859-1',
    'es_ar':                                'es_AR.ISO8859-1',
    'es_bo':                                'es_BO.ISO8859-1',
    'es_cl':                                'es_CL.ISO8859-1',
    'es_co':                                'es_CO.ISO8859-1',
    'es_cr':                                'es_CR.ISO8859-1',
    'es_cu':                                'es_CU.ISO8859-1',
    'es_do':                                'es_DO.ISO8859-1',
    'es_ec':                                'es_EC.ISO8859-1',
    'es_es':                                'es_ES.ISO8859-1',
    'es_gt':                                'es_GT.ISO8859-1',
    'es_hn':                                'es_HN.ISO8859-1',
    'es_mx':                                'es_MX.ISO8859-1',
    'es_ni':                                'es_NI.ISO8859-1',
    'es_pa':                                'es_PA.ISO8859-1',
    'es_pe':                                'es_PE.ISO8859-1',
    'es_pr':                                'es_PR.ISO8859-1',
    'es_py':                                'es_PY.ISO8859-1',
    'es_sv':                                'es_SV.ISO8859-1',
    'es_us':                                'es_US.ISO8859-1',
    'es_uy':                                'es_UY.ISO8859-1',
    'es_ve':                                'es_VE.ISO8859-1',
    'estonian':                             'et_EE.ISO8859-1',
    'et':                                   'et_EE.ISO8859-15',
    'et_ee':                                'et_EE.ISO8859-15',
    'eu':                                   'eu_ES.ISO8859-1',
    'eu_es':                                'eu_ES.ISO8859-1',
    'eu_fr':                                'eu_FR.ISO8859-1',
    'fa':                                   'fa_IR.UTF-8',
    'fa_ir':                                'fa_IR.UTF-8',
    'fa_ir.isiri3342':                      'fa_IR.ISIRI-3342',
    'ff_sn':                                'ff_SN.UTF-8',
    'fi':                                   'fi_FI.ISO8859-15',
    'fi_fi':                                'fi_FI.ISO8859-15',
    'fil_ph':                               'fil_PH.UTF-8',
    'finnish':                              'fi_FI.ISO8859-1',
    'fo':                                   'fo_FO.ISO8859-1',
    'fo_fo':                                'fo_FO.ISO8859-1',
    'fr':                                   'fr_FR.ISO8859-1',
    'fr_be':                                'fr_BE.ISO8859-1',
    'fr_ca':                                'fr_CA.ISO8859-1',
    'fr_ch':                                'fr_CH.ISO8859-1',
    'fr_fr':                                'fr_FR.ISO8859-1',
    'fr_lu':                                'fr_LU.ISO8859-1',
    'fran\xe7ais':                          'fr_FR.ISO8859-1',
    'fre_fr':                               'fr_FR.ISO8859-1',
    'french':                               'fr_FR.ISO8859-1',
    'french.iso88591':                      'fr_CH.ISO8859-1',
    'french_france':                        'fr_FR.ISO8859-1',
    'fur_it':                               'fur_IT.UTF-8',
    'fy_de':                                'fy_DE.UTF-8',
    'fy_nl':                                'fy_NL.UTF-8',
    'ga':                                   'ga_IE.ISO8859-1',
    'ga_ie':                                'ga_IE.ISO8859-1',
    'galego':                               'gl_ES.ISO8859-1',
    'galician':                             'gl_ES.ISO8859-1',
    'gbm_in':                               'gbm_IN.UTF-8',
    'gd':                                   'gd_GB.ISO8859-1',
    'gd_gb':                                'gd_GB.ISO8859-1',
    'ger_de':                               'de_DE.ISO8859-1',
    'german':                               'de_DE.ISO8859-1',
    'german.iso88591':                      'de_CH.ISO8859-1',
    'german_germany':                       'de_DE.ISO8859-1',
    'gez_er':                               'gez_ER.UTF-8',
    'gez_et':                               'gez_ET.UTF-8',
    'gl':                                   'gl_ES.ISO8859-1',
    'gl_es':                                'gl_ES.ISO8859-1',
    'greek':                                'el_GR.ISO8859-7',
    'gu_in':                                'gu_IN.UTF-8',
    'gv':                                   'gv_GB.ISO8859-1',
    'gv_gb':                                'gv_GB.ISO8859-1',
    'ha_ng':                                'ha_NG.UTF-8',
    'hak_tw':                               'hak_TW.UTF-8',
    'he':                                   'he_IL.ISO8859-8',
    'he_il':                                'he_IL.ISO8859-8',
    'hebrew':                               'he_IL.ISO8859-8',
    'hi':                                   'hi_IN.ISCII-DEV',
    'hi_in':                                'hi_IN.ISCII-DEV',
    'hi_in.isciidev':                       'hi_IN.ISCII-DEV',
    'hif_fj':                               'hif_FJ.UTF-8',
    'hne':                                  'hne_IN.UTF-8',
    'hne_in':                               'hne_IN.UTF-8',
    'hr':                                   'hr_HR.ISO8859-2',
    'hr_hr':                                'hr_HR.ISO8859-2',
    'hrvatski':                             'hr_HR.ISO8859-2',
    'hsb_de':                               'hsb_DE.ISO8859-2',
    'ht_ht':                                'ht_HT.UTF-8',
    'hu':                                   'hu_HU.ISO8859-2',
    'hu_hu':                                'hu_HU.ISO8859-2',
    'hungarian':                            'hu_HU.ISO8859-2',
    'hy_am':                                'hy_AM.UTF-8',
    'hy_am.armscii8':                       'hy_AM.ARMSCII_8',
    'ia':                                   'ia.UTF-8',
    'ia_fr':                                'ia_FR.UTF-8',
    'icelandic':                            'is_IS.ISO8859-1',
    'id':                                   'id_ID.ISO8859-1',
    'id_id':                                'id_ID.ISO8859-1',
    'ie':                                   'ie.UTF-8',
    'ig_ng':                                'ig_NG.UTF-8',
    'ik_ca':                                'ik_CA.UTF-8',
    'in':                                   'id_ID.ISO8859-1',
    'in_id':                                'id_ID.ISO8859-1',
    'is':                                   'is_IS.ISO8859-1',
    'is_is':                                'is_IS.ISO8859-1',
    'iso-8859-1':                           'en_US.ISO8859-1',
    'iso-8859-15':                          'en_US.ISO8859-15',
    'iso8859-1':                            'en_US.ISO8859-1',
    'iso8859-15':                           'en_US.ISO8859-15',
    'iso_8859_1':                           'en_US.ISO8859-1',
    'iso_8859_15':                          'en_US.ISO8859-15',
    'it':                                   'it_IT.ISO8859-1',
    'it_ch':                                'it_CH.ISO8859-1',
    'it_it':                                'it_IT.ISO8859-1',
    'italian':                              'it_IT.ISO8859-1',
    'iu':                                   'iu_CA.NUNACOM-8',
    'iu_ca':                                'iu_CA.NUNACOM-8',
    'iu_ca.nunacom8':                       'iu_CA.NUNACOM-8',
    'iw':                                   'he_IL.ISO8859-8',
    'iw_il':                                'he_IL.ISO8859-8',
    'iw_il.utf8':                           'iw_IL.UTF-8',
    'ja':                                   'ja_JP.eucJP',
    'ja_jp':                                'ja_JP.eucJP',
    'ja_jp.euc':                            'ja_JP.eucJP',
    'ja_jp.mscode':                         'ja_JP.SJIS',
    'ja_jp.pck':                            'ja_JP.SJIS',
    'japan':                                'ja_JP.eucJP',
    'japanese':                             'ja_JP.eucJP',
    'japanese-euc':                         'ja_JP.eucJP',
    'japanese.euc':                         'ja_JP.eucJP',
    'jp_jp':                                'ja_JP.eucJP',
    'ka':                                   'ka_GE.GEORGIAN-ACADEMY',
    'ka_ge':                                'ka_GE.GEORGIAN-ACADEMY',
    'ka_ge.georgianacademy':                'ka_GE.GEORGIAN-ACADEMY',
    'ka_ge.georgianps':                     'ka_GE.GEORGIAN-PS',
    'ka_ge.georgianrs':                     'ka_GE.GEORGIAN-ACADEMY',
    'kab_dz':                               'kab_DZ.UTF-8',
    'kk_kz':                                'kk_KZ.ptcp154',
    'kl':                                   'kl_GL.ISO8859-1',
    'kl_gl':                                'kl_GL.ISO8859-1',
    'km_kh':                                'km_KH.UTF-8',
    'kn':                                   'kn_IN.UTF-8',
    'kn_in':                                'kn_IN.UTF-8',
    'ko':                                   'ko_KR.eucKR',
    'ko_kr':                                'ko_KR.eucKR',
    'ko_kr.euc':                            'ko_KR.eucKR',
    'kok_in':                               'kok_IN.UTF-8',
    'korean':                               'ko_KR.eucKR',
    'korean.euc':                           'ko_KR.eucKR',
    'ks':                                   'ks_IN.UTF-8',
    'ks_in':                                'ks_IN.UTF-8',
    'ks_in@devanagari.utf8':                'ks_IN.UTF-8@devanagari',
    'ku_tr':                                'ku_TR.ISO8859-9',
    'kv_ru':                                'kv_RU.UTF-8',
    'kw':                                   'kw_GB.ISO8859-1',
    'kw_gb':                                'kw_GB.ISO8859-1',
    'ky':                                   'ky_KG.UTF-8',
    'ky_kg':                                'ky_KG.UTF-8',
    'lb_lu':                                'lb_LU.UTF-8',
    'lg_ug':                                'lg_UG.ISO8859-10',
    'li_be':                                'li_BE.UTF-8',
    'li_nl':                                'li_NL.UTF-8',
    'lij_it':                               'lij_IT.UTF-8',
    'lithuanian':                           'lt_LT.ISO8859-13',
    'ln_cd':                                'ln_CD.UTF-8',
    'lo':                                   'lo_LA.MULELAO-1',
    'lo_la':                                'lo_LA.MULELAO-1',
    'lo_la.cp1133':                         'lo_LA.IBM-CP1133',
    'lo_la.ibmcp1133':                      'lo_LA.IBM-CP1133',
    'lo_la.mulelao1':                       'lo_LA.MULELAO-1',
    'lt':                                   'lt_LT.ISO8859-13',
    'lt_lt':                                'lt_LT.ISO8859-13',
    'ltg_lv.utf8':                          'ltg_LV.UTF-8',
    'lv':                                   'lv_LV.ISO8859-13',
    'lv_lv':                                'lv_LV.ISO8859-13',
    'lzh_tw':                               'lzh_TW.UTF-8',
    'mag_in':                               'mag_IN.UTF-8',
    'mai':                                  'mai_IN.UTF-8',
    'mai_in':                               'mai_IN.UTF-8',
    'mai_np':                               'mai_NP.UTF-8',
    'mdf_ru':                               'mdf_RU.UTF-8',
    'mfe_mu':                               'mfe_MU.UTF-8',
    'mg_mg':                                'mg_MG.ISO8859-15',
    'mhr_ru':                               'mhr_RU.UTF-8',
    'mi':                                   'mi_NZ.ISO8859-1',
    'mi_nz':                                'mi_NZ.ISO8859-1',
    'miq_ni':                               'miq_NI.UTF-8',
    'mjw_in':                               'mjw_IN.UTF-8',
    'mk':                                   'mk_MK.ISO8859-5',
    'mk_mk':                                'mk_MK.ISO8859-5',
    'ml':                                   'ml_IN.UTF-8',
    'ml_in':                                'ml_IN.UTF-8',
    'mn_mn':                                'mn_MN.UTF-8',
    'mni_in':                               'mni_IN.UTF-8',
    'mnw_mm':                               'mnw_MM.UTF-8',
    'mr':                                   'mr_IN.UTF-8',
    'mr_in':                                'mr_IN.UTF-8',
    'ms':                                   'ms_MY.ISO8859-1',
    'ms_my':                                'ms_MY.ISO8859-1',
    'mt':                                   'mt_MT.ISO8859-3',
    'mt_mt':                                'mt_MT.ISO8859-3',
    'my_mm':                                'my_MM.UTF-8',
    'nan_tw':                               'nan_TW.UTF-8',
    'nb':                                   'nb_NO.ISO8859-1',
    'nb_no':                                'nb_NO.ISO8859-1',
    'nds_de':                               'nds_DE.UTF-8',
    'nds_nl':                               'nds_NL.UTF-8',
    'ne_np':                                'ne_NP.UTF-8',
    'nhn_mx':                               'nhn_MX.UTF-8',
    'niu_nu':                               'niu_NU.UTF-8',
    'niu_nz':                               'niu_NZ.UTF-8',
    'nl':                                   'nl_NL.ISO8859-1',
    'nl_aw':                                'nl_AW.UTF-8',
    'nl_be':                                'nl_BE.ISO8859-1',
    'nl_nl':                                'nl_NL.ISO8859-1',
    'nn':                                   'nn_NO.ISO8859-1',
    'nn_no':                                'nn_NO.ISO8859-1',
    'no':                                   'no_NO.ISO8859-1',
    'no@nynorsk':                           'ny_NO.ISO8859-1',
    'no_no':                                'no_NO.ISO8859-1',
    'no_no.iso88591@bokmal':                'no_NO.ISO8859-1',
    'no_no.iso88591@nynorsk':               'no_NO.ISO8859-1',
    'norwegian':                            'no_NO.ISO8859-1',
    'nr':                                   'nr_ZA.ISO8859-1',
    'nr_za':                                'nr_ZA.ISO8859-1',
    'nso':                                  'nso_ZA.ISO8859-15',
    'nso_za':                               'nso_ZA.ISO8859-15',
    'ny':                                   'ny_NO.ISO8859-1',
    'ny_no':                                'ny_NO.ISO8859-1',
    'nynorsk':                              'nn_NO.ISO8859-1',
    'oc':                                   'oc_FR.ISO8859-1',
    'oc_fr':                                'oc_FR.ISO8859-1',
    'om_et':                                'om_ET.UTF-8',
    'om_ke':                                'om_KE.ISO8859-1',
    'or':                                   'or_IN.UTF-8',
    'or_in':                                'or_IN.UTF-8',
    'os_ru':                                'os_RU.UTF-8',
    'pa':                                   'pa_IN.UTF-8',
    'pa_in':                                'pa_IN.UTF-8',
    'pa_pk':                                'pa_PK.UTF-8',
    'pap_an':                               'pap_AN.UTF-8',
    'pap_aw':                               'pap_AW.UTF-8',
    'pap_cw':                               'pap_CW.UTF-8',
    'pd':                                   'pd_US.ISO8859-1',
    'pd_de':                                'pd_DE.ISO8859-1',
    'pd_us':                                'pd_US.ISO8859-1',
    'ph':                                   'ph_PH.ISO8859-1',
    'ph_ph':                                'ph_PH.ISO8859-1',
    'pl':                                   'pl_PL.ISO8859-2',
    'pl_pl':                                'pl_PL.ISO8859-2',
    'polish':                               'pl_PL.ISO8859-2',
    'portuguese':                           'pt_PT.ISO8859-1',
    'portuguese_brazil':                    'pt_BR.ISO8859-1',
    'posix':                                'C',
    'posix-utf2':                           'C',
    'pp':                                   'pp_AN.ISO8859-1',
    'pp_an':                                'pp_AN.ISO8859-1',
    'ps_af':                                'ps_AF.UTF-8',
    'pt':                                   'pt_PT.ISO8859-1',
    'pt_br':                                'pt_BR.ISO8859-1',
    'pt_pt':                                'pt_PT.ISO8859-1',
    'quz_pe':                               'quz_PE.UTF-8',
    'raj_in':                               'raj_IN.UTF-8',
    'rif_ma':                               'rif_MA.UTF-8',
    'ro':                                   'ro_RO.ISO8859-2',
    'ro_ro':                                'ro_RO.ISO8859-2',
    'romanian':                             'ro_RO.ISO8859-2',
    'ru':                                   'ru_RU.UTF-8',
    'ru_ru':                                'ru_RU.UTF-8',
    'ru_ua':                                'ru_UA.KOI8-U',
    'rumanian':                             'ro_RO.ISO8859-2',
    'russian':                              'ru_RU.ISO8859-5',
    'rw':                                   'rw_RW.ISO8859-1',
    'rw_rw':                                'rw_RW.ISO8859-1',
    'sa_in':                                'sa_IN.UTF-8',
    'sah_ru':                               'sah_RU.UTF-8',
    'sat_in':                               'sat_IN.UTF-8',
    'sc_it':                                'sc_IT.UTF-8',
    'scn_it':                               'scn_IT.UTF-8',
    'sd':                                   'sd_IN.UTF-8',
    'sd_in':                                'sd_IN.UTF-8',
    'sd_in@devanagari.utf8':                'sd_IN.UTF-8@devanagari',
    'sd_pk':                                'sd_PK.UTF-8',
    'se_no':                                'se_NO.UTF-8',
    'serbocroatian':                        'sr_RS.UTF-8@latin',
    'sgs_lt':                               'sgs_LT.UTF-8',
    'sh':                                   'sr_RS.UTF-8@latin',
    'sh_ba.iso88592@bosnia':                'sr_CS.ISO8859-2',
    'sh_hr':                                'sh_HR.ISO8859-2',
    'sh_hr.iso88592':                       'hr_HR.ISO8859-2',
    'sh_sp':                                'sr_CS.ISO8859-2',
    'sh_yu':                                'sr_RS.UTF-8@latin',
    'shn_mm':                               'shn_MM.UTF-8',
    'shs_ca':                               'shs_CA.UTF-8',
    'si':                                   'si_LK.UTF-8',
    'si_lk':                                'si_LK.UTF-8',
    'sid_et':                               'sid_ET.UTF-8',
    'sinhala':                              'si_LK.UTF-8',
    'sk':                                   'sk_SK.ISO8859-2',
    'sk_sk':                                'sk_SK.ISO8859-2',
    'sl':                                   'sl_SI.ISO8859-2',
    'sl_cs':                                'sl_CS.ISO8859-2',
    'sl_si':                                'sl_SI.ISO8859-2',
    'slovak':                               'sk_SK.ISO8859-2',
    'slovene':                              'sl_SI.ISO8859-2',
    'slovenian':                            'sl_SI.ISO8859-2',
    'sm_ws':                                'sm_WS.UTF-8',
    'so_dj':                                'so_DJ.ISO8859-1',
    'so_et':                                'so_ET.UTF-8',
    'so_ke':                                'so_KE.ISO8859-1',
    'so_so':                                'so_SO.ISO8859-1',
    'sp':                                   'sr_CS.ISO8859-5',
    'sp_yu':                                'sr_CS.ISO8859-5',
    'spanish':                              'es_ES.ISO8859-1',
    'spanish_spain':                        'es_ES.ISO8859-1',
    'sq':                                   'sq_AL.ISO8859-2',
    'sq_al':                                'sq_AL.ISO8859-2',
    'sq_mk':                                'sq_MK.UTF-8',
    'sr':                                   'sr_RS.UTF-8',
    'sr@cyrillic':                          'sr_RS.UTF-8',
    'sr@latn':                              'sr_RS.UTF-8@latin',
    'sr_cs':                                'sr_CS.UTF-8',
    'sr_cs.iso88592@latn':                  'sr_CS.ISO8859-2',
    'sr_cs@latn':                           'sr_CS.UTF-8@latin',
    'sr_me':                                'sr_ME.UTF-8',
    'sr_rs':                                'sr_RS.UTF-8',
    'sr_rs@latn':                           'sr_RS.UTF-8@latin',
    'sr_sp':                                'sr_CS.ISO8859-2',
    'sr_yu':                                'sr_RS.UTF-8@latin',
    'sr_yu.cp1251@cyrillic':                'sr_CS.CP1251',
    'sr_yu.iso88592':                       'sr_CS.ISO8859-2',
    'sr_yu.iso88595':                       'sr_CS.ISO8859-5',
    'sr_yu.iso88595@cyrillic':              'sr_CS.ISO8859-5',
    'sr_yu.microsoftcp1251@cyrillic':       'sr_CS.CP1251',
    'sr_yu.utf8':                           'sr_RS.UTF-8',
    'sr_yu.utf8@cyrillic':                  'sr_RS.UTF-8',
    'sr_yu@cyrillic':                       'sr_RS.UTF-8',
    'ss':                                   'ss_ZA.ISO8859-1',
    'ss_za':                                'ss_ZA.ISO8859-1',
    'ssy_er':                               'ssy_ER.UTF-8',
    'st':                                   'st_ZA.ISO8859-1',
    'st_za':                                'st_ZA.ISO8859-1',
    'su_id':                                'su_ID.UTF-8',
    'sv':                                   'sv_SE.ISO8859-1',
    'sv_fi':                                'sv_FI.ISO8859-1',
    'sv_se':                                'sv_SE.ISO8859-1',
    'sw_ke':                                'sw_KE.UTF-8',
    'sw_tz':                                'sw_TZ.UTF-8',
    'swedish':                              'sv_SE.ISO8859-1',
    'syr':                                  'syr.UTF-8',
    'szl_pl':                               'szl_PL.UTF-8',
    'ta':                                   'ta_IN.TSCII-0',
    'ta_in':                                'ta_IN.TSCII-0',
    'ta_in.tscii':                          'ta_IN.TSCII-0',
    'ta_in.tscii0':                         'ta_IN.TSCII-0',
    'ta_lk':                                'ta_LK.UTF-8',
    'tcy_in.utf8':                          'tcy_IN.UTF-8',
    'te':                                   'te_IN.UTF-8',
    'te_in':                                'te_IN.UTF-8',
    'tg':                                   'tg_TJ.KOI8-C',
    'tg_tj':                                'tg_TJ.KOI8-C',
    'th':                                   'th_TH.ISO8859-11',
    'th_th':                                'th_TH.ISO8859-11',
    'th_th.tactis':                         'th_TH.TIS620',
    'th_th.tis620':                         'th_TH.TIS620',
    'thai':                                 'th_TH.ISO8859-11',
    'the_np':                               'the_NP.UTF-8',
    'ti_er':                                'ti_ER.UTF-8',
    'ti_et':                                'ti_ET.UTF-8',
    'tig_er':                               'tig_ER.UTF-8',
    'tk_tm':                                'tk_TM.UTF-8',
    'tl':                                   'tl_PH.ISO8859-1',
    'tl_ph':                                'tl_PH.ISO8859-1',
    'tn':                                   'tn_ZA.ISO8859-15',
    'tn_za':                                'tn_ZA.ISO8859-15',
    'to_to':                                'to_TO.UTF-8',
    'tok':                                  'tok.UTF-8',
    'tpi_pg':                               'tpi_PG.UTF-8',
    'tr':                                   'tr_TR.ISO8859-9',
    'tr_cy':                                'tr_CY.ISO8859-9',
    'tr_tr':                                'tr_TR.ISO8859-9',
    'ts':                                   'ts_ZA.ISO8859-1',
    'ts_za':                                'ts_ZA.ISO8859-1',
    'tt':                                   'tt_RU.TATAR-CYR',
    'tt_ru':                                'tt_RU.TATAR-CYR',
    'tt_ru.tatarcyr':                       'tt_RU.TATAR-CYR',
    'tt_ru@iqtelif':                        'tt_RU.UTF-8@iqtelif',
    'turkish':                              'tr_TR.ISO8859-9',
    'ug_cn':                                'ug_CN.UTF-8',
    'uk':                                   'uk_UA.KOI8-U',
    'uk_ua':                                'uk_UA.KOI8-U',
    'univ.utf8':                            'en_US.UTF-8',
    'universal.utf8@ucs4':                  'en_US.UTF-8',
    'unm_us':                               'unm_US.UTF-8',
    'ur':                                   'ur_PK.CP1256',
    'ur_in':                                'ur_IN.UTF-8',
    'ur_pk':                                'ur_PK.CP1256',
    'uz':                                   'uz_UZ.UTF-8',
    'uz_uz':                                'uz_UZ.UTF-8',
    've':                                   've_ZA.UTF-8',
    've_za':                                've_ZA.UTF-8',
    'vi':                                   'vi_VN.TCVN',
    'vi_vn':                                'vi_VN.TCVN',
    'vi_vn.tcvn':                           'vi_VN.TCVN',
    'vi_vn.tcvn5712':                       'vi_VN.TCVN',
    'vi_vn.viscii':                         'vi_VN.VISCII',
    'vi_vn.viscii111':                      'vi_VN.VISCII',
    'wa':                                   'wa_BE.ISO8859-1',
    'wa_be':                                'wa_BE.ISO8859-1',
    'wae_ch':                               'wae_CH.UTF-8',
    'wal_et':                               'wal_ET.UTF-8',
    'wo_sn':                                'wo_SN.UTF-8',
    'xh':                                   'xh_ZA.ISO8859-1',
    'xh_za':                                'xh_ZA.ISO8859-1',
    'yi':                                   'yi_US.CP1255',
    'yi_us':                                'yi_US.CP1255',
    'yo_ng':                                'yo_NG.UTF-8',
    'yue_hk':                               'yue_HK.UTF-8',
    'yuw_pg':                               'yuw_PG.UTF-8',
    'zgh_ma':                               'zgh_MA.UTF-8',
    'zh':                                   'zh_CN.eucCN',
    'zh_cn':                                'zh_CN.gb2312',
    'zh_cn.big5':                           'zh_TW.big5',
    'zh_cn.euc':                            'zh_CN.eucCN',
    'zh_hk':                                'zh_HK.big5hkscs',
    'zh_hk.big5hk':                         'zh_HK.big5hkscs',
    'zh_sg':                                'zh_SG.GB2312',
    'zh_sg.gbk':                            'zh_SG.GBK',
    'zh_tw':                                'zh_TW.big5',
    'zh_tw.euc':                            'zh_TW.eucTW',
    'zh_tw.euctw':                          'zh_TW.eucTW',
    'zu':                                   'zu_ZA.ISO8859-1',
    'zu_za':                                'zu_ZA.ISO8859-1',
}
windows_locale = {
    0x0036: "af", # Afrikaans
    0x0436: "af_ZA", # Afrikaans - South Africa
    0x001c: "sq", # Albanian
    0x041c: "sq_AL", # Albanian - Albania
    0x0084: "gsw", # Alsatian
    0x0484: "gsw_FR", # Alsatian - France
    0x005e: "am", # Amharic
    0x045e: "am_ET", # Amharic - Ethiopia
    0x0001: "ar", # Arabic
    0x0401: "ar_SA", # Arabic - Saudi Arabia
    0x0801: "ar_IQ", # Arabic - Iraq
    0x0c01: "ar_EG", # Arabic - Egypt
    0x1001: "ar_LY", # Arabic - Libya
    0x1401: "ar_DZ", # Arabic - Algeria
    0x1801: "ar_MA", # Arabic - Morocco
    0x1c01: "ar_TN", # Arabic - Tunisia
    0x2001: "ar_OM", # Arabic - Oman
    0x2401: "ar_YE", # Arabic - Yemen
    0x2801: "ar_SY", # Arabic - Syria
    0x2c01: "ar_JO", # Arabic - Jordan
    0x3001: "ar_LB", # Arabic - Lebanon
    0x3401: "ar_KW", # Arabic - Kuwait
    0x3801: "ar_AE", # Arabic - U.A.E.
    0x3c01: "ar_BH", # Arabic - Bahrain
    0x4001: "ar_QA", # Arabic - Qatar
    0x002b: "hy", # Armenian
    0x042b: "hy_AM", # Armenian - Armenia
    0x004d: "as", # Assamese
    0x044d: "as_IN", # Assamese - India
    0x002c: "az", # Azerbaijani (Latin)
    0x742c: "az", # Azerbaijani (Cyrillic)
    0x782c: "az", # Azerbaijani (Latin)
    0x042c: "az_AZ", # Azerbaijani (Latin) - Azerbaijan
    0x0045: "bn", # Bangla
    0x0445: "bn_IN", # Bangla - India
    0x0845: "bn_BD", # Bangla - Bangladesh
    0x006d: "ba", # Bashkir
    0x046d: "ba_RU", # Bashkir - Russia
    0x002d: "eu", # Basque
    0x042d: "eu_ES", # Basque - Spain
    0x0023: "be", # Belarusian
    0x0423: "be_BY", # Belarusian - Belarus
    0x641a: "bs", # Bosnian (Cyrillic)
    0x681a: "bs", # Bosnian (Latin)
    0x141a: "bs_BA", # Bosnian (Latin) - Bosnia and Herzegovina
    0x201a: "bs_BA", # Bosnian (Cyrillic) - Bosnia and Herzegovina
    0x781a: "bs", # Bosnian (Latin)
    0x007e: "br", # Breton
    0x047e: "br_FR", # Breton - France
    0x0002: "bg", # Bulgarian
    0x0402: "bg_BG", # Bulgarian - Bulgaria
    0x0055: "my", # Burmese
    0x0455: "my_MM", # Burmese - Myanmar
    0x0003: "ca", # Catalan
    0x0403: "ca_ES", # Catalan - Spain
    0x0803: "ca_ES", # Valencian - Spain
    0x0092: "ku", # Central Kurdish
    0x7c92: "ku", # Central Kurdish
    0x0492: "ku_IQ", # Central Kurdish - Iraq
    0x005c: "chr", # Cherokee
    0x7c5c: "chr", # Cherokee
    0x045c: "chr_US", # Cherokee - United States
    0x0004: "zh", # Chinese (Simplified)
    0x7804: "zh", # Chinese (Simplified)
    0x7c04: "zh", # Chinese (Traditional)
    0x0404: "zh_TW", # Chinese (Traditional) - Taiwan
    0x0804: "zh_CN", # Chinese (Simplified) - People's Republic of China
    0x0c04: "zh_HK", # Chinese (Traditional) - Hong Kong S.A.R.
    0x1004: "zh_SG", # Chinese (Simplified) - Singapore
    0x1404: "zh_MO", # Chinese (Traditional) - Macao S.A.R.
    0x0083: "co", # Corsican
    0x0483: "co_FR", # Corsican - France
    0x001a: "hr", # Croatian
    0x041a: "hr_HR", # Croatian - Croatia
    0x101a: "hr_BA", # Croatian (Latin) - Bosnia and Herzegovina
    0x0005: "cs", # Czech
    0x0405: "cs_CZ", # Czech - Czech Republic
    0x0006: "da", # Danish
    0x0406: "da_DK", # Danish - Denmark
    0x008c: "prs", # Dari
    0x048c: "prs_AF", # Dari - Afghanistan
    0x0065: "dv", # Divehi
    0x0465: "dv_MV", # Divehi - Maldives
    0x0013: "nl", # Dutch
    0x0413: "nl_NL", # Dutch - Netherlands
    0x0813: "nl_BE", # Dutch - Belgium
    0x0c51: "dz_BT", # Dzongkha - Bhutan
    0x0009: "en", # English
    0x0409: "en_US", # English - United States
    0x0809: "en_GB", # English - United Kingdom
    0x0c09: "en_AU", # English - Australia
    0x1009: "en_CA", # English - Canada
    0x1409: "en_NZ", # English - New Zealand
    0x1809: "en_IE", # English - Ireland
    0x1c09: "en_ZA", # English - South Africa
    0x2009: "en_JM", # English - Jamaica
    0x2809: "en_BZ", # English - Belize
    0x2c09: "en_TT", # English - Trinidad and Tobago
    0x3009: "en_ZW", # English - Zimbabwe
    0x3409: "en_PH", # English - Republic of the Philippines
    0x3c09: "en_HK", # English - Hong Kong
    0x4009: "en_IN", # English - India
    0x4409: "en_MY", # English - Malaysia
    0x4809: "en_SG", # English - Singapore
    0x4c09: "en_AE", # English - United Arab Emirates
    0x0025: "et", # Estonian
    0x0425: "et_EE", # Estonian - Estonia
    0x0038: "fo", # Faroese
    0x0438: "fo_FO", # Faroese - Faroe Islands
    0x0064: "fil", # Filipino
    0x0464: "fil_PH", # Filipino - Philippines
    0x000b: "fi", # Finnish
    0x040b: "fi_FI", # Finnish - Finland
    0x000c: "fr", # French
    0x040c: "fr_FR", # French - France
    0x080c: "fr_BE", # French - Belgium
    0x0c0c: "fr_CA", # French - Canada
    0x100c: "fr_CH", # French - Switzerland
    0x140c: "fr_LU", # French - Luxembourg
    0x180c: "fr_MC", # French - Principality of Monaco
    0x1c0c: "fr_029", # French - Caribbean
    0x200c: "fr_RE", # French - Reunion
    0x240c: "fr_CD", # French - Congo, DRC
    0x280c: "fr_SN", # French - Senegal
    0x2c0c: "fr_CM", # French - Cameroon
    0x300c: "fr_CI", # French - Côte d'Ivoire
    0x340c: "fr_ML", # French - Mali
    0x380c: "fr_MA", # French - Morocco
    0x3c0c: "fr_HT", # French - Haiti
    0x0062: "fy", # Frisian
    0x0462: "fy_NL", # Frisian - Netherlands
    0x0067: "ff", # Fulah
    0x7c67: "ff", # Fulah (Latin)
    0x0467: "ff_NG",
    0x0867: "ff_SN", # Fulah - Senegal
    0x0056: "gl", # Galician
    0x0456: "gl_ES", # Galician - Spain
    0x0037: "ka", # Georgian
    0x0437: "ka_GE", # Georgian - Georgia
    0x0007: "de", # German
    0x0407: "de_DE", # German - Germany
    0x0807: "de_CH", # German - Switzerland
    0x0c07: "de_AT", # German - Austria
    0x1007: "de_LU", # German - Luxembourg
    0x1407: "de_LI", # German - Liechtenstein
    0x0008: "el", # Greek
    0x0408: "el_GR", # Greek - Greece
    0x006f: "kl", # Greenlandic
    0x046f: "kl_GL", # Greenlandic - Greenland
    0x0074: "gn", # Guarani
    0x0474: "gn_PY", # Guarani - Paraguay
    0x0047: "gu", # Gujarati
    0x0447: "gu_IN", # Gujarati - India
    0x0068: "ha", # Hausa (Latin)
    0x7c68: "ha", # Hausa (Latin)
    0x0468: "ha_NG", # Hausa (Latin) - Nigeria
    0x0075: "haw", # Hawaiian
    0x0475: "haw_US", # Hawaiian - United States
    0x000d: "he", # Hebrew
    0x040d: "he_IL", # Hebrew - Israel
    0x0039: "hi", # Hindi
    0x0439: "hi_IN", # Hindi - India
    0x000e: "hu", # Hungarian
    0x040e: "hu_HU", # Hungarian - Hungary
    0x000f: "is", # Icelandic
    0x040f: "is_IS", # Icelandic - Iceland
    0x0070: "ig", # Igbo
    0x0470: "ig_NG", # Igbo - Nigeria
    0x0021: "id", # Indonesian
    0x0421: "id_ID", # Indonesian - Indonesia
    0x005d: "iu", # Inuktitut (Latin)
    0x785d: "iu", # Inuktitut (Syllabics)
    0x7c5d: "iu", # Inuktitut (Latin)
    0x045d: "iu_CA", # Inuktitut (Syllabics) - Canada
    0x085d: "iu_CA", # Inuktitut (Latin) - Canada
    0x003c: "ga", # Irish
    0x083c: "ga_IE", # Irish - Ireland
    0x0010: "it", # Italian
    0x0410: "it_IT", # Italian - Italy
    0x0810: "it_CH", # Italian - Switzerland
    0x0011: "ja", # Japanese
    0x0411: "ja_JP", # Japanese - Japan
    0x004b: "kn", # Kannada
    0x044b: "kn_IN", # Kannada - India
    0x0471: "kr_NG", # Kanuri (Latin) - Nigeria
    0x0060: "ks", # Kashmiri
    0x0460: "ks", # Kashmiri - Perso_Arabic
    0x0860: "ks_IN", # Kashmiri (Devanagari) - India
    0x003f: "kk", # Kazakh
    0x043f: "kk_KZ", # Kazakh - Kazakhstan
    0x0053: "km", # Khmer
    0x0453: "km_KH", # Khmer - Cambodia
    0x0087: "rw", # Kinyarwanda
    0x0487: "rw_RW", # Kinyarwanda - Rwanda
    0x0041: "sw", # Kiswahili
    0x0441: "sw_KE", # Kiswahili - Kenya
    0x0057: "kok", # Konkani
    0x0457: "kok_IN", # Konkani - India
    0x0012: "ko", # Korean
    0x0412: "ko_KR", # Korean - Korea
    0x0040: "ky", # Kyrgyz
    0x0440: "ky_KG", # Kyrgyz - Kyrgyzstan
    0x0054: "lo", # Lao
    0x0454: "lo_LA", # Lao - Lao P.D.R.
    0x0476: "la_VA", # Latin - Vatican City
    0x0026: "lv", # Latvian
    0x0426: "lv_LV", # Latvian - Latvia
    0x0027: "lt", # Lithuanian
    0x0427: "lt_LT", # Lithuanian - Lithuania
    0x7c2e: "dsb", # Lower Sorbian
    0x082e: "dsb_DE", # Lower Sorbian - Germany
    0x006e: "lb", # Luxembourgish
    0x046e: "lb_LU", # Luxembourgish - Luxembourg
    0x002f: "mk", # Macedonian
    0x042f: "mk_MK", # Macedonian - North Macedonia
    0x003e: "ms", # Malay
    0x043e: "ms_MY", # Malay - Malaysia
    0x083e: "ms_BN", # Malay - Brunei Darussalam
    0x004c: "ml", # Malayalam
    0x044c: "ml_IN", # Malayalam - India
    0x003a: "mt", # Maltese
    0x043a: "mt_MT", # Maltese - Malta
    0x0081: "mi", # Maori
    0x0481: "mi_NZ", # Maori - New Zealand
    0x007a: "arn", # Mapudungun
    0x047a: "arn_CL", # Mapudungun - Chile
    0x004e: "mr", # Marathi
    0x044e: "mr_IN", # Marathi - India
    0x007c: "moh", # Mohawk
    0x047c: "moh_CA", # Mohawk - Canada
    0x0050: "mn", # Mongolian (Cyrillic)
    0x7850: "mn", # Mongolian (Cyrillic)
    0x7c50: "mn", # Mongolian (Traditional Mongolian)
    0x0450: "mn_MN", # Mongolian (Cyrillic) - Mongolia
    0x0c50: "mn_MN", # Mongolian (Traditional Mongolian) - Mongolia
    0x0061: "ne", # Nepali
    0x0461: "ne_NP", # Nepali - Nepal
    0x0861: "ne_IN", # Nepali - India
    0x0014: "no", # Norwegian (Bokmal)
    0x0414: "nb_NO", # Norwegian (Bokmal) - Norway
    0x0814: "nn_NO", # Norwegian (Nynorsk) - Norway
    0x7814: "nn", # Norwegian (Nynorsk)
    0x7c14: "nb", # Norwegian (Bokmal)
    0x0082: "oc", # Occitan
    0x0482: "oc_FR", # Occitan - France
    0x0048: "or", # Odia
    0x0448: "or_IN", # Odia - India
    0x0072: "om", # Oromo
    0x0472: "om_ET", # Oromo - Ethiopia
    0x0063: "ps", # Pashto
    0x0463: "ps_AF", # Pashto - Afghanistan
    0x0029: "fa", # Persian
    0x0429: "fa_IR", # Persian - Iran
    0x0015: "pl", # Polish
    0x0415: "pl_PL", # Polish - Poland
    0x0016: "pt", # Portuguese
    0x0416: "pt_BR", # Portuguese - Brazil
    0x0816: "pt_PT", # Portuguese - Portugal
    0x0046: "pa", # Punjabi
    0x7c46: "pa", # Punjabi
    0x0446: "pa_IN", # Punjabi - India
    0x0846: "pa_PK", # Punjabi - Islamic Republic of Pakistan
    0x006b: "quz", # Quechua
    0x046b: "quz_BO", # Quechua - Bolivia
    0x086b: "quz_EC", # Quechua - Ecuador
    0x0c6b: "quz_PE", # Quechua - Peru
    0x0018: "ro", # Romanian
    0x0418: "ro_RO", # Romanian - Romania
    0x0818: "ro_MD", # Romanian - Moldova
    0x0017: "rm", # Romansh
    0x0417: "rm_CH", # Romansh - Switzerland
    0x0019: "ru", # Russian
    0x0419: "ru_RU", # Russian - Russia
    0x0819: "ru_MD", # Russian - Moldova
    0x0085: "sah", # Sakha
    0x0485: "sah_RU", # Sakha - Russia
    0x003b: "se", # Sami (Northern)
    0x043b: "se_NO", # Sami (Northern) - Norway
    0x083b: "se_SE", # Sami (Northern) - Sweden
    0x0c3b: "se_FI", # Sami (Northern) - Finland
    0x7c3b: "smj", # Sami (Lule)
    0x103b: "smj_NO", # Sami (Lule) - Norway
    0x143b: "smj_SE", # Sami (Lule) - Sweden
    0x783b: "sma", # Sami (Southern)
    0x183b: "sma_NO", # Sami (Southern) - Norway
    0x1c3b: "sma_SE", # Sami (Southern) - Sweden
    0x743b: "sms", # Sami (Skolt)
    0x203b: "sms_FI", # Sami (Skolt) - Finland
    0x703b: "smn", # Sami (Inari)
    0x243b: "smn_FI", # Sami (Inari) - Finland
    0x004f: "sa", # Sanskrit
    0x044f: "sa_IN", # Sanskrit - India
    0x0091: "gd", # Scottish Gaelic
    0x0491: "gd_GB", # Scottish Gaelic - United Kingdom
    0x6c1a: "sr", # Serbian (Cyrillic)
    0x701a: "sr", # Serbian (Latin)
    0x7c1a: "sr", # Serbian (Latin)
    0x081a: "sr_CS", # Serbian (Latin) - Serbia and Montenegro (Former)
    0x0c1a: "sr_CS", # Serbian (Cyrillic) - Serbia and Montenegro (Former)
    0x181a: "sr_BA", # Serbian (Latin) - Bosnia and Herzegovina
    0x1c1a: "sr_BA", # Serbian (Cyrillic) - Bosnia and Herzegovina
    0x241a: "sr_RS", # Serbian (Latin) - Serbia
    0x281a: "sr_RS", # Serbian (Cyrillic) - Serbia
    0x2c1a: "sr_ME", # Serbian (Latin) - Montenegro
    0x301a: "sr_ME", # Serbian (Cyrillic) - Montenegro
    0x006c: "nso", # Sesotho sa Leboa
    0x046c: "nso_ZA", # Sesotho sa Leboa - South Africa
    0x0032: "tn", # Setswana
    0x0432: "tn_ZA", # Setswana - South Africa
    0x0832: "tn_BW", # Setswana - Botswana
    0x0059: "sd", # Sindhi
    0x7c59: "sd", # Sindhi
    0x0859: "sd_PK", # Sindhi - Islamic Republic of Pakistan
    0x005b: "si", # Sinhala
    0x045b: "si_LK", # Sinhala - Sri Lanka
    0x001b: "sk", # Slovak
    0x041b: "sk_SK", # Slovak - Slovakia
    0x0024: "sl", # Slovenian
    0x0424: "sl_SI", # Slovenian - Slovenia
    0x0477: "so_SO", # Somali - Somalia
    0x0030: "st", # Sotho
    0x0430: "st_ZA", # Sotho - South Africa
    0x000a: "es", # Spanish
    0x040a: "es_ES", # Spanish - Spain
    0x080a: "es_MX", # Spanish - Mexico
    0x0c0a: "es_ES", # Spanish - Spain
    0x100a: "es_GT", # Spanish - Guatemala
    0x140a: "es_CR", # Spanish - Costa Rica
    0x180a: "es_PA", # Spanish - Panama
    0x1c0a: "es_DO", # Spanish - Dominican Republic
    0x200a: "es_VE", # Spanish - Bolivarian Republic of Venezuela
    0x240a: "es_CO", # Spanish - Colombia
    0x280a: "es_PE", # Spanish - Peru
    0x2c0a: "es_AR", # Spanish - Argentina
    0x300a: "es_EC", # Spanish - Ecuador
    0x340a: "es_CL", # Spanish - Chile
    0x380a: "es_UY", # Spanish - Uruguay
    0x3c0a: "es_PY", # Spanish - Paraguay
    0x400a: "es_BO", # Spanish - Bolivia
    0x440a: "es_SV", # Spanish - El Salvador
    0x480a: "es_HN", # Spanish - Honduras
    0x4c0a: "es_NI", # Spanish - Nicaragua
    0x500a: "es_PR", # Spanish - Puerto Rico
    0x540a: "es_US", # Spanish - United States
    0x5c0a: "es_CU", # Spanish - Cuba
    0x001d: "sv", # Swedish
    0x041d: "sv_SE", # Swedish - Sweden
    0x081d: "sv_FI", # Swedish - Finland
    0x005a: "syr", # Syriac
    0x045a: "syr_SY", # Syriac - Syria
    0x0028: "tg", # Tajik (Cyrillic)
    0x7c28: "tg", # Tajik (Cyrillic)
    0x0428: "tg_TJ", # Tajik (Cyrillic) - Tajikistan
    0x005f: "tzm", # Tamazight (Latin)
    0x785f: "tzm",
    0x7c5f: "tzm", # Tamazight (Latin)
    0x085f: "tzm_DZ", # Tamazight (Latin) - Algeria
    0x045f: "tzm_MA", # Central Atlas Tamazight (Arabic) - Morocco
    0x105f: "tzm_MA",
    0x0049: "ta", # Tamil
    0x0449: "ta_IN", # Tamil - India
    0x0849: "ta_LK", # Tamil - Sri Lanka
    0x0044: "tt", # Tatar
    0x0444: "tt_RU", # Tatar - Russia
    0x004a: "te", # Telugu
    0x044a: "te_IN", # Telugu - India
    0x001e: "th", # Thai
    0x041e: "th_TH", # Thai - Thailand
    0x0051: "bo", # Tibetan
    0x0451: "bo_CN", # Tibetan - People's Republic of China
    0x0073: "ti", # Tigrinya
    0x0473: "ti_ET", # Tigrinya - Ethiopia
    0x0873: "ti_ER", # Tigrinya - Eritrea
    0x0031: "ts", # Tsonga
    0x0431: "ts_ZA", # Tsonga - South Africa
    0x001f: "tr", # Turkish
    0x041f: "tr_TR", # Turkish - Turkey
    0x0042: "tk", # Turkmen
    0x0442: "tk_TM", # Turkmen - Turkmenistan
    0x0022: "uk", # Ukrainian
    0x0422: "uk_UA", # Ukrainian - Ukraine
    0x002e: "hsb", # Upper Sorbian
    0x042e: "hsb_DE", # Upper Sorbian - Germany
    0x0020: "ur", # Urdu
    0x0420: "ur_PK", # Urdu - Islamic Republic of Pakistan
    0x0820: "ur_IN", # Urdu - India
    0x0080: "ug", # Uyghur
    0x0480: "ug_CN", # Uyghur - People's Republic of China
    0x0043: "uz", # Uzbek (Latin)
    0x7843: "uz", # Uzbek (Cyrillic)
    0x7c43: "uz", # Uzbek (Latin)
    0x0443: "uz_UZ", # Uzbek (Latin) - Uzbekistan
    0x0033: "ve", # Venda
    0x0433: "ve_ZA", # Venda - South Africa
    0x002a: "vi", # Vietnamese
    0x042a: "vi_VN", # Vietnamese - Vietnam
    0x0052: "cy", # Welsh
    0x0452: "cy_GB", # Welsh - United Kingdom
    0x0088: "wo", # Wolof
    0x0488: "wo_SN", # Wolof - Senegal
    0x0034: "xh", # Xhosa
    0x0434: "xh_ZA", # Xhosa - South Africa
    0x0078: "ii", # Yi
    0x0478: "ii_CN", # Yi - People's Republic of China
    0x043d: "yi_001", # Yiddish - World
    0x006a: "yo", # Yoruba
    0x046a: "yo_NG", # Yoruba - Nigeria
    0x0035: "zu", # Zulu
    0x0435: "zu_ZA", # Zulu - South Africa
    0x0086: "qut",
    0x00010407: "de_DE",
    0x0001040e: "hu_HU",
    0x00010437: "ka_GE",
    0x00020804: "zh_CN",
    0x00021004: "zh_SG",
    0x00021404: "zh_MO",
    0x00030404: "zh_TW",
    0x00040404: "zh_TW",
    0x00040411: "ja_JP",
    0x00040c04: "zh_HK",
    0x00041404: "zh_MO",
    0x00050804: "zh_CN",
    0x00051004: "zh_SG",
}
encoding_aliases = {
    '646'                : 'ascii',
    'ansi_x3.4_1968'     : 'ascii',
    'ansi_x3_4_1968'     : 'ascii', # some email headers use this non-standard name
    'ansi_x3.4_1986'     : 'ascii',
    'cp367'              : 'ascii',
    'csascii'            : 'ascii',
    'ibm367'             : 'ascii',
    'iso646_us'          : 'ascii',
    'iso_646.irv_1991'   : 'ascii',
    'iso_ir_6'           : 'ascii',
    'us'                 : 'ascii',
    'us_ascii'           : 'ascii',
    'base64'             : 'base64_codec',
    'base_64'            : 'base64_codec',
    'big5_tw'            : 'big5',
    'csbig5'             : 'big5',
    'big5_hkscs'         : 'big5hkscs',
    'csbig5hkscs'        : 'big5hkscs',
    'hkscs'              : 'big5hkscs',
    'bz2'                : 'bz2_codec',
    '037'                : 'cp037',
    'csibm037'           : 'cp037',
    'ebcdic_cp_ca'       : 'cp037',
    'ebcdic_cp_nl'       : 'cp037',
    'ebcdic_cp_us'       : 'cp037',
    'ebcdic_cp_wt'       : 'cp037',
    'ibm037'             : 'cp037',
    'ibm039'             : 'cp037',
    '1026'               : 'cp1026',
    'csibm1026'          : 'cp1026',
    'ibm1026'            : 'cp1026',
    '1125'                : 'cp1125',
    'ibm1125'             : 'cp1125',
    'cp866u'              : 'cp1125',
    'ruscii'              : 'cp1125',
    '1140'               : 'cp1140',
    'ccsid01140'         : 'cp1140',
    'cp01140'            : 'cp1140',
    'csibm01140'         : 'cp1140',
    'ebcdic_us_37_euro'  : 'cp1140',
    'ibm01140'           : 'cp1140',
    'ibm1140'            : 'cp1140',
    '1250'               : 'cp1250',
    'cswindows1250'      : 'cp1250',
    'windows_1250'       : 'cp1250',
    '1251'               : 'cp1251',
    'cswindows1251'      : 'cp1251',
    'windows_1251'       : 'cp1251',
    '1252'               : 'cp1252',
    'cswindows1252'      : 'cp1252',
    'windows_1252'       : 'cp1252',
    '1253'               : 'cp1253',
    'cswindows1253'      : 'cp1253',
    'windows_1253'       : 'cp1253',
    '1254'               : 'cp1254',
    'cswindows1254'      : 'cp1254',
    'windows_1254'       : 'cp1254',
    '1255'               : 'cp1255',
    'cswindows1255'      : 'cp1255',
    'windows_1255'       : 'cp1255',
    '1256'               : 'cp1256',
    'cswindows1256'      : 'cp1256',
    'windows_1256'       : 'cp1256',
    '1257'               : 'cp1257',
    'cswindows1257'      : 'cp1257',
    'windows_1257'       : 'cp1257',
    '1258'               : 'cp1258',
    'cswindows1258'      : 'cp1258',
    'windows_1258'       : 'cp1258',
    '273'                : 'cp273',
    'ibm273'             : 'cp273',
    'csibm273'           : 'cp273',
    '424'                : 'cp424',
    'csibm424'           : 'cp424',
    'ebcdic_cp_he'       : 'cp424',
    'ibm424'             : 'cp424',
    '437'                : 'cp437',
    'cspc8codepage437'   : 'cp437',
    'ibm437'             : 'cp437',
    '500'                : 'cp500',
    'csibm500'           : 'cp500',
    'ebcdic_cp_be'       : 'cp500',
    'ebcdic_cp_ch'       : 'cp500',
    'ibm500'             : 'cp500',
    '775'                : 'cp775',
    'cspc775baltic'      : 'cp775',
    'ibm775'             : 'cp775',
    '850'                : 'cp850',
    'cspc850multilingual' : 'cp850',
    'ibm850'             : 'cp850',
    '852'                : 'cp852',
    'cspcp852'           : 'cp852',
    'ibm852'             : 'cp852',
    '855'                : 'cp855',
    'csibm855'           : 'cp855',
    'ibm855'             : 'cp855',
    '857'                : 'cp857',
    'csibm857'           : 'cp857',
    'ibm857'             : 'cp857',
    '858'                : 'cp858',
    'ccsid00858'         : 'cp858',
    'cp00858'            : 'cp858',
    'csibm00858'         : 'cp858',
    'csibm858'           : 'cp858',
    'ibm00858'           : 'cp858',
    'ibm858'             : 'cp858',
    'pc_multilingual_850_euro' : 'cp858',
    '860'                : 'cp860',
    'csibm860'           : 'cp860',
    'ibm860'             : 'cp860',
    '861'                : 'cp861',
    'cp_is'              : 'cp861',
    'csibm861'           : 'cp861',
    'ibm861'             : 'cp861',
    '862'                : 'cp862',
    'cspc862latinhebrew' : 'cp862',
    'ibm862'             : 'cp862',
    '863'                : 'cp863',
    'csibm863'           : 'cp863',
    'ibm863'             : 'cp863',
    '864'                : 'cp864',
    'csibm864'           : 'cp864',
    'ibm864'             : 'cp864',
    '865'                : 'cp865',
    'csibm865'           : 'cp865',
    'ibm865'             : 'cp865',
    '866'                : 'cp866',
    'csibm866'           : 'cp866',
    'ibm866'             : 'cp866',
    '869'                : 'cp869',
    'cp_gr'              : 'cp869',
    'csibm869'           : 'cp869',
    'ibm869'             : 'cp869',
    '874'                : 'cp874',
    'cswindows874'       : 'cp874',
    'ms874'              : 'cp874',
    'windows_874'        : 'cp874',
    '932'                : 'cp932',
    'cswindows31j'       : 'cp932',
    'ms932'              : 'cp932',
    'mskanji'            : 'cp932',
    'ms_kanji'           : 'cp932',
    'windows_31j'        : 'cp932',
    '949'                : 'cp949',
    'csksc56011987'      : 'cp949',
    'iso_ir_149'         : 'cp949',
    'korean'             : 'cp949',
    'ks_c_5601_1987'     : 'cp949',
    'ks_c_5601_1989'     : 'cp949',
    'ksc5601'            : 'cp949',
    'ks_c_5601'          : 'cp949',
    'ksc_5601'           : 'cp949',
    'ksx1001'            : 'cp949',
    'ks_x_1001'          : 'cp949',
    'ms949'              : 'cp949',
    'uhc'                : 'cp949',
    '950'                : 'cp950',
    'ms950'              : 'cp950',
    'jisx0213'           : 'euc_jis_2004',
    'eucjis2004'         : 'euc_jis_2004',
    'euc_jis2004'        : 'euc_jis_2004',
    'eucjisx0213'        : 'euc_jisx0213',
    'cseucpkdfmtjapanese' : 'euc_jp',
    'eucjp'              : 'euc_jp',
    'ujis'               : 'euc_jp',
    'u_jis'              : 'euc_jp',
    'cseuckr'            : 'euc_kr',
    'euckr'              : 'euc_kr',
    'csgb18030'          : 'gb18030',
    'gb18030_2000'       : 'gb18030',
    'chinese'            : 'gb2312',
    'csgb2312'           : 'gb2312',
    'csiso58gb231280'    : 'gb2312',
    'euc_cn'             : 'gb2312',
    'euccn'              : 'gb2312',
    'eucgb2312_cn'       : 'gb2312',
    'gb2312_1980'        : 'gb2312',
    'gb2312_80'          : 'gb2312',
    'gb_2312_80'         : 'gb2312',
    'iso_ir_58'          : 'gb2312',
    '936'                : 'gbk',
    'cp936'              : 'gbk',
    'csgbk'              : 'gbk',
    'ms936'              : 'gbk',
    'windows_936'        : 'gbk',
    'hex'                : 'hex_codec',
    'cp1051'             : 'hp_roman8',
    'cshproman8'         : 'hp_roman8',
    'ibm1051'            : 'hp_roman8',
    'r8'                 : 'hp_roman8',
    'roman8'             : 'hp_roman8',
    'hzgb'               : 'hz',
    'hz_gb'              : 'hz',
    'hz_gb_2312'         : 'hz',
    'csiso2022jp'        : 'iso2022_jp',
    'iso2022jp'          : 'iso2022_jp',
    'iso_2022_jp'        : 'iso2022_jp',
    'iso2022jp_1'        : 'iso2022_jp_1',
    'iso_2022_jp_1'      : 'iso2022_jp_1',
    'csiso2022jp2'       : 'iso2022_jp_2',
    'iso2022jp_2'        : 'iso2022_jp_2',
    'iso_2022_jp_2'      : 'iso2022_jp_2',
    'iso_2022_jp_2004'   : 'iso2022_jp_2004',
    'iso2022jp_2004'     : 'iso2022_jp_2004',
    'iso2022jp_3'        : 'iso2022_jp_3',
    'iso_2022_jp_3'      : 'iso2022_jp_3',
    'iso2022jp_ext'      : 'iso2022_jp_ext',
    'iso_2022_jp_ext'    : 'iso2022_jp_ext',
    'csiso2022kr'        : 'iso2022_kr',
    'iso2022kr'          : 'iso2022_kr',
    'iso_2022_kr'        : 'iso2022_kr',
    'csisolatin6'        : 'iso8859_10',
    'iso_8859_10'        : 'iso8859_10',
    'iso_8859_10_1992'   : 'iso8859_10',
    'iso_ir_157'         : 'iso8859_10',
    'l6'                 : 'iso8859_10',
    'latin6'             : 'iso8859_10',
    'latin_6'            : 'iso8859_10',
    'thai'               : 'iso8859_11',
    'iso_8859_11'        : 'iso8859_11',
    'iso_8859_11_2001'   : 'iso8859_11',
    'csiso885913'        : 'iso8859_13',
    'iso_8859_13'        : 'iso8859_13',
    'l7'                 : 'iso8859_13',
    'latin7'             : 'iso8859_13',
    'latin_7'            : 'iso8859_13',
    'csiso885914'        : 'iso8859_14',
    'iso_8859_14'        : 'iso8859_14',
    'iso_8859_14_1998'   : 'iso8859_14',
    'iso_celtic'         : 'iso8859_14',
    'iso_ir_199'         : 'iso8859_14',
    'l8'                 : 'iso8859_14',
    'latin8'             : 'iso8859_14',
    'latin_8'            : 'iso8859_14',
    'csiso885915'        : 'iso8859_15',
    'iso_8859_15'        : 'iso8859_15',
    'l9'                 : 'iso8859_15',
    'latin9'             : 'iso8859_15',
    'latin_9'            : 'iso8859_15',
    'csiso885916'        : 'iso8859_16',
    'iso_8859_16'        : 'iso8859_16',
    'iso_8859_16_2001'   : 'iso8859_16',
    'iso_ir_226'         : 'iso8859_16',
    'l10'                : 'iso8859_16',
    'latin10'            : 'iso8859_16',
    'latin_10'           : 'iso8859_16',
    'csisolatin2'        : 'iso8859_2',
    'iso_8859_2'         : 'iso8859_2',
    'iso_8859_2_1987'    : 'iso8859_2',
    'iso_ir_101'         : 'iso8859_2',
    'l2'                 : 'iso8859_2',
    'latin2'             : 'iso8859_2',
    'latin_2'            : 'iso8859_2',
    'csisolatin3'        : 'iso8859_3',
    'iso_8859_3'         : 'iso8859_3',
    'iso_8859_3_1988'    : 'iso8859_3',
    'iso_ir_109'         : 'iso8859_3',
    'l3'                 : 'iso8859_3',
    'latin3'             : 'iso8859_3',
    'latin_3'            : 'iso8859_3',
    'csisolatin4'        : 'iso8859_4',
    'iso_8859_4'         : 'iso8859_4',
    'iso_8859_4_1988'    : 'iso8859_4',
    'iso_ir_110'         : 'iso8859_4',
    'l4'                 : 'iso8859_4',
    'latin4'             : 'iso8859_4',
    'latin_4'            : 'iso8859_4',
    'csisolatincyrillic' : 'iso8859_5',
    'cyrillic'           : 'iso8859_5',
    'iso_8859_5'         : 'iso8859_5',
    'iso_8859_5_1988'    : 'iso8859_5',
    'iso_ir_144'         : 'iso8859_5',
    'arabic'             : 'iso8859_6',
    'asmo_708'           : 'iso8859_6',
    'csisolatinarabic'   : 'iso8859_6',
    'ecma_114'           : 'iso8859_6',
    'iso_8859_6'         : 'iso8859_6',
    'iso_8859_6_1987'    : 'iso8859_6',
    'iso_ir_127'         : 'iso8859_6',
    'csisolatingreek'    : 'iso8859_7',
    'ecma_118'           : 'iso8859_7',
    'elot_928'           : 'iso8859_7',
    'greek'              : 'iso8859_7',
    'greek8'             : 'iso8859_7',
    'iso_8859_7'         : 'iso8859_7',
    'iso_8859_7_1987'    : 'iso8859_7',
    'iso_ir_126'         : 'iso8859_7',
    'csiso88598e'        : 'iso8859_8',
    'csiso88598i'        : 'iso8859_8',
    'csisolatinhebrew'   : 'iso8859_8',
    'hebrew'             : 'iso8859_8',
    'iso_8859_8'         : 'iso8859_8',
    'iso_8859_8_1988'    : 'iso8859_8',
    'iso_ir_138'         : 'iso8859_8',
    'iso_8859_8_i'       : 'iso8859_8',
    'iso_8859_8_e'       : 'iso8859_8',
    'csisolatin5'        : 'iso8859_9',
    'iso_8859_9'         : 'iso8859_9',
    'iso_8859_9_1989'    : 'iso8859_9',
    'iso_ir_148'         : 'iso8859_9',
    'l5'                 : 'iso8859_9',
    'latin5'             : 'iso8859_9',
    'latin_5'            : 'iso8859_9',
    'cp1361'             : 'johab',
    'ms1361'             : 'johab',
    'cskoi8r'            : 'koi8_r',
    'cskoi8u'            : 'koi8_u',
    'cskz1048'          : 'kz1048',
    'kz_1048'           : 'kz1048',
    'rk1048'            : 'kz1048',
    'strk1048_2002'     : 'kz1048',
    '8859'               : 'latin_1',
    'cp819'              : 'latin_1',
    'csisolatin1'        : 'latin_1',
    'ibm819'             : 'latin_1',
    'iso8859'            : 'latin_1',
    'iso8859_1'          : 'latin_1',
    'iso_8859_1'         : 'latin_1',
    'iso_8859_1_1987'    : 'latin_1',
    'iso_ir_100'         : 'latin_1',
    'l1'                 : 'latin_1',
    'latin'              : 'latin_1',
    'latin1'             : 'latin_1',
    'maccyrillic'        : 'mac_cyrillic',
    'macgreek'           : 'mac_greek',
    'maciceland'         : 'mac_iceland',
    'maccentraleurope'   : 'mac_latin2',
    'mac_centeuro'       : 'mac_latin2',
    'maclatin2'          : 'mac_latin2',
    'csmacintosh'        : 'mac_roman',
    'macintosh'          : 'mac_roman',
    'mac'                : 'mac_roman',
    'macroman'           : 'mac_roman',
    'macturkish'         : 'mac_turkish',
    'ansi'               : 'mbcs',
    'dbcs'               : 'mbcs',
    'csptcp154'          : 'ptcp154',
    'pt154'              : 'ptcp154',
    'cp154'              : 'ptcp154',
    'cyrillic_asian'     : 'ptcp154',
    'quopri'             : 'quopri_codec',
    'quoted_printable'   : 'quopri_codec',
    'quotedprintable'    : 'quopri_codec',
    'rot13'              : 'rot_13',
    'csshiftjis'         : 'shift_jis',
    'shiftjis'           : 'shift_jis',
    'sjis'               : 'shift_jis',
    's_jis'              : 'shift_jis',
    'shiftjis2004'       : 'shift_jis_2004',
    'sjis_2004'          : 'shift_jis_2004',
    's_jis_2004'         : 'shift_jis_2004',
    'shiftjisx0213'      : 'shift_jisx0213',
    'sjisx0213'          : 'shift_jisx0213',
    's_jisx0213'         : 'shift_jisx0213',
    'cstis620'           : 'tis_620',
    'tis620'             : 'tis_620',
    'tis_620_0'          : 'tis_620',
    'tis_620_2529_0'     : 'tis_620',
    'tis_620_2529_1'     : 'tis_620',
    'iso_ir_166'         : 'tis_620',
    'csutf16'            : 'utf_16',
    'u16'                : 'utf_16',
    'utf16'              : 'utf_16',
    'csutf16be'          : 'utf_16_be',
    'unicodebigunmarked' : 'utf_16_be',
    'utf_16be'           : 'utf_16_be',
    'csutf16le'          : 'utf_16_le',
    'unicodelittleunmarked' : 'utf_16_le',
    'utf_16le'           : 'utf_16_le',
    'csutf32'            : 'utf_32',
    'u32'                : 'utf_32',
    'utf32'              : 'utf_32',
    'csutf32be'          : 'utf_32_be',
    'utf_32be'           : 'utf_32_be',
    'csutf32le'          : 'utf_32_le',
    'utf_32le'           : 'utf_32_le',
    'csunicode11utf7'    : 'utf_7',
    'csutf7'             : 'utf_7',
    'u7'                 : 'utf_7',
    'utf7'               : 'utf_7',
    'unicode_1_1_utf_7'  : 'utf_7',
    'csutf8'             : 'utf_8',
    'u8'                 : 'utf_8',
    'utf'                : 'utf_8',
    'utf8'               : 'utf_8',
    'utf8_ucs2'          : 'utf_8',
    'utf8_ucs4'          : 'utf_8',
    'cp65001'            : 'utf_8',
    'utf8_sig'           : 'utf_8_sig',
    'uu'                 : 'uu_codec',
    'zip'                : 'zlib_codec',
    'zlib'               : 'zlib_codec',
    'x_mac_japanese'      : 'shift_jis',
    'x_mac_korean'        : 'euc_kr',
    'x_mac_simp_chinese'  : 'gb2312',
    'x_mac_trad_chinese'  : 'big5',
}
