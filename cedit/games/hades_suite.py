"""The Hades / Hades II Editor Suite's fields and rules, without any UI.

cedit's own suite window (games/hades_window.py) and hub's cedit plugin both use this, so the two can't drift
apart: SECTIONS lays out every field (tab -> group -> (key, label, kind, min, max)), read_fields() reads them
all out of a parsed save, write_fields() writes them back with the suite's bookkeeping, and PRESETS are the
"Tester Quick Presets" buttons, applied to a {key: value} dict of the suite's values.

Field kinds and where they live in the save (GameState is _luabin[0]["GameState"], CurrentRun its sibling):
    res            GameState.Resources[key]           (also LifetimeResourcesGained and ResourcesViewed on write)
    arcana_card    GameState.MetaUpgradeState[key]    {"Level": 1-3, "Unlocked": bool} -> {"level", "unlocked"}
    aspect_rank    WeaponsUnlocked / WorldUpgradesAdded flags key2..key5, and WeaponAspectRanks[key] on write
    familiar_rank  GameState.FamiliarLevels[key] (or FamiliarStatus[key].Level)
    familiar_bool  GameState.FamiliarStatus[key].Unlocked
    gift_tier      GameState.GiftData[key].Value (or NPCData[key].Value)
    shrine_vow     GameState.ShrinePointData[key] (or ActivePacts[key])
    keepsake       GameState.KeepsakeChambers[key]
    weapon_unlock  GameState.WeaponsUnlocked[key]
    world_upgrade  GameState.WorldUpgradesAdded[key]
    state_num      GameState[key]
    run_hero       CurrentRun.Hero[key]
    run_meta       CurrentRun[key]
    header_int / header_bool / header_str   Header[key]
"""
from __future__ import annotations

from typing import Any

NUMBER_KINDS = ("res", "keepsake", "state_num", "header_int", "run_hero", "run_meta", "aspect_rank",
                "familiar_rank", "gift_tier", "shrine_vow")
BOOL_KINDS = ("header_bool", "weapon_unlock", "world_upgrade", "familiar_bool")

