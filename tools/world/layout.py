"""Hand-authored map of Starlight Valley, shared by the terrain generator and (as JSON) by the game.
x = east, z = south, metres, centre of the map = (0, 0). yaw: 0 faces south, 90 faces east."""
import math

SIZE = 2048
shore = lambda z: 735 + 35 * math.sin(z / 170 + 1) + 14 * math.sin(z / 61) + 165 * math.exp(-((z + 250) / 95) ** 2)

# x, z, half x, half z, level (None = local mean), falloff
PADS = [
    (-35, 160, 135, 92, 20., 70), (345, -52, 72, 46, 17., 45), (-170, -120, 17, 17, None, 30), (-620, 80, 24, 20, None, 40),
    (-330, -752, 20, 18, None, 45), (200, -768, 22, 20, None, 45), (836, -252, 22, 18, 30., 30), (520, 560, 62, 46, None, 40), (410, -165, 38, 30, None, 35),
    (205, -128, 12, 12, 16., 25), (-20, 308, 22, 16, None, 30), (150, 450, 20, 20, None, 36), (758, 20, 9, 9, .5, 14), (-690, -80, 24, 24, None, 45),
]
# x, z, water level, half width
RIVER = [(-130, -1010, 112, 3.0), (-100, -900, 96, 3.2), (-60, -700, 68, 3.6), (40, -560, 43, 3.6), (150, -420, 25, 3.1), (215, -250, 16.4, 5.5), (229, -80, 14.4, 5.6), (228, 0, 14.0, 5.0),
         (227, 90, 13.2, 6), (270, 230, 10, 8), (370, 326, 7.0, 7), (460, 352, 5.4, 5.0), (570, 382, 3.2, 8), (690, 365, 1.2, 11), (800, 320, 0.0, 16), (930, 300, 0.0, 26)]
PONDS = [(150, 450, 15, .55), (-690, -80, 17, .9)]
ROADS = {   # name: (width, kind, points)
    'drive': (4.4, 'cobble', [(0, 128), (0, 150), (2, 165), (40, 166), (100, 164), (150, 118), (186, 40), (206, 0), (228, 0), (250, 0), (275, -28), (300, -50), (350, -50), (415, -50)]),
    'coast': (3.4, 'dirt', [(415, -50), (470, -48), (520, -45), (620, -30), (690, -6), (726, 14), (748, 20)]),
    'lighthouse': (3.0, 'dirt', [(520, -45), (580, -110), (660, -190), (740, -238), (800, -250), (828, -250)]),
    'highland': (3.0, 'dirt', [(2, 165), (-40, 156), (-48, 120), (-46, 62), (-90, -30), (-140, -92), (-152, -200), (-120, -330), (-185, -450), (-300, -530), (-262, -640), (-320, -740)]),
    'stones': (2.6, 'dirt', [(-152, -200), (-70, -262), (60, -340), (125, -403), (150, -420), (175, -437), (225, -520), (178, -640), (202, -750)]),
    'forest': (2.8, 'dirt', [(-48, 158), (-110, 160), (-190, 160), (-260, 140), (-350, 100), (-450, 62), (-560, 96), (-620, 82), (-712, 8), (-752, -140), (-650, -262), (-480, -232), (-360, -160), (-250, -150), (-176, -138), (-140, -92)]),
    'southwood': (2.6, 'dirt', [(-620, 82), (-642, 220), (-560, 350), (-400, 384), (-250, 332), (-130, 296), (-50, 300), (18, 296), (62, 256), (64, 200), (60, 166)]),
    'lavender': (3.0, 'dirt', [(368, -46), (392, 60), (410, 160), (446, 270), (466, 330), (460, 352), (454, 374), (470, 450), (505, 530)]),
    'mill': (2.6, 'dirt', [(186, 40), (186, -40), (192, -110)]),
    'orchard': (2.6, 'dirt', [(395, -50), (404, -100), (408, -160)]),
}
XC = [(-20, 310), (40, 335), (100, 330), (160, 352), (187, 405), (165, 446), (135, 456), (90, 486), (30, 505), (-40, 482), (-92, 430), (-74, 370), (-34, 334)]
XC_JUMPS = [('xc_log', .085), ('xc_hedge', .16), ('xc_barrels', .245), ('xc_coop', .335), ('xc_stone_wall', .545), ('xc_table', .625), ('xc_logpile', .71), ('xc_hedge', .80), ('xc_log', .885)]
RIVER_BRIDGES = [('stone_bridge', 228, 0, 90), ('wood_bridge', 150, -420, 123.5), ('stone_bridge', 460, 352, -15.7)]
FLAT = [(10, 208, 37, 24, 'arena'), (-62, 205, 13.5, 33.5, 'arena'), (58, 120, 14, 29, 'arena'), (0, 143, 13, 15, 'cobble'), (18, 118, 5, 6, 'cobble'), (345, -51, 52, 9, 'cobble')]     # painted ground rectangles

