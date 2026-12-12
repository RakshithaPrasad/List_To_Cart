# Recipe eval: test1 (test)
Fingerprint a98b00109d09, recipes.py VERSION v3, 2026-12-12 16:11. Frozen from tuning2.
| Measure | Result |
| --- | --- |
| Diet violations (target 0) | **0** |
| Essential ingredients present (recall) | 112/116 = 97% |
| Lines that belong (precision) | 144/148 = 97% |
| Main amounts in range | 8/10 = 80% |
| Lines the store carries (diagnostic) | 95% |
| Gemini calls this run | 8, ₹12.15, median 6.9 s, max 10.9 s |
| Case | Dish | Viol. | Recall | Precision | Amounts | Missing | Extra lines |
| --- | --- | --- | --- | --- | --- | --- | --- |
| X1 | chole, 4 |   | 95% | 100% | chickpeas (kabuli chana) 250 g ok | chole masala |  |
| X2 | dum aloo, 4, Jain |   | 100% | 90% | raw banana (in place of potato) 5 pc ok |  | cinnamon, cloves |
| X3 | masala dosa, 6, No onion, garlic |   | 100% | 100% | rice (dosa batter) 400 g ok, urad dal (dosa batter) 110 g ok, potato 600 g OUT |  |  |
| X4 | veg korma, 2, Vegan |   | 95% | 96% |  | cauliflower | coriander powder |
| X5 | veg pulao, 10 |   | 100% | 96% | basmati rice 1000 g ok |  | garam masala |
| X6 | sambar, 8, Jain |   | 85% | 100% | toor dal 300 g OUT | beans, dried red chillies |  |
| X7 | chicken curry, 6 |   | 100% | 100% | chicken 1000 g ok |  |  |
| X8 | pineapple cake, 15, Eggless |   | 100% | 100% | maida (all-purpose flour) 360 g ok, sugar 300 g ok |  |  |