SECTIONS = [
    {
        "title": "General",
        "groups": [
            ("Settings & Progress", [
                ("EasyModeLevel", "God Mode Level (0-30)", "state_num", 0, 30),
                ("EasyMode", "God Mode Active", "header_bool", 0, 1),
                ("HardMode", "Hell Mode Active", "header_bool", 0, 1),
                ("Runs", "Total Runs Count", "header_int", 0, 99999),
                ("Grasp", "Grasp Capacity (Altar Points)", "header_int", 0, 100),
                ("Location", "Active Room / Location", "header_str", 0, 0),
            ])
        ]
    },
    {
        "title": "Resources",
        "groups": [
            ("Major Currencies & Points", [
                ("MetaCurrency", "Bones", "res", 0, 99999),
                ("MemPointsCommon", "Psyche", "res", 0, 99999),
                ("MetaCardPointsCommon", "Ash", "res", 0, 99999),
                ("MetaFabric", "Fate Fabric", "res", 0, 9999),
                ("CardUpgradePoints", "Moon Dust", "res", 0, 9999),
                ("WeaponPointsRare", "Nightmare / Star Dust", "res", 0, 9999),
                ("MixerShadow", "Shadow (Alchemy)", "res", 0, 9999),
                ("MajorTalentPoints", "Zodiac Sand", "res", 0, 9999),
                ("CharonPoints", "Obol Points (Charon Gold Credit)", "res", 0, 999),
                ("TrashPoints", "Garbage", "res", 0, 999),
            ]),
            ("Mining Ores & Minerals", [
                ("OreFSilver", "Silver (Erebus)", "res", 0, 999),
                ("OreGLime", "Limestone (Oceanus)", "res", 0, 999),
                ("OreHGlassrock", "Glassrock (Fields)", "res", 0, 999),
                ("OreIMarble", "Marble (Tartarus)", "res", 0, 999),
                ("OreNBronze", "Bronze (City of Ephyra)", "res", 0, 999),
                ("OreOIron", "Iron (Rift of Thessaly)", "res", 0, 999),
                ("OrePAdamant", "Adamant (Mount Olympus)", "res", 0, 999),
                ("OreQScales", "Plasma / Dragon Scales (Summit)", "res", 0, 999),
                ("OreChaosProtoplasm", "Protoplasm (Primordial Chaos)", "res", 0, 999),
            ]),
            ("Boss Reagents & God Materials", [
                ("MixerFBoss", "Cinder (Hecate)", "res", 0, 999),
                ("MixerGBoss", "Pearl (Scylla & the Sirens)", "res", 0, 999),
                ("MixerHBoss", "Wool (Polyphemus)", "res", 0, 999),
                ("MixerIBoss", "Golden Apple (Eris)", "res", 0, 999),
                ("MixerJBoss", "Entropy / Zodiac Sand (Chronos)", "res", 0, 999),
                ("MixerNBoss", "Tears (Charybdis / Ephyra Boss)", "res", 0, 999),
                ("MixerOBoss", "Gale Iron (Thessaly Boss)", "res", 0, 999),
                ("MixerPBoss", "Fire Feather (Prometheus / Olympus)", "res", 0, 999),
                ("MixerQBoss", "Cosmic Entropy (Typhon / Summit)", "res", 0, 999),
                ("Mixer6Common", "Darkness (Primordial Chaos Realm)", "res", 0, 999),
            ])
        ]
    },
    {
        "title": "Aspects & Weapons",
        "groups": [
            ("Descura - Witch's Staff", [
                ("BaseStaffAspect", "Aspect of Melinoë (Staff)", "aspect_rank", 1, 5),
                ("StaffClearCastAspect", "Aspect of Circe", "aspect_rank", 1, 5),
                ("StaffSelfHitAspect", "Aspect of Momus", "aspect_rank", 1, 5),
                ("StaffRaiseDeadAspect", "Aspect of Anubis (Hidden)", "aspect_rank", 1, 5),
            ]),
            ("Lim and Oros - Sister Blades", [
                ("DaggerBackstabAspect", "Aspect of Melinoë (Daggers)", "aspect_rank", 1, 5),
                ("DaggerBlockAspect", "Aspect of Artemis", "aspect_rank", 1, 5),
                ("DaggerHomingThrowAspect", "Aspect of Pan", "aspect_rank", 1, 5),
                ("DaggerTripleAspect", "Aspect of the Morrigan (Hidden)", "aspect_rank", 1, 5),
            ]),
            ("Ygnium - Umbral Flames", [
                ("TorchSpecialDurationAspect", "Aspect of Melinoë (Torches)", "aspect_rank", 1, 5),
                ("TorchDetonateAspect", "Aspect of Moros", "aspect_rank", 1, 5),
                ("TorchSprintRecallAspect", "Aspect of Eos", "aspect_rank", 1, 5),
                ("TorchAutofireAspect", "Aspect of Supay (Hidden)", "aspect_rank", 1, 5),
            ]),
            ("Zorephet - Moonstone Axe", [
                ("AxeRecoveryAspect", "Aspect of Melinoë (Axe)", "aspect_rank", 1, 5),
                ("AxeArmCastAspect", "Aspect of Charon", "aspect_rank", 1, 5),
                ("AxePerfectCriticalAspect", "Aspect of Thanatos", "aspect_rank", 1, 5),
                ("AxeRallyAspect", "Aspect of Nergal (Hidden)", "aspect_rank", 1, 5),
            ]),
            ("Revaal - Argent Skull", [
                ("LobAmmoBoostAspect", "Aspect of Melinoë (Skull)", "aspect_rank", 1, 5),
                ("LobCloseAttackAspect", "Aspect of Medea", "aspect_rank", 1, 5),
                ("LobImpulseAspect", "Aspect of Persephone", "aspect_rank", 1, 5),
                ("LobGunAspect", "Aspect of Hel (Hidden)", "aspect_rank", 1, 5),
            ]),
            ("Althea - Black Coat", [
                ("BaseSuitAspect", "Aspect of Melinoë (Coat)", "aspect_rank", 1, 5),
                ("SuitHexAspect", "Aspect of Nyx", "aspect_rank", 1, 5),
                ("SuitMarkCritAspect", "Aspect of Selene", "aspect_rank", 1, 5),
                ("SuitComboAspect", "Aspect of Shiva (Hidden)", "aspect_rank", 1, 5),
            ])
        ]
    },
    {
        "title": "Familiars",
        "groups": [
            ("Frinos the Frog", [
                ("FrogBondLevel", "Frinos Bond Level (1-5)", "familiar_rank", 1, 5),
                ("FrogUnlocked", "Recruited / Unlocked", "familiar_bool", 0, 1),
                ("FrogHealthBonus", "Maximum Health Perk Level", "familiar_rank", 1, 5),
                ("FrogBlockMissiles", "Block Projectiles Perk Level", "familiar_rank", 1, 5),
            ]),
            ("Toula the Cat", [
                ("CatBondLevel", "Toula Bond Level (1-5)", "familiar_rank", 1, 5),
                ("CatUnlocked", "Recruited / Unlocked", "familiar_bool", 0, 1),
                ("CatRevive", "Extra Death Defiance Perk Level", "familiar_rank", 1, 5),
                ("CatDamageClaw", "Claw Strike Attack Perk Level", "familiar_rank", 1, 5),
                ("CatFishingFish", "Bonus Fishing Catches Perk Level", "familiar_rank", 1, 5),
            ]),
            ("Raki the Raven", [
                ("RavenBondLevel", "Raki Bond Level (1-5)", "familiar_rank", 1, 5),
                ("RavenUnlocked", "Recruited / Unlocked", "familiar_bool", 0, 1),
                ("RavenPeckCrit", "Critical Chance Perk Level", "familiar_rank", 1, 5),
                ("RavenCollectSeeds", "Auto Forage & Seeds Perk Level", "familiar_rank", 1, 5),
            ]),
            ("Gale the Polecat", [
                ("PolecatBondLevel", "Gale Bond Level (1-5)", "familiar_rank", 1, 5),
                ("PolecatUnlocked", "Recruited / Unlocked", "familiar_bool", 0, 1),
                ("PolecatDodgeSpeed", "Dodge & Sprint Perk Level", "familiar_rank", 1, 5),
                ("PolecatResourceSniff", "Resource Sniffer Perk Level", "familiar_rank", 1, 5),
            ]),
            ("Beast Loyalty & Treats", [
                ("SuperGiftPoints", "Witch's Delight (Beast Treats)", "res", 0, 999),
            ])
        ]
    },
    {
        "title": "Relationships",
        "groups": [
            ("Crossroads Residents (Affinity & Hearts)", [
                ("NPC_Hecate_01", "Headmistress Hecate", "gift_tier", 0, 10),
                ("NPC_Odysseus_01", "Odysseus", "gift_tier", 0, 10),
                ("NPC_Dora_01", "Dora the Shade", "gift_tier", 0, 10),
                ("NPC_Nemesis_01", "Nemesis (Retribution)", "gift_tier", 0, 10),
                ("NPC_Moros_01", "Moros (Doom)", "gift_tier", 0, 10),
                ("NPC_Eris_01", "Eris (Strife)", "gift_tier", 0, 10),
                ("NPC_Charon_01", "Charon the Boatman", "gift_tier", 0, 10),
                ("NPC_Skelly_01", "Commander Schelemeus (Skelly)", "gift_tier", 0, 10),
                ("NPC_Chronos_01", "Chronos (Titan of Time)", "gift_tier", 0, 10),
                ("NPC_Arachne_01", "Arachne the Weaver", "gift_tier", 0, 10),
                ("NPC_Narcissus_01", "Narcissus", "gift_tier", 0, 10),
                ("NPC_Echo_01", "Echo the Nymph", "gift_tier", 0, 10),
                ("NPC_Medea_01", "Medea", "gift_tier", 0, 10),
                ("NPC_Circe_01", "Circe the Sorceress", "gift_tier", 0, 10),
                ("NPC_Icarus_01", "Icarus", "gift_tier", 0, 10),
                ("NPC_Artemis_01", "Artemis (Huntress)", "gift_tier", 0, 10),
                ("NPC_Heracles_01", "Heracles", "gift_tier", 0, 10),
                ("NPC_Selene_01", "Selene (Moon)", "gift_tier", 0, 10),
                ("NPC_Hermes_01", "Hermes (Messenger)", "gift_tier", 0, 10),
                ("NPC_Chaos_01", "Primordial Chaos", "gift_tier", 0, 10),
            ]),
            ("Gift Items & Indulgences", [
                ("GiftPoints", "Nectar", "res", 0, 999),
                ("GiftPointsRare", "Ambrosia", "res", 0, 999),
                ("BathSalt", "Bath Salts (Hot Springs)", "res", 0, 999),
                ("TwinLure", "Twin Lures (Fishing Pier)", "res", 0, 999),
                ("BathingGifts", "Herbal Tea (Taverna)", "res", 0, 999),
                ("CharonPoints", "Obol Points", "res", 0, 999),
            ])
        ]
    },
    {
        "title": "Oath & Fear",
        "groups": [
            ("Vows of the Night (Pacts of Punishment)", [
                ("EnemyDamageShrineUpgrade", "Vow of Blood (Enemy Damage +20%/Rank)", "shrine_vow", 0, 3),
                ("EnemyHealthShrineUpgrade", "Vow of Dominance (Enemy Health +10%/Rank)", "shrine_vow", 0, 3),
                ("HealingReductionShrineUpgrade", "Vow of Scars (Healing Reduction -25%/Rank)", "shrine_vow", 0, 3),
                ("EnemySpeedShrineUpgrade", "Vow of Frenzy (Enemy Move & Attack Speed)", "shrine_vow", 0, 3),
                ("EnemyCountShrineUpgrade", "Vow of Hordes (Enemy Pack Density)", "shrine_vow", 0, 3),
                ("ShopPriceShrineUpgrade", "Vow of Arrogance (Shop Price Increase)", "shrine_vow", 0, 3),
                ("EnemyShieldShrineUpgrade", "Vow of Barrier (Enemy Blue Armor Shields)", "shrine_vow", 0, 3),
                ("BoonRerollShrineUpgrade", "Vow of Forsaking (Boon Choices Banished)", "shrine_vow", 0, 3),
                ("TimeLimitShrineUpgrade", "Vow of Desperation (Strict Room Timer)", "shrine_vow", 0, 3),
                ("BiomeSpeedShrineUpgrade", "Vow of Panic (Faster Hazard Timers)", "shrine_vow", 0, 3),
                ("ManaBurnShrineUpgrade", "Vow of Hubris (Magick Cost Prime)", "shrine_vow", 0, 3),
                ("SpawnMinionShrineUpgrade", "Vow of Haunting (Revenant Spirits)", "shrine_vow", 0, 3),
            ])
        ]
    },
    {
        "title": "Cauldron & Incantations",
        "groups": [
            ("Crossroads Infrastructure Incantations", [
                ("WorldUpgradeTaverna", "Woodland Cleansing (Taverna / Bar)", "world_upgrade", 0, 1),
                ("WorldUpgradeBathHouse", "Spring of Purity (Hot Springs)", "world_upgrade", 0, 1),
                ("WorldUpgradeFishingPier", "Watery Haven (Fishing Pier)", "world_upgrade", 0, 1),
                ("WorldUpgradeFountainChambers", "Fonts of Cleansing (Fountain Rooms)", "world_upgrade", 0, 1),
                ("WorldUpgradeAltars", "Attunement of the Altar (Expanded Grasp)", "world_upgrade", 0, 1),
                ("WorldUpgradeShadowExtraction", "Extraction of Shadow (Cauldron Alchemy)", "world_upgrade", 0, 1),
                ("WorldUpgradeAutoHarvestOnExit", "Greatest Gift of Gaia (Auto Harvest)", "world_upgrade", 0, 1),
            ]),
            ("Surface & Boss Difficulty Incantations", [
                ("WorldUpgradeSurfaceWards", "Permeating Modiste (Survive Surface Curse)", "world_upgrade", 0, 1),
                ("WorldUpgradeBossDifficultyT2", "Rivals of Depth and Sea (Scylla T2)", "world_upgrade", 0, 1),
                ("WorldUpgradeBossDifficultyT3", "Rivals of Plain and Peak (Cerberus T3)", "world_upgrade", 0, 1),
                ("WorldUpgradeBossDifficultyT4", "Rivals of Old and Rot (Chronos T4)", "world_upgrade", 0, 1),
            ])
        ]
    },
    {
        "title": "Garden",
        "groups": [
            ("Seeds & Harvest Spores", [
                ("PlantFNightshadeSeed", "Nightshade Seeds (Erebus)", "res", 0, 999),
                ("PlantGCattailSeed", "Cattail Seeds (Oceanus)", "res", 0, 999),
                ("PlantHWheatSeed", "Wheat Seeds (Fields of Mourning)", "res", 0, 999),
                ("PlantIPoppySeed", "Poppy Seeds (Tartarus)", "res", 0, 999),
                ("PlantNGarlicSeed", "Garlic Tubers (City of Ephyra)", "res", 0, 999),
                ("PlantOMandrakeSeed", "Mandrake Seeds (Rift of Thessaly)", "res", 0, 999),
                ("PlantPOliveSeed", "Olive Seeds (Mount Olympus)", "res", 0, 999),
                ("PlantQSnakereedSeed", "Snakereed Seeds (The Summit)", "res", 0, 999),
                ("PlantChaosThalamusSeed", "Origin Seeds (Primordial Chaos)", "res", 0, 999),
            ]),
            ("Harvested Flora & Gathered Herbs", [
                ("PlantFNightshade", "Nightshade (Erebus)", "res", 0, 999),
                ("PlantFMoly", "Moly (Erebus - Wild)", "res", 0, 999),
                ("PlantGCattail", "Cattail (Oceanus)", "res", 0, 999),
                ("PlantGLotus", "Lotus (Oceanus - Wild)", "res", 0, 999),
                ("PlantHWheat", "Wheat (Fields of Mourning)", "res", 0, 999),
                ("PlantHMyrtle", "Myrtle (Fields - Wild)", "res", 0, 999),
                ("PlantIPoppy", "Poppy (Tartarus)", "res", 0, 999),
                ("PlantIShaderot", "Shaderot (Tartarus - Wild)", "res", 0, 999),
                ("PlantNGarlic", "Garlic (City of Ephyra)", "res", 0, 999),
                ("PlantNMoss", "Moss (Ephyra - Wild)", "res", 0, 999),
                ("PlantOMandrake", "Mandrake (Rift of Thessaly)", "res", 0, 999),
                ("PlantODriftwood", "Driftwood (Thessaly - Wild)", "res", 0, 999),
                ("PlantPOlive", "Olive (Mount Olympus)", "res", 0, 999),
                ("PlantPIris", "Iris (Olympus - Wild)", "res", 0, 999),
                ("PlantQSnakereed", "Snakereed (The Summit)", "res", 0, 999),
                ("PlantQFang", "Fang (Summit - Wild)", "res", 0, 999),
                ("PlantChaosThalamus", "Thalamus (Chaos)", "res", 0, 999),
            ])
        ]
    },
    {
        "title": "Fish Catches",
        "groups": [
            ("Underworld Catches", [
                ("FishFCommon", "Moper (Erebus)", "res", 0, 99),
                ("FishFRare", "Figment (Erebus)", "res", 0, 99),
                ("FishFLegendary", "Soulbelly (Erebus)", "res", 0, 99),
                ("FishGCommon", "Chiton (Oceanus)", "res", 0, 99),
                ("FishGRare", "Gutterpop (Oceanus)", "res", 0, 99),
                ("FishGLegendary", "Stalkfin (Oceanus)", "res", 0, 99),
                ("FishHCommon", "Soby (Fields)", "res", 0, 99),
                ("FishHRare", "Anguish (Fields)", "res", 0, 99),
                ("FishHLegendary", "Tearjerker (Fields)", "res", 0, 99),
                ("FishICommon", "Jiffy (Tartarus)", "res", 0, 99),
                ("FishIRare", "Goldfish (Tartarus)", "res", 0, 99),
                ("FishILegendary", "Styxeon (Tartarus)", "res", 0, 99),
            ]),
            ("Surface & Chaos Catches", [
                ("FishNCommon", "Ribeye (Ephyra)", "res", 0, 99),
                ("FishNRare", "Zeel (Ephyra)", "res", 0, 99),
                ("FishNLegendary", "Neckbiter (Ephyra)", "res", 0, 99),
                ("FishOCommon", "Shrimp (Thessaly)", "res", 0, 99),
                ("FishORare", "Chrab (Thessaly)", "res", 0, 99),
                ("FishOLegendary", "Squid (Thessaly)", "res", 0, 99),
                ("FishPCommon", "Pillartop (Olympus)", "res", 0, 99),
                ("FishPRare", "Chrestle (Olympus)", "res", 0, 99),
                ("FishPLegendary", "Starsailor (Olympus)", "res", 0, 99),
                ("FishQCommon", "Lamprey (Summit)", "res", 0, 99),
                ("FishQRare", "Stormgullet (Summit)", "res", 0, 99),
                ("FishQLegendary", "Chimaerid (Summit)", "res", 0, 99),
                ("FishChaosCommon", "Mati (Chaos)", "res", 0, 99),
                ("FishChaosRare", "Projelly (Chaos)", "res", 0, 99),
                ("FishChaosLegendary", "Voidskate (Chaos)", "res", 0, 99),
            ])
        ]
    },
    {
        "title": "Arcana Cards",
        "groups": [
            ("Altar of Ashes (All 25 Cards: Rank 1-3 & Unlocked Status)", [
                ("ChanneledCast", "I. The Sorceress", "arcana_card", 1, 3),
                ("HealthRegen", "II. The Wayward Son", "arcana_card", 1, 3),
                ("LowManaDamageBonus", "III. The Huntress", "arcana_card", 1, 3),
                ("CastCount", "IV. Eternity", "arcana_card", 1, 3),
                ("SorceryRegenUpgrade", "V. The Moon", "arcana_card", 1, 3),
                ("CastBuff", "VI. The Furies", "arcana_card", 1, 3),
                ("BonusHealth", "VII. Persistence", "arcana_card", 1, 3),
                ("BonusDodge", "VIII. The Messenger", "arcana_card", 1, 3),
                ("ManaOverTime", "IX. The Unseen", "arcana_card", 1, 3),
                ("MagicCrit", "X. Night", "arcana_card", 1, 3),
                ("SprintShield", "XI. The Swift Runner", "arcana_card", 1, 3),
                ("LastStand", "XII. Death", "arcana_card", 1, 3),
                ("MaxHealthPerRoom", "XIII. The Centaur", "arcana_card", 1, 3),
                ("StatusVulnerability", "XIV. Origination", "arcana_card", 1, 3),
                ("ChanneledBlock", "XV. The Lovers", "arcana_card", 1, 3),
                ("TradeOff", "XVI. The Fates", "arcana_card", 1, 3),
                ("StartingGold", "XVII. The Boatman", "arcana_card", 1, 3),
                ("MetaToRunUpgrade", "XVIII. The Artificer", "arcana_card", 1, 3),
                ("RarityBoost", "XIX. Excellence", "arcana_card", 1, 3),
                ("BonusRarity", "XX. The Queen", "arcana_card", 1, 3),
                ("DoorReroll", "XXI. The Enchantress", "arcana_card", 1, 3),
                ("ScreenReroll", "XXII. The Champions", "arcana_card", 1, 3),
                ("LowHealthBonus", "XXIII. Strength", "arcana_card", 1, 3),
                ("EpicRarityBoost", "XXIV. Divinity", "arcana_card", 1, 3),
                ("CardDraw", "XXV. Judgment", "arcana_card", 1, 3),
            ])
        ]
    },
    {
        "title": "Keepsakes",
        "groups": [
            ("Keepsake Chambers / Affinity", [
                ("ManaOverTimeRefundKeepsake", "Silver Wheel (Hecate)", "keepsake", 0, 100),
                ("BossPreDamageKeepsake", "Knuckle Bones (Odysseus)", "keepsake", 0, 100),
                ("ReincarnationKeepsake", "Luckier Tooth (Skelly)", "keepsake", 0, 100),
                ("DoorHealReserveKeepsake", "Ghost Onion (Dora)", "keepsake", 0, 100),
                ("DeathVengeanceKeepsake", "Evil Eye (Nemesis)", "keepsake", 0, 100),
                ("BonusMoneyKeepsake", "Gold Purse (Charon)", "keepsake", 0, 100),
                ("BlockDeathKeepsake", "Engraved Pin (Moros)", "keepsake", 0, 100),
                ("EscalatingKeepsake", "Discordant Bell (Eris)", "keepsake", 0, 100),
                ("TimedBuffKeepsake", "Metallic Droplet (Hermes)", "keepsake", 0, 100),
                ("LowHealthCritKeepsake", "White Antler (Artemis)", "keepsake", 0, 100),
                ("SpellTalentKeepsake", "Moon Beam (Selene)", "keepsake", 0, 100),
                ("ForceZeusBoonKeepsake", "Cloud Bangle (Zeus)", "keepsake", 0, 100),
                ("ForceHeraBoonKeepsake", "Iridescent Fan (Hera)", "keepsake", 0, 100),
                ("ForcePoseidonBoonKeepsake", "Vivid Sea (Poseidon)", "keepsake", 0, 100),
                ("ForceDemeterBoonKeepsake", "Barley Sheaf (Demeter)", "keepsake", 0, 100),
                ("ForceApolloBoonKeepsake", "Harmonic Photon (Apollo)", "keepsake", 0, 100),
                ("ForceAphroditeBoonKeepsake", "Beautiful Mirror (Aphrodite)", "keepsake", 0, 100),
                ("ForceHephaestusBoonKeepsake", "Adamant Shard (Hephaestus)", "keepsake", 0, 100),
                ("ForceHestiaBoonKeepsake", "Everlasting Ember (Hestia)", "keepsake", 0, 100),
                ("ForceAresBoonKeepsake", "Sword Hilt (Ares)", "keepsake", 0, 100),
                ("AthenaEncounterKeepsake", "Gorgon Amulet (Athena)", "keepsake", 0, 100),
                ("SkipEncounterKeepsake", "Fig Leaf (Dionysus)", "keepsake", 0, 100),
                ("ArmorGainKeepsake", "Silken Sash (Arachne)", "keepsake", 0, 100),
                ("FountainRarityKeepsake", "Aromatic Phial (Narcissus)", "keepsake", 0, 100),
                ("UnpickedBoonKeepsake", "Concave Stone (Echo)", "keepsake", 0, 100),
                ("DecayingBoostKeepsake", "Lion Fang (Heracles)", "keepsake", 0, 100),
                ("DamagedDamageBoostKeepsake", "Blackened Fleece (Medea)", "keepsake", 0, 100),
                ("BossMetaUpgradeKeepsake", "Crystal Figurine (Circe)", "keepsake", 0, 100),
                ("TempHammerKeepsake", "Experimental Hammer (Icarus)", "keepsake", 0, 100),
                ("HadesAndPersephoneKeepsake", "Jeweled Pom (Hades & Persephone)", "keepsake", 0, 100),
                ("RarifyKeepsake", "Calling Card (Zagreus)", "keepsake", 0, 100),
                ("GoldifyKeepsake", "Time Piece (Chronos)", "keepsake", 0, 100),
                ("RandomBlessingKeepsake", "Transcendent Embryo (Chaos)", "keepsake", 0, 100),
            ])
        ]
    },
    {
        "title": "Active Run",
        "groups": [
            ("Current Run Hero Stats", [
                ("Health", "Current Health", "run_hero", 0, 9999),
                ("MaxHealth", "Max Health", "run_hero", 0, 9999),
                ("Mana", "Current Magick", "run_hero", 0, 9999),
                ("MaxMana", "Max Magick", "run_hero", 0, 9999),
                ("MaxLastStands", "Max Death Defiances", "run_hero", 0, 10),
                ("NumRerolls", "Fates (Rerolls)", "run_meta", 0, 99),
            ])
        ]
    }
]


