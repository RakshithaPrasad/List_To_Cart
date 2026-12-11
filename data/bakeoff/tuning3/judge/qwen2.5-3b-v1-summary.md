# LLM judge: tuning3, judge model qwen2.5:3b

215 lines, 10.4 min (2.9 s a line), cost Rs 0 (local).

**Cohen's Kappa: 0.23** (agreement 83%; trust the judge only if Kappa >= 0.6).

| | Judge: right | Judge: wrong | Judge: unclear |
|---|---|---|---|
| Human: right (202) | 170 | 32 | 0 |
| Human: wrong (13) | 5 | 8 | 0 |

Disagreements (human first, then judge):

- P02 line 3 (product): "Groundnut oil - five litre" -> groundnut oil, ready. Human right, judge wrong: The store does not sell groundnut oil in 5 litre quantities.
- V02 line 5 (product): "noodles 500 grams" -> noodles, check. Human right, judge wrong: The app's top pick is not the exact product type requested and the quantity is different.
- P07 line 1 (not_in_catalog): "Deepa oil - 3 l." -> olive oil, not_available. Human right, judge wrong: The app's product type (olive oil) is correct, but the quantity (3 l) is not available in the store.
- P07 line 2 (category): "Fortune - 3 l." -> coconut oil, check. Human right, judge wrong: The app's product type (cooking oil) does not match the store's product types (coconut oil).
- P07 line 12 (product): "ದಪ್ಪ ಅವಲಕ್ಕಿ - 1 kg" -> poha, ready. Human right, judge wrong: The app understood 'flattened rice' but the store does not sell flattened rice under that name.
- P07 line 13 (product): "Paper ಅವಲಕ್ಕಿ - 1/2 kg." -> poha, ready. Human right, judge wrong: The app's product type 'poha' does not match the requested item 'flattened rice'.
- P07 line 16 (product): "ಜೀರಿಗೆ ಅಕ್ಕಿ - 2 kg." -> cumin seeds, ready. Human right, judge wrong: App's product type 'cumin seeds' does not match the requested product 'rice'
- P07 line 21 (not_in_catalog): "Gayathri powder - 1/2 kg." -> coffee powder, not_available. Human right, judge wrong: The app understood the quantity as 0.5 kg but the store only sells 0.5 kg as 'Gayathri powder', not 'Coffee - Powder, Extra Strong, 500 g x 1'
- P07 line 26 (product): "Maggi - pack of 8." -> noodles, ready. Human right, judge wrong: The app's product type (noodles) does not match the store's product types (Maggi noodles are a specific brand of instant noodles, not a general category of noodles).
- P07 line 29 (not_in_catalog): "Surf Top load - 2 l." -> detergent powder, not_available. Human right, judge wrong: The app's product type (detergent powder) does not match the store's product types (detergent).
- P07 line 30 (product): "Comfort - 1 l." -> fabric conditioner, check. Human right, judge wrong: The app's product type is fabric conditioner, but the store does not sell perfume or fabric conditioner under that name.
- P08 line 1 (not_in_catalog): "Sourdough bread" -> bread, not_available. Human right, judge wrong: Sourdough bread is not sold at this store
- P08 line 2 (not_in_catalog): "A2 Milk - 1 litre" -> milk, not_available. Human right, judge wrong: A2 Milk is not sold in the store
- P08 line 3 (not_in_catalog): "Greek yogurt - 2" -> curd, not_available. Human right, judge wrong: Greek yogurt is not sold at this store
- P08 line 5 (not_in_catalog): "Cheri tomato - 1 box" -> tomato, not_available. Human right, judge wrong: The app's status is 'Not available', which is incorrect as the store sells tomatoes.
- P08 line 7 (not_in_catalog): "Pasta" -> noodles, check. Human wrong, judge right: The app's product type (noodles) matches the customer's request for pasta, and the status is 'Check these', allowing the customer to choose the appropriate product.
- P08 line 8 (not_in_catalog): "Mozzarella (fresh)" -> cream, not_available. Human right, judge wrong: The app understood 'mozzarella' which is a specific type of cheese, not cream
- P08 line 12 (not_in_catalog): "Lal Gajar" -> carrot, not_available. Human right, judge wrong: The store does not sell the product 'Lal Gajar'
- P10 line 3 (product): "salted benne - 200 gms." -> butter, ready. Human right, judge wrong: App's product type is butter, but the line asks for salted benne which is not butter
- P11 line 10 (product): "Sabja seeds." -> sabja, ready. Human right, judge wrong: The app understood 'basil seeds' which is not what the customer asked for (sabja seeds).
- P14 line 1 (product): "Tissue paper - 2 box" -> tissues, ready. Human right, judge wrong: The app's top pick is not a tissue, which is what the store sells.
- P14 line 7 (not_in_catalog): "Yogurt - greek - 2" -> curd, not_available. Human right, judge wrong: The app's product type 'curd' does not match the customer's request for 'greek yogurt'
- V05 line 10 (category): "Cooking oil 1 liter" -> coconut oil, check. Human right, judge wrong: The store does not sell coconut oil, only cooking oil.
- V08 line 7 (not_in_catalog): "eradu kg ragi" -> ragi flour, ready. Human wrong, judge right: The app understood the quantity correctly and the product type matches what the store sells.
- P15 line 1 (product): "Butter 200 gms" -> butter, ready. Human right, judge wrong: App's top pick is not butter but Butter Chiplets (Cubes)
- P15 line 2 (product): "tofu 1 pack" -> tofu, ready. Human right, judge wrong: Store does not sell Organic Masala Tofu - Soy Paneer, only tofu
- P18 line 9 (product): "Avalakki - paper" -> poha, ready. Human right, judge wrong: Avalakki is not a product type sold in the store, it is a local-language name for flattened rice which is a product type.
- P20 line 3 (product): "Bread - 1 pack" -> bread, ready. Human right, judge wrong: Store does not sell bread
- P20 line 4 (not_in_catalog): "Cream cheese" -> cream, check. Human wrong, judge right: The app's product type 'cream' matches the customer's request for 'cream cheese', and the quantity is correctly represented as none.
- P20 line 6 (category): "Oil - 500ml ." -> olive oil, ready. Human wrong, judge right: The app's product type (olive oil) matches the store's inventory and the quantity (500 ml) is correct.
- P20 line 7 (not_in_catalog): "Ghee - organic - 1 kg." -> ghee, not_available. Human right, judge wrong: The app's product type is 'ghee', but the store does not sell 'organic ghee'.
- P20 line 9 (not_in_catalog): "kaal kg kadle" -> chana dal, check. Human wrong, judge right: The app understood the quantity correctly and the product type is what the line asks for.
- P22 line 2 (product): "Washing powder - Surf excel." -> detergent powder, ready. Human right, judge wrong: The app's product type (detergent powder) does not match the customer's request (Surf excel washing powder).
- P22 line 3 (not_in_catalog): "Dettol" -> toilet cleaner, not_available. Human right, judge wrong: Dettol is a brand name and not a specific product type sold by the store
- P22 line 4 (product): "Comfort conditioner - fabric" -> fabric conditioner, ready. Human right, judge wrong: The app's product type is not what the line asks for
- V11 line 7 (product): "makhan" -> butter, ready. Human right, judge wrong: The store does not sell 'makhan', it only sells 'butter'.
- V11 line 22 (product): "avalakki ondu kg" -> poha, ready. Human right, judge wrong: The store does not sell avalakki or poha
