# LLM judge: tuning3, judge model qwen2.5:3b

215 lines, 8.8 min (2.5 s a line), cost Rs 0 (local).

**Cohen's Kappa: 0.26** (agreement 92%; trust the judge only if Kappa >= 0.6).

| | Judge: right | Judge: wrong | Judge: unclear |
|---|---|---|---|
| Human: right (202) | 193 | 9 | 0 |
| Human: wrong (13) | 9 | 4 | 0 |

Disagreements (human first, then judge):

- P07 line 10 (product): "ಉಪ್ಪಿಟ್ಟು ರವೆ - 1 kg" -> vermicelli, not_available. Human wrong, judge right: asks for semolina; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 16 (product): "ಜೀರಿಗೆ ಅಕ್ಕಿ - 2 kg." -> cumin seeds, ready. Human right, judge wrong: asks for 2 kg of cumin seeds; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 22 (product): "Red label - 1/4 kg." -> tea, ready. Human right, judge wrong: asks for Red label - 1/4 kg.; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 29 (not_in_catalog): "Surf Top load - 2 l." -> detergent powder, not_available. Human right, judge wrong: asks for Surf Top load - 2 l.; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P07 line 34 (product): "Bansi rave - 1/4 kg." -> sooji / rava, not_available. Human wrong, judge right: asks for semolina; general_group=False, store_sells=False, type_matches=True, quantity_ok=True
- P08 line 5 (not_in_catalog): "Cheri tomato - 1 box" -> tomato, not_available. Human right, judge wrong: asks for Cheri tomato - 1 box; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P08 line 7 (not_in_catalog): "Pasta" -> noodles, check. Human wrong, judge right: asks for pasta; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P08 line 12 (not_in_catalog): "Lal Gajar" -> carrot, not_available. Human right, judge wrong: asks for Lal Gajar; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V08 line 2 (not_in_catalog): "one ice cream" -> cream, check. Human wrong, judge right: asks for one ice cream; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V08 line 7 (not_in_catalog): "eradu kg ragi" -> ragi flour, ready. Human wrong, judge right: asks for 2 kg of ragi; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V09 line 12 (product): "शिमला मिर्च" -> capsicum, ready. Human right, judge wrong: asks for chilli powder; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V09 line 14 (product): "कसूरी मेथी" -> methi seeds, check. Human right, judge wrong: asks for dried fenugreek leaves; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V09 line 15 (product): "सब्जी मसाला" -> sambar powder, not_available. Human wrong, judge right: asks for सब्जी मसाला; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P20 line 4 (not_in_catalog): "Cream cheese" -> cream, check. Human wrong, judge right: asks for cream cheese; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P20 line 6 (category): "Oil - 500ml ." -> olive oil, ready. Human wrong, judge right: asks for Oil - 500ml; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P20 line 7 (not_in_catalog): "Ghee - organic - 1 kg." -> ghee, not_available. Human right, judge wrong: asks for Ghee - organic - 1 kg.; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P20 line 9 (not_in_catalog): "kaal kg kadle" -> chana dal, check. Human wrong, judge right: asks for chickpeas; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P22 line 3 (not_in_catalog): "Dettol" -> toilet cleaner, not_available. Human right, judge wrong: asks for Dettol; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