def fields():
    """Every field as (key, label, kind, min, max), in tab order. A key appearing twice (CharonPoints is on
    two tabs) is one field."""
    seen = {}
    for section in SECTIONS:
        for _group, items in section["groups"]:
            for item in items:
                seen.setdefault(item[0], item)
    return list(seen.values())


def _parts(data, create):
    get = (lambda d, k, default: d.setdefault(k, default)) if create else (lambda d, k, default: d.get(k, default))
    header = get(data, "Header", {})
    luabin = get(data, "_luabin", [{}])
    root = luabin[0] if luabin else {}
    game_state = get(root, "GameState", {})
    current_run = get(root, "CurrentRun", {})
    return header, root, game_state, current_run


def read_fields(data: dict[str, Any]) -> dict[str, Any]:
    """Every suite field's current value, as the suite window shows it (numbers clamped where it clamps)."""
    header, _root, gs, run = _parts(data, create=False)
    hero = run.get("Hero", {})
    resources = gs.get("Resources", {})
    arcana = gs.get("MetaUpgradeState", {})
    keepsakes = gs.get("KeepsakeChambers", {})
    weapons = gs.get("WeaponsUnlocked", {})
    world = gs.get("WorldUpgradesAdded", {})
    fam_levels = gs.get("FamiliarLevels", {})
    fam_status = gs.get("FamiliarStatus", {})
    gifts = gs.get("GiftData", {})
    npcs = gs.get("NPCData", {})
    shrine = gs.get("ShrinePointData", {})
    pacts = gs.get("ActivePacts", {})

    out = {}
    for key, _label, kind, _lo, _hi in fields():
        if kind == "res":
            out[key] = int(resources.get(key, 0))
        elif kind == "arcana_card":
            card = arcana.get(key, {})
            if isinstance(card, dict):
                level, unlocked = int(card.get("Level", 1)), bool(card.get("Unlocked", False))
            else:
                level, unlocked = 1, bool(card)
            out[key] = {"level": max(1, min(3, level)), "unlocked": unlocked}
        elif kind == "aspect_rank":
            level = 1
            for r in range(2, 6):
                if weapons.get(f"{key}{r}") or world.get(f"{key}{r}"):
                    level += 1
            out[key] = level
        elif kind == "familiar_rank":
            status = fam_status.get(key)
            fallback = status.get("Level", 1) if isinstance(status, dict) else 1
            out[key] = max(1, min(5, int(fam_levels.get(key, fallback))))
        elif kind == "familiar_bool":
            status = fam_status.get(key)
            out[key] = bool(status.get("Unlocked", False) if isinstance(status, dict) else fam_status.get(key, False))
        elif kind == "gift_tier":
            gift = gifts.get(key)
            if isinstance(gift, dict):
                value = gift.get("Value", npcs.get(key, {}).get("Value", 0))
            else:
                value = gifts.get(key, 0)
            out[key] = max(0, min(10, int(value)))
        elif kind == "shrine_vow":
            out[key] = max(0, min(3, int(shrine.get(key, pacts.get(key, 0)))))
        elif kind == "keepsake":
            out[key] = int(keepsakes.get(key, 0))
        elif kind == "weapon_unlock":
            out[key] = bool(weapons.get(key, False))
        elif kind == "world_upgrade":
            out[key] = bool(world.get(key, False))
        elif kind == "state_num":
            out[key] = int(gs.get(key, 0))
        elif kind == "run_hero":
            out[key] = int(hero.get(key, 0))
        elif kind == "run_meta":
            out[key] = int(run.get(key, 0))
        elif kind == "header_int":
            out[key] = int(header.get(key, 0))
        elif kind == "header_bool":
            out[key] = bool(header.get(key, False))
        elif kind == "header_str":
            out[key] = str(header.get(key, ""))
    return out