OBJECTS = [  # asset, x, z, yaw[, y offset]
    ('stable_main', 0, 112, 0), ('grooming_shelter', 20, 118, 0), ('barn_hay', -27, 116, 0), ('covered_arena', 58, 120, 0), ('manor_house', -74, 112, 0), ('gazebo', -100, 142, 30),
    ('tack_shop', 336, -70, 0), ('cottage_a', 312, -71, 0), ('cottage_b', 361, -71, 0), ('cottage_a', 386, -72, 8), ('cottage_b', 314, -31, 180), ('cottage_a', 341, -31, 180), ('cottage_b', 392, -30, 180),
    ('windmill', -170, -120, 25), ('watermill', 215.5, -128, 0), ('lighthouse', 846, -252, -90), ('ruin_tower', -330, -752, 140), ('stone_circle', 200, -768, 0), ('boathouse_pier', 765, 20, 90),
    # estate dressing
    ('mounting_block', 10, 132, 90), ('trough_water', 11.5, 140, 90), ('water_pump', 11.6, 143.2, -90), ('bench', -10.5, 134, 90), ('bench', -10.5, 146, 90), ('planter_flowers', -9.5, 127, 0), ('planter_flowers', 9.5, 127, 0),
    ('lantern_post', -13, 128, 90), ('lantern_post', 13, 128, -90), ('lantern_post', -12, 157, 90), ('lantern_post', 12, 157, -90), ('hay_bale', -21, 124, 0), ('hay_bale', -21, 125, 10), ('hay_round', -34, 128, 40), ('hay_round', -36.4, 126.5, 80),
    ('cart', -17, 128, 200), ('wheelbarrow', -13.2, 122, 30), ('muck_fork', -8.6, 122, 90), ('barrel', 14.2, 113, 0), ('barrel', 14.3, 112.2, 0), ('notice_board', 16, 150, -90), ('signpost', 26, 160, 0), ('saddle_rack', 15.2, 121, 90), ('grooming_kit', 17.2, 116, 40),
    ('picnic_table', -88, 150, 20), ('planter_flowers', -70, 123, 0), ('planter_flowers', -78, 123, 0), ('bench', -64, 124, 0), ('lantern_post', -80, 126, 0), ('flag_banner', -28, 184, 0), ('flag_banner', 48, 184, 0), ('flag_banner', 48, 232, 0), ('flag_banner', -28, 232, 0),
    ('bench', 0, 182.5, 180), ('bench', 6, 182.5, 180), ('bench', 14, 182.5, 180), ('bench', -48, 200, 90), ('bench', -48, 208, 90), ('trough_water', -125, 177, 0), ('trough_water', -128, 118, 0), ('hay_bale', -140, 200, 30),
    # village
    ('well', 351, -53, 0), ('market_stall', 326, -46, 180), ('market_stall', 372, -56, 0), ('market_stall', 377, -56, 0), ('notice_board', 344, -58.5, 0), ('bench', 355.5, -52, 90), ('lantern_post', 300, -57, 0), ('lantern_post', 324, -58, 0), ('lantern_post', 349, -58, 0), ('lantern_post', 374, -42.5, 180), ('lantern_post', 352, -42.5, 180), ('lantern_post', 398, -57, 0),
    ('planter_flowers', 331, -64, 0), ('planter_flowers', 341, -64, 0), ('planter_flowers', 357, -65, 0), ('planter_flowers', 316, -65, 0), ('barrel', 322, -66, 0), ('crate', 323.5, -45, 10), ('apple_basket', 325, -44, 0), ('crate', 379.3, -57.4, 30), ('cart', 402, -44, 100), ('signpost', 293, -40, 90), ('trough_water', 368, -41.5, 180),
    # coast
    ('rowing_boat', 756, 38, 70), ('rowing_boat', 752, 44, 100), ('barrel', 757, 11, 0), ('crate', 756, 9.6, 20), ('lantern_post', 744, 14, 90), ('bench', 741, 27, 90), ('signpost', 524, -54, 0), ('bench', 838, -236, 60), ('picnic_table', 716, 34, 10),
    # hills and forest
    ('bench', -160, -103, 25), ('signpost', -146, -206, 0), ('campfire', -620, 72, 0), ('fallen_log_a', -623.5, 71, 80), ('fallen_log_a', -619, 68, 10), ('bench', -616.4, 73, -90), ('signpost', -612, 90, 0), ('barrel', -633, 66, 0),
    ('signpost', 12, 300, 0), ('flag_banner', -36, 300, 0), ('flag_banner', -6, 322, 0), ('notice_board', -36, 312, 90), ('picnic_table', 494, 520, 0), ('bench', 498, 512, 20), ('crate', 420, -146, 10), ('apple_basket', 419, -145, 0), ('cart', 424, -150, 40), ('barrel', 206, -118, 0), ('crate', 206, -117, 0),
    ('signpost', 188, 48, -90), ('signpost', 412, 168, 0),
]
FENCES = [  # asset, closed polyline?, points (gaps: list of (x, z, radius))
    ('fence_paddock_white', [(-27, 184), (47, 184), (47, 232), (-27, 232), (-27, 184)], [(10, 184, 2.6)]),
    ('fence_rail', [(-152, 172), (-98, 172), (-98, 238), (-152, 238), (-152, 172)], [(-98, 180, 2.4)]),
    ('fence_rail', [(-162, 84), (-112, 84), (-112, 148), (-162, 148), (-162, 84)], [(-112, 140, 2.4)]),
    ('fence_paddock_white', [(18, 158.5), (90, 157.5)], []), ('fence_paddock_white', [(18, 173.5), (52, 173.5)], []),
    ('fence_stone', [(296, -84), (400, -86)], []), ('fence_stone', [(296, -16), (355, -14)], []), ('fence_rail', [(372, -198), (450, -198), (450, -134), (416, -134)], []), ('fence_rail', [(398, -134), (372, -134), (372, -198)], []),
    ('fence_stone', [(806, -274), (842, -280), (868, -264)], []), ('fence_rail', [(456, 512), (456, 610), (584, 610), (584, 512), (520, 512)], []),
]
TREES = [('oak_a', -44, 142, 1.05), ('oak_b', 27, 146, .9), ('birch_a', -92, 118, 1), ('birch_b', -96, 124, .9), ('oak_c', -52, 92, 1), ('willow_a', -108, 154, .8), ('oak_a', 84, 182, 1), ('oak_b', -38, 244, 1), ('birch_a', 60, 240, 1), ('oak_c', 94, 92, 1.1), ('apple_blossom_a', -60, 134, 1), ('apple_blossom_a', -84, 134, .9),
         ('oak_b', 352, -88, .9), ('birch_a', 326, -88, 1), ('apple_blossom_a', 356, -30, .9), ('apple_blossom_a', 300, -28, 1), ('oak_a', 420, -34, 1), ('willow_a', 206, 18, 1), ('willow_a', 246, -30, 1), ('willow_a', 212, -152, 1), ('oak_c', -28, 292, 1.05), ('pine_a', -641, 70, 1.1), ('pine_b', -600, 66, 1.1)]
