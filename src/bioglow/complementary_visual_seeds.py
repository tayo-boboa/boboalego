"""Curated visual descriptions and page regions for the complementary snapshots.

Each seed is a visible-fact description. It does not infer curriculum meaning,
BIOGLOW alignment, or child-facing release. Regions point at the page rectangle
where the described object sits; the box is taken from the extracted image
asset unless an explicit page-level bbox is given.
"""

from __future__ import annotations

from typing import Any

DESCRIPTION_SEEDS: dict[str, dict[str, Any]] = {
    # Rainforest Alliance Environmental Curriculum
    "XLR-001-S001#p001": {
        "short": (
            "Three lesson-card photographs in a row: a red-eyed tree frog, a "
            "bunch of green bananas, and a person paddling a boat on a river."
        ),
        "elements": (
            "red-eyed tree frog",
            "green bananas",
            "person in a boat",
            "river",
        ),
        "regions": (
            {
                "image_sha256": "29b1ff81b257922eed2ab4c79dadafd71038dac0c4005402c9dabe072403810e",
                "label": "red-eyed tree frog",
            },
            {
                "image_sha256": "8d4764b12b04b35a8ba72a5eda7c0e479d836fd93c38580b085ac3e2d15c5635",
                "label": "green bananas",
            },
            {
                "image_sha256": "aeca0e349c4ccba0b4b9c259f5ec98fc56502f1a5fb887a111a948884d3fbfbe",
                "label": "person in a boat",
            },
        ),
    },
    "XLR-001-S001#p002": {
        "short": (
            "Three lesson-card photographs: sunlit rainforest foliage, a person "
            "holding yellow cacao pods, and a cleared agricultural landscape."
        ),
        "elements": (
            "sunlit rainforest foliage",
            "person holding cacao pods",
            "cleared agricultural land",
        ),
        "regions": (
            {
                "image_sha256": "3994fc410e9a7debf2a6083cb5207d79a4a176b10e1a06229fe4cc2d91ed0293",
                "label": "rainforest foliage",
            },
            {
                "image_sha256": "008200f82f5bcfcc28ed776129d28e6494a9c98ac027af290ffb3da8320a2bf1",
                "label": "person with cacao pods",
            },
            {
                "image_sha256": "c0fdcebb70b975ea3d955a3b0a2bca0bf7564a59757c8bdfae93c479a70e638c",
                "label": "cleared agricultural land",
            },
        ),
    },
    "XLR-001-S001#p003": {
        "short": (
            "Three lesson-card photographs: an okapi, two people working a farm "
            "plot, and misty forested hills."
        ),
        "elements": ("okapi", "two people farming", "misty forested hills"),
        "regions": (
            {
                "image_sha256": "551d2e4246088f7f2f0169628d4a6605f38a0a597ab422d04e344c145ec76472",
                "label": "okapi",
            },
            {
                "image_sha256": "76e2ec75657cec37a6824ce9208b2e97069cb085ee9f3b751a359e144ac26d3c",
                "label": "two people farming",
            },
            {
                "image_sha256": "cb60f629534b00c643ab85c6b922396c00a90274dd91cd9959e63d2503f2c12b",
                "label": "misty forested hills",
            },
        ),
    },
    "XLR-001-S001#p004": {
        "short": (
            "Six lesson-card photographs in two rows: a sloth, dense forest "
            "canopy, a community group, terraced hillsides, a person examining a "
            "cacao branch, and hands planting a seedling."
        ),
        "elements": (
            "sloth",
            "forest canopy",
            "community group",
            "terraced hillsides",
            "person with cacao branch",
            "hands planting a seedling",
        ),
        "regions": (
            {
                "image_sha256": "0dac412af32827168bf3f1c5a1271300fb5e53bb59bad2bf6549a57cdcf995c1",
                "label": "sloth",
            },
            {
                "image_sha256": "f56264e8c510a8fca35b57694cc5e1b7dff72e54726e50e5ca354c7247fcd86b",
                "label": "forest canopy",
            },
            {
                "image_sha256": "8acceb73341c8823346fc9ba82bb29e523018bda922d50708158846a7c7b40ff",
                "label": "community group",
            },
            {
                "image_sha256": "5068da50018af837cc73433a572d304fbca17314767582a071ab8290ad772bf2",
                "label": "terraced hillsides",
            },
            {
                "image_sha256": "6506246e335fe1586af09c0c1a3251569520c63f03ae9d09c836e62890dde04d",
                "label": "person with cacao branch",
            },
            {
                "image_sha256": "a304249bfaf6e0aabdc103aaf037cce4d0ec9dae3badb839aa3645576f14269d",
                "label": "hands planting a seedling",
            },
        ),
    },
    "XLR-001-S001#p005": {
        "short": (
            "Large close-up photograph of a spectacled owl with bright yellow "
            "eyes and mottled brown feathers."
        ),
        "elements": ("spectacled owl", "yellow eyes", "brown feathers"),
        "regions": (
            {
                "image_sha256": "cfe968441d196e44372178f7bf9cda8630eaa19ad8007b4041edc692caa320d4",
                "label": "spectacled owl",
            },
        ),
    },
    "XLR-001-S001#p006": {
        "short": (
            "Two small photographs at the foot of a standards-alignment page: a "
            "person shopping in a store and a person hugging a tree."
        ),
        "elements": ("person shopping", "person hugging a tree"),
        "regions": (
            {
                "image_sha256": "eb2fde5bd850a844adcfa8bfe39a487fb17ab98090f1f92f61bfd7df38fc368e",
                "label": "person shopping",
            },
            {
                "image_sha256": "4eee61419a34118b92da7c9d899a26d8872e4eac4540d4b1573decb2f35789c5",
                "label": "person hugging a tree",
            },
        ),
    },
    # WWF Wild Classroom Biodiversity Toolkit
    "XLR-002-S001#p001": {
        "short": (
            "Educator guide cover: the word BIODIVERSITY built from nature "
            "photographs over a full-page forest image, with the WWF Wild "
            "Classroom logo below."
        ),
        "elements": ("BIODIVERSITY cover", "forest photographs", "WWF Wild Classroom logo"),
        "regions": (
            {
                "image_sha256": "5a9b6e523878fc2e860a138bc551a0348f3258bf5f842f19628a7b6a4a567265",
                "label": "BIODIVERSITY cover",
            },
            {
                "image_sha256": "b8cd1f76c60b3369338a605dfdc2e8d9c2edb7c65e32b97cdb357094fd90ae3b",
                "label": "WWF Wild Classroom logo",
            },
        ),
    },
    "XLR-002-S001#p003": {
        "short": (
            "Page about biodiversity with a wide photograph of mangrove roots along a shoreline."
        ),
        "elements": ("mangrove roots", "shoreline", "water"),
        "regions": (
            {
                "image_sha256": "aa780161c7288dd1171cf2cb05a17fa0738394754b5f14295a13e00d81ee5c14",
                "label": "mangrove roots",
            },
        ),
    },
    "XLR-002-S001#p007": {
        "short": (
            "Page about threats to biodiversity with a wide photograph of polar bears on sea ice."
        ),
        "elements": ("polar bears", "sea ice"),
        "regions": (
            {
                "image_sha256": "ac30acbe5f11f008db1bcdfa06eda8bbc2d27ef47a9372fe1024703ab80f5a48",
                "label": "polar bears on sea ice",
            },
        ),
    },
    "XLR-002-S001#p011": {
        "short": ("Activity opener with a photograph of an adult and child hugging a tree trunk."),
        "elements": ("adult", "child", "tree trunk"),
        "regions": (
            {
                "image_sha256": "62e65ac69f277053deb2551da4f471f94ce171ec6b6ab0c5b2bce0f7e5d43bcc",
                "label": "adult and child hugging a tree",
            },
        ),
    },
    "XLR-002-S001#p015": {
        "short": (
            "Page of extended-learning options with a photograph of a lizard on a white background."
        ),
        "elements": ("lizard",),
        "regions": (
            {
                "image_sha256": "9d7a3fb241fd6043492413f854a9e8af1b415d04bba2f0ee51db51d5022c9424",
                "label": "lizard",
            },
        ),
    },
    "XLR-002-S001#p017": {
        "short": (
            "Activity opener with a wide photograph of an elephant walking across a savanna."
        ),
        "elements": ("elephant", "savanna", "grass"),
        "regions": (
            {
                "image_sha256": "04a46e2aacc7309154035b8795b5f314fbef4e76ba9dfc37b543041113079db6",
                "label": "elephant in savanna",
            },
        ),
    },
    "XLR-002-S001#p021": {
        "short": (
            "Species-selection page with a line chart titled Population of "
            "Tigers, showing a declining trend from 1990 to 2018."
        ),
        "elements": ("Population of Tigers chart", "line graph", "declining trend"),
        "regions": (
            {
                "image_sha256": "cd2e1d8ac1c0f28c42bab446f48a324fc6e2bc17376ec485b586698a5398ddfa",
                "label": "Population of Tigers chart",
            },
        ),
    },
    "XLR-002-S001#p022": {
        "short": (
            "Page with an aerial photograph of a bright green and orange algae bloom in water."
        ),
        "elements": ("algae bloom", "water", "aerial view"),
        "regions": (
            {
                "image_sha256": "c5a9196447e4b1c202b0d4749df5775caefbc0a95a1e98550b3ceff76ebaed74",
                "label": "algae bloom",
            },
        ),
    },
    "XLR-002-S001#p023": {
        "short": ("Page with a photograph of a polar bear walking across snow."),
        "elements": ("polar bear", "snow"),
        "regions": (
            {
                "image_sha256": "565a962920a3f6200b5ab828b1a183a7b46bb028c6b458248e5185470d0fb776",
                "label": "polar bear walking",
            },
        ),
    },
    "XLR-002-S001#p024": {
        "short": ("Page with a close-up photograph of carnivorous pitcher plants."),
        "elements": ("pitcher plants", "leaves"),
        "regions": (
            {
                "image_sha256": "70ecde2ccd3d933750e3423ba34b6db644d096ec223c3498b6d96913f31f3d6a",
                "label": "pitcher plants",
            },
        ),
    },
    "XLR-002-S001#p026": {
        "short": ("Page with a photograph of mangrove roots standing in shallow water."),
        "elements": ("mangrove roots", "shallow water"),
        "regions": (
            {
                "image_sha256": "60f8c97d46f48aaa3b50424044d32908a98423053a82925d1e82a0260f95c32c",
                "label": "mangrove roots",
            },
        ),
    },
    "XLR-002-S001#p028": {
        "short": ("Activity page with a photograph of a tiger walking through mossy forest."),
        "elements": ("tiger", "moss", "forest"),
        "regions": (
            {
                "image_sha256": "f5c8310895a56f3bcad140b583c10eb77a6170f03ceb48426a69c3b99d334f84",
                "label": "tiger in forest",
            },
        ),
    },
    "XLR-002-S001#p029": {
        "short": ("Page with a photograph of a glacier and icebergs in a calm blue bay."),
        "elements": ("glacier", "icebergs", "blue bay"),
        "regions": (
            {
                "image_sha256": "3216bb98907eabb8eb8f51c7d7990f1e0e9e9d3e3a915b075e19ae79fb472040",
                "label": "glacier and icebergs",
            },
        ),
    },
    "XLR-002-S001#p031": {
        "short": ("Materials page with a close-up photograph of a tiger's face."),
        "elements": ("tiger face",),
        "regions": (
            {
                "image_sha256": "9a5df887bc43994a6b6e5ac25493c111c3de0c979a70a2805b03a52a1347745c",
                "label": "tiger face",
            },
        ),
    },
    "XLR-002-S001#p035": {
        "short": ("Activity opener with a photograph of two rhinos standing in tall grass."),
        "elements": ("two rhinos", "tall grass"),
        "regions": (
            {
                "image_sha256": "66218b349fc0639cef57e221b9beaac8e3950edf33ecaed502e12a79129ff95c",
                "label": "two rhinos",
            },
        ),
    },
    "XLR-002-S001#p040": {
        "short": ("Activity page with a photograph of deforested land and tree stumps."),
        "elements": ("deforested land", "tree stumps"),
        "regions": (
            {
                "image_sha256": "fbf2eace092643497319285b6764aff701ea85d753f2bb93ba1ece4f710397c5",
                "label": "deforested land",
            },
        ),
    },
    "XLR-002-S001#p045": {
        "short": ("Activity page with a photograph of an African wild dog standing in dry grass."),
        "elements": ("African wild dog", "dry grass"),
        "regions": (
            {
                "image_sha256": "520138122d3f07933859df0093081528ecf05a42e32fab52619a995ab273468d",
                "label": "African wild dog",
            },
        ),
    },
    "XLR-002-S001#p047": {
        "short": ("Biomimicry opener with a photograph of a textured leaf or fossil surface."),
        "elements": ("leaf texture", "fossil-like surface"),
        "regions": (
            {
                "image_sha256": "c34304889fb27a9afe1e91ab605556a6edc83be4293904c1b3967fce209b3d2d",
                "label": "leaf or fossil texture",
            },
        ),
    },
    "XLR-002-S001#p049": {
        "short": ("Vocabulary page with a close-up photograph of a frog on wood."),
        "elements": ("frog", "wood"),
        "regions": (
            {
                "image_sha256": "feeed072f49068207cfb5fa8085dc0cfacb7fcfd1830769a36f00ad24c1c4601",
                "label": "frog on wood",
            },
        ),
    },
    # PBS Kids Design Squad
    "XLR-003-S001#p001": {
        "short": (
            "Design Squad page with a wide banner and four square tiles: "
            "Episodes, How Does It Work?, Real Engineers, and What Is...?."
        ),
        "elements": (
            "Design Squad banner",
            "Episodes tile",
            "How Does It Work? tile",
            "Real Engineers tile",
            "What Is...? tile",
        ),
        "regions": (
            {
                "image_sha256": "d1e11961f94704daf14840cbdbbe8115b95e4bc1e26ac4ba63fd62976cfa0492",
                "label": "Design Squad banner",
            },
            {
                "image_sha256": "e7d17cd712890c4e023d0a031fc192687ac719b048e3c67a061a256df1c0b599",
                "label": "Episodes tile",
            },
            {
                "image_sha256": "7236d1db64527499f089c2576bc69c90d96a3fc4bb89ba488c0194e50a327103",
                "label": "How Does It Work? tile",
            },
            {
                "image_sha256": "a8c9b19962ff3118fd7bfaa6cd38d9a2baf060f2deca8c97a9c7443e4b77b4f4",
                "label": "Real Engineers tile",
            },
            {
                "image_sha256": "9946018b3fcaabf738a5ed73273db92090745de4819267c3407d29ebf5dd17e1",
                "label": "What Is...? tile",
            },
        ),
    },
    # Exploratorium Tinkering Studio
    "XLR-004-S001#p001": {
        "short": (
            "Tinkering Projects landing page with a full-width hero photograph "
            "of a bicycle wheel, a red-dotted motor, a battery, and wired "
            "components, above the title and open-source description."
        ),
        "elements": ("bicycle wheel", "red-dotted motor", "battery", "wires"),
        "regions": (
            {
                "bbox": (0.0, 170.0, 595.0, 394.0),
                "label": "Tinkering Projects hero photograph",
            },
        ),
    },
    "XLR-004-S001#p002": {
        "short": (
            "Project index page with six project thumbnails: a wooden automata "
            "mechanism, a colorful kinetic sculpture, a tinkering table, a child "
            "with butterfly cutouts, pinned light experiments, and a balancing "
            "sculpture."
        ),
        "elements": (
            "wooden automata",
            "kinetic sculpture",
            "tinkering table",
            "child with butterfly cutouts",
            "pinned light experiments",
            "balancing sculpture",
        ),
        "regions": (
            {
                "image_sha256": "e6e4578f34f91bf3d2abbbe186750019e838e28a212bdf5040f7aca14a1dde2c",
                "label": "wooden automata",
            },
            {
                "image_sha256": "1c0fdc4ee395063a95b2ec60aad49a9a4e8c8c7605bbb111bc8417421af57e58",
                "label": "kinetic sculpture",
            },
            {
                "image_sha256": "6317df37b47368bb0abc196f7413e4040b94ed9f32c7dbd89a5bdf0ef4885004",
                "label": "tinkering table",
            },
            {
                "image_sha256": "cedc1941c9b25b121ddca45b0ab090e5005d7e4559d65e484297e76a95fe09bc",
                "label": "child with butterfly cutouts",
            },
            {
                "image_sha256": "5fa41063f074380daa334dc2334d1c49c1342bae019db61950b64a88bb1761d4",
                "label": "pinned light experiments",
            },
            {
                "image_sha256": "a54cf4d7fed7e590d31c61e8fed89a5c76b676a72ff27cef23145c8569ec1966",
                "label": "balancing sculpture",
            },
        ),
    },
    "XLR-004-S001#p003": {
        "short": (
            "Project index page with six project thumbnails: children at a craft "
            "table, a person holding a blue tube, a cardboard automata flower, "
            "hands working with paper and tape, pinned photos, and hands with a "
            "circuit board."
        ),
        "elements": (
            "children at a craft table",
            "person with blue tube",
            "cardboard automata flower",
            "hands with paper and tape",
            "pinned photos",
            "circuit board",
        ),
        "regions": (
            {
                "image_sha256": "64b8661937dd619017549e89fc137a82f2fca7669c25ed16a0a954f35d9915c6",
                "label": "children at a craft table",
            },
            {
                "image_sha256": "23b37d701a62c55797539630124ac3bb2b059366ddb77682bc6b39a29847d229",
                "label": "person with blue tube",
            },
            {
                "image_sha256": "c5fb6e2e2e8f9e1e6e9f5298ae476ea02f4649e9a6c3bfe963afb2bec286d885",
                "label": "cardboard automata flower",
            },
            {
                "image_sha256": "a8d7a23292292f3787f726c1b3c05573a626e5cefaf66442b732a66df2a5dd6c",
                "label": "hands with paper and tape",
            },
            {
                "image_sha256": "f82bf02e470749078ce23eec7574e5c928c94f508fd4c2fd6a08164b629f2e09",
                "label": "pinned photos",
            },
            {
                "image_sha256": "a5bb837c182dad42f9036d93cc7c0c3eb062460c6034ea0da300bf9f5f233d5c",
                "label": "circuit board",
            },
        ),
    },
    # Exploratorium Science Snacks
    "XLR-004-S002#p001": {
        "short": (
            "Science Snacks index page with three tile images: a row of colorful "
            "science books, a 'Special' sign, and a plate of scientific snacks."
        ),
        "elements": ("colorful science books", "Special sign", "scientific snacks plate"),
        "regions": (
            {
                "image_sha256": "f62d7606b9f1906c05144259e5aa272e7e70672369c7576107aa7c20c68a075a",
                "label": "colorful science books",
            },
            {
                "image_sha256": "f43e131b2e9c7aac60a7ff15e5dbb046553f8cc6e582748b9d27c923197f0ea2",
                "label": "Special sign",
            },
            {
                "image_sha256": "58457cd1f52c2889ebcc2b0c1377dae9383553d3e461cffb6b17bdafb2002db6",
                "label": "scientific snacks plate",
            },
        ),
    },
    "XLR-004-S002#p002": {
        "short": (
            "Science Snacks index page with a grid of nine activity thumbnails, "
            "including shells, a shadow, refraction, an oyster, paper tubes, "
            "headphones, a balloon, and moss."
        ),
        "elements": (
            "shadow",
            "shells",
            "headphones",
            "refraction",
            "paper tube",
            "oyster",
            "moss",
            "two people with paper tubes",
            "yellow balloon",
        ),
        "regions": (
            {
                "image_sha256": "1fb13c3594790eb2fad72eb56a32b8314cab4958ba5150e398ac46c188c33380",
                "label": "shadow of legs",
            },
            {
                "image_sha256": "1f9938ded5d0297fb30452c3bf5ec747548d7c246ed4ad01f4cc227aaf782ad3",
                "label": "shells",
            },
            {
                "image_sha256": "efe0d7d8246f1152da4922e64e1f53871edd11b6c4392f7df0e857c124f3c532",
                "label": "person with headphones",
            },
            {
                "image_sha256": "3ccf100ddcf596033af29ae5a3ef397e4a928095f324f5dc58652998813bc209",
                "label": "colorful refraction",
            },
            {
                "image_sha256": "59a461594f4672608c870f2e2af5cefdb0acaf981478fe0297027fb0bfc1f7ac",
                "label": "person with paper tube",
            },
            {
                "image_sha256": "4adf9344d10ff203a368c337aa649333066e9132148688c039ecd11b1ca743e2",
                "label": "oyster in water",
            },
            {
                "image_sha256": "509aa1c9226cae1568321d6f0de29c5502130e762d7663d3907ff7c50bfdc719",
                "label": "moss in hand",
            },
            {
                "image_sha256": "b964abb089abc11d6223b53d800cab58c0ffe722d25d0daa2ea83f86a44bacec",
                "label": "two people with paper tubes",
            },
            {
                "image_sha256": "19ad61b2fc8d1a8c4cbd8c84083b0cd87ac3863123dbfb2a339adff7cb218aed",
                "label": "person with yellow balloon",
            },
        ),
    },
    "XLR-004-S002#p003": {
        "short": (
            "Science Snacks activity page with a hand holding a water bottle and "
            "three smaller activity images: a person with a blue tube, a person "
            "tasting something, and a blue water pattern."
        ),
        "elements": (
            "hand holding water bottle",
            "person with blue tube",
            "person tasting",
            "blue water pattern",
        ),
        "regions": (
            {
                "image_sha256": "3e1d284f40b02c13a77704334230c80737197d2d5eeabe5914fd706031fc2eab",
                "label": "person with blue tube",
            },
            {
                "image_sha256": "2bf8f960dc33f4f0f5eb98d7c36cc3a45684d35aebc169687d40e4da59aafd09",
                "label": "person tasting",
            },
            {
                "image_sha256": "6a92dfb1ce5585cdfba2c53f962bc1afddedd61494f7a5fa6f9db199ca1603fd",
                "label": "blue water pattern",
            },
            {
                "image_sha256": "e3004099efe95a5345bb8db885c74f403e1605acd7cc4c12f676dea0c9c86943",
                "label": "hand holding water bottle",
            },
        ),
    },
    # LEGO Build the Change
    "XLR-005-S001#p001": {
        "short": (
            "Build the Change landing page with a full-width hero image of "
            "children building with LEGO bricks, above a blue 'What is Build "
            "the Change?' panel."
        ),
        "elements": ("children building with LEGO bricks", "blue information panel"),
        "regions": (
            {
                "bbox": (7.0, 96.0, 588.0, 490.0),
                "label": "Build the Change hero image",
            },
        ),
    },
    "XLR-005-S002#p001": {
        "short": (
            "Free Build the Change Materials index page with a Playful Cities "
            "Challenge description and a small thumbnail of a children's city "
            "model."
        ),
        "elements": ("Playful Cities Challenge description", "city-model thumbnail"),
        "regions": (
            {
                "bbox": (34.0, 585.0, 126.0, 653.0),
                "label": "Playful Cities Challenge thumbnail",
            },
        ),
    },
    "XLR-005-S002#p002": {
        "short": (
            "Course index page describing Designing Places for People and "
            "Playful Schools Challenge, each with a small circular thumbnail."
        ),
        "elements": (
            "Designing Places for People thumbnail",
            "Playful Schools Challenge thumbnail",
        ),
        "regions": (
            {
                "bbox": (35.0, 158.0, 145.0, 268.0),
                "label": "Designing Places for People thumbnail",
            },
            {
                "bbox": (35.0, 557.0, 145.0, 667.0),
                "label": "Playful Schools Challenge thumbnail",
            },
        ),
    },
    # Institute of Play — HTML page
    "XLR-006-S001#p001": {
        "short": (
            "Institute of Play landing page with the Connected Learning "
            "Alliance logo and introductory text about transforming education "
            "through play."
        ),
        "elements": ("Connected Learning Alliance logo", "introductory text"),
        "regions": (
            {
                "image_sha256": "9d19f1c80c96434a0bb64d2186931d6d83c691a69467dafb957177385380c654",
                "label": "Connected Learning Alliance logo",
            },
        ),
    },
    "XLR-006-S001#p002": {
        "short": (
            "Quest to Learn page with a book cover for 'Quest to Learn: "
            "Developing the School for Digital Kids' and three small "
            "mission-pack thumbnails."
        ),
        "elements": (
            "Quest to Learn book cover",
            "Dr. Smaltz mission pack",
            "Self on the Stand mission pack",
            "Shark Tank mission pack",
        ),
        "regions": (
            {
                "image_sha256": "f419d238e8a9c4887b0575db292f8e8409c0e9411abe43d67a340adf34441665",
                "label": "Quest to Learn book cover",
            },
            {
                "image_sha256": "b721e1205a2712d463b2efddb70d747ea0d14c38cd4d9788f5975649d6b8282e",
                "label": "Dr. Smaltz mission pack",
            },
            {
                "image_sha256": "03a9eb631e8dc473c0a31d6f870a064cdbd282a1627990742992a714ff8d20ec",
                "label": "Self on the Stand mission pack",
            },
            {
                "image_sha256": "d88cdc47c8ee2cc893c3e465d7e31472f7e13d7a3db432750e5794bcea744f5a",
                "label": "Shark Tank mission pack",
            },
        ),
    },
    "XLR-006-S001#p005": {
        "short": (
            "Resources page with two game-pack covers: Assessing Quest to Learn "
            "and Connecting Youth: Digital Learning Research Project."
        ),
        "elements": ("Assessing Quest to Learn cover", "Connecting Youth cover"),
        "regions": (
            {
                "image_sha256": "1cabee1122977dbee9bcf591c21ad8aaf7a4042d739971db5a18da1aea69817c",
                "label": "Assessing Quest to Learn cover",
            },
            {
                "image_sha256": "f5f58ba78c8acfa82c5fd3e7c786fd767629bbca7144d0d200747156480bed54",
                "label": "Connecting Youth cover",
            },
        ),
    },
    "XLR-006-S001#p006": {
        "short": ("Games page with two game-pack covers: Absolute Blast! and Socratic Smackdown."),
        "elements": ("Absolute Blast! cover", "Socratic Smackdown cover"),
        "regions": (
            {
                "image_sha256": "499903c337ed094f2816c7ec32b59f4842c2cba2cb097064ea82703f6e65c7dd",
                "label": "Absolute Blast! cover",
            },
            {
                "image_sha256": "13328d020111d01bc08d624b3566823b42a92f43f38bf79442fde3ada0466dc0",
                "label": "Socratic Smackdown cover",
            },
        ),
    },
    "XLR-006-S001#p007": {
        "short": (
            "Download page with the Q Design Pack: Games and Learning cover and "
            "the Nintendo Labo Teacher Guide."
        ),
        "elements": ("Q Design Pack cover", "Nintendo Labo Teacher Guide"),
        "regions": (
            {
                "image_sha256": "553f67e850e2904dda25cbfe177b709075f7c646bd1f6a23c8c42c639c432b0c",
                "label": "Q Design Pack cover",
            },
            {
                "image_sha256": "f5f9e31afffc2071c177646209e6682adcdcb23c394d1e135f1b147b2572e941",
                "label": "Nintendo Labo Teacher Guide",
            },
        ),
    },
    # Institute of Play — Games and Learning PDF
    "XLR-006-S002#p003": {
        "short": (
            "Three small photographs of students working at tables with laptops "
            "and hands-on materials."
        ),
        "elements": ("students at a table", "laptop", "hands-on materials"),
        "regions": (
            {
                "image_sha256": "ca751cd42eca4c6b417afc50e4f04fb90f3855059fde2d8fdcc58c751559c03b",
                "label": "students at a table",
            },
            {
                "image_sha256": "da4985eb08e595e94bc1434701036d2a1b5cfb79811a8f9b2c6a331722727608",
                "label": "students with a laptop",
            },
            {
                "image_sha256": "c0ef839506ee159efd8210e3ce9e7bec86dd6c7d4ef43311b8f96a702b6135fe",
                "label": "students with materials",
            },
        ),
    },
    "XLR-006-S002#p005": {
        "short": (
            "Page with a large photograph of students playing a board game, a "
            "laptop screen, and a small photo of students handling a green "
            "object."
        ),
        "elements": (
            "students playing a board game",
            "laptop screen",
            "students with green object",
        ),
        "regions": (
            {
                "image_sha256": "0fe608dfc30db2d48a60d31fab7ccf8857d107591476c060dbfcbab2b87975d6",
                "label": "students playing a board game",
            },
            {
                "image_sha256": "105ff1f6798fe834cbddd058b6abef7cc4b26d82d44e86179b2edbc075ac1991",
                "label": "laptop screen",
            },
            {
                "image_sha256": "ed8d6902448dfe72b1cafbcc996ff072534750084a67c7a62e9b04074d87c138",
                "label": "students with green object",
            },
        ),
    },
    "XLR-006-S002#p006": {
        "short": (
            "Page with a large photograph of students playing a board game and "
            "two smaller photos of students working at tables."
        ),
        "elements": ("students playing a board game", "students at a table"),
        "regions": (
            {
                "image_sha256": "a1f2fab5e389399d60c1c6eafbafc1f136679bca5b02a898d30664956528d676",
                "label": "students at a table",
            },
            {
                "image_sha256": "e9495d9f6257068e66b012a11a34c21c70003be7f8b3abbc95ac66467ecb4869",
                "label": "students playing a board game",
            },
            {
                "image_sha256": "67d0d9b263f16024aaed40795823f4f46e42fb921a8cb781dfae7301cd86a585",
                "label": "students working at a table",
            },
        ),
    },
    "XLR-006-S002#p017": {
        "short": (
            "Two photographs of students playing a board game and a student writing in a red shirt."
        ),
        "elements": ("students with a board game", "student writing"),
        "regions": (
            {
                "image_sha256": "dd2fb4189639ebe39ea2f76934c23055c19f9359a8c5d2526a8630fa3645f139",
                "label": "students with a board game",
            },
            {
                "image_sha256": "ac13eb6deb516eda42fe4005e3725d29d562b6786dd538fe48363c4727d0b8f3",
                "label": "student writing",
            },
        ),
    },
    "XLR-006-S002#p018": {
        "short": ("Photograph of a student writing or drawing at a desk."),
        "elements": ("student writing", "desk"),
        "regions": (
            {
                "image_sha256": "5442869da9028f7e989e2099cb2868a67afe6e566e6a843ead7ca3e931bd7079",
                "label": "student writing at a desk",
            },
        ),
    },
    "XLR-006-S002#p044": {
        "short": ("Photograph of students working together at a table with papers."),
        "elements": ("students at a table", "papers"),
        "regions": (
            {
                "image_sha256": "64b8fc6a86befdd14c9087614a7396eb22043f851c728eabf9c06dbc4d28a084",
                "label": "students working at a table",
            },
        ),
    },
    "XLR-006-S002#p045": {
        "short": (
            "Two photographs of a classroom discussion and students working at "
            "a table with materials."
        ),
        "elements": ("classroom discussion", "students at a table with materials"),
        "regions": (
            {
                "image_sha256": "5344a13c7a3ab91ea4d639ff07d9998ae401d5e140d35fee702081e7d32ddb4e",
                "label": "classroom discussion",
            },
            {
                "image_sha256": "e5d14f94fb84d515291c6247ee24f2e04bad44b1e8756984b6415c4324009c3e",
                "label": "students at a table with materials",
            },
        ),
    },
    "XLR-006-S002#p048": {
        "short": (
            "Wide photograph of a classroom of students working together on a design activity."
        ),
        "elements": ("classroom", "students working together"),
        "regions": (
            {
                "image_sha256": "7feff71b6075c64fa8748e43fde37ae4711a035a68810a1b2e0e27036abcf64f",
                "label": "classroom design activity",
            },
        ),
    },
}

# A blank end page produced by the HTML print. It is omitted rather than
# described, and the omission is recorded in the summary.
OMITTED_LAYER_IDS: tuple[str, ...] = ("XLR-004-S002#p006",)
OMITTED_LAYER_REASONS: dict[str, str] = {
    "XLR-004-S002#p006": "blank print page with no visible content",
}