def _is_base_aspect(key):
    return (key.startswith("Base") or "Backstab" in key or "Recovery" in key or "Duration" in key
            or "AmmoBoost" in key)


def write_fields(data: dict[str, Any], values: dict[str, Any]) -> None:
    """Write the given fields (any subset, {key: value} as read_fields gives them) into the save, with the
    suite's bookkeeping: a resource also raises its lifetime total and marks it viewed, Nectar's two names stay
    equal, an aspect's rank sets its unlock flags, and the top-level Resources mirror GameState's."""
    header, _root, gs, run = _parts(data, create=True)
    hero = run.setdefault("Hero", {})
    resources = gs.setdefault("Resources", {})
    arcana = gs.setdefault("MetaUpgradeState", {})
    keepsakes = gs.setdefault("KeepsakeChambers", {})
    weapons = gs.setdefault("WeaponsUnlocked", {})
    world = gs.setdefault("WorldUpgradesAdded", {})
    aspect_ranks = gs.setdefault("WeaponAspectRanks", {})
    fam_levels = gs.setdefault("FamiliarLevels", {})
    fam_status = gs.setdefault("FamiliarStatus", {})
    gifts = gs.setdefault("GiftData", {})
    shrine = gs.setdefault("ShrinePointData", {})
    lifetime = gs.setdefault("LifetimeResourcesGained", {})
    viewed = gs.setdefault("ResourcesViewed", {})
    kinds = {key: kind for key, _label, kind, _lo, _hi in fields()}

    for key, value in values.items():
        kind = kinds.get(key)
        if kind == "res":
            val = float(value)
            resources[key] = val
            lifetime[key] = max(lifetime.get(key, 0.0), val)
            viewed[key] = True
            if key == "GiftPoints":
                resources["GiftPointsCommon"] = val
                lifetime["GiftPointsCommon"] = max(lifetime.get("GiftPointsCommon", 0.0), val)
            elif key == "GiftPointsCommon":
                resources["GiftPoints"] = val
                lifetime["GiftPoints"] = max(lifetime.get("GiftPoints", 0.0), val)
        elif kind == "arcana_card":
            card = arcana.setdefault(key, {})
            if not isinstance(card, dict):
                card = {}
                arcana[key] = card
            card["Level"] = float(value["level"])
            card["Unlocked"] = bool(value["unlocked"])
        elif kind == "aspect_rank":
            level = int(value)
            if level > 1 or _is_base_aspect(key):
                weapons[key] = True
                world[key] = True
            for r in range(2, 6):
                active = r <= level
                weapons[f"{key}{r}"] = active
                world[f"{key}{r}"] = active
            aspect_ranks[key] = float(level)
            weapons[key] = True
        elif kind == "familiar_rank":
            fam_levels[key] = float(value)
        elif kind == "familiar_bool":
            status = fam_status.setdefault(key, {})
            if isinstance(status, dict):
                status["Unlocked"] = bool(value)
            else:
                fam_status[key] = bool(value)
        elif kind == "gift_tier":
            entry = gifts.setdefault(key, {})
            if isinstance(entry, dict):
                entry["Value"] = float(value)
            else:
                gifts[key] = float(value)
        elif kind == "shrine_vow":
            shrine[key] = float(value)
        elif kind == "keepsake":
            keepsakes[key] = float(value)
        elif kind == "weapon_unlock":
            weapons[key] = bool(value)
        elif kind == "world_upgrade":
            world[key] = bool(value)
        elif kind == "state_num":
            gs[key] = float(value)
        elif kind == "run_hero":
            hero[key] = float(value)
        elif kind == "run_meta":
            run[key] = float(value)
        elif kind == "header_int":
            header[key] = int(value)
        elif kind == "header_bool":
            header[key] = bool(value)
        elif kind == "header_str":
            header[key] = str(value).strip()
    data["Resources"] = resources


