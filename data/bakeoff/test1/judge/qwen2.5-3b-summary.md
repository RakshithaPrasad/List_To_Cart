# LLM judge: test1, judge model qwen2.5:3b

207 lines, 18.8 min (5.4 s a line), cost Rs 0 (local).

**Cohen's Kappa: 0.46** (agreement 89%; trust the judge only if Kappa >= 0.6).

| | Judge: right | Judge: wrong | Judge: unclear |
|---|---|---|---|
| Human: right (183) | 173 | 10 | 0 |
| Human: wrong (24) | 12 | 12 | 0 |

Disagreements (human first, then judge):

- P03 line 8 (product): "Mirch" -> green chilli, check. Human right, judge wrong: asks for chilli; general_group=False, store_sells=False, type_matches=True, quantity_ok=True
- P04 line 5 (not_in_catalog): "1 ltr sarson ka tail" -> mustard seeds, check. Human wrong, judge right: asks for 1 ltr sarson ka tail; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P05 line 9 (not_in_catalog): "Roasted channa - 1/2 kg." -> chana dal, not_available. Human right, judge wrong: asks for Roasted channa - 1/2 kg.; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P05 line 13 (not_in_catalog): "Ginger powder - 50 gr" -> ginger, check. Human wrong, judge right: asks for ginger powder; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P05 line 16 (product): "Pepper - 100gr" -> pepper powder, check. Human wrong, judge right: asks for pepper; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P06 line 6 (not_in_catalog): "2 x Ice Cream" -> cream, check. Human wrong, judge right: asks for 2 pieces of ice cream; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P12 line 8 (not_in_catalog): "nutmeg - 50 gms." -> muskmelon, not_available. Human right, judge wrong: asks for nutmeg - 50 gms.; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V03 line 3 (product): "ರವೆ ಅರ್ಧ ಕೆಜಿ" -> jaggery, ready. Human wrong, judge right: asks for 0.5 kg of jaggery; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V03 line 6 (not_in_catalog): "ಪೌಡರ್ಡ್ ಜಾಗರಿ ಅರ್ಧ ಕೆಜಿ" -> vermicelli, check. Human wrong, judge right: asks for vermicelli roasted ಅರ್ಧ ಕೆಜಿ; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V03 line 14 (product): "ಸೋಯಾ ಅರ್ಧ ಕೆಜಿ" -> soy sauce, ready. Human right, judge wrong: asks for soya; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V03 line 15 (product): "ಬನ್ಸಿ ರವೆ ಅರ್ಧ ಕೆಜಿ" -> vermicelli, not_available. Human wrong, judge right: asks for half kg of semolina; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V03 line 19 (product): "ಗ್ರೌಂಡ್ ನಟ್ ಕಾಲ್ ಕೆಜಿ" -> groundnut oil, check. Human right, judge wrong: asks for ground nut ಕಾಲ್ ಕೆಜಿ; general_group=False, store_sells=False, type_matches=False, quantity_ok=False
- V03 line 21 (not_in_catalog): "ಮ್ಯೂಸ್ಲಿ ಒಂದು ಪ್ಯಾಕೆಟ್" -> oats, not_available. Human right, judge wrong: asks for muesli one packet; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V04 line 10 (not_in_catalog): "एक लीटर सरसों का तेल" -> mustard seeds, ready. Human wrong, judge right: asks for one liter of mustard oil; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V04 line 12 (product): "लाल मिर्च का मसाला" -> chilli flakes, check. Human wrong, judge right: asks for red chilli masala; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V04 line 15 (not_in_catalog): "एक लीटर का दोसा बैटर" -> curd, not_available. Human right, judge wrong: asks for One liter of dosa batter; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V04 line 17 (not_in_catalog): "शेज़वान चटनी" -> chilli sauce, not_available. Human right, judge wrong: asks for शेजवान चटनी; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V07 line 10 (category): "खाने का तेल एक लीटर" -> coconut oil, check. Human right, judge wrong: asks for cooking oil; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P21 line 4 (not_in_catalog): "Lemon Juice" -> lemon, check. Human wrong, judge right: asks for lemon juice; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P21 line 6 (not_in_catalog): "Tomato Puree" -> tomato sauce, check. Human wrong, judge right: asks for tomato puree; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V10 line 4 (product): "1 ಕೆಜಿ ಬಾಂಬೆ ರವ" -> vermicelli, not_available. Human wrong, judge right: asks for one bag of semolina; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V10 line 11 (not_in_catalog): "ಘಾಟಿ ಮೆಣಸು ಕಾಲ್ ಕೆಜಿ" -> chilli flakes, not_available. Human right, judge wrong: asks for red chillies; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
