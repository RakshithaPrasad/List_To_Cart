# LLM judge: test1, judge model qwen2.5:7b

207 lines, 49.6 min (14.4 s a line), cost Rs 0 (local).

**Cohen's Kappa: 0.45** (agreement 84%; trust the judge only if Kappa >= 0.6).

| | Judge: right | Judge: wrong | Judge: unclear |
|---|---|---|---|
| Human: right (183) | 155 | 28 | 0 |
| Human: wrong (24) | 5 | 19 | 0 |

Disagreements (human first, then judge):

- P03 line 6 (not_in_catalog): "Schejwan Chutney" -> chilli sauce, not_available. Human right, judge wrong: asks for schezwan chutney; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P03 line 8 (product): "Mirch" -> green chilli, check. Human right, judge wrong: asks for chilli; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P05 line 9 (not_in_catalog): "Roasted channa - 1/2 kg." -> chana dal, not_available. Human right, judge wrong: asks for Roasted channa; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P06 line 1 (product): "ಅಕ್ಕಿ" -> rice (sona masoori), ready. Human right, judge wrong: asks for jowar; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P09 line 9 (product): "Cheese" -> cheese slices, ready. Human right, judge wrong: asks for cheese; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P12 line 5 (product): "peeled corn" -> sweet corn, not_available. Human wrong, judge right: asks for peeled corn; general_group=False, store_sells=False, type_matches=True, quantity_ok=True
- P12 line 8 (not_in_catalog): "nutmeg - 50 gms." -> muskmelon, not_available. Human right, judge wrong: asks for nutmeg; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P13 line 7 (product): "1 pack paper avalakki" -> poha, ready. Human right, judge wrong: asks for paper avalakki; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V03 line 2 (not_in_catalog): "ಬ್ಯಾಡಗಿ ಮೆಣಸು ಕಾಲ್ ಕೆಜಿ" -> chilli sauce, not_available. Human right, judge wrong: asks for red chilli; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V03 line 3 (product): "ರವೆ ಅರ್ಧ ಕೆಜಿ" -> jaggery, ready. Human wrong, judge right: asks for powdered jaggery; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V03 line 6 (not_in_catalog): "ಪೌಡರ್ಡ್ ಜಾಗರಿ ಅರ್ಧ ಕೆಜಿ" -> vermicelli, check. Human wrong, judge right: asks for vermicelli roasted; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V03 line 14 (product): "ಸೋಯಾ ಅರ್ಧ ಕೆಜಿ" -> soy sauce, ready. Human right, judge wrong: asks for soya; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V03 line 19 (product): "ಗ್ರೌಂಡ್ ನಟ್ ಕಾಲ್ ಕೆಜಿ" -> groundnut oil, check. Human right, judge wrong: asks for groundnut; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V03 line 21 (not_in_catalog): "ಮ್ಯೂಸ್ಲಿ ಒಂದು ಪ್ಯಾಕೆಟ್" -> oats, not_available. Human right, judge wrong: asks for muesli one packet; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V04 line 10 (not_in_catalog): "एक लीटर सरसों का तेल" -> mustard seeds, ready. Human wrong, judge right: asks for mustard oil; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V04 line 11 (product): "एक केजी रागी" -> ragi flour, ready. Human right, judge wrong: asks for ragi; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V04 line 15 (not_in_catalog): "एक लीटर का दोसा बैटर" -> curd, not_available. Human right, judge wrong: asks for 1 l dosa batter; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V04 line 17 (not_in_catalog): "शेज़वान चटनी" -> chilli sauce, not_available. Human right, judge wrong: asks for schezwan chutney; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V04 line 19 (product): "एक किलो कॉफ़ी" -> coffee powder, ready. Human right, judge wrong: asks for coffee; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V06 line 2 (product): "ಗೋಧಿ ಹಿಟ್ಟು ಎರಡು ಕೆಜಿ" -> wheat atta, ready. Human right, judge wrong: asks for poha; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V06 line 5 (product): "ಮೊಸರು ಐನೂರು ಗ್ರಾಂ" -> curd, ready. Human right, judge wrong: asks for curd; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- V06 line 10 (category): "ಅಡುಗೆ ಎಣ್ಣೆ ಒಂದು ಲೀಟರ್" -> coconut oil, check. Human right, judge wrong: asks for cooking oil; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V06 line 11 (product): "ಟೀ ಪುಡಿ ಇನ್ನೂರೈವತ್ತು ಗ್ರಾಂ" -> tea, ready. Human right, judge wrong: asks for tea patti; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- V06 line 15 (product): "ತುಪ್ಪ ಐನೂರು ಮಿಲಿ" -> ghee, ready. Human right, judge wrong: asks for tuppa anurumilla; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- V07 line 2 (product): "आटा दो किलो" -> besan, ready. Human right, judge wrong: asks for flour; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V07 line 8 (product): "आलू डेढ़ किलो" -> potato, ready. Human right, judge wrong: asks for potato 3 kg; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- V07 line 10 (category): "खाने का तेल एक लीटर" -> coconut oil, check. Human right, judge wrong: asks for cooking oil; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P16 line 9 (product): "apple - 500 gms. * 2" -> apple, ready. Human right, judge wrong: asks for 2 apples, 500 g each; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P17 line 5 (product): "Paneer 200 gms x 2" -> paneer, ready. Human right, judge wrong: asks for paneer; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P17 line 7 (product): "Rice 2kg x 5" -> rice (sona masoori), ready. Human right, judge wrong: asks for Rice 2kg x 5; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P21 line 6 (not_in_catalog): "Tomato Puree" -> tomato sauce, check. Human wrong, judge right: asks for tomato puree; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V10 line 11 (not_in_catalog): "ಘಾಟಿ ಮೆಣಸು ಕಾಲ್ ಕೆಜಿ" -> chilli flakes, not_available. Human right, judge wrong: asks for red chilli; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V12 line 2 (product): "ಕಡಲೆ ಒಂದೊಂದು ಕೆಜಿ" -> chana dal, check. Human right, judge wrong: asks for Bengal gram; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
