"""Generate 200 realistic seed listings and crisp PNG placeholder cards."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SEED_SQL_PATH = ROOT / "db" / "seed" / "seed.sql"
PLACEHOLDER_DIR = ROOT / "web" / "public" / "placeholders"

CATEGORIES = [
    ("Women", "women"),
    ("Beauty", "beauty"),
    ("Kids", "kids"),
    ("Electronics", "electronics"),
    ("Men", "men"),
    ("Home", "home"),
    ("Vintage & Collectibles", "vintage-collectibles"),
    ("Sports & Outdoors", "sports-outdoors"),
]

# Muted studio palettes per category (no neon/AI-slop gradients)
CATEGORY_PALETTE = {
    "women": {"bg": (246, 243, 242), "accent": (214, 72, 82), "ink": (54, 51, 56)},
    "beauty": {"bg": (247, 244, 245), "accent": (196, 98, 122), "ink": (56, 49, 54)},
    "kids": {"bg": (244, 246, 249), "accent": (67, 152, 204), "ink": (48, 56, 66)},
    "electronics": {"bg": (242, 244, 247), "accent": (49, 130, 189), "ink": (40, 44, 52)},
    "men": {"bg": (243, 244, 246), "accent": (72, 92, 114), "ink": (38, 42, 48)},
    "home": {"bg": (246, 245, 241), "accent": (158, 118, 84), "ink": (55, 50, 46)},
    "vintage-collectibles": {"bg": (246, 244, 238), "accent": (176, 124, 58), "ink": (58, 49, 39)},
    "sports-outdoors": {"bg": (242, 246, 244), "accent": (56, 132, 102), "ink": (39, 52, 47)},
}

# 25 realistic catalog items per category (200 total)
CATALOG: dict[str, list[tuple[str, str, int, int, bool, str]]] = {
    "women": [
        ("Lululemon Align High-Rise Pant 25\" Black", "Lululemon", 5800, 2, True, "Buttery-soft Nulu fabric, size 6. Worn twice indoors, zero pilling on seams."),
        ("Coach Tabby Shoulder Bag 26 Chalk", "Coach", 21500, 2, True, "Pebbled leather with brass C hardware, includes dust bag and both straps."),
        ("Aritzia Wilfred Effortless Pant Tall", "Aritzia", 6800, 1, False, "New without tags in Light Birch, size 4. Crisp drape and front pleats."),
        ("Free People Ottoman Slouchy Tunic Ivory", "Free People", 4200, 3, True, "Ribbed knit mock-neck sweater size Small. Oversized fit, clean cuffs."),
        ("Madewell Transport Tote English Saddle", "Madewell", 7400, 3, False, "Full-grain vegetable-tanned leather tote with interior zip pocket and gentle patina."),
        ("Nike Sportswear Phoenix Fleece Hoodie", "Nike", 3400, 2, True, "Heather oatmeal oversized pullover hoodie, size Medium, soft brushed interior."),
        ("Reformation Juliette Midi Dress Emerald", "Reformation", 11800, 2, True, "Viscose crepe slit dress, size 6. Dry-cleaned once after a summer wedding."),
        ("Alo Yoga Accolade Crewneck Sweatshirt", "Alo Yoga", 5200, 2, False, "Gravel gray unisex fit size Small. Soft fleece interior, no stains."),
        ("Kate Spade Sylvia Dome Crossbody", "Kate Spade", 6400, 3, True, "Crossgrain black leather with gold hardware and adjustable strap."),
        ("Everlane Cashmere Crew Sweater Camel", "Everlane", 6200, 2, True, "100% Grade-A cashmere size M. Hand-washed and stored folded with cedar."),
        ("Zara Tailored Double-Breasted Blazer", "Zara", 4400, 1, False, "New with tags, charcoal wool-blend blazer size S with structured shoulders."),
        ("Patagonia Better Sweater 1/4 Zip Fleece", "Patagonia", 5600, 3, True, "Birch white knit fleece pullover size M. Clean zipper and elbows."),
        ("Birkenstock Arizona Suede Taupe EU 38", "Birkenstock", 7200, 2, False, "Soft footbed suede sandals worn lightly indoors; minimal cork wear."),
        ("Tory Burch Minnie Travel Ballet Flat", "Tory Burch", 9600, 3, True, "Royal tan tumbled leather size 8 with dust bag. Minor sole scuffing."),
        ("Levi's 501 Original Fit Jeans 27x30", "Levi's", 3800, 3, False, "100% cotton button-fly vintage wash denim with clean hems."),
        ("Anthropologie Somerset Maxi Dress", "Anthropologie", 8900, 2, True, "Cotton poplin tiered dress in rust floral, size S, pockets intact."),
        ("Dr. Martens Jadon Platform Boots US 7", "Dr. Martens", 11200, 3, False, "Polished smooth black leather with side zip; lightly creased at toe."),
        ("SKIMS Fits Everybody Bodysuit Onyx", "SKIMS", 3200, 1, True, "Brand new with tag, size M square-neck short sleeve bodysuit."),
        ("Tory Burch Kira Chevron Card Case", "Tory Burch", 5400, 2, True, "Quilted black lambskin with gold logo, fits 5 cards plus folded cash."),
        ("Sezane Gaspard Cardigan Rosewood", "Sezane", 9800, 2, False, "Kid mohair and alpaca blend size S, pearlized buttons worn front or back."),
        ("Converse Chuck 70 High Parchment 7.5", "Converse", 4200, 3, True, "Heavyweight canvas high-tops, clean OrthoLite insoles, minor foxing wear."),
        ("UGG Tasman Slipper Chestnut Women 8", "UGG", 6800, 2, False, "Suede upper with UGGplush lining, worn indoors only."),
        ("Banana Republic Silk Satin Midi Skirt", "Banana Republic", 3600, 1, True, "NWT bias-cut champagne midi skirt, size 6, concealed side zip."),
        ("On Cloud 5 Running Shoes Glacier 8.5", "On", 8200, 3, False, "Speed-lacing breathable mesh trainers, plenty of CloudTec tread left."),
        ("Michael Kors Jet Set Travel Tote", "Michael Kors", 7800, 3, True, "Saffiano navy leather zip-top tote fits a 14-inch laptop easily."),
    ],
    "beauty": [
        ("Dyson Airwrap Multi-Styler Complete", "Dyson", 36500, 2, True, "Prussian blue & copper with all 6 attachments and presentation case."),
        ("Sol de Janeiro Cheirosa 62 Mist 240ml", "Sol de Janeiro", 2600, 1, True, "Factory sealed full-size fragrance mist, salted caramel & pistachio."),
        ("Laneige Lip Sleeping Mask Berry 20g", "Laneige", 1600, 1, True, "Unopened boxed jar with applicator spatula included."),
        ("Summer Fridays Lip Butter Balm Vanilla", "Summer Fridays", 1900, 1, True, "Brand new in box, never swatched or opened."),
        ("Olaplex No.3 Hair Perfector 250ml Salon", "Olaplex", 3800, 1, False, "Sealed jumbo bottle with verifiable batch code."),
        ("Charlotte Tilbury Pillow Talk Palette", "Charlotte Tilbury", 3600, 2, True, "Luxury Eyeshadow Quad swatched once cleanly; mirror film intact."),
        ("Rare Beauty Soft Pinch Blush Happy", "Rare Beauty", 1800, 1, True, "New in box dewy liquid blush, full size 7.5ml."),
        ("Glossier You Eau de Parfum 50ml", "Glossier", 4800, 2, False, "90% remaining in original bottle with clean atomizer."),
        ("Drunk Elephant Protini Polypeptide Cream", "Drunk Elephant", 4600, 1, True, "Sealed 50ml jar purchased last month; stored away from heat."),
        ("Tatcha The Dewy Skin Cream 50ml", "Tatcha", 5200, 1, True, "Brand new sealed purple jar with gold spoon inside box."),
        ("NARS Radiant Creamy Concealer Custard", "NARS", 2200, 1, False, "Unopened full size 6ml concealer tube."),
        ("Hourglass Ambient Lighting Palette Vol 1", "Hourglass", 4200, 2, True, "Used 3 times lightly with clean brush; outer case scratch-free."),
        ("K18 Leave-In Molecular Repair Mask 50ml", "K18", 4400, 1, True, "Sealed pump bottle, authentic salon distributor batch."),
        ("Maison Margiela Replica By the Fireplace", "Maison Margiela", 8400, 2, False, "100ml EDT bottle, approx 85% full with original box."),
        ("Dior Addict Lip Glow Oil 001 Pink", "Dior", 2900, 1, True, "Brand new in white Dior carton, untouched applicator."),
        ("Paula's Choice 2% BHA Liquid Exfoliant", "Paula's Choice", 2400, 1, True, "118ml bottle, sealed foil cap intact."),
        ("Gisou Honey Infused Hair Oil 50ml", "Gisou", 3200, 2, False, "95% full glass dropper bottle in box."),
        ("La Roche-Posay Cicaplast Balm B5 100ml", "La Roche-Posay", 1500, 1, True, "New sealed tube, French pharmacy batch."),
        ("Jo Malone Wood Sage & Sea Salt 30ml", "Jo Malone", 5400, 2, True, "Sprayed twice, includes cream ribbon box."),
        ("Huda Beauty Easy Bake Loose Powder", "Huda Beauty", 2800, 1, False, "Shade Pound Cake, factory seal still on sifter."),
        ("Supergoop Unseen Sunscreen SPF 40 50ml", "Supergoop", 2600, 1, True, "Unopened tube, exp 2028."),
        ("Moroccanoil Treatment Original 100ml", "Moroccanoil", 3400, 1, False, "New glass bottle with pump in retail box."),
        ("Fenty Beauty Gloss Bomb Fenty Glow", "Fenty Beauty", 1600, 1, True, "Brand new in box, full-size luminizer."),
        ("CeraVe SA Smoothing Cleanser 473ml", "CeraVe", 1400, 1, False, "Unused sealed pump bottle."),
        ("Simplehuman 5x Sensor Makeup Mirror", "Simplehuman", 8800, 2, True, "Brushed stainless steel rechargeable mirror with USB cable."),
    ],
    "kids": [
        ("LEGO Star Wars Millennium Falcon 75257", "LEGO", 9800, 2, True, "100% complete set with all 7 minifigures and manual, sorted in zip bags."),
        ("Uppababy PiggyBack Ride-Along Board", "UPPAbaby", 7500, 3, False, "Fits Vista V2 stroller; smooth wheels and clean grip tape."),
        ("Patagonia Baby Reversible Puff-Ball", "Patagonia", 4600, 2, True, "Size 12-18M insulated jacket, reversible print, no tears or stains."),
        ("Nintendo Switch Lite Coral + Case", "Nintendo", 12800, 2, True, "Clean screen with tempered protector applied; charger and hardshell case."),
        ("Hanna Andersson Organic Pajama Set 6Y", "Hanna Andersson", 2200, 2, True, "100% organic cotton two-piece print PJs, washed once in free & clear."),
        ("Boden Applique Corduroy Dress 4-5Y", "Mini Boden", 2600, 2, False, "Soft cotton lining, floral embroidery intact."),
        ("Nike Air Jordan 1 Mid Toddler 8C", "Jordan", 3200, 3, True, "Chicago colorway, clean outsoles and Velcro ankle strap."),
        ("Ergobaby Omni 360 Cool Air Mesh", "Ergobaby", 7200, 2, True, "Pearl grey breathable carrier, clean buckles, smoke-free home."),
        ("Jellycat Bashful Beige Bunny Medium", "Jellycat", 2100, 1, True, "New with paper tags attached, stored on nursery shelf."),
        ("Lovevery The Thinker Play Kit", "Lovevery", 5800, 2, False, "Complete wooden sensory box, ball drop, and board books in great shape."),
        ("Gap Kids Sherpa Denim Trucker Jacket", "Gap", 2400, 2, True, "Size Medium (8), cozy sherpa collar and body lining."),
        ("Bumbo Floor Seat with Play Tray", "Bumbo", 2800, 3, False, "Cool grey foam seat with removable white tray and safety straps."),
        ("Crocs Classic Clog Toddler C9 Navy", "Crocs", 1800, 2, True, "Clean treads, Jibbitz holes undamaged."),
        ("Skip Hop Explore & More Activity Center", "Skip Hop", 6400, 3, False, "All musical toys working, washable seat pad included."),
        ("Columbia Youth Benton Springs Fleece", "Columbia", 1900, 2, True, "Youth Small (6/7), bright cobalt blue, smooth zip."),
        ("Hot Wheels 50-Car Collector Case + Cars", "Hot Wheels", 3800, 3, False, "Includes carry case packed with 50 clean die-cast vehicles."),
        ("American Girl Truly Me Doll #89", "American Girl", 6200, 2, True, "Tight limbs, brushed hair, wearing original meet outfit."),
        ("Micro Kickboard Mini Deluxe Scooter", "Micro", 4800, 3, False, "Aqua LED wheels spin smoothly, adjustable T-bar."),
        ("Carter's Fleece Zip Footie Bundle (4pk)", "Carter's", 2200, 2, True, "Size 9M bundle of 4 clean zip sleepers, no pilling."),
        ("VTech Sit-to-Stand Learning Walker", "VTech", 2000, 3, False, "All lights and music buttons work, clean wheels."),
        ("Zara Kids Knit Cardigan Mustard 5Y", "Zara", 1800, 1, True, "New with tags, wooden button front."),
        ("Yoto Mini Audio Player + 4 Story Cards", "Yoto", 5400, 2, True, "Latest revision with silicone adventure jacket and USB-C cable."),
        ("Keenz 7S Stroller Wagon Rain Cover", "Keenz", 2400, 1, False, "Unused OEM clear ventilated weather shield."),
        ("Adidas Kids Samba Classic Indoor 1Y", "Adidas", 2800, 3, True, "Black/white leather, clean gum rubber sole."),
        ("Wooden Montessori Balance Board", "Melissa & Doug", 3400, 2, False, "Curved beechwood wobble board with felt underside."),
    ],
    "electronics": [
        ("Sony WH-1000XM5 Wireless Headphones", "Sony", 21500, 2, True, "Midnight black ANC headphones with original case, USB-C & 3.5mm cable."),
        ("Apple AirPods Pro 2nd Gen USB-C", "Apple", 14800, 2, True, "Sanitized, genuine Apple serial verified, MagSafe charging case included."),
        ("Keychron K2 Pro QMK Wireless Keyboard", "Keychron", 7200, 2, False, "Hot-swappable Gateron Brown tactile switches, Mac & Windows keycaps."),
        ("Kindle Paperwhite 11th Gen 16GB", "Amazon", 9600, 2, True, "No ads model in black, flush 6.8\" warm-light screen, battery holds weeks."),
        ("Logitech MX Master 3S Wireless Mouse", "Logitech", 6800, 2, True, "Graphite Quiet Clicks edition with Logi Bolt receiver."),
        ("Nintendo Switch OLED White Dock Set", "Nintendo", 22900, 2, False, "Mint screen, white Joy-Cons with zero drift, dock, grip, and HDMI."),
        ("Apple iPad Air 5th Gen 64GB Space Gray", "Apple", 34900, 2, True, "M1 chip, 94% battery health, screen protector installed from day one."),
        ("Bose SoundLink Flex Bluetooth Speaker", "Bose", 8400, 2, True, "Stone blue waterproof speaker, crisp bass, USB-C charging."),
        ("Razer BlackWidow V3 Mechanical Keyboard", "Razer", 5400, 3, False, "Green clicky switches, RGB Chroma tested on every key."),
        ("Anker 737 Power Bank 24000mAh 140W", "Anker", 7900, 1, True, "Open box unused, OLED wattage display, 140W USB-C PD 3.1."),
        ("Canon EOS M50 Mark II Body + 15-45mm", "Canon", 41500, 2, False, "Low shutter count (~3,200), battery, charger, and clean sensor."),
        ("Samsung T7 Shield 2TB Portable SSD", "Samsung", 11800, 1, True, "Factory sealed rugged USB 3.2 Gen 2 NVMe external SSD."),
        ("Apple Watch Series 9 41mm Midnight", "Apple", 23500, 2, True, "GPS model, 98% battery health, includes sport band and magnetic charger."),
        ("Elgato Stream Deck MK.2 15-Key", "Elgato", 9400, 2, False, "LCD macro controller with magnetic faceplate and desk stand."),
        ("Google Nest Learning Thermostat 3rd Gen", "Google", 11200, 2, True, "Stainless steel ring, reset to factory defaults with trim plate."),
        ("Blue Yeti USB Condenser Microphone", "Blue", 6200, 3, False, "Blackout edition, zero desk-stand wobble, clean capsule."),
        ("GoPro HERO11 Black + 2 Enduro Batteries", "GoPro", 20500, 2, True, "No lens scratches, includes dual charger and waterproof housing."),
        ("Sony DualSense PS5 Controller Cobalt", "Sony", 4600, 2, True, "No stick drift, adaptive triggers tested on PC & PS5."),
        ("TP-Link Deco XE75 Wi-Fi 6E Mesh (2-Pk)", "TP-Link", 14200, 2, False, "Tri-band AXE5400 nodes factory reset with power adapters."),
        ("Apple Magic Trackpad Multi-Touch", "Apple", 7400, 2, True, "White glass surface, Lightning braided cable included."),
        ("Fujifilm Instax Mini 12 Mint Green", "Fujifilm", 5200, 1, True, "Brand new in retail box with wrist strap and AA batteries."),
        ("Audio-Technica ATH-M50x Studio Monitor", "Audio-Technica", 8600, 3, False, "Freshly replaced Brainwavz earpads, all 3 detachable cables."),
        ("Raspberry Pi 5 8GB + Official Cooler", "Raspberry Pi", 7200, 1, True, "Tested at idle, includes official 27W USB-C power supply."),
        ("Steam Deck 512GB LCD + Carrying Case", "Valve", 28500, 2, False, "Anti-glare etched glass, clean joysticks, original 45W PSU."),
        ("Shure SM7B Dynamic Vocal Microphone", "Shure", 26500, 2, True, "Studio-kept, clean pop filter and windscreen, authentic box."),
    ],
    "men": [
        ("Patagonia Nano Puff Jacket Forge Grey M", "Patagonia", 11400, 2, True, "PrimaLoft Gold insulation, packable chest pocket, zero snags."),
        ("Nike Dunk Low Panda Men's US 10", "Nike", 7800, 2, True, "Worn 4 times outdoors, OG box included, minimal toe crease."),
        ("Carhartt WIP Detroit Jacket Black L", "Carhartt", 13200, 2, False, "Organic Dearborn canvas with blanket lining and corduroy collar."),
        ("Apple Watch Ultra Trail Loop Band M/L", "Apple", 4200, 2, True, "Genuine Apple band, clean hook-and-loop weave."),
        ("Ralph Lauren Oxford Button-Down White M", "Polo Ralph Lauren", 3600, 2, True, "100% cotton custom fit shirt, crisp collar, embroidered pony."),
        ("Levi's 511 Slim Fit Selvedge 32x32", "Levi's", 4600, 2, False, "Dark indigo stretch denim, unhemmed original chainstitch."),
        ("Arc'teryx Atom LT Hoody Black Large", "Arc'teryx", 16800, 2, True, "2023 revision, Coreloft Compact insulation, DWR still beads water."),
        ("New Balance 990v6 Grey Men's 10.5", "New Balance", 12900, 2, False, "Made in USA, FuelCell midsole clean, box and extra laces."),
        ("Seiko 5 Sports SRPD55 Automatic Watch", "Seiko", 14500, 2, True, "4R36 automatic movement keeping accurate time, extra bracelet links."),
        ("Lululemon ABC Classic-Fit Pant 32x30", "Lululemon", 6800, 2, True, "Warpstreme obsidian fabric, hidden zip pocket intact."),
        ("The North Face Nuptse 700 Vest Black M", "The North Face", 13800, 2, False, "Lofty goose down baffle vest, stowable collar hood."),
        ("Ray-Ban Wayfarer Classic Tortoise 50mm", "Ray-Ban", 7400, 2, True, "G-15 green lenses scratch-free, original leather case."),
        ("Adidas Ultraboost Light Running 9.5", "Adidas", 7200, 2, False, "Core black Primeknit upper, Continental rubber tread crisp."),
        ("Pendleton Board Shirt Virgin Wool L", "Pendleton", 5600, 3, True, "Classic plaid loop-collar wool shirt, no moth holes."),
        ("Uniqlo U Heavyweight Crewneck Tee 3-Pk", "Uniqlo", 2800, 1, True, "Size Large, black/white/olive new folded without packaging."),
        ("Allbirds Tree Runners Kaikoura White 10", "Allbirds", 4600, 2, False, "Machine-washed once, fresh merino insoles."),
        ("Red Wing Iron Ranger 8111 Amber 9.5D", "Red Wing", 19800, 3, True, "Broken-in harness leather, Goodyear welt Vibram mini-lug sole."),
        ("Nike Tech Fleece Full-Zip Hoodie Grey", "Nike", 5800, 2, True, "Size Medium, bonded zipper pockets, zero fabric pulls."),
        ("Vuori Kore Short 7\" Lined Charcoal M", "Vuori", 3900, 2, False, "Lightweight four-way stretch athletic shorts."),
        ("Fjallraven Kanken Classic 16L Graphite", "Fjallraven", 4800, 2, True, "Vinylon F water-resistant backpack with removable seat pad."),
        ("J.Crew Ludlow Cashmere Blazer Navy 40R", "J.Crew", 11200, 2, False, "Italian cashmere-wool blend, Bemberg lining, worn twice."),
        ("Timberland 6-Inch Premium Wheat 10", "Timberland", 8900, 3, True, "Waterproof nubuck leather, clean padded collar."),
        ("Bellroy Slim Sleeve Leather Wallet", "Bellroy", 4400, 1, True, "New in box, caramel eco-tanned leather with RFID shield."),
        ("Hoka Clifton 9 Running Shoes Black 10", "Hoka", 8400, 2, False, "Under 30 miles logged, plush CMEVA cushion."),
        ("Barbour Ashby Waxed Jacket Olive M", "Barbour", 18500, 3, True, "Recently re-waxed Sylkoil cotton, tartan lining spotless."),
    ],
    "home": [
        ("KitchenAid Artisan 5-Qt Stand Mixer", "KitchenAid", 22500, 2, False, "Empire Red tilt-head mixer with dough hook, wire whip, and flat beater."),
        ("Le Creuset 5.5-Qt Dutch Oven Cerise", "Le Creuset", 23500, 2, True, "Enameled cast iron, clean sand interior without crazing or chips."),
        ("Fellow Stagg EKG Electric Kettle Black", "Fellow", 11200, 2, True, "Variable temp gooseneck pour-over kettle, descaled and clean."),
        ("Breville Bambino Plus Espresso Machine", "Breville", 31500, 2, False, "Brushed stainless steel, includes portafilter, tamper, and milk pitcher."),
        ("Dyson V8 Absolute Cordless Vacuum", "Dyson", 18900, 3, False, "Cleaned bin and HEPA filters, Motorbar head & crevice tools included."),
        ("Nespresso Vertuo Next + Aeroccino 3", "Nespresso", 9800, 2, True, "Matte black coffee maker descaled and tested."),
        ("Sonos Era 100 Smart Speaker White", "Sonos", 16500, 2, True, "Factory reset, power cord included, rich stereo sound."),
        ("Staub Cast Iron Braiser 3.5-Qt Graphite", "Staub", 16800, 2, True, "Black matte enamel interior, self-basting spikes under lid."),
        ("AeroGarden Harvest Elite Slim Copper", "AeroGarden", 6800, 2, True, "Stainless LED indoor herb planter, pump runs quietly."),
        ("Philips Hue White & Color Starter Kit", "Philips Hue", 8900, 1, True, "Bridge + 3 A19 800-lumen Matter-ready bulbs, sealed box."),
        ("YETI Rambler 46oz Chug Cap Navy", "YETI", 3400, 1, True, "Brand new with wrapper, double-wall vacuum insulated."),
        ("Ninja Creami Deluxe 11-in-1 Ice Cream", "Ninja", 13400, 2, False, "Includes 3 pint tubs with lids, used four times."),
        ("Crate & Barrel Acacia Serving Board", "Crate & Barrel", 2800, 2, True, "Oiled solid acacia wood paddle board, zero knife gouges."),
        ("Vitamix E310 Explorian Blender Black", "Vitamix", 21500, 2, False, "48oz container clean and cloud-free, tamper included."),
        ("Chemex Classic 8-Cup Pour-Over Carafe", "Chemex", 3200, 2, True, "Borosilicate glass with walnut collar and rawhide tie."),
        ("Casper Original Foam Pillow Standard", "Casper", 3800, 1, True, "Unopened sealed box, outer breathable cotton cover."),
        ("Anova Precision Cooker Nano Sous Vide", "Anova", 6400, 2, False, "Bluetooth 3.0 circulator, calibrated and spotless stainless skirt."),
        ("Zwilling Pro 8-Inch Chef's Knife", "Zwilling", 7800, 2, True, "German high-carbon stainless steel, factory edge honed."),
        ("Simplehuman 45L Rectangular Step Can", "Simplehuman", 8400, 2, False, "Fingerprint-proof brushed stainless steel, soft-close lid."),
        ("Baratza Encore Conical Burr Grinder", "Baratza", 10400, 2, False, "Clean hopper and burrs, includes grounds bin and brush."),
        ("SMEG 2-Slice Toaster Cream", "SMEG", 11800, 2, True, "Retro stainless body, removable crumb tray clean."),
        ("Muji Ultrasonic Aroma Diffuser Large", "Muji", 4200, 2, True, "Clean water reservoir, warm LED nightlight, AC adapter."),
        ("Pendleton Yakima Camp Throw Blanket", "Pendleton", 7900, 2, False, "Mineral Umber virgin wool blend, dry-cleaned."),
        ("IKEA Symfonisk Table Lamp Speaker", "IKEA", 11200, 2, True, "Sonos-powered fabric shade lamp speaker, works with AirPlay 2."),
        ("OXO Good Grips POP Container 5-Pc Set", "OXO", 3900, 1, True, "New airtight pantry storage canisters, BPA-free."),
    ],
    "vintage-collectibles": [
        ("Polaroid SX-70 Land Camera Tested", "Polaroid", 14800, 3, True, "Chrome & tan leather folding SLR, bellows light-tight, tested with film."),
        ("Nintendo Game Boy Advance SP AGS-101", "Nintendo", 11800, 3, True, "Pearl Blue backlit screen, clean hinge, OEM charger included."),
        ("Pokemon Base Set Charizard Holo Sleeve", "Pokemon", 16500, 3, True, "1999 Wizards unlimited holo in magnetic one-touch, LP condition."),
        ("Sony Walkman WM-FX290 Cassette Player", "Sony", 4600, 3, True, "Freshly replaced drive belt, plays tapes at accurate speed."),
        ("Vintage Pyrex Butterprint Mixing Bowl", "Pyrex", 4800, 3, False, "1950s Amish Butterprint 403 2.5-qt turquoise bowl, bright gloss."),
        ("Funko Pop Spider-Man #03 Vaulted", "Funko", 4200, 2, True, "Mint box stored in 0.5mm hard stack protector."),
        ("Canon AE-1 Program 35mm + 50mm f/1.8", "Canon", 17900, 3, False, "No shutter squeak, fresh light seals, clear viewfinder."),
        ("LEGO Classic Space Galaxy Explorer", "LEGO", 7600, 2, True, "Complete 10497 anniversary build with box and instructions."),
        ("Seiko Quartz Chronograph 7A28-7020", "Seiko", 24500, 3, False, "1983 James Bond era chronograph, all pushers crisp and resetting."),
        ("Tamagotchi Connection V3 Translucent", "Bandai", 5200, 3, True, "Clean pixel display, responsive buttons, fresh CR2032 battery."),
        ("Fiestaware Vintage Cobalt Pitcher 67oz", "Fiesta", 3900, 3, False, "Glaze intact with zero fleabites or hairline cracks."),
        ("Magic: The Gathering Revised Dual Land", "Wizards", 19500, 3, True, "MP Plateau authenticated under loupe, sleeved in top loader."),
        ("Braun AB1 Dieter Rams Alarm Clock", "Braun", 6400, 3, True, "1980s West Germany quartz clock, runs quietly and keeps time."),
        ("Disney Mickey Mouse 1970s Tin Lunchbox", "Aladdin", 5800, 4, False, "Authentic vintage graphics with thermos clasp intact."),
        ("Fisher-Price Chatter Telephone 1968", "Fisher-Price", 3200, 3, True, "Wood base version with original paper litho and working bell."),
        ("Sony Trinitron Watchman FD-210 CRT", "Sony", 5400, 3, False, "Powers on cleanly, crisp monochrome micro-CRT screen."),
        ("Leica Summar 5cm f/2 Screw Mount Lens", "Leica", 28500, 3, False, "1936 M39 collapsible lens, smooth focus helicoid, clean aperture."),
        ("Star Wars 1977 Kenner Luke Figure", "Kenner", 6800, 3, True, "Hong Kong stamp, original yellow telescoping saber intact."),
        ("Kodak Brownie Hawkeye Flash Camera", "Kodak", 2600, 3, False, "Bakelite body crack-free, clear glass viewfinder."),
        ("Hot Wheels Redline Twin Mill 1969", "Mattel", 7200, 3, True, "Spectraflame Antifreeze green, straight axles, clean redlines."),
        ("Tivoli Audio Model One Walnut Radio", "Tivoli", 8800, 2, True, "Henry Kloss analog AM/FM tuner, warm wood cabinet."),
        ("Beatles Abbey Road 1969 UK Vinyl LP", "Apple Records", 7900, 3, False, "VG+ media ultrasonic cleaned, sturdy laminated sleeve."),
        ("Nintendo 64 Charcoal Console + 2 Pads", "Nintendo", 11200, 3, True, "Includes Expansion Pak, tight analog sticks, OEM AV & PSU."),
        ("Olivetti Lettera 32 Portable Typewriter", "Olivetti", 16200, 3, False, "Serviced with fresh ribbon, all keys snap cleanly, zip case."),
        ("Yashica Electro 35 GSN Rangefinder", "Yashica", 9600, 3, True, "45mm f/1.7 lens clean, battery adapter included, accurate meter."),
    ],
    "sports-outdoors": [
        ("Garmin Forerunner 265 GPS Watch", "Garmin", 28900, 2, True, "AMOLED running watch, crisp bezel, charging cable and box."),
        ("Patagonia Black Hole Duffel 55L Black", "Patagonia", 9600, 2, True, "Recycled ripstop TPU laminate, removable padded shoulder straps."),
        ("Osprey Talon 22 Hiking Daypack Green", "Osprey", 8200, 2, False, "Size M/L AirScape backpanel, all buckles and hip pockets clean."),
        ("YETI Hopper Flip 12 Soft Cooler Navy", "YETI", 16500, 2, False, "DryHide shell, HydroLok zipper lubed and watertight."),
        ("Bowflex SelectTech 552 Single Dumbbell", "Bowflex", 12400, 3, False, "5 to 52.5 lb dial turns smoothly across every weight increment."),
        ("Yeti Trailhead Camp Chair Charcoal", "YETI", 18500, 2, True, "FlexGrid fabric and carry bag, used on two car-camping trips."),
        ("Theragun Prime Massage Gun Gen 5", "Therabody", 16800, 2, True, "4 attachments, travel pouch, USB-C charger included."),
        ("Manduka PRO 6mm Yoga Mat Black 71\"", "Manduka", 7400, 2, True, "Broken-in high-density closed-cell mat, zero peeling."),
        ("NEMO Tensor Ultralight Sleeping Pad", "NEMO", 11200, 2, True, "Regular wide insulated R-4.2 pad, Vortex pump sack included."),
        ("Wilson Blade 98 v8 Tennis Racket 4 3/8", "Wilson", 13800, 2, False, "16x19 string pattern, fresh Luxilon ALU Power strings."),
        ("Hydro Flask 32oz Wide Mouth Trail", "Hydro Flask", 2800, 1, True, "Lightweight stainless bottle, obsidian matte finish, unused."),
        ("Arc'teryx Beta Jacket Men's M Blue", "Arc'teryx", 26500, 2, True, "GORE-TEX waterproof shell, taped seams crisp, zero delamination."),
        ("Black Diamond Spot 400-R Headlamp", "Black Diamond", 3800, 1, True, "Rechargeable 400 lumen waterproof headlamp, sealed pack."),
        ("Shimano SPD-SL Ultegra Pedals R8000", "Shimano", 9200, 2, False, "Carbon composite road pedals, smooth bearings, clean cleats."),
        ("Coleman Classic 2-Burner Propane Stove", "Coleman", 4800, 3, False, "Tested ignition and regulators, clean grates and windscreen."),
        ("Selkirk Vanguard Power Air Pickleball", "Selkirk", 14200, 2, True, "Invikta shape, clean carbon grit face, edgeguardless frame."),
        ("REI Co-op Half Dome SL 2+ Tent", "REI Co-op", 17800, 2, False, "Footprint, aluminum poles, rainfly, stakes complete, zero mildew."),
        ("Salomon Speedcross 6 Trail Men's 10", "Salomon", 7600, 2, True, "Mud Contagrip lugs crisp, Quicklace system intact."),
        ("Jetboil Flash Camping Stove System", "Jetboil", 7400, 2, True, "1L FluxRing cooking cup, piezo igniter sparks cleanly."),
        ("Titleist Pro V1 Golf Balls (24-Pack)", "Titleist", 6800, 1, True, "Brand new 2 dozen sleeves, high numbers 5-8."),
        ("Klean Kanteen TKPro 32oz Thermos", "Klean Kanteen", 2600, 1, True, "Plastic-free stainless vacuum bottle with integrated cup."),
        ("Oakley Sutro Lite Matte Black Prizm", "Oakley", 9800, 2, True, "Prizm Road lens scratch-free, hard zip vault case included."),
        ("MSR PocketRocket 2 Ultralight Stove", "MSR", 3400, 2, True, "Weighs 2.6 oz, includes red hard carrying case."),
        ("TRX Home2 Suspension Trainer System", "TRX", 10400, 2, True, "Door anchor, suspension anchor, and mesh travel bag complete."),
        ("Thule Chasm 40L Gear Duffel Olive", "Thule", 7800, 2, False, "Weather-resistant tarpaulin duffel converts to backpack."),
    ],
}


def sql_escape(value: str) -> str:
    return value.replace("'", "''")


def draw_rounded_box(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], radius: int, fill, outline=None, width: int = 1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_product_motif(draw: ImageDraw.ImageDraw, slug: str, variant: int, palette: dict[str, tuple[int, int, int]]):
    accent = palette["accent"]
    ink = palette["ink"]
    soft = tuple(min(255, c + 145) for c in accent[:3])
    mid = (218, 221, 226)

    if slug == "women":
        if variant % 5 == 0:  # Handbag
            draw.arc((245, 165, 355, 255), start=180, end=360, fill=ink, width=10)
            draw_rounded_box(draw, (190, 225, 410, 395), 24, accent, outline=ink, width=6)
            draw_rounded_box(draw, (206, 240, 394, 305), 14, soft, outline=ink, width=4)
            draw.ellipse((288, 293, 312, 317), fill=ink)
        elif variant % 5 == 1:  # Dress / Top silhouette
            pts = [(235, 175), (275, 165), (300, 190), (325, 165), (365, 175), (385, 245), (350, 260), (345, 230), (370, 415), (230, 415), (255, 230), (250, 260), (215, 245)]
            draw.polygon(pts, fill=soft, outline=ink, width=6)
            draw.line((254, 285, 346, 285), fill=accent, width=8)
        elif variant % 5 == 2:  # Sneaker / Boot
            draw_rounded_box(draw, (175, 330, 425, 375), 16, (255, 255, 255), outline=ink, width=6)
            draw.polygon([(190, 330), (205, 210), (270, 210), (320, 275), (415, 295), (420, 330)], fill=accent, outline=ink, width=6)
            draw.line((265, 235, 300, 265), fill=(255, 255, 255), width=6)
        elif variant % 5 == 3:  # Sunglasses / Accessory
            draw_rounded_box(draw, (170, 245, 285, 335), 28, accent, outline=ink, width=7)
            draw_rounded_box(draw, (315, 245, 430, 335), 28, accent, outline=ink, width=7)
            draw.line((285, 275, 315, 275), fill=ink, width=8)
        else:  # Folded knitwear
            draw_rounded_box(draw, (190, 200, 410, 385), 22, soft, outline=ink, width=6)
            draw_rounded_box(draw, (220, 230, 380, 355), 14, (255, 255, 255), outline=accent, width=4)
            draw.line((250, 265, 350, 265), fill=accent, width=6)
            draw.line((250, 295, 350, 295), fill=accent, width=6)
            draw.line((250, 325, 320, 325), fill=accent, width=6)

    elif slug == "beauty":
        if variant % 5 == 0:  # Perfume bottle
            draw_rounded_box(draw, (265, 155, 335, 205), 10, ink)
            draw_rounded_box(draw, (282, 205, 318, 225), 4, mid, outline=ink, width=4)
            draw_rounded_box(draw, (215, 225, 385, 405), 28, soft, outline=ink, width=6)
            draw_rounded_box(draw, (245, 265, 355, 355), 10, (255, 255, 255), outline=accent, width=4)
        elif variant % 5 == 1:  # Compact palette
            draw_rounded_box(draw, (185, 195, 415, 395), 26, (255, 255, 255), outline=ink, width=6)
            colors = [accent, soft, (224, 168, 158), (190, 128, 120)]
            coords = [(210, 220, 290, 285), (310, 220, 390, 285), (210, 305, 290, 370), (310, 305, 390, 370)]
            for c, box in zip(colors, coords):
                draw_rounded_box(draw, box, 12, c, outline=ink, width=4)
        elif variant % 5 == 2:  # Serum dropper
            draw_rounded_box(draw, (280, 150, 320, 210), 14, ink)
            draw_rounded_box(draw, (265, 210, 335, 235), 8, mid, outline=ink, width=4)
            draw_rounded_box(draw, (240, 235, 360, 405), 22, accent, outline=ink, width=6)
            draw_rounded_box(draw, (258, 275, 342, 360), 8, (255, 255, 255))
        elif variant % 5 == 3:  # Cream jar
            draw_rounded_box(draw, (205, 235, 395, 270), 12, ink)
            draw_rounded_box(draw, (200, 268, 400, 395), 24, (255, 255, 255), outline=ink, width=6)
            draw_rounded_box(draw, (220, 295, 380, 365), 12, soft, outline=accent, width=3)
        else:  # Hair styler / wand
            draw_rounded_box(draw, (265, 165, 335, 415), 24, ink)
            draw_rounded_box(draw, (272, 175, 328, 265), 18, accent)
            draw.ellipse((286, 305, 314, 333), fill=soft)

    elif slug == "kids":
        if variant % 5 == 0:  # Building blocks
            draw_rounded_box(draw, (200, 275, 295, 370), 12, accent, outline=ink, width=6)
            draw_rounded_box(draw, (305, 275, 400, 370), 12, soft, outline=ink, width=6)
            draw_rounded_box(draw, (252, 180, 348, 275), 12, (255, 255, 255), outline=ink, width=6)
            draw.ellipse((285, 212, 315, 242), fill=accent)
        elif variant % 5 == 1:  # Handheld console
            draw_rounded_box(draw, (155, 220, 445, 365), 30, accent, outline=ink, width=6)
            draw_rounded_box(draw, (225, 242, 375, 343), 10, (255, 255, 255), outline=ink, width=5)
            draw.ellipse((178, 270, 206, 298), fill=ink)
            draw.ellipse((396, 262, 416, 282), fill=(255, 255, 255))
            draw.ellipse((396, 296, 416, 316), fill=(255, 255, 255))
        elif variant % 5 == 2:  # Plush toy silhouette
            draw.ellipse((210, 175, 265, 230), fill=soft, outline=ink, width=5)
            draw.ellipse((335, 175, 390, 230), fill=soft, outline=ink, width=5)
            draw.ellipse((225, 195, 375, 340), fill=(255, 255, 255), outline=ink, width=6)
            draw.ellipse((255, 250, 275, 270), fill=ink)
            draw.ellipse((325, 250, 345, 270), fill=ink)
            draw.ellipse((285, 280, 315, 305), fill=accent)
        elif variant % 5 == 3:  # Kids sneaker
            draw_rounded_box(draw, (180, 325, 420, 365), 14, (255, 255, 255), outline=ink, width=6)
            draw.polygon([(195, 325), (215, 225), (295, 225), (345, 275), (410, 290), (410, 325)], fill=soft, outline=ink, width=6)
            draw_rounded_box(draw, (255, 240, 325, 262), 6, accent, outline=ink, width=4)
        else:  # Wooden puzzle / wagon
            draw_rounded_box(draw, (185, 215, 415, 345), 18, soft, outline=ink, width=6)
            draw.ellipse((205, 330, 265, 390), fill=accent, outline=ink, width=6)
            draw.ellipse((335, 330, 395, 390), fill=accent, outline=ink, width=6)

    elif slug == "electronics":
        if variant % 5 == 0:  # Headphones
            draw.arc((205, 165, 395, 355), start=180, end=360, fill=ink, width=14)
            draw_rounded_box(draw, (185, 265, 238, 365), 22, accent, outline=ink, width=6)
            draw_rounded_box(draw, (362, 265, 415, 365), 22, accent, outline=ink, width=6)
        elif variant % 5 == 1:  # Tablet / Laptop
            draw_rounded_box(draw, (175, 185, 425, 365), 18, ink)
            draw_rounded_box(draw, (192, 202, 408, 348), 10, (255, 255, 255))
            draw_rounded_box(draw, (220, 230, 315, 315), 10, soft)
            draw_rounded_box(draw, (330, 230, 388, 265), 8, accent)
            draw_rounded_box(draw, (330, 280, 388, 315), 8, mid)
        elif variant % 5 == 2:  # Camera
            draw_rounded_box(draw, (245, 175, 355, 215), 10, ink)
            draw_rounded_box(draw, (175, 205, 425, 385), 22, (255, 255, 255), outline=ink, width=6)
            draw.ellipse((235, 230, 365, 360), fill=ink)
            draw.ellipse((255, 250, 345, 340), fill=accent)
            draw.ellipse((278, 273, 322, 317), fill=ink)
        elif variant % 5 == 3:  # Mechanical keyboard
            draw_rounded_box(draw, (155, 225, 445, 360), 16, (255, 255, 255), outline=ink, width=6)
            for row in range(3):
                y = 245 + row * 34
                for col in range(6):
                    x = 175 + col * 42
                    fill_c = accent if (row == 0 and col == 0) or (row == 2 and col == 5) else soft
                    draw_rounded_box(draw, (x, y, x + 34, y + 26), 5, fill_c, outline=ink, width=3)
        else:  # Smart watch / Earbuds case
            draw_rounded_box(draw, (262, 145, 338, 425), 16, mid, outline=ink, width=5)
            draw_rounded_box(draw, (225, 215, 375, 355), 32, ink)
            draw_rounded_box(draw, (242, 232, 358, 338), 22, accent)

    elif slug == "men":
        if variant % 5 == 0:  # Puffer / Utility jacket
            draw_rounded_box(draw, (200, 175, 400, 395), 22, accent, outline=ink, width=6)
            draw.line((300, 175, 300, 395), fill=ink, width=6)
            for y in (235, 285, 335):
                draw.line((204, y, 396, y), fill=ink, width=4)
        elif variant % 5 == 1:  # Men's sneaker
            draw_rounded_box(draw, (170, 325, 430, 370), 14, (255, 255, 255), outline=ink, width=6)
            draw.polygon([(185, 325), (205, 225), (275, 225), (325, 280), (415, 295), (420, 325)], fill=soft, outline=ink, width=6)
            draw.line((235, 295, 370, 295), fill=accent, width=10)
        elif variant % 5 == 2:  # Analog wristwatch
            draw_rounded_box(draw, (268, 145, 332, 425), 12, ink)
            draw.ellipse((220, 205, 380, 365), fill=(255, 255, 255), outline=ink, width=8)
            draw.ellipse((238, 223, 362, 347), fill=soft)
            draw.line((300, 285, 300, 245), fill=ink, width=6)
            draw.line((300, 285, 335, 285), fill=accent, width=6)
        elif variant % 5 == 3:  # Backpack
            draw.arc((255, 155, 345, 215), start=180, end=360, fill=ink, width=10)
            draw_rounded_box(draw, (205, 195, 395, 395), 28, soft, outline=ink, width=6)
            draw_rounded_box(draw, (235, 280, 365, 370), 16, accent, outline=ink, width=5)
        else:  # Collared shirt
            draw.polygon([(210, 195), (265, 175), (300, 210), (335, 175), (390, 195), (410, 275), (365, 290), (365, 405), (235, 405), (235, 290), (190, 275)], fill=(255, 255, 255), outline=ink, width=6)
            draw.line((300, 210, 300, 405), fill=accent, width=5)

    elif slug == "home":
        if variant % 5 == 0:  # Stand mixer / Kitchen appliance
            draw_rounded_box(draw, (195, 355, 405, 395), 12, ink)
            draw_rounded_box(draw, (200, 190, 385, 245), 22, accent, outline=ink, width=6)
            draw_rounded_box(draw, (200, 240, 255, 355), 12, accent, outline=ink, width=6)
            draw_rounded_box(draw, (275, 265, 385, 355), 18, (255, 255, 255), outline=ink, width=5)
        elif variant % 5 == 1:  # Dutch oven pot
            draw_rounded_box(draw, (185, 235, 415, 265), 14, accent, outline=ink, width=6)
            draw_rounded_box(draw, (275, 212, 325, 235), 8, ink)
            draw_rounded_box(draw, (198, 265, 402, 380), 26, accent, outline=ink, width=6)
            draw_rounded_box(draw, (168, 285, 200, 315), 8, ink)
            draw_rounded_box(draw, (400, 285, 432, 315), 8, ink)
        elif variant % 5 == 2:  # Gooseneck kettle
            draw_rounded_box(draw, (205, 365, 395, 395), 10, ink)
            draw.polygon([(225, 365), (245, 215), (345, 215), (365, 365)], fill=(255, 255, 255), outline=ink, width=6)
            draw.arc((165, 225, 245, 335), start=90, end=270, fill=ink, width=10)
            draw.line((355, 305, 415, 225), fill=ink, width=10)
        elif variant % 5 == 3:  # Smart speaker / Lamp
            draw_rounded_box(draw, (225, 185, 375, 385), 34, (255, 255, 255), outline=ink, width=6)
            draw_rounded_box(draw, (242, 205, 358, 365), 24, soft)
            draw.ellipse((288, 215, 312, 239), fill=accent)
        else:  # Vacuum / Coffee carafe
            draw_rounded_box(draw, (230, 175, 370, 390), 24, soft, outline=ink, width=6)
            draw_rounded_box(draw, (252, 215, 348, 335), 14, (255, 255, 255), outline=accent, width=4)

    elif slug == "vintage-collectibles":
        if variant % 5 == 0:  # Instant Polaroid camera
            draw_rounded_box(draw, (185, 195, 415, 365), 24, (255, 255, 255), outline=ink, width=6)
            draw.line((188, 315, 412, 315), fill=accent, width=10)
            draw.ellipse((255, 220, 345, 310), fill=ink)
            draw.ellipse((275, 240, 325, 290), fill=accent)
            draw_rounded_box(draw, (240, 345, 360, 410), 8, (255, 255, 255), outline=ink, width=5)
        elif variant % 5 == 1:  # Vinyl LP record
            draw.ellipse((185, 170, 415, 400), fill=ink)
            draw.ellipse((215, 200, 385, 370), outline=(90, 90, 95), width=2)
            draw.ellipse((255, 240, 345, 330), fill=accent)
            draw.ellipse((292, 277, 308, 293), fill=(255, 255, 255))
        elif variant % 5 == 2:  # Retro Game Boy
            draw_rounded_box(draw, (220, 155, 380, 415), 22, soft, outline=ink, width=6)
            draw_rounded_box(draw, (242, 180, 358, 275), 10, (186, 202, 172), outline=ink, width=5)
            draw_rounded_box(draw, (246, 310, 286, 330), 4, ink)
            draw_rounded_box(draw, (256, 300, 276, 340), 4, ink)
            draw.ellipse((326, 305, 348, 327), fill=accent)
            draw.ellipse((302, 325, 324, 347), fill=accent)
        elif variant % 5 == 3:  # Collectible card slab
            draw_rounded_box(draw, (215, 155, 385, 415), 14, (255, 255, 255), outline=ink, width=6)
            draw_rounded_box(draw, (232, 172, 368, 210), 6, soft, outline=accent, width=3)
            draw_rounded_box(draw, (232, 222, 368, 395), 10, accent, outline=ink, width=4)
            draw.ellipse((265, 265, 335, 335), fill=(255, 255, 255))
        else:  # Cassette / Radio
            draw_rounded_box(draw, (175, 205, 425, 365), 18, (255, 255, 255), outline=ink, width=6)
            draw_rounded_box(draw, (198, 228, 402, 305), 10, accent, outline=ink, width=4)
            draw.ellipse((232, 245, 274, 287), fill=(255, 255, 255), outline=ink, width=4)
            draw.ellipse((326, 245, 368, 287), fill=(255, 255, 255), outline=ink, width=4)

    else:  # sports-outdoors
        if variant % 5 == 0:  # GPS Sport Watch / Gear
            draw_rounded_box(draw, (262, 145, 338, 425), 14, ink)
            draw.ellipse((220, 205, 380, 365), fill=accent, outline=ink, width=8)
            draw.ellipse((240, 225, 360, 345), fill=(255, 255, 255))
            draw.arc((258, 243, 342, 327), start=200, end=60, fill=accent, width=8)
        elif variant % 5 == 1:  # Trail Backpack / Duffel
            draw_rounded_box(draw, (180, 215, 420, 365), 28, accent, outline=ink, width=6)
            draw_rounded_box(draw, (220, 235, 380, 345), 16, soft, outline=ink, width=4)
            draw.line((220, 290, 380, 290), fill=ink, width=6)
        elif variant % 5 == 2:  # Insulated Bottle / Cooler
            draw_rounded_box(draw, (268, 155, 332, 195), 10, ink)
            draw_rounded_box(draw, (242, 195, 358, 405), 24, (255, 255, 255), outline=ink, width=6)
            draw_rounded_box(draw, (248, 255, 352, 345), 10, accent)
        elif variant % 5 == 3:  # Tennis / Pickleball Paddle
            draw_rounded_box(draw, (225, 155, 375, 335), 42, accent, outline=ink, width=6)
            draw_rounded_box(draw, (282, 335, 318, 420), 8, ink)
            for gx in range(255, 355, 22):
                draw.line((gx, 180, gx, 310), fill=(255, 255, 255), width=3)
        else:  # Camping Tent / Mountain Peak
            draw.polygon([(170, 380), (300, 175), (430, 380)], fill=soft, outline=ink, width=6)
            draw.polygon([(255, 380), (300, 265), (345, 380)], fill=accent, outline=ink, width=5)


def generate_placeholders() -> None:
    PLACEHOLDER_DIR.mkdir(parents=True, exist_ok=True)
    for _name, slug in CATEGORIES:
        palette = CATEGORY_PALETTE[slug]
        for variant in range(1, 6):
            img = Image.new("RGB", (600, 600), palette["bg"])
            draw = ImageDraw.Draw(img)
            # Subtle studio card frame with zero overlaid text so UI price chips stay unobstructed
            draw_rounded_box(draw, (32, 32, 568, 568), 24, (255, 255, 255), outline=(232, 234, 237), width=2)
            draw_product_motif(draw, slug, variant - 1, palette)
            out_path = PLACEHOLDER_DIR / f"{slug}-{variant}.png"
            img.save(out_path, format="PNG", optimize=True)


def generate_seed_sql() -> None:
    lines: list[str] = [
        "-- Seed data for Circulate: 8 categories and 200 realistic C2C listings",
        "-- Idempotent: safe to run repeatedly on an initialized database.",
        "",
        "INSERT INTO categories (id, name, slug) VALUES",
    ]
    cat_rows = [
        f"    ({idx}, '{sql_escape(name)}', '{slug}')"
        for idx, (name, slug) in enumerate(CATEGORIES, start=1)
    ]
    lines.append(",\n".join(cat_rows))
    lines.append("ON CONFLICT (slug) DO NOTHING;")
    lines.append("SELECT setval('categories_id_seq', (SELECT COALESCE(MAX(id), 1) FROM categories));")
    lines.append("")
    lines.append("DO $$")
    lines.append("BEGIN")
    lines.append("    IF (SELECT COUNT(*) FROM listings) = 0 THEN")
    lines.append("        INSERT INTO listings (")
    lines.append("            title, description, price_cents, condition, brand,")
    lines.append("            category_id, shipping_paid_by_seller, suggested_price_cents,")
    lines.append("            image_url, created_at")
    lines.append("        ) VALUES")

    base_time = datetime(2026, 11, 20, 12, 0, 0, tzinfo=timezone.utc)
    # Interleave across categories so newest listings on home page show rich variety!
    entries: list[tuple[int, str, str, int, int, str, int, bool, int, str, datetime]] = []
    idx_counter = 0
    for item_pos in range(25):
        for cat_id, (_, slug) in enumerate(CATEGORIES, start=1):
            title, brand, price_cents, condition, shipping, desc = CATALOG[slug][item_pos]
            # Deterministic realistic ML suggestion delta (-12% to +14% around ask)
            factor = 0.90 + ((item_pos * 7 + cat_id * 3) % 23) * 0.01
            suggested_cents = max(100, int(round((price_cents * factor) / 100.0) * 100))
            variant = (item_pos % 5) + 1
            image_url = f"/placeholders/{slug}-{variant}.png"
            created_at = base_time + timedelta(minutes=idx_counter * 17)
            entries.append(
                (
                    idx_counter,
                    title,
                    desc,
                    price_cents,
                    condition,
                    brand,
                    cat_id,
                    shipping,
                    suggested_cents,
                    image_url,
                    created_at,
                )
            )
            idx_counter += 1

    value_rows: list[str] = []
    for _, title, desc, price_cents, condition, brand, cat_id, shipping, suggested_cents, image_url, created_at in entries:
        ship_sql = "TRUE" if shipping else "FALSE"
        ts_sql = created_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        value_rows.append(
            f"        ('{sql_escape(title)}', '{sql_escape(desc)}', {price_cents}, {condition}, "
            f"'{sql_escape(brand)}', {cat_id}, {ship_sql}, {suggested_cents}, '{image_url}', '{ts_sql}')"
        )
    lines.append(",\n".join(value_rows) + ";")
    lines.append("    END IF;")
    lines.append("END $$;")
    lines.append("")

    SEED_SQL_PATH.parent.mkdir(parents=True, exist_ok=True)
    SEED_SQL_PATH.write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    generate_placeholders()
    generate_seed_sql()
    print(f"Generated 40 PNG placeholders in {PLACEHOLDER_DIR} and 200 seed rows in {SEED_SQL_PATH}")
