# LLM judge: tuning3, judge model qwen3.5:27b

215 lines, 24.9 min (6.9 s a line), cost Rs 0 (local).

**Cohen's Kappa: 0.38** (agreement 87%; trust the judge only if Kappa >= 0.6).

| | Judge: right | Judge: wrong | Judge: unclear |
|---|---|---|---|
| Human: right (202) | 175 | 27 | 0 |
| Human: wrong (13) | 2 | 11 | 0 |

Disagreements (human first, then judge):

- P07 line 1 (not_in_catalog): "Deepa oil - 3 l." -> olive oil, not_available. Human right, judge wrong: asks for Deepa brand cooking oil, 3 liters; general_group=True, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 11 (product): "ದಪ್ಪ ಅಕ್ಕಿ - 2 kg." -> rice (sona masoori), ready. Human right, judge wrong: asks for thick rice - 2 kg; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 16 (product): "ಜೀರಿಗೆ ಅಕ್ಕಿ - 2 kg." -> cumin seeds, ready. Human right, judge wrong: asks for cumin rice - 2 kg; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 19 (product): "ಕಲ್ಲು ಉಪ್ಪು - 1" -> salt, ready. Human right, judge wrong: asks for rock salt - 1; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 21 (not_in_catalog): "Gayathri powder - 1/2 kg." -> coffee powder, not_available. Human right, judge wrong: asks for Gayathri brand coffee powder, 0.5 kg; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P07 line 26 (product): "Maggi - pack of 8." -> noodles, ready. Human right, judge wrong: asks for Maggi noodles, pack of 8; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P07 line 29 (not_in_catalog): "Surf Top load - 2 l." -> detergent powder, not_available. Human right, judge wrong: asks for Surf top load detergent, 2 liters; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P07 line 35 (product): "Garlic ginger paste - 200 g." -> ginger, check. Human right, judge wrong: asks for garlic ginger paste, 200 g; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P08 line 6 (product): "Mirch -" -> green chilli, check. Human right, judge wrong: asks for Chilli; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P08 line 12 (not_in_catalog): "Lal Gajar" -> carrot, not_available. Human right, judge wrong: asks for red carrot; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P10 line 3 (product): "salted benne - 200 gms." -> butter, ready. Human right, judge wrong: asks for salted butter - 200 grams; general_group=False, store_sells=False, type_matches=True, quantity_ok=True
- V08 line 7 (not_in_catalog): "eradu kg ragi" -> ragi flour, ready. Human wrong, judge right: asks for 2 kg of ragi; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V09 line 14 (product): "कसूरी मेथी" -> methi seeds, check. Human right, judge wrong: asks for dried fenugreek leaves; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- V09 line 15 (product): "सब्जी मसाला" -> sambar powder, not_available. Human wrong, judge right: asks for vegetable masala; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P15 line 5 (product): "beans & carrot 1/4 kg each" -> beans, check. Human right, judge wrong: asks for beans and carrots, 0.25 kg of each; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P15 line 6 (product): "beans & carrot 1/4 kg each" -> carrot, ready. Human right, judge wrong: asks for beans and carrot, 0.25 kg of each; general_group=False, store_sells=True, type_matches=False, quantity_ok=False
- P18 line 1 (product): "Akki hittu" -> rice flour, ready. Human right, judge wrong: asks for rice flour; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 2 (product): "Jola hittu" -> jowar flour, ready. Human right, judge wrong: asks for jowar flour; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 3 (product): "Besan" -> besan, ready. Human right, judge wrong: asks for besan; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 4 (product): "Godhi hittu" -> wheat atta, ready. Human right, judge wrong: asks for wheat flour; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 5 (product): "Rave" -> sooji / rava, ready. Human right, judge wrong: asks for rava; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 6 (product): "Akki - basmati" -> basmati rice, ready. Human right, judge wrong: asks for basmati rice; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 7 (product): "Rave - sanna rave" -> sooji / rava, check. Human right, judge wrong: asks for fine semolina; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 8 (product): "Akki hittu" -> rice flour, ready. Human right, judge wrong: asks for rice flour; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P18 line 9 (product): "Avalakki - paper" -> poha, ready. Human right, judge wrong: asks for Avalakki paper; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P20 line 10 (product): "aada kilo besan" -> besan, ready. Human right, judge wrong: asks for half kilogram of gram flour; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P22 line 1 (product): "Lime dishwash liquid - 500ml." -> dishwash liquid, ready. Human right, judge wrong: asks for Lime dishwash liquid, 500ml; general_group=False, store_sells=False, type_matches=True, quantity_ok=True
- V11 line 16 (product): "achaar" -> mixed veg pickle, ready. Human right, judge wrong: asks for pickle; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V11 line 24 (product): "akki hattu kg" -> rice (sona masoori), check. Human right, judge wrong: asks for 1 kg of rice flour; general_group=False, store_sells=True, type_matches=False, quantity_ok=False
