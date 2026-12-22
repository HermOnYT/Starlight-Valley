class_name HorseDB
## Static catalogue: breeds, coats, markings. Pure data plus small lookups.

const BREEDS := {
	"hanoverian": {name = "Hanoverian", speed = 7, stamina = 7, agility = 7, temper = "Willing", price = 1400, hint = "An athletic all-rounder with a powerful, ground-covering trot."},
	"arabian": {name = "Arabian", speed = 8, stamina = 10, agility = 7, temper = "Spirited", price = 1900, hint = "Fine-boned, dish-faced and tireless. Carries its tail like a banner."},
	"andalusian": {name = "Andalusian", speed = 6, stamina = 7, agility = 10, temper = "Proud", price = 2300, hint = "Cresty neck, flowing mane, and a natural gift for dressage."},
	"friesian": {name = "Friesian", speed = 6, stamina = 6, agility = 8, temper = "Gentle", price = 2600, hint = "High-stepping, feathered and unmistakable."},
	"thoroughbred": {name = "Thoroughbred", speed = 10, stamina = 7, agility = 6, temper = "Bold", price = 2200, hint = "Long, lean and built to gallop."},
	"quarter_horse": {name = "American Quarter Horse", speed = 9, stamina = 6, agility = 8, temper = "Steady", price = 1500, hint = "Compact and muscular with explosive sprint speed."},
	"appaloosa": {name = "Appaloosa", speed = 7, stamina = 8, agility = 7, temper = "Clever", price = 1600, hint = "Spotted, sure-footed and always thinking."},
	"icelandic": {name = "Icelandic Horse", speed = 6, stamina = 10, agility = 7, temper = "Hardy", price = 1200, hint = "Small, sturdy and double-maned, at home on any mountain path."},
	"welsh_pony": {name = "Welsh Pony", speed = 5, stamina = 8, agility = 9, temper = "Cheeky", price = 900, hint = "A pretty pony with quick feet and opinions."},
	"clydesdale": {name = "Clydesdale", speed = 5, stamina = 9, agility = 5, temper = "Calm", price = 1700, hint = "A feathered giant with a soft heart."},
}

## body, shade (topline), light (belly), points, points amount, mane root, mane tip
const COATS := {
	"bay": {name = "Bay", c = ["5e3019", "35190d", "865233", "0b0807"], pts = 1.0, mane = ["0c0908", "1d1411"]},
	"dark_bay": {name = "Dark Bay", c = ["351a10", "190c08", "5f3820", "070505"], pts = 1.0, mane = ["080606", "150e0c"]},
	"chestnut": {name = "Chestnut", c = ["854522", "5a2a14", "ab6a40", "683018"], pts = 0.35, mane = ["84401f", "b5703f"]},
	"black": {name = "Black", c = ["110e0e", "080707", "1f1917", "060505"], pts = 1.0, mane = ["070606", "120f0f"]},
	"grey": {name = "Dapple Grey", c = ["8f9092", "55575b", "c3c3c3", "2c2c2f"], pts = 0.75, mane = ["55565a", "c8c6c2"], dapple = 1.0},
	"white_grey": {name = "White Grey", c = ["cfcbc4", "aaa6a0", "dedad4", "8a8580"], pts = 0.35, mane = ["c9c4bb", "e2ddd4"], dapple = 0.15},
	"palomino": {name = "Palomino", c = ["bd8440", "935d28", "dbb277", "a8713a"], pts = 0.12, mane = ["d9c9a6", "efe5cd"], dapple = 0.12},
	"buckskin": {name = "Buckskin", c = ["b08a55", "7d5b33", "cfae7c", "0d0a08"], pts = 1.0, mane = ["0d0a09", "241a14"]},
	"cremello": {name = "Cremello", c = ["dcc6a2", "c7ab82", "eadcc3", "dcc0a0"], pts = 0.2, mane = ["ecdfc8", "f5eee0"], skin = "b98a7c", eye = "5a86a8"},
	"roan": {name = "Bay Roan", c = ["7b4a3c", "4a271f", "9d7466", "100b0a"], pts = 1.0, mane = ["100c0b", "2b1f1c"], roan = 0.85},
	"blue_roan": {name = "Blue Roan", c = ["34343a", "1b1a1e", "56565c", "0a0909"], pts = 1.0, mane = ["0b0a0b", "232126"], roan = 0.8},
	"pinto": {name = "Pinto", c = ["5f2c17", "3a180c", "86502f", "120c0a"], pts = 0.8, mane = ["1a110d", "d8d0c4"], patches = 0.62},
	"black_pinto": {name = "Black Pinto", c = ["141111", "0a0808", "231c1a", "070606"], pts = 1.0, mane = ["0b0909", "ddd6cb"], patches = 0.58},
	"leopard": {name = "Leopard Appaloosa", c = ["5a3220", "341a10", "7d5238", "140d0a"], pts = 0.7, mane = ["2a1c16", "7a6a5c"], leopard = 1.0},
	"blanket": {name = "Blanket Appaloosa", c = ["4a2414", "2b130a", "74452b", "0d0908"], pts = 0.95, mane = ["120c0a", "33231b"], leopard = 0.42},
	"flaxen": {name = "Flaxen Chestnut", c = ["6f3015", "481c0b", "9b5730", "5a2813"], pts = 0.3, mane = ["c39a63", "e6cd9f"]},
}

const BREED_COATS := {
	"hanoverian": ["bay", "dark_bay", "chestnut", "black", "grey"],
	"arabian": ["grey", "bay", "chestnut", "white_grey", "black"],
	"andalusian": ["white_grey", "grey", "bay", "black", "palomino"],
	"friesian": ["black"],
	"thoroughbred": ["dark_bay", "bay", "chestnut", "grey", "black"],
	"quarter_horse": ["palomino", "buckskin", "roan", "chestnut", "blue_roan", "cremello"],
	"appaloosa": ["leopard", "blanket"],
	"icelandic": ["flaxen", "pinto", "buckskin", "blue_roan", "black_pinto"],
	"welsh_pony": ["white_grey", "palomino", "roan", "chestnut", "cremello"],
	"clydesdale": ["bay", "dark_bay", "blue_roan", "black"],
}
const FACES := {"none": 0.0, "star": 0.25, "stripe": 0.5, "blaze": 0.75, "bald": 1.0}


static func info(breed: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://assets/models/horses/%s.json" % breed))


static func random_look(breed: String, rng: RandomNumberGenerator) -> Dictionary:
	var coats: Array = BREED_COATS[breed]
	var socks := []
	for i in 4:
		socks.append([0.0, 0.0, 0.16, 0.26, 0.38][rng.randi_range(0, 4)])
	if breed == "friesian":
		socks = [0.0, 0.0, 0.0, 0.0]
	if breed == "clydesdale":
		socks = [0.46, 0.44, 0.52, 0.5]
	return {
		breed = breed, coat = coats[rng.randi_range(0, coats.size() - 1)], socks = socks,
		face = "blaze" if breed == "clydesdale" else ("none" if breed == "friesian" else FACES.keys()[rng.randi_range(0, 3)]),
		seed = rng.randf(),
	}