SHRINES = [(-118, 60), (246, 60), (-226, -300), (-352, -770), (222, -792), (858, -232), (700, 250), (-706, -62), (-540, 420), (560, 600), (430, -190), (60, 640)]
LOCATIONS = [  # id, name, x, z, radius, region
    ('estate', 'Starlight Estate', 0, 160, 110, 'Starlight Valley'), ('village', 'Larkmere', 350, -50, 75, 'Starlight Valley'), ('windmill', 'Gustcap Windmill', -170, -120, 40, 'Starlight Valley'), ('watermill', 'Old Tansy Mill', 205, -128, 35, 'Starlight Valley'),
    ('meadow', 'Skylark Meadow', 40, 400, 120, 'Starlight Valley'), ('orchard', 'Blossom Orchard', 410, -165, 45, 'Starlight Valley'), ('lavender', 'Lavender Rise', 520, 560, 75, 'Starlight Valley'),
    ('glade', 'Emberglade Camp', -620, 78, 45, 'Whisperwood'), ('pool', 'Mirror Pool', -690, -80, 40, 'Whisperwood'), ('southwood', 'Fernway Hollow', -540, 370, 60, 'Whisperwood'),
    ('ruin', 'Hawkwatch Ruin', -330, -752, 45, 'Greyfell Highlands'), ('stones', 'The Singing Stones', 200, -768, 45, 'Greyfell Highlands'), ('falls', 'Greyfell Crossing', 150, -420, 45, 'Greyfell Highlands'),
    ('pier', 'Saltwhistle Pier', 755, 20, 45, 'Pearlwind Coast'), ('lighthouse', 'Dawnkeeper Light', 846, -252, 50, 'Pearlwind Coast'), ('beach', 'Pearlwind Sands', 715, 200, 90, 'Pearlwind Coast'),
]