_CURRENCIES = ["MetaCurrency", "MemPointsCommon", "MetaCardPointsCommon", "MetaFabric", "CardUpgradePoints",
               "WeaponPointsRare", "MixerShadow", "MajorTalentPoints"]


def apply_preset(values: dict[str, Any], preset: str) -> dict[str, Any]:
    """One of the suite's Tester Quick Presets applied to a {key: value} dict (returns a new one). Numbers
    stop at each field's maximum, as the suite's spin boxes do."""
    out = dict(values)
    info = {key: (kind, lo, hi) for key, _label, kind, lo, hi in fields()}
    def bump(key, amount):
        _kind, _lo, hi = info[key]
        out[key] = min(hi, int(out.get(key, 0)) + amount)
    for key, (kind, _lo, _hi) in info.items():
        if preset == "materials" and kind == "res" and not key.startswith("Fish") and key not in _CURRENCIES[:3]:
            bump(key, 10)
        elif preset == "arcana" and kind == "arcana_card":
            out[key] = {"level": 3, "unlocked": True}
        elif preset == "aspects" and kind == "aspect_rank":
            out[key] = 5
        elif preset == "aspects" and kind == "weapon_unlock":
            out[key] = True
        elif preset == "familiars" and kind == "familiar_rank":
            out[key] = 5
        elif preset == "familiars" and kind == "familiar_bool":
            out[key] = True
        elif preset == "relationships" and kind == "gift_tier":
            out[key] = 10
        elif preset == "incantations" and kind == "world_upgrade":
            out[key] = True
    if preset == "currencies":
        for key in _CURRENCIES:
            if key in info:
                bump(key, 1000)
    return out


PRESETS = [
    ("materials", "+10 All Materials"),
    ("currencies", "+1,000 All Currencies"),
    ("arcana", "Max All Arcana (Rank 3)"),
    ("aspects", "Max All Aspects (Rank 5)"),
    ("familiars", "Max All Familiars"),
    ("relationships", "Max Relationships (10 Hearts)"),
    ("incantations", "Complete All Incantations"),
]
