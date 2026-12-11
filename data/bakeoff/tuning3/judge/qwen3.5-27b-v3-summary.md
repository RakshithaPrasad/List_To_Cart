# LLM judge: tuning3, judge model qwen3.5:27b

215 lines, 23.2 min (6.5 s a line), cost Rs 0 (local).

**Cohen's Kappa: 0.62** (agreement 94%; trust the judge only if Kappa >= 0.6).

| | Judge: right | Judge: wrong | Judge: unclear |
|---|---|---|---|
| Human: right (201) | 192 | 9 | 0 |
| Human: wrong (14) | 3 | 11 | 0 |

Disagreements (human first, then judge):

- P07 line 1 (not_in_catalog): "Deepa oil - 3 l." -> olive oil, not_available. Human right, judge wrong: asks for Deepa brand cooking oil, 3 liters; general_group=True, store_sells=False, type_matches=False, quantity_ok=True
- P07 line 21 (not_in_catalog): "Gayathri powder - 1/2 kg." -> coffee powder, not_available. Human right, judge wrong: asks for Gayathri brand coffee powder; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P07 line 26 (product): "Maggi - pack of 8." -> noodles, ready. Human right, judge wrong: asks for Maggi noodles, pack of 8; general_group=False, store_sells=True, type_matches=True, quantity_ok=False
- P07 line 29 (not_in_catalog): "Surf Top load - 2 l." -> detergent powder, not_available. Human right, judge wrong: asks for Surf Top load detergent liquid; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- P07 line 35 (product): "Garlic ginger paste - 200 g." -> ginger, check. Human right, judge wrong: asks for ginger garlic paste; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P08 line 12 (not_in_catalog): "Lal Gajar" -> carrot, not_available. Human right, judge wrong: asks for red carrot; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V08 line 7 (not_in_catalog): "eradu kg ragi" -> ragi flour, ready. Human wrong, judge right: asks for 2 kg ragi; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- V09 line 14 (product): "कसूरी मेथी" -> methi seeds, check. Human right, judge wrong: asks for dried fenugreek leaves; general_group=False, store_sells=True, type_matches=False, quantity_ok=True
- V09 line 15 (product): "सब्जी मसाला" -> sambar powder, not_available. Human wrong, judge right: asks for vegetable masala; general_group=False, store_sells=False, type_matches=False, quantity_ok=True
- P20 line 9 (not_in_catalog): "kaal kg kadle" -> chana dal, check. Human wrong, judge right: asks for 0.25 kg chickpeas; general_group=False, store_sells=True, type_matches=True, quantity_ok=True
- P22 line 3 (not_in_catalog): "Dettol" -> toilet cleaner, not_available. Human right, judge wrong: asks for Dettol; general_group=True, store_sells=False, type_matches=False, quantity_ok=True
- V11 line 24 (product): "akki hattu kg" -> rice (sona masoori), check. Human right, judge wrong: asks for rice flour 1 kg; general_group=False, store_sells=True, type_matches=False, quantity_ok=False
