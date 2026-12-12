# Recipe eval: tuning1 (tuning)
Fingerprint bdcae5bd4eca, recipes.py VERSION v2, 2026-12-12 16:03.
| Measure | Result |
| --- | --- |
| Diet violations (target 0) | **0** |
| Essential ingredients present (recall) | 96/102 = 94% |
| Lines that belong (precision) | 125/126 = 99% |
| Main amounts in range | 12/13 = 92% |
| Lines the store carries (diagnostic) | 96% |
| Gemini calls this run | 8, ₹10.40, median 7.25 s, max 8.6 s |
| Case | Dish | Viol. | Recall | Precision | Amounts | Missing | Extra lines |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | fish curry, 4 |   | 93% | 100% | fish 500 g ok | fenugreek seeds |  |
| T2 | dal khichdi, 4, Jain |   | 100% | 100% | rice 200 g ok, moong dal 150 g ok |  |  |
| T3 | palak paneer, 6 |   | 91% | 100% | spinach 2 bunch ok, paneer 400 g ok | kasuri methi |  |
| T4 | rajma chawal, 6, No onion, garlic |   | 93% | 100% | rajma 300 g ok, tomato 400 g ok | kasuri methi |  |
| T5 | dal tadka, 3, Vegan |   | 88% | 100% | toor dal 150 g ok | dried red chillies, kasuri methi |  |
| T6 | bisi bele bath, 4 |   | 93% | 100% | rice 200 g OUT, toor dal 100 g ok | dried red chillies |  |
| T7 | veg biryani, 8, Jain |   | 100% | 96% | basmati rice 600 g ok |  | coriander powder |
| T8 | vanilla cake, 5, Eggless |   | 100% | 100% | maida (all-purpose flour) 150 g ok, sugar 120 g ok |  |  |
