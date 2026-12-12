"""Build the demo store catalog (each product in several pack sizes) and simulated past orders.

Names and brands come from the BigBasket Kaggle dataset (data/raw/BigBasket Products.csv).
The dataset has no pack sizes, no plain fresh milk and no fresh chicken, so pack sizes,
prices and stock are simulated, and a few items are added by hand (source = manual).

Run: python3 scripts/build_catalog.py   -> data/catalog.csv, data/past_orders.csv
"""
import csv, re, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/raw/BigBasket Products.csv"

FRUIT_TYPES = ["Apples & Pomegranate", "Organic Fruits", "Exotic Fruits", "Mangoes", "Seasonal Fruits",
               "Banana, Sapota & Papaya", "Kiwi, Melon, Citrus Fruit"]
FRUIT_EXC = r"\+|cut|diced|peeled|single serve|slice|chunk|dried|raw|blossom|flower|stem|baby|salad"


# One entry per product type:
# (type, category, BigBasket "type" values, include regex, exclude regex,
#  pack sizes to cycle through, price per kg / l / piece in ₹, preferred brands, also called)
T = [
    # dairy
    ("milk", "dairy", ["Milk"], r"milk", r"flavou|powder|condensed|soya|almond|shake|lassi", ["500 ml", "1 l"], 56, ["Nandini", "Amul", "Heritage"], "doodh, dudh, haalu, paalu"),
    ("curd", "dairy", ["Curd"], r"curd|dahi", r"peanut|organic", ["400 g", "500 g", "1 kg"], 80, ["Nandini", "Amul", "Milky Mist"], "dahi, mosaru, thayir"),
    ("paneer", "dairy", ["Paneer, Tofu & Cream"], r"paneer", r"tofu|soy", ["200 g", "500 g"], 450, ["Amul", "Milky Mist", "Nandini"], "paneer, cottage cheese"),
    ("tofu", "plant-based", ["Paneer, Tofu & Cream", "Tofu"], r"tofu", r"^$", ["200 g"], 500, [], "soya paneer, soy paneer"),
    ("butter", "dairy", ["Butter & Margarine"], r"butter", r"margarine|peanut|garlic|spread", ["100 g", "500 g"], 560, ["Amul", "Nandini"], "makhan, benne"),
    ("cheese slices", "dairy", ["Cheese"], r"slice", r"^$", ["200 g"], 700, ["Amul", "Britannia"], "cheese, cheese slice"),
    ("ghee", "dairy", ["Ghee & Vanaspati"], r"ghee", r"vanaspati", ["500 ml", "1 l"], 650, ["Nandini", "Amul", "GRB"], "tuppa, desi ghee, neyyi, clarified butter"),
    ("buttermilk", "dairy", ["Buttermilk & Lassi"], r"butter ?milk", r"^$", ["200 ml"], 75, ["Nandini", "Amul"], "chaas, chhach, majjige, mor"),
    ("lassi", "dairy", ["Buttermilk & Lassi"], r"lassi", r"mango|rose", ["200 ml"], 125, ["Amul"], "lassi, sweet lassi"),
    ("cream", "dairy", ["Paneer, Tofu & Cream"], r"cream", r"whip|sour|topping", ["200 ml"], 380, ["Amul", "Milky Mist"], "fresh cream, malai"),
    # eggs and meat (real lists include them, so a sixth category)
    ("eggs", "eggs, meat & fish", ["Farm Eggs"], r"egg", r"^$", ["6 pc", "12 pc"], 7, [], "anda, motte, egg"),
    ("seer fish", "eggs, meat & fish", ["Fresh Fish"], r"seer", r"\+|head|finger|chunk", ["500 g"], 1100, [], "surmai, anjal, vanjaram, king fish"),
    ("rohu", "eggs, meat & fish", ["Fresh Fish"], r"rohu", r"\+|head|finger|chunk", ["500 g"], 300, [], "rui, rohu fish"),
    ("mackerel", "eggs, meat & fish", ["Fresh Fish"], r"mackerel", r"\+|head|finger|chunk", ["500 g"], 300, [], "bangda, bangude, ayala"),
    ("prawns", "eggs, meat & fish", ["Fresh Fish"], r"prawn", r"\+|head|finger|chunk", ["250 g"], 800, [], "jhinga, sigadi, chemmeen, shrimp"),
    ("basa", "eggs, meat & fish", ["Fresh Fish", "Frozen Fish & Seafood"], r"basa", r"\+|head|finger|chunk", ["500 g"], 450, [], "basa fillet, fish fillet"),
    ("mutton", "eggs, meat & fish", ["Fresh Mutton"], r"mutton", r"\+|mince|liver|bones|shoulder", ["500 g"], 800, [], "gosht, kuri mamsa, mutton curry cut"),
    ("mutton keema", "eggs, meat & fish", ["Fresh Mutton"], r"mince", r"\+|head|finger|chunk", ["500 g"], 850, [], "keema, kheema, mutton mince"),
    ("mutton liver", "eggs, meat & fish", ["Fresh Mutton"], r"liver", r"\+|head|finger|chunk", ["250 g"], 500, [], "kaleji, mutton liver"),
    # staples
    ("rice (sona masoori)", "staples", ["Raw Rice"], r"sona|masoori|masuri", r"organic|brown|broken|\+", ["5 kg", "1 kg", "10 kg"], 70, [], "chawal, akki, sona masoori, rice"),
    ("basmati rice", "staples", ["Basmati Rice"], r"basmati", r"broken|tukda|\+|brown", ["1 kg", "5 kg"], 130, ["India Gate", "Daawat"], "basmati chawal, basmati akki"),
    ("wheat atta", "staples", ["Atta Whole Wheat"], r"atta|wheat", r"gluten|low gi|\+|multigrain", ["5 kg", "10 kg", "1 kg"], 50, ["Aashirvaad", "Pillsbury"], "atta, gehun atta, godhi hittu, godihittu, wheat flour"),
    ("rice flour", "staples", ["Rice & Other Flours", "Organic Flours"], r"rice flour|akki hittu", r"red|\+", ["500 g", "1 kg"], 80, [], "chawal ka atta, akki hittu, rice powder"),
    ("jowar flour", "staples", ["Rice & Other Flours", "Organic Flours", "Organic Millet & Flours"], r"jowar", r"\+|mix", ["1 kg", "500 g"], 90, [], "jowar atta, jola hittu, jolada hittu, sorghum flour"),
    ("ragi flour", "staples", ["Rice & Other Flours", "Organic Flours", "Organic Millet & Flours"], r"ragi", r"\+|mix|malt", ["1 kg", "500 g"], 80, [], "ragi hittu, nachni atta, finger millet flour"),
    ("besan", "staples", ["Sooji, Maida & Besan"], r"besan|gram flour", r"\+", ["500 g", "1 kg"], 110, [], "besan, kadale hittu, gram flour"),
    ("sooji / rava", "staples", ["Sooji, Maida & Besan"], r"sooji|suji|rava|semolina", r"\+|vermicelli", ["500 g", "1 kg"], 60, [], "suji, rava, rave, bombay rava"),
    ("poha", "staples", ["Poha, Sabudana & Murmura"], r"poha|avalakki|aval", r"ready|\+|red|low gi", ["500 g", "1 kg"], 70, [], "poha, avalakki, aval, flattened rice"),
    ("toor dal", "staples", ["Toor, Channa & Moong Dal"], r"toor|arhar|tur ", r"\+|organic", ["1 kg", "500 g"], 160, ["Tata Sampann"], "arhar dal, togari bele, tuvar dal"),
    ("moong dal", "staples", ["Toor, Channa & Moong Dal"], r"moong", r"\+|organic|whole", ["500 g", "1 kg"], 140, ["Tata Sampann"], "moong dal, hesaru bele"),
    ("chana dal", "staples", ["Toor, Channa & Moong Dal"], r"chana|channa", r"\+|organic|roasted", ["500 g", "1 kg"], 100, ["Tata Sampann"], "chana dal, kadale bele, bengal gram"),
    ("urad dal", "staples", ["Urad & Other Dals"], r"urad", r"\+|organic|whole|black", ["500 g", "1 kg"], 150, [], "urad dal, uddina bele"),
    ("sugar", "staples", ["Sugar & Jaggery"], r"sugar", r"jaggery|brown|free|cube|icing|low gi|sweet care|coconut", ["1 kg", "5 kg"], 48, [], "cheeni, shakkar, sakkare"),
    ("jaggery", "staples", ["Sugar & Jaggery", "Organic Sugar, Jaggery"], r"jaggery|gud|bella", r"powder\+", ["500 g", "1 kg"], 80, [], "gud, bella, vellam"),
    ("salt", "staples", ["Salts"], r"salt", r"rock|black|pink|sea|himalayan|low sodium|lite", ["1 kg"], 28, ["Tata"], "namak, uppu"),
    ("sunflower oil", "staples", ["Sunflower, Rice Bran Oil"], r"sunflower", r"\+", ["1 l", "5 l"], 160, ["Fortune", "Gold Winner", "Freedom"], "refined oil, sunflower enne, surajmukhi tel"),
    ("groundnut oil", "staples", ["Groundnut Oil", "Organic Edible Oil, Ghee"], r"groundnut|peanut", r"\+", ["1 l", "5 l"], 200, [], "kadlekai enne, moongphali tel, peanut oil"),
    ("olive oil", "staples", ["Olive & Canola Oils", "Pure, Pomace Olive Oil", "Extra Virgin Olive Oil"], r"olive", r"\+|spray", ["500 ml", "1 l"], 900, [], "olive oil"),
    ("coconut oil", "staples", ["Other Edible Oils"], r"coconut", r"\+|virgin", ["500 ml", "1 l"], 300, ["Parachute"], "kobbari enne, nariyal tel, thengai ennai"),
    ("tea", "staples", ["Leaf & Dust Tea"], r"tea", r"green|\+", ["250 g", "500 g", "1 kg"], 500, ["Red Label", "Tata Tea", "Taj Mahal"], "chai, chai patti, tea pudi, red label"),
    ("coffee powder", "staples", ["Ground Coffee"], r"coffee", r"\+|bean", ["200 g", "500 g"], 900, ["Bru", "Narasus", "Cothas"], "coffee pudi, filter coffee, kaapi"),
    ("honey", "staples", ["Honey"], r"honey", r"\+|lemon|ginger|ashwagandha|tulsi|cinnamon", ["250 g", "500 g"], 600, ["Dabur", "Saffola"], "shahad, jenu tuppa, jenu"),
    ("peanut butter", "staples", ["Choco & Nut Spread"], r"peanut butter", r"\+|chocolate|coconut|honey|jaggery|dark|jelly", ["340 g", "1 kg"], 500, [], "peanut butter, kadlekai butter"),
    ("noodles", "staples", ["Instant Noodles"], r"noodle|maggi", r"cup|\+", ["280 g", "560 g"], 210, ["Maggi"], "maggi, noodles"),
    ("bread", "staples", ["Milk, White & Sandwich", "Brown, Wheat & Multigrain"], r"bread", r"\+", ["400 g"], 110, [], "bread, double roti"),
    ("masoor dal", "staples", ["Urad & Other Dals", "Organic Dals & Pulses"], r"masoo?r", r"\+|whole|malka", ["500 g", "1 kg"], 120, ["Tata Sampann"], "masur dal, mysore bele, red lentils, lal masoor"),
    ("rajma", "staples", ["Urad & Other Dals", "Organic Dals & Pulses"], r"rajma", r"\+", ["500 g"], 160, [], "kidney beans, capparadavare, rajmah"),
    ("tamarind", "staples", ["Whole Spices", "Organic Masalas & Spices", "Cooking Pastes"], r"tamarind|hunise", r"\+|chutney|rice|concentrate", ["500 g"], 200, [], "imli, hunase hannu, hunisehannu, puli"),
    ("garlic pickle", "staples", ["Other Veg Pickle"], r"pickle - garlic|garlic pickle", r"\+", ["300 g"], 400, ["MTR", "Mother"], "lehsun achar, garlic achar, bellulli uppinakayi"),
    ("mixed veg pickle", "staples", ["Other Veg Pickle"], r"mix", r"\+|olive|ready", ["300 g"], 350, ["MTR", "Mother"], "mix achar, mixed pickle, mix uppinakayi"),
    ("vinegar", "staples", ["Regular & White Vinegar", "Vinegar"], r"vinegar", r"\+|apple|cider|chilli|spicy|malt", ["500 ml"], 100, [], "sirka, white vinegar, synthetic vinegar"),
    ("soy sauce", "staples", ["Chilli & Soya Sauce", "Thai & Asian Sauces"], r"soy", r"\+|marinade|honey", ["200 g"], 400, ["Ching", "Dr. Oetker", "Weikfield"], "soya sauce, dark soy sauce"),
    ("chilli sauce", "staples", ["Chilli & Soya Sauce"], r"chill?i sauce", r"\+|sweet|bhut|garlic|green|secret red", ["200 g"], 350, ["Ching", "Weikfield", "Dr. Oetker"], "red chilli sauce"),
    ("tomato sauce", "staples", ["Tomato Ketchup & Sauces"], r"tomato|hot & sweet|sweet & spicy", r"\+|ketchup|bhoot", ["500 g"], 200, ["MAGGI", "Kissan"], "sauce, hot & sweet sauce"),
    ("ketchup", "staples", ["Tomato Ketchup & Sauces"], r"ketchup", r"\+|no salt|imported|organic", ["500 g"], 200, ["Kissan", "MAGGI", "Heinz"], "tomato ketchup, sauce"),
    ("vermicelli", "staples", ["Vermicelli"], r"vermicelli|semiya", r"\+|millet|rice", ["400 g"], 120, ["MTR", "Bambino", "Anil"], "semiya, shavige, sevai, seviyan, bambino"),
    ("murmura", "staples", ["Poha, Sabudana & Murmura", "Organic Rice, Other Rice"], r"puff|murmur|kadle puri", r"\+|salted", ["250 g"], 120, [], "puffed rice, mandakki, kadle puri, kurmura, churmuri, charmuri"),
    ("papad", "staples", ["Papads, Ready To Fry"], r"papad|appalam|happala", r"\+|onion|ring|mini|pani puri|chips|sago|sabudana|masala|chilli", ["200 g"], 300, ["Lijjat", "Mother", "Atish"], "happala, appalam, pappadam"),
    ("sabudana", "staples", ["Poha, Sabudana & Murmura"], r"sabudana|sago", r"\+", ["500 g"], 120, [], "sago, sabakki, javvarisi, tapioca pearls"),
    ("oats", "staples", ["Oats & Porridge"], r"oats", r"\+|masala|granola|millet|choco|flavou|muesli|fruit|nut|honey|biscuit|cookie|bar", ["1 kg"], 180, ["Quaker", "Saffola", "Kelloggs"], "rolled oats, jai, oatmeal"),
    # masalas
    ("turmeric powder", "masalas", ["Powdered Spices"], r"turmeric|haldi", r"\+|latte", ["100 g", "200 g"], 350, ["MDH", "Everest", "Eastern"], "haldi, arishina, manjal"),
    ("chilli powder", "masalas", ["Powdered Spices"], r"chill?[iy] powder|mirch", r"\+|kashmiri", ["100 g", "200 g"], 400, ["MDH", "Everest", "Eastern"], "red chilli powder, lal mirch, menasina pudi, khara pudi"),
    ("coriander powder", "masalas", ["Powdered Spices"], r"coriander|dhania|dhaniya", r"\+|cumin|jeera", ["100 g", "200 g"], 300, ["MDH", "Everest"], "dhania powder, dhaniya pudi, dhaniya masala, dhania masala"),
    ("cumin seeds", "masalas", ["Whole Spices"], r"cumin|jeera", r"\+|black|shahi|powder", ["100 g", "200 g"], 600, [], "jeera, jeerige"),
    ("mustard seeds", "masalas", ["Whole Spices"], r"mustard|sasive|\brai\b", r"\+|yellow|kalonji", ["100 g"], 200, [], "rai, sarson, sasive"),
    ("garam masala", "masalas", ["Blended Masalas"], r"garam masala", r"\+", ["100 g"], 900, ["MDH", "Everest"], "garam masala"),
    ("sambar powder", "masalas", ["Blended Masalas"], r"sambar|sambhar", r"\+|rasam", ["100 g", "200 g"], 600, ["MTR", "Eastern"], "sambar pudi, sambar masala"),
    ("jeera powder", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"(jeera|cumin)(/\w+)? powder", r"\+|jaljeera", ["100 g"], 700, ["Everest", "MDH", "Catch"], "cumin powder, jeera pudi, jeerige pudi"),
    ("hing", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"hing\b|asafoetida", r"\+|tea|crystal", ["50 g", "100 g"], 2000, ["Everest", "MDH", "LG"], "hing, asafoetida, ingu, perungayam"),
    ("methi seeds", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"methi|fenugreek", r"\+|kasuri|powder|vinegar|ground|leaves", ["100 g"], 150, [], "methi dana, menthya, menthe, fenugreek seeds, vendhayam"),
    ("ajwain", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"ajwain|carom", r"\+|cracker|honey", ["100 g"], 300, [], "om kalu, carom seeds, omam"),
    ("fennel seeds", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"fennel|saunf|sompu", r"\+|powder|honey", ["100 g"], 300, [], "saunf, sompu, badi saunf"),
    ("cardamom", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"cardamom|elakki|elaichi", r"\+|black|badi|powder|tea|chai", ["50 g"], 3000, [], "elaichi, elakki, yelakki, choti elaichi"),
    ("cinnamon", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"cinnamon|dalchini|chakke", r"\+|honey|tea|jam|jelly|gum|oat|coffee|powder", ["50 g"], 800, [], "dalchini, chakke, lavanga chakke"),
    ("cloves", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"clove|lavanga\b|lavanga ", r"\+|bay|honey|tea|oil|garlic", ["50 g"], 1500, [], "laung, lavanga"),
    ("bay leaves", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"bay lea", r"\+", ["50 g"], 400, [], "tej patta, pulao ele, lavangada ele"),
    ("black pepper", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"black pepper|kari menasu|kali mirch", r"\+|powder|sauce|grinder|candy|white|wok|ground", ["100 g"], 900, [], "kali mirch, kari menasu, menasu, milagu, whole pepper"),
    ("pepper powder", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"pepper powder", r"\+|white", ["100 g"], 1000, ["Everest", "MDH", "Catch"], "black pepper powder, kali mirch powder, menasu pudi"),
    ("chaat masala", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"cha+t masala", r"\+", ["100 g"], 600, ["Everest", "MDH", "Catch"], "chat masala"),
    ("amchur powder", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"amch[ou]+r|mango powder", r"\+", ["100 g"], 500, [], "amchoor, dry mango powder"),
    ("oregano", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"oregano", r"\+|snack|masala|seasoning", ["25 g"], 3000, [], "pizza herbs, oregano leaves"),
    ("chilli flakes", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"chill?i flakes", r"\+", ["40 g"], 2000, [], "red chilli flakes, pizza chilli"),
    ("kala namak", "masalas", ["Powdered Spices", "Whole Spices", "Blended Masalas", "Organic Masalas & Spices", "Herbs, Seasonings & Rubs", "Herbs & Seasoning", "Salts"], r"black salt|kala namak", r"\+|grinder", ["100 g"], 300, [], "black salt, sanchal, kappu uppu"),
    # vegetables (all Fresho in the dataset, so alternatives are varieties, not brands)
    ("onion", "vegetables", ["Potato, Onion & Tomato", "Organic Vegetables"], r"onion", r"spring|sliced|diced|chopped|\+", ["1 kg", "2 kg"], 40, [], "pyaz, eerulli, erulli, kanda, ullipaya"),
    ("tomato", "vegetables", ["Potato, Onion & Tomato", "Organic Vegetables"], r"tomato", r"diced|cherry|puree|green|\+", ["500 g", "1 kg"], 40, [], "tamatar, tomoto, takkali"),
    ("potato", "vegetables", ["Potato, Onion & Tomato", "Organic Vegetables"], r"potato", r"sweet|baby|\+|cut|wedges", ["1 kg"], 40, [], "aloo, aloogadde, batata"),
    ("green chilli", "vegetables", ["Lemon, Ginger & Garlic", "Indian & Exotic Herbs", "Organic Vegetables"], r"chill?i", r"\+|red|dry|bhaji|bajji", ["100 g", "250 g"], 80, [], "hari mirch, hasi menasinakai, mirchi"),
    ("ginger", "vegetables", ["Lemon, Ginger & Garlic", "Organic Vegetables"], r"ginger", r"\+|&|paste|chopped|mango", ["100 g", "250 g"], 150, [], "adrak, shunti, inji"),
    ("garlic", "vegetables", ["Lemon, Ginger & Garlic", "Organic Vegetables"], r"garlic", r"\+|&|paste|chopped|peeled", ["100 g", "250 g"], 200, [], "lehsun, bellulli, poondu"),
    ("lemon", "vegetables", ["Lemon, Ginger & Garlic", "Organic Vegetables"], r"lemon", r"\+|grass", ["250 g"], 120, [], "nimbu, nimbe hannu"),
    ("carrot", "vegetables", ["Root Vegetables", "Organic Vegetables"], r"carrot", r"\+|cut|baby", ["500 g"], 60, [], "gajar, carrot"),
    ("beans", "vegetables", ["Beans, Brinjals & Okra", "Organic Vegetables"], r"beans", r"\+|cut|sprout", ["250 g", "500 g"], 80, [], "french beans, hurali kai"),
    ("coriander leaves", "green leafy vegetables", ["Indian & Exotic Herbs", "Leafy Vegetables"], r"coriander", r"chopped|\+", ["100 g"], 100, [], "dhania patta, hara dhania, kottambari soppu, kotmbri, kothamalli"),
    ("curry leaves", "green leafy vegetables", ["Indian & Exotic Herbs", "Leafy Vegetables"], r"curry leaves", r"\+", ["100 g"], 100, [], "kadi patta, karibevu, karuveppilai"),
    ("mint", "green leafy vegetables", ["Leafy Vegetables", "Organic Vegetables", "Indian & Exotic Herbs"], r"mint", r"chopped|\+", ["100 g"], 100, [], "pudina, pudina soppu"),
    ("basil", "green leafy vegetables", ["Leafy Vegetables", "Organic Vegetables", "Indian & Exotic Herbs"], r"basil|tulsi", r"\+", ["100 g"], 400, [], "tulsi, tulasi, italian basil"),
    ("spring onion", "green leafy vegetables", ["Leafy Vegetables", "Organic Vegetables"], r"spring onion", r"chopped|\+", ["250 g"], 80, [], "hara pyaz, eerulli soppu, scallion"),
    ("spinach", "green leafy vegetables", ["Leafy Vegetables", "Organic Vegetables"], r"palak|spinach", r"chopped|\+", ["250 g"], 80, [], "palak, palak soppu, spinach"),
    ("methi", "green leafy vegetables", ["Leafy Vegetables", "Organic Vegetables"], r"methi", r"chopped|\+", ["250 g"], 100, [], "menthya soppu, fenugreek leaves, methi saag"),
    ("amaranthus", "green leafy vegetables", ["Leafy Vegetables", "Organic Vegetables"], r"amaranth", r"chopped|\+", ["250 g"], 80, [], "chaulai, harive soppu, dantu soppu, rajgira"),
    ("broccoli", "vegetables", ["Exotic Vegetables", "Organic Vegetables"], r"broccoli", r"floret|\+", ["250 g"], 240, [], "broccoli"),
    ("ladies finger", "vegetables", ["Beans, Brinjals & Okra", "Organic Vegetables"], r"ladies finger|okra|bhindi", r"diced|\+", ["500 g"], 60, [], "bhindi, okra, bende kai, lady finger"),
    ("capsicum", "vegetables", ["Cucumber & Capsicum", "Organic Vegetables", "Exotic Vegetables"], r"capsicum", r"red|yellow|purple|diced|\+", ["500 g"], 70, [], "shimla mirch, donne menasinakai, green capsicum"),
    ("red bell pepper", "vegetables", ["Cucumber & Capsicum", "Organic Vegetables", "Exotic Vegetables"], r"capsicum - red", r"diced|\+", ["250 g"], 240, [], "red capsicum, lal shimla mirch"),
    ("yellow bell pepper", "vegetables", ["Cucumber & Capsicum", "Organic Vegetables", "Exotic Vegetables"], r"capsicum - yellow", r"diced|\+", ["250 g"], 240, [], "yellow capsicum, peeli shimla mirch"),
    ("sweet corn", "vegetables", ["Exotic Vegetables", "Organic Vegetables"], r"sweet corn", r"kernel|pellet", ["2 pc"], 20, [], "bhutta, makai, makka, mekke jola, musukina jola, corn"),   # plain "jola" stays jowar (user)
    ("baby corn", "vegetables", ["Exotic Vegetables", "Cut & Peeled Veggies"], r"baby corn", r"^$", ["200 g"], 200, [], "baby corn"),
    ("brinjal", "vegetables", ["Beans, Brinjals & Okra", "Organic Vegetables"], r"brinjal", r"\+", ["500 g"], 50, [], "baingan, badanekai, eggplant, vankaya"),
    ("cauliflower", "vegetables", ["Cabbage & Cauliflower", "Organic Vegetables"], r"cauliflower", r"cut|\+", ["1 pc"], 35, [], "gobi, phool gobi, hookosu"),
    ("cabbage", "vegetables", ["Cabbage & Cauliflower", "Organic Vegetables"], r"cabbage", r"grated|chinese|red|\+", ["1 pc"], 30, [], "patta gobi, band gobi, kosu, ele kosu"),
    ("green peas", "vegetables", ["Frozen Vegetables", "Organic Vegetables", "Beans, Brinjals & Okra"], r"green peas", r"coated|wasabi|\+", ["500 g"], 120, [], "matar, batani, hasi batani, peas"),
    ("lauki", "vegetables", ["Gourd, Pumpkin, Drumstick", "Organic Vegetables"], r"bottle gourd", r"diced|\+", ["1 pc"], 35, [], "bottle gourd, ghiya, dudhi, sorekai"),
    ("radish", "vegetables", ["Root Vegetables", "Organic Vegetables"], r"radish", r"sliced|\+", ["500 g"], 50, [], "mooli, moolangi, mullangi"),
    ("beetroot", "vegetables", ["Root Vegetables", "Organic Vegetables"], r"beetroot", r"diced|julienne|\+", ["500 g"], 60, [], "chukandar, beet, beetroot"),
    # fruits (all Fresho in the dataset, so alternatives are varieties; deduped by name like vegetables)
    ("banana", "fruits", FRUIT_TYPES, r"^banana", FRUIT_EXC + r"", ["6 pc"], 8, [], "kela, bale hannu, balehannu, yelakki, elakki, vazhaipazham"),
    ("apple", "fruits", FRUIT_TYPES, r"^apple", FRUIT_EXC + r"", ["1 kg"], 220, [], "seb, sebu, saeb"),
    ("pomegranate", "fruits", FRUIT_TYPES, r"pomegranate", FRUIT_EXC + r"", ["1 kg"], 230, [], "anar, anaar, dalimbe"),
    ("mosambi", "fruits", FRUIT_TYPES, r"mosambi", FRUIT_EXC + r"", ["1 kg"], 90, [], "sweet lime, musambi, mosumbi"),
    ("orange", "fruits", FRUIT_TYPES, r"orange", FRUIT_EXC + r"", ["1 kg"], 160, [], "santra, kittale, narangi"),
    ("papaya", "fruits", FRUIT_TYPES, r"papaya", FRUIT_EXC + r"", ["1 pc"], 60, [], "papita, parangi hannu, papaya"),
    ("watermelon", "fruits", FRUIT_TYPES, r"watermelon", FRUIT_EXC + r"", ["1 pc"], 70, [], "tarbooz, tarbuj, kallangadi"),
    ("muskmelon", "fruits", FRUIT_TYPES, r"muskmelon", FRUIT_EXC + r"", ["1 pc"], 60, [], "kharbooja, kharbuja, kharbuj"),
    ("grapes", "fruits", FRUIT_TYPES, r"grapes", FRUIT_EXC + r"", ["500 g"], 130, [], "angoor, angur, drakshi"),
    ("guava", "fruits", FRUIT_TYPES, r"guava", FRUIT_EXC + r"", ["500 g"], 110, [], "amrood, amrud, seebe hannu, perala"),
    ("pineapple", "fruits", FRUIT_TYPES, r"pineapple", FRUIT_EXC + r"", ["1 pc"], 80, [], "ananas, anaanas"),
    ("sapota", "fruits", FRUIT_TYPES, r"sapota", FRUIT_EXC + r"", ["500 g"], 100, [], "chikoo, chiku, sapota"),
    ("mango", "fruits", FRUIT_TYPES, r"mango", FRUIT_EXC + r"|raw|powder", ["1 kg"], 150, [], "aam, mavina hannu, alphonso, banganapalli"),
    ("kiwi", "fruits", FRUIT_TYPES, r"kiwi", FRUIT_EXC + r"", ["3 pc"], 25, [], "kiwi fruit"),
    ("pear", "fruits", FRUIT_TYPES, r"\bpear\b", FRUIT_EXC + r"", ["500 g"], 250, [], "nashpati, naspati, pear"),
    ("avocado", "fruits", FRUIT_TYPES, r"avocado", FRUIT_EXC + r"", ["1 pc"], 120, [], "butter fruit, avacado"),
    # snacks & drinks, personal care (from items on tuning-half lists: Bournvita, Dark Fantasy, Lux soap)
    ("health drink", "snacks & drinks", ["Kids (5+Yrs)", "Men & Women"], r"health drink|nutrition drink|bournvita|horlicks|boost",
     r"\+|little champs|protein|women|mother|lite|pouch|cookie|biscuit|badam|whey|pediasure|magic", ["500 g"], 450,
     ["Bournvita", "Horlicks", "Boost"], "bournvita, horlicks, boost, complan, malt drink, chocolate health drink"),
    ("biscuits", "snacks & drinks", ["Cream Biscuits & Wafers", "Cookies", "Marie, Health, Digestive", "Glucose & Milk Biscuits"],
     r"biscuit|cookie", r"\+|gluten|sugar ?free|pack of|family pack|combo", ["200 g"], 350,
     ["Sunfeast", "Britannia", "Parle"], "biscuit, biscuits, cookies, dark fantasy, good day, marie, parle-g"),
    ("bath soap", "personal care", ["Bathing Bars & Soaps"], r"soap|bar", r"\+|pack of|buy|combo|hand|baby|gift|super saver|\dx|x\d",
     ["1 pc"], 40, ["Lux", "Santoor", "Mysore Sandal"], "soap, bathing soap, sabun, snana sopu, lux, santoor, mysore sandal"),
    ("candles", "household", ["Candles & Match Box"], r"candle", r"\+|scented|decorative|birthday|floating|tealight|beaded|diya|metal",
     ["6 pc"], 10, [], "candle, mombatti, mombathi, wax candle"),
    # household
    ("dishwash bar", "household", ["Dishwash Bars & Powders"], r"bar", r"\+|powder", ["500 g"], 120, ["Vim", "Exo", "Pril"], "vim bar, bartan sabun, pathre sopu"),
    ("dishwash liquid", "household", ["Dishwash Liquids & Pastes"], r"liquid|gel", r"\+|refill", ["500 ml"], 220, ["Vim", "Pril", "Exo"], "vim liquid, dish soap"),
    ("detergent powder", "household", ["Detergent Powder, Liquid"], r"powder", r"\+", ["1 kg"], 120, ["Surf Excel", "Ariel", "Tide"], "surf, washing powder, sabun pudi"),
    ("floor cleaner", "household", ["Floor & Other Cleaners"], r"floor", r"\+|wipe", ["1 l"], 200, ["Lizol", "Domex"], "lizol, phenyl, floor liquid"),
    ("toilet cleaner", "household", ["Toilet Cleaners"], r"toilet", r"\+|tablet|block|brush", ["500 ml", "1 l"], 180, ["Harpic", "Domex"], "harpic, toilet liquid"),
    ("garbage bags", "household", ["Garbage Bags"], r"garbage", r"\+", ["30 pc"], 3, [], "dustbin bags, dustbin cover, kasa cover"),
    ("scrub pad", "household", ["Utensil Scrub-Pad, Glove"], r"scrub pad|scrub sponge|scrubber|sponge", r"\+|brush|glove|combo|bathroom|tile", ["3 pc"], 20, ["Scotch brite", "Exo", "Vim"], "scrubber, bartan scrubber, steel wool, scotch brite, paatre tikkuva"),
    ("kitchen towel", "household", ["Kitchen Rolls", "Paper Napkin, Tissue Box"], r"kitchen towel", r"\+|washable|reusable|non-woven|combo", ["2 pc"], 60, ["Origami", "Selpak", "Paseo"], "kitchen roll, paper towel, tissue roll"),
    ("butter paper", "household", ["Aluminium Foil, Clingwrap", "Bakeware Accessories"], r"parchment|butter paper|baking paper", r"\+|cup", ["1 pc"], 150, [], "baking paper, parchment paper"),
    ("aluminium foil", "household", ["Aluminium Foil, Clingwrap"], r"alumin[iu]+m foil|foil - ", r"\+|container", ["1 pc"], 120, ["Hindalco", "BB Home"], "foil, silver foil, foil paper"),
    ("ziplock bags", "household", ["Aluminium Foil, Clingwrap", "Garbage Bags"], r"zip|sandwich bag", r"\+", ["1 pc"], 200, ["Glad"], "zip lock, zipper bags, ziploc, freezer bags"),
    ("fabric conditioner", "household", ["Fabric Pre, Post Wash"], r"conditioner|softener", r"\+|^softouch", ["860 ml"], 260, ["Comfort", "Softouch"], "comfort, fabric softener, softener"),
    ("air freshener", "household", ["Air Freshener"], r"freshener|spray|zipper|gel", r"\+|car|refill|diffuser", ["1 pc"], 150, ["Odonil", "Aer", "Ambi Pur"], "room freshener, room spray, odonil"),
    ("mosquito vaporiser refill", "household", ["Mosquito Repellent"], r"refill", r"\+|machine|combo|patch", ["1 pc"], 80, ["Good knight", "All Out", "Mortein"], "good knight refill, all out refill, liquidator, mosquito liquid, machine refill"),
    ("mosquito coil", "household", [], r"coil", r"\+", ["10 pc"], 4, [], "machar coil, soll coil, mosquito batti"),
    ("cockroach gel", "household", ["Insect Repellent"], r"gel", r"\+", ["1 pc"], 120, [], "roach gel, cockroach killer gel, jirale gel"),
    ("cockroach chalk", "household", ["Insect Repellent"], r"chalk", r"\+", ["1 pc"], 25, [], "lakshman rekha, chalk, jirale chalk"),
    ("tissues", "household", ["Paper Napkin, Tissue Box"], r"facial tissue|tissue box|hanky|napkin", r"\+|toilet|kitchen|party|sanitary|floral", ["1 pc"], 100, ["Origami", "Selpak", "Paseo"], "tissue paper, napkins, facial tissue, tissue box"),
    ("batteries", "household", ["Battery & Electrical"], r"battery", r"\+|charger|rechargeable|free|combo|button|9v", ["4 pc"], 30, ["Duracell", "Eveready", "Panasonic"], "cell, pencil cell, AA battery, AAA battery"),
    ("matchbox", "household", [], r"matchbox", r"\+", ["10 pc"], 2, [], "match box, maachis, benki potna, kaddi potna, theepetti"),
    # dry fruits & seeds
    ("cashews", "dry fruits & seeds", ["Cashews", "Almonds", "Raisins", "Other Dry Fruits", "Organic Dry Fruits"], r"cashew|kaju", r"\+|masala|peri|pepper|salted|roasted", ["250 g", "500 g"], 900, [], "kaju, godambi, mundiri"),
    ("almonds", "dry fruits & seeds", ["Cashews", "Almonds", "Raisins", "Other Dry Fruits", "Organic Dry Fruits"], r"almond|badam", r"\+|masala|peri|salted|roasted|flour|oil", ["250 g", "500 g"], 850, [], "badam, baadami"),
    ("raisins", "dry fruits & seeds", ["Cashews", "Almonds", "Raisins", "Other Dry Fruits", "Organic Dry Fruits"], r"raisin|kishmish|draksh", r"\+", ["250 g", "500 g"], 400, [], "kishmish, ona drakshi, dry grapes"),
    ("walnuts", "dry fruits & seeds", ["Cashews", "Almonds", "Raisins", "Other Dry Fruits", "Organic Dry Fruits"], r"walnut|akrodu|akhrot", r"\+|inshell", ["250 g", "500 g"], 1200, [], "akhrot, akrodu"),
    ("pistachios", "dry fruits & seeds", ["Cashews", "Almonds", "Raisins", "Other Dry Fruits", "Organic Dry Fruits"], r"pista", r"\+", ["250 g", "500 g"], 1300, [], "pista"),
    ("dates", "dry fruits & seeds", ["Cashews", "Almonds", "Raisins", "Other Dry Fruits", "Organic Dry Fruits"], r"dates", r"\+|syrup|dry dates|chuara", ["250 g", "500 g"], 400, [], "khajur, kharjura, kharjoor"),
    ("figs", "dry fruits & seeds", ["Cashews", "Almonds", "Raisins", "Other Dry Fruits", "Organic Dry Fruits"], r"fig|anjeer", r"\+", ["250 g", "500 g"], 1200, [], "anjeer, anjura, atti hannu"),
    ("makhana", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Whole Spices", "Healthy, Baked Snacks"], r"makhana|fox ?nut", r"\+|tangy|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam", ["100 g"], 1000, [], "foxnuts, phool makhana, lotus seeds"),
    ("pumpkin seeds", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Whole Spices", "Healthy, Baked Snacks"], r"pumpkin seed", r"\+|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam", ["200 g"], 800, [], "kaddu beej, kumbalakayi beeja"),
    ("sunflower seeds", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Whole Spices", "Healthy, Baked Snacks"], r"sunflower seed", r"\+|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam", ["200 g"], 600, [], "surajmukhi beej, suryakanti beeja"),
    ("chia seeds", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Whole Spices", "Healthy, Baked Snacks"], r"chia", r"\+|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam", ["200 g"], 700, [], "chia beej"),
    ("melon seeds", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Dry Fruits & Berries", "Mukhwas", "Herbs & Seasoning"], r"melon seed|magaj", r"\+|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam|oil|meal|butter|drink|holy", ["200 g"], 800, [], "magaz, magaj, char magaz, watermelon seeds, kallangadi beeja"),
    ("flaxseeds", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Dry Fruits & Berries", "Mukhwas", "Herbs & Seasoning"], r"flax|alsi", r"\+|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam|oil|meal|butter|drink|holy", ["200 g"], 300, [], "alsi, agase, agase beeja, linseed, flax seeds"),
    ("sabja", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Dry Fruits & Berries", "Mukhwas", "Herbs & Seasoning"], r"sabja|basil seed", r"\+|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam|oil|meal|butter|drink|holy", ["100 g"], 500, [], "basil seeds, tukmaria, sabja beeja, falooda seeds"),
    ("dry apricots", "dry fruits & seeds", ["Other Dry Fruits", "Organic Dry Fruits", "Roasted Seeds & Nuts", "Dry Fruits & Berries", "Mukhwas", "Herbs & Seasoning"], r"apricot|jardalu", r"\+|mint|masala|tandoori|tomato|cheese|pudina|herb|peri|salt|cream|choco|noodle|pepper|caramel|chatpata|bbq|b\.b\.q|honey|paprika|mix|flavou|jam|oil|meal|butter|drink|holy", ["200 g"], 1000, [], "khubani, jardalu, apricots"),
]

# Added after the bake-off began (Day 6): built after chicken, so every earlier item ID and stock flag stays put.
LATE = [
    # whole jowar (user: "jola" on a list means the grain, not the flour; moved from vegetables to staples at the user's request)
    ("jowar", "staples", ["Organic Millet & Flours", "Cereals & Millets"], r"jowar|sorghum", r"flour|atta|daliya|flake|rava|\+|mix",
     ["1 kg"], 70, [], "jola, jolada kaalu, whole jowar, jowar grain, sorghum"),
    # Phase 2 (Day 12, user's go): ingredients the dish recipes needed that the store didn't sell
    ("maida", "staples", ["Sooji, Maida & Besan", "Organic Flours"], r"maida", r"\+|sooji|besan|rice",
     ["1 kg"], 50, ["bb Royal"], "all purpose flour, all-purpose flour, refined flour, plain flour, maida hittu"),
    ("cocoa powder", "staples", ["Home Baking", "Baking, Cake Decorations", "Cooking Chocolate, Cocoa"], r"cocoa",
     r"mix|cake|choco|butter|bar|keto|\+", ["100 g"], 1000, ["Weikfield"], "cocoa, unsweetened cocoa powder, baking cocoa"),
    ("baking powder", "staples", ["Home Baking", "Baking, Cake Decorations"], r"baking powder", r"\+",
     ["100 g"], 400, ["Weikfield"], "baking powder"),
    ("baking soda", "staples", ["Home Baking", "Baking, Cake Decorations"], r"baking soda", r"\+|clean",
     ["100 g"], 250, [], "cooking soda, meetha soda, sodium bicarbonate, soda bicarbonate, khane ka soda"),
    ("vanilla essence", "staples", ["Home Baking", "Baking, Cake Decorations"], r"vanilla (essence|extract)|essence - vanilla", r"\+",
     ["20 ml"], 2000, [], "vanilla extract, vanilla"),
    ("kasuri methi", "masalas", ["Whole Spices", "Organic Masalas & Spices"], r"kasuri|kasoori", r"\+|powder",
     ["25 g"], 1200, ["Mdh", "Everest"], "kasoori methi, dried fenugreek leaves, dried methi leaves, dry methi"),
    ("raw banana", "vegetables", ["Organic Vegetables", "Banana, Sapota & Papaya", "Exotic Vegetables", "Potato, Onion & Tomato"],
     r"banana - raw", r"diced|slice|flour|chips", ["3 pc"], 12, [], "kacha kela, plantain, green banana, baale kai, vazhakkai, kele"),
    ("dry red chillies", "masalas", ["Whole Spices", "Organic Masalas & Spices"], r"chill", r"\+|powder|pepper|bird|green|flake|pickle",
     ["100 g"], 400, ["bb Royal"], "dried red chillies, whole red chillies, dry red chilli, sukhi lal mirch, kashmiri chilli, guntur chilli, ona menasinakai"),
    ("kabuli chana", "staples", ["Toor, Channa & Moong Dal", "Organic Dals & Pulses", "Cereals & Millets"],
     r"kabuli|chickpea|chikpea", r"\+|masala|canned|Â", ["1 kg"], 160, ["Tata Sampann"],
     "chickpeas, chick peas, white chana, safed chana, kabuli kadale, chole chana"),
    ("pav bhaji masala", "masalas", ["Blended Masalas"], r"pav ?bhaji", r"\+|combo|ready|kohinoor", ["100 g"], 600,
     ["Everest", "MDH", "Mdh"], "pav bhaji masala"),
    ("bisi bele bath powder", "masalas", ["Blended Masalas", "Powdered Spices", "Organic Masalas & Spices"], r"bisi ?bele|bisibele",
     r"\+|ready|mix|millet", ["100 g"], 550, ["MTR"], "bisibele bath powder, bisi bele bhath masala, bisibelebath masala, bisi bele bath masala"),
    ("saffron", "masalas", ["Whole Spices", "Organic Masalas & Spices"], r"saffron", r"\+|premium|spanish", ["1 g"], 300000,
     ["Everest", "bb Royal"], "kesar, zafran"),
    ("coconut milk", "staples", ["Curry Paste, Coconut Milk"], r"coconut milk", r"\+|powder|combo", ["200 ml"], 450,
     ["Dabur", "Kara"], "nariyal doodh, thengina haalu, coconut milk"),
]

# Pack sizes each product is sold in (the first is the usual size). The dataset has no pack sizes, so these
# are simulated, as stores sell them. Types not listed keep one size per product, cycled from T.
SIZES = {}
for _types, _sizes in [
    ("rice (sona masoori)|wheat atta", ["5 kg", "1 kg", "2 kg", "10 kg"]),
    ("basmati rice", ["1 kg", "500 g", "2 kg", "5 kg"]),
    ("rice flour|jowar flour|ragi flour|besan|sooji / rava|poha|toor dal|moong dal|chana dal|urad dal|masoor dal|jaggery",
     ["1 kg", "250 g", "500 g", "2 kg", "5 kg"]),
    ("sugar", ["1 kg", "500 g", "2 kg", "5 kg"]),
    ("jowar", ["1 kg", "500 g", "2 kg"]),
    ("salt", ["1 kg", "500 g", "2 kg"]),
    ("rajma|oats|sabudana", ["1 kg", "250 g", "500 g", "2 kg"]),
    ("murmura", ["250 g", "500 g", "1 kg"]),
    ("vermicelli", ["400 g", "200 g", "1 kg"]),
    ("tamarind", ["500 g", "200 g", "1 kg"]),
    ("sunflower oil|groundnut oil", ["1 l", "500 ml", "2 l", "5 l"]),
    ("olive oil", ["1 l", "250 ml", "500 ml", "2 l"]),
    ("coconut oil", ["500 ml", "250 ml", "1 l", "2 l"]),
    ("tea|honey", ["500 g", "250 g", "1 kg"]),
    ("coffee powder", ["200 g", "100 g", "500 g", "1 kg"]),
    ("peanut butter", ["500 g", "350 g", "1 kg"]),
    ("noodles", ["280 g", "70 g", "560 g"]),
    ("bread", ["400 g", "200 g", "800 g"]),
    ("garlic pickle|mixed veg pickle", ["300 g", "200 g", "500 g", "1 kg"]),
    ("vinegar", ["500 ml", "200 ml", "1 l"]),
    ("soy sauce", ["200 ml", "100 ml", "500 ml", "1 l"]),
    ("chilli sauce", ["200 g", "500 g", "1 kg"]),
    ("tomato sauce|ketchup", ["500 g", "200 g", "1 kg"]),
    ("papad", ["200 g", "100 g", "400 g"]),
    ("turmeric powder|chilli powder|coriander powder|cumin seeds|mustard seeds|garam masala|sambar powder|jeera powder|"
     "methi seeds|ajwain|fennel seeds|black pepper|pepper powder|chaat masala|amchur powder|kala namak", ["100 g", "50 g", "200 g", "500 g"]),
    ("hing|cardamom|cinnamon|cloves|bay leaves", ["50 g", "25 g", "100 g", "200 g"]),
    ("oregano|chilli flakes", ["25 g", "50 g", "100 g"]),
    ("onion|potato", ["1 kg", "500 g", "2 kg", "5 kg"]),
    ("tomato", ["1 kg", "500 g", "2 kg"]),
    ("green chilli|ginger|garlic", ["100 g", "250 g", "500 g"]),
    ("lemon", ["250 g", "500 g", "1 kg"]),
    ("carrot|beans|ladies finger|capsicum|brinjal|green peas|radish|beetroot", ["500 g", "250 g", "1 kg"]),
    ("broccoli|red bell pepper|yellow bell pepper", ["250 g", "500 g"]),
    ("baby corn", ["200 g", "400 g"]),
    ("cauliflower|cabbage|lauki", ["1 pc", "2 pc"]),
    ("sweet corn", ["2 pc", "1 pc", "4 pc"]),
    ("basil", ["100 g", "50 g", "250 g"]),
    ("coriander leaves|curry leaves|mint|spring onion|spinach|methi|amaranthus", ["1 bunch"]),
    ("curd", ["400 g", "200 g", "500 g", "1 kg"]),
    ("paneer", ["200 g", "100 g", "500 g", "1 kg"]),
    ("tofu", ["200 g", "400 g"]),
    ("cheese slices", ["200 g", "100 g", "750 g"]),
    ("ghee", ["500 ml", "200 ml", "1 l"]),
    ("buttermilk", ["200 ml", "500 ml", "1 l"]),
    ("lassi|cream", ["200 ml", "1 l"]),
    ("eggs", ["6 pc", "12 pc", "30 pc"]),
    ("seer fish|rohu|mackerel|basa|mutton|mutton keema|chicken", ["500 g", "250 g", "1 kg"]),
    ("prawns|mutton liver", ["250 g", "500 g"]),
    ("cashews|almonds|raisins|walnuts|pistachios|dates|figs", ["250 g", "100 g", "500 g", "1 kg"]),
    ("pumpkin seeds|sunflower seeds|chia seeds|melon seeds|flaxseeds|dry apricots", ["200 g", "100 g", "500 g"]),
    ("makhana|sabja", ["100 g", "200 g", "500 g"]),
    ("banana", ["6 pc", "12 pc"]),
    ("apple|pomegranate|mosambi|orange|mango", ["1 kg", "500 g", "2 kg"]),
    ("grapes|guava|sapota|pear", ["500 g", "250 g", "1 kg"]),
    ("papaya|watermelon|muskmelon|pineapple|avocado", ["1 pc", "2 pc"]),
    ("kiwi", ["3 pc", "6 pc"]),
    ("detergent powder", ["1 kg", "500 g", "2 kg", "4 kg"]),
    ("dishwash liquid", ["500 ml", "250 ml", "750 ml", "2 l"]),
    ("dishwash bar", ["500 g", "300 g"]),
    ("floor cleaner", ["1 l", "500 ml", "2 l"]),
    ("toilet cleaner", ["500 ml", "1 l"]),
    ("fabric conditioner", ["860 ml", "430 ml", "2 l"]),
    ("garbage bags", ["30 pc", "15 pc", "60 pc"]),
    ("health drink", ["500 g", "200 g", "1 kg"]),
    ("biscuits", ["200 g", "75 g", "500 g"]),
    ("bath soap", ["1 pc", "4 pc"]),
    ("candles", ["6 pc", "12 pc"]),
    ("maida", ["1 kg", "500 g", "2 kg"]),
    ("kabuli chana", ["1 kg", "500 g", "2 kg"]),
    ("cocoa powder|baking powder", ["100 g", "50 g", "200 g"]),
    ("baking soda", ["100 g", "200 g", "500 g"]),
    ("vanilla essence", ["20 ml", "50 ml"]),
    ("kasuri methi", ["25 g", "50 g", "100 g"]),
    ("dry red chillies", ["100 g", "50 g", "200 g"]),
    ("pav bhaji masala|bisi bele bath powder", ["100 g", "50 g", "200 g"]),
    ("saffron", ["1 g", "2 g"]),
    ("coconut milk", ["200 ml", "400 ml", "1 l"]),
    ("raw banana", ["3 pc", "6 pc"]),
]:
    for _t in _types.split("|"):
        SIZES[_t] = _sizes

# Households write leafy greens by the bunch ("ondu kattu kottambari", "ek gaddi palak"), so they are sold as
# 1 bunch; the weight of a bunch (grams) prices it and lets "100 g coriander" match one bunch.
# Brand prices that differ a lot from the type's average (₹ per kg / l), checked by hand. Nandini (KMF) curd is
# about half the price of branded cups.
BRAND_PRICE = {("Nandini", "curd"): 58}

BUNCH_G = {"coriander leaves": 100, "curry leaves": 50, "mint": 100, "spring onion": 200, "spinach": 250,
           "methi": 200, "amaranthus": 250}

# Items the dataset lacks (no plain fresh milk or fresh chicken; Nandini is the Bengaluru staple).
MANUAL = [
    ("milk", "Toned Milk", "Nandini"), ("milk", "Shubham Standardised Milk", "Nandini"),
    ("curd", "Curd - Pouch", "Nandini"),
    ("basil", "Basil Leaves - Italian", "Fresho"), ("green peas", "Green Peas - Fresh", "Fresho"),
    ("mosquito coil", "Mosquito Repellent Coil", "Good knight"), ("mosquito coil", "Mosquito Coil - Jumbo", "Mortein"),
    ("matchbox", "Safety Matches - Pack of 10", "Ship"), ("matchbox", "Safety Matches - Pack of 10", "Homelites"),
    ("cockroach chalk", "Insecticidal Chalk", "Lakshman Rekha"), ("cockroach gel", "Anti Roach Gel", "HIT"),
    ("biscuits", "Dark Fantasy Choco Fills", "Sunfeast"),
    ("chicken", "Chicken - Curry Cut, Skinless", "Fresho"),
    ("chicken", "Chicken - Breast, Boneless", "Fresho"),
    ("chicken", "Chicken - Whole, Skinless", "Fresho"),
]
EXTRA = {"chicken": ("eggs, meat & fish", ["500 g", "450 g", "1 kg"], 260, "koli, murgi, chicken")}

SIZE_RE = re.compile(r"(\d+(?:\.\d+)?)\s?(kg|g|gm|gms|ml|l|ltr|litre)\b", re.I)
UNIT = {"kg": ("kg", 1), "g": ("g", 1), "gm": ("g", 1), "gms": ("g", 1), "ml": ("ml", 1), "l": ("l", 1), "ltr": ("l", 1), "litre": ("l", 1)}


def base_qty(size):
    """'500 g' -> 0.5 (kg); '6 pc' -> 6 (pieces)."""
    n, u = size.split()
    n = float(n)
    return n / 1000 if u in ("g", "ml") else n


def price(name, brand, size, per_unit):
    factor = 0.85 + (zlib.crc32((brand + name).encode()) % 40) / 100  # stable 0.85-1.24 per item
    if "organic" in name.lower():
        factor *= 1.4
    q = base_qty(size)
    if not size.endswith("pc"):
        factor *= 1.0 if q <= 1 else 0.96 if q < 5 else 0.92   # bigger packs a little cheaper per kg / l
    return max(1, round(per_unit * q * factor))


def strip_size(name):
    """'Oats 1 kg' -> 'Oats', so one product can be listed in several pack sizes."""
    return re.sub(r"[\s,(-]*" + SIZE_RE.pattern + r"\)?", "", name, flags=re.I).strip(" -,") or name


VEG = ("vegetables", "green leafy vegetables", "fruits")  # several varieties of one brand (Fresho), so dedupe by name
BY_NAME = {"seer fish", "rohu", "mackerel", "prawns", "basa", "mutton", "mutton keema", "mutton liver"}  # also Fresho only


def add_type(out, rows, i, entry):
    ptype, cat, bbtypes, inc, exc, sizes, per_unit, prefer, aka = entry
    picked = [(n, b, "manual") for t, n, b in MANUAL if t == ptype]
    cands = [r for r in rows if r["type"] in bbtypes and re.search(inc, r["product"], re.I)
             and not re.search(exc, r["product"], re.I)
             and not re.search(r"\beach\b", r["product"], re.I)]  # skip combo packs
    rank = lambda r: (not any(p.lower() in r["brand"].lower() for p in prefer),
                      -float(r["rating"] or 0), len(r["product"]))
    seen = {b.lower() for _, b, _ in picked} if cat not in VEG and ptype not in BY_NAME else set()
    for r in sorted(cands, key=rank):
        key = r["brand"].strip().lower() if cat not in VEG and ptype not in BY_NAME else r["product"].lower()
        if len(picked) >= 3 or key in seen:
            continue
        seen.add(key)
        picked.append((r["product"].strip(), r["brand"].strip(), f"bigbasket:{r['index']}"))
    for j, (name, brand, src) in enumerate(picked):
        stock = "no" if (i % 6 == 5 and j == 2) else "yes"
        if ptype in SIZES:      # every product in every listed pack size, usual size first
            name = strip_size(name)
            pu = BRAND_PRICE.get((brand, ptype), per_unit)
            for size in SIZES[ptype]:
                priced = f"{BUNCH_G[ptype] * int(size.split()[0])} g" if size.endswith("bunch") else size
                out.append([ptype, name, brand, size, price(name, brand, priced, pu), cat, aka, stock, src])
            continue
        m = SIZE_RE.search(name)
        size = f"{m.group(1)} {UNIT[m.group(2).lower()][0]}" if m else sizes[j % len(sizes)]
        out.append([ptype, name, brand, size, price(name, brand, size, per_unit), cat, aka, stock, src])
    if len(picked) < 3:
        print(f"  only {len(picked)} for {ptype}")


def main():
    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    out = []
    for i, entry in enumerate(T):
        add_type(out, rows, i, entry)
    # chicken comes only from MANUAL
    cat, sizes, per_unit, aka = EXTRA["chicken"]
    for _, name, brand in (m for m in MANUAL if m[0] == "chicken"):
        for size in SIZES["chicken"]:
            out.append(["chicken", name, brand, size, price(name, brand, size, per_unit), cat, aka, "yes", "manual"])
    for k, entry in enumerate(LATE):
        add_type(out, rows, len(T) + k, entry)

    for r in out:   # pack weight in g or ml (bunch = its usual weight; pieces have none)
        n, u = r[3].split()
        r.append(BUNCH_G[r[0]] * int(n) if u == "bunch" else int(float(n) * 1000) if u in ("kg", "l") else int(float(n)) if u in ("g", "ml") else "")
    header = ["item_id", "product_type", "name", "brand", "pack_size", "price_inr", "category", "also_called", "in_stock", "source", "pack_weight_g"]
    with open(ROOT / "data/catalog.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for k, r in enumerate(out, 1):
            w.writerow([f"P{k:03d}"] + r)
    print(f"{len(out)} items, {len({r[0] for r in out})} product types -> data/catalog.csv")
    brands = sorted({r["brand"].strip() for r in rows if r["brand"].strip()} | {r[2] for r in out}, key=str.lower)
    (ROOT / "data/brands.txt").write_text("\n".join(brands) + "\n", encoding="utf-8")   # Match: a brand is not a kind
    return out


def past_orders(out):
    """Two simulated households: their usual product (by brand keyword) and pack size."""
    ids = {(r[0], r[2]): f"P{k:03d}" for k, r in enumerate(out, 1)}
    by_type = {}
    for k, r in enumerate(out, 1):
        by_type.setdefault(r[0], []).append((f"P{k:03d}", r[2]))
    households = {
        "H1": ("Ananya & Karthik (Bengaluru, cook writes the list)",
               {"milk": "Nandini", "curd": "Nandini", "wheat atta": "Aashirvaad", "ghee": "Nandini", "rice (sona masoori)": "",
                "toor dal": "Tata", "sunflower oil": "", "coffee powder": "", "sugar": "", "onion": "", "tomato": "",
                "coriander leaves": "", "eggs": "", "dishwash bar": "Vim", "detergent powder": "Surf"}),
        "H2": ("Priya (orders for her parents' household)",
               {"milk": "Nandini", "curd": "Milky Mist", "wheat atta": "Pillsbury", "ghee": "", "basmati rice": "",
                "groundnut oil": "", "tea": "", "jaggery": "", "turmeric powder": "MDH", "sambar powder": "MTR",
                "potato": "", "green chilli": "", "floor cleaner": "Lizol"}),
    }
    rows = []
    for hid, (label, wants) in households.items():
        for ptype, brand in wants.items():
            opts = by_type.get(ptype, [])
            hit = next((pid for pid, b in opts if brand and brand.lower() in b.lower()), opts[0][0] if opts else None)
            if hit:
                rows.append([hid, label, hit, ptype, 1 + zlib.crc32((hid + ptype).encode()) % 6])
    with open(ROOT / "data/past_orders.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["household_id", "household", "item_id", "product_type", "times_ordered"])
        w.writerows(rows)
    print(f"{len(rows)} past-order rows -> data/past_orders.csv")


if __name__ == "__main__":
    out = main()
    past_orders(out)
    assert len(out) >= 140 and all(r[4] > 0 for r in out), "catalog too small or bad price"
