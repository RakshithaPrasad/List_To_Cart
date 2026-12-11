# LLM judge: test1, judge model qwen3.5:27b

207 lines, 21.6 min (6.3 s a line), cost Rs 0 (local).

**Cohen's Kappa: 0.73** (agreement 94%; trust the judge only if Kappa >= 0.6).

| | Judge: right | Judge: wrong | Judge: unclear |
|---|---|---|---|
| Human: right (183) | 173 | 10 | 0 |
| Human: wrong (24) | 3 | 21 | 0 |

Disagreements (human first, then judge):

- P03 line 1 (product): "Toned Milk" -> milk, ready. Human right, judge wrong: asks for toned milk; general_group=False, store_sells=False, type_matches=True, quantity_ok=True
- P12 line 11 (product): "masala oats - 1/2 kg." -> oats, not_available. Human wrong, judge right: asks for masala oats; general_group=False, store_sells=False, type_matches=True, quantity_ok=True
- V03 line 2 (not_in_catalog): "ಬ್ಯಾಡಗಿ ಮೆಣಸು ಕಾಲ್ ಕೆಜಿ" -> chilli sauce, not_available. Human right, judge wrong: asks for badagi red chilli powder 0.25 kg; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V03 line 3 (product): "ರವೆ ಅರ್ಧ ಕೆಜಿ" -> jaggery, ready. Human wrong, judge right: asks for powdered jaggery; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V03 line 5 (product): "ವರ್ಮಿಸೆಲ್ಲಿ ರೋಸ್ಟೆಡ್ ಅರ್ಧ ಕೆಜಿ" -> vermicelli, check. Human right, judge wrong: asks for semolina half kg; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V03 line 6 (not_in_catalog): "ಪೌಡರ್ಡ್ ಜಾಗರಿ ಅರ್ಧ ಕೆಜಿ" -> vermicelli, check. Human wrong, judge right: asks for roasted vermicelli; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V03 line 14 (product): "ಸೋಯಾ ಅರ್ಧ ಕೆಜಿ" -> soy sauce, ready. Human right, judge wrong: asks for soybeans half kg; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V03 line 16 (product): "ಅವಲಕ್ಕಿ ಕಾಲ್ ಕೆಜಿ" -> poha, ready. Human right, judge wrong: asks for poha half kg; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- V03 line 18 (product): "ಉಪ್ಪಿನಕಾಯಿ ಕಾಲ್ ಕೆಜಿ" -> mixed veg pickle, check. Human right, judge wrong: asks for half a kilo of pickle; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- V03 line 19 (product): "ಗ್ರೌಂಡ್ ನಟ್ ಕಾಲ್ ಕೆಜಿ" -> groundnut oil, check. Human right, judge wrong: asks for groundnuts 0.25 kg; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V07 line 2 (product): "आटा दो किलो" -> besan, ready. Human right, judge wrong: asks for wheat flour; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P21 line 7 (not_in_catalog): "Dessert" -> biscuits, not_available. Human right, judge wrong: asks for dessert; general_group=True, store_sells=False, type_matches=False, quantity_ok=True
- V10 line 11 (not_in_catalog): "ಘಾಟಿ ಮೆಣಸು ಕಾಲ್ ಕೆಜಿ" -> chilli flakes, not_available. Human right, judge wrong: asks for dried red chillies, 0.25 kg; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
