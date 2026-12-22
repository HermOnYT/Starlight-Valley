class_name Items
## Everything that can be owned. kind: feed | tack | wear | tool

const ALL := {
	# feed: food / water / bond
	"hay": {name = "Sweet Hay", kind = "feed", price = 4, food = 35, bond = 1, text = "Meadow hay, cut at midsummer."},
	"oats": {name = "Rolled Oats", kind = "feed", price = 9, food = 55, bond = 1, energy = 25, text = "Restores extra stamina for the next ride."},
	"apple": {name = "Crisp Apple", kind = "feed", price = 6, food = 12, bond = 4, text = "A favourite. Builds trust."},
	"carrot": {name = "Garden Carrot", kind = "feed", price = 5, food = 14, bond = 3, text = "Crunchy, earthy, irresistible."},
	"star_biscuit": {name = "Star Biscuit", kind = "feed", price = 22, food = 20, bond = 9, text = "Baked in Larkmere. Horses can hear the tin from two fields away."},
	# saddles
	"saddle_chestnut": {name = "Chestnut Saddle", kind = "tack", slot = "saddle", price = 0, color = "5a2e18"},
	"saddle_black": {name = "Midnight Saddle", kind = "tack", slot = "saddle", price = 180, color = "1a1513", bonus = "agility"},
	"saddle_honey": {name = "Honey Saddle", kind = "tack", slot = "saddle", price = 240, color = "9a5a2a", bonus = "stamina"},
	"saddle_burgundy": {name = "Burgundy Saddle", kind = "tack", slot = "saddle", price = 420, color = "4d1a1c", bonus = "speed", level = 6},
	# bridles
	"bridle_chestnut": {name = "Chestnut Bridle", kind = "tack", slot = "bridle", price = 0, color = "4a2616"},
	"bridle_black": {name = "Midnight Bridle", kind = "tack", slot = "bridle", price = 110, color = "171210"},
	"bridle_honey": {name = "Honey Bridle", kind = "tack", slot = "bridle", price = 140, color = "8a4f24"},
	# saddle pads
	"pad_slate": {name = "Slate Blue Pad", kind = "tack", slot = "pad", price = 0, color = "35506a", trim = "e9e2d2"},
	"pad_cream": {name = "Cream Pad", kind = "tack", slot = "pad", price = 60, color = "ded3bb", trim = "5d4634"},
	"pad_sage": {name = "Sage Pad", kind = "tack", slot = "pad", price = 60, color = "5f7355", trim = "e9e2d2"},
	"pad_lavender": {name = "Lavender Pad", kind = "tack", slot = "pad", price = 75, color = "7c6ba0", trim = "e8dcc0"},
	"pad_rose": {name = "Dusk Rose Pad", kind = "tack", slot = "pad", price = 75, color = "a35f66", trim = "f0e4d8"},
	"pad_ink": {name = "Competition Pad", kind = "tack", slot = "pad", price = 160, color = "f0ece2", trim = "20283a", level = 4},
	"pad_star": {name = "Starlight Pad", kind = "tack", slot = "pad", price = 0, color = "1d2747", trim = "d9b866", reward = true},
	# leg wraps
	"wraps_white": {name = "White Wraps", kind = "tack", slot = "wraps", price = 45, color = "e8e4da"},
	"wraps_slate": {name = "Slate Wraps", kind = "tack", slot = "wraps", price = 45, color = "35506a"},
	"wraps_lavender": {name = "Lavender Wraps", kind = "tack", slot = "wraps", price = 55, color = "7c6ba0"},
	"wraps_star": {name = "Starlight Wraps", kind = "tack", slot = "wraps", price = 0, color = "1d2747", reward = true},
	# tops
	"polo_sky": {name = "Sky Polo", kind = "wear", slot = "top", part = "Polo", price = 0, color = "7a9aa6"},
	"polo_coral": {name = "Coral Polo", kind = "wear", slot = "top", part = "Polo", price = 45, color = "b8604e"},
	"polo_sage": {name = "Sage Polo", kind = "wear", slot = "top", part = "Polo", price = 45, color = "6f8562"},
	"jumper_oat": {name = "Oatmeal Jumper", kind = "wear", slot = "top", part = "Jumper", price = 0, color = "c3b193"},
	"jumper_forest": {name = "Forest Jumper", kind = "wear", slot = "top", part = "Jumper", price = 70, color = "3f5a45"},
	"jumper_plum": {name = "Plum Jumper", kind = "wear", slot = "top", part = "Jumper", price = 70, color = "5e4666"},
	"jacket_navy": {name = "Navy Show Jacket", kind = "wear", slot = "top", part = "Jacket", price = 190, color = "27344d"},
	"jacket_black": {name = "Black Show Jacket", kind = "wear", slot = "top", part = "Jacket", price = 210, color = "191a1e", level = 3},
	"jacket_wine": {name = "Wine Hunt Jacket", kind = "wear", slot = "top", part = "Jacket", price = 260, color = "5c2028", level = 5},
	"jacket_star": {name = "Starlight Jacket", kind = "wear", slot = "top", part = "Jacket", price = 0, color = "232d55", reward = true},
	# vests
	"vest_none": {name = "No Vest", kind = "wear", slot = "vest", price = 0, color = ""},
	"vest_quilt": {name = "Quilted Vest", kind = "wear", slot = "vest", price = 80, color = "4a5638"},
	"vest_safety": {name = "Eventing Vest", kind = "wear", slot = "vest", price = 120, color = "23262c"},
	# trousers
	"breeches_cream": {name = "Cream Breeches", kind = "wear", slot = "bottom", part = "Breeches", price = 0, color = "d9cdb6"},
	"breeches_white": {name = "Show Breeches", kind = "wear", slot = "bottom", part = "Breeches", price = 90, color = "eeeae2"},
	"breeches_navy": {name = "Navy Breeches", kind = "wear", slot = "bottom", part = "Breeches", price = 80, color = "2b3850"},
	"breeches_moss": {name = "Moss Breeches", kind = "wear", slot = "bottom", part = "Breeches", price = 80, color = "555c42"},
	"jeans_blue": {name = "Worn Jeans", kind = "wear", slot = "bottom", part = "Jeans", price = 0, color = "4b637f"},
	"jeans_charcoal": {name = "Charcoal Jeans", kind = "wear", slot = "bottom", part = "Jeans", price = 50, color = "33363c"},
	# boots
	"boots_brown": {name = "Brown Riding Boots", kind = "wear", slot = "boots", part = "TallBoots", price = 0, color = "3a2417"},
	"boots_black": {name = "Polished Black Boots", kind = "wear", slot = "boots", part = "TallBoots", price = 120, color = "121012"},
	"boots_paddock": {name = "Paddock Boots", kind = "wear", slot = "boots", part = "ShortBoots", price = 60, color = "4b2e1c"},
	# gloves
	"gloves_none": {name = "No Gloves", kind = "wear", slot = "gloves", price = 0, color = ""},
	"gloves_tan": {name = "Tan Gloves", kind = "wear", slot = "gloves", price = 35, color = "8a5f3c"},
	"gloves_white": {name = "White Gloves", kind = "wear", slot = "gloves", price = 45, color = "ece8df"},
	"gloves_black": {name = "Black Gloves", kind = "wear", slot = "gloves", price = 40, color = "17171a"},
	# helmets
	"helmet_ink": {name = "Ink Helmet", kind = "wear", slot = "helmet", price = 0, color = "262c36"},
	"helmet_mocha": {name = "Mocha Helmet", kind = "wear", slot = "helmet", price = 90, color = "4a3428"},
	"helmet_white": {name = "White Helmet", kind = "wear", slot = "helmet", price = 130, color = "dcdad4"},
	"helmet_star": {name = "Starlight Helmet", kind = "wear", slot = "helmet", price = 0, color = "1f2849", reward = true},
}
const STARTER := ["saddle_chestnut", "bridle_chestnut", "pad_slate", "polo_sky", "jumper_oat", "vest_none", "breeches_cream", "jeans_blue", "boots_brown", "gloves_none", "helmet_ink"]


static func of_slot(kind: String, slot: String) -> Array:
	var o := []
	for id: String in ALL:
		if ALL[id].kind == kind and ALL[id].get("slot", "") == slot:
			o.append(id)
	return o


static func wear_look(outfit: Dictionary, base: Dictionary) -> Dictionary:
	var l := base.duplicate()
	for slot: String in outfit:
		var it: Dictionary = ALL.get(outfit[slot], {})
		if it.is_empty():
			continue
		match slot:
			"top", "bottom", "boots":
				l[slot] = it.part
				l[slot + "_color"] = it.color
			_:
				l[slot] = it.color
	return l


static func tack_look(tack: Dictionary) -> Dictionary:
	var o := {}
	for slot: String in tack:
		if ALL.has(tack[slot]):
			o[slot] = ALL[tack[slot]].color
			if slot == "pad":
				o.trim = ALL[tack[slot]].trim
	return o
