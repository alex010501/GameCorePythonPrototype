from enum import Enum


class TerrainType(Enum):
    PLAINS = "plains"
    HILLS = "hills"
    MOUNTAINS = "mountains"

    OCEAN = "ocean"
    SHALLOW_WATER = "shallow_water"

    FOREST = "forest"
    DESERT = "desert"
    SWAMP = "swamp"
    WATER = "water"


class BiomeType(Enum):
    OCEAN = "ocean"
    COASTAL = "coastal"

    TUNDRA = "tundra"
    BOREAL_FOREST = "boreal_forest"
    COLD_STEPPE = "cold_steppe"

    TEMPERATE_GRASSLAND = "temperate_grassland"
    TEMPERATE_FOREST = "temperate_forest"
    STEPPE = "steppe"

    DESERT = "desert"
    SAVANNA = "savanna"
    TROPICAL_FOREST = "tropical_forest"

    WETLAND = "wetland"

    HIGHLAND = "highland"
    ALPINE = "alpine"


class SettlementType(Enum):
    VILLAGE = "village"
    TOWN = "town"
    CITY = "city"
    METROPOLIS = "metropolis"
    CAPITAL = "capital"


class RaceType(Enum):
    ELF = "elf"
    DWARF = "dwarf"
    FORG = "forg"
    HUMAN = "human"


class EraType(Enum):
    PRIMITIVE = "primitive"
    ANTIQUITY = "antiquity"
    MEDIEVAL = "medieval"
    STEAMPUNK = "steampunk"

class Gender(Enum):
    MALE = "male"
    FEMALE = "female"


class Estate(Enum):
    SLAVE = "slave"
    PEASANT = "peasant"
    MERCHANT = "merchant"
    ARTISAN = "artisan"
    PRIEST = "priest"
    WARRIOR = "warrior"
    NOBLE = "noble"
    KING = "king"


class MagicElement(Enum):
    NONE = "none"
    FIRE = "fire"
    AIR = "air"
    EARTH = "earth"
    WATER = "water"

class DangerSourceType(Enum):
    WILD_BEASTS = "wild_beasts"
    MONSTER_LAIR = "monster_lair"
    BANDITS = "bandits"
    ANCIENT_RUINS = "ancient_ruins"


class SettlementSpecialization(Enum):
    AGRICULTURE = "agriculture"
    FISHING = "fishing"
    FORESTRY = "forestry"
    MINING = "mining"
    CRAFT = "craft"
    TRADE = "trade"
    MILITARY = "military"
    RELIGIOUS = "religious"
    ALCHEMY = "alchemy"
    INDUSTRY = "industry"


class ResourceType(Enum):
    GRAIN = "grain"
    WOOD = "wood"
    FISH = "fish"
    HERBS = "herbs"
    POISON_PLANTS = "poison_plants"
    IRON = "iron"
    COPPER = "copper"
    STONE = "stone"
    COAL = "coal"
    CRYSTAL = "crystal"
    ANCIENT_RELICS = "ancient_relics"


class GoodsType(Enum):
    FOOD = "food"
    WOOD_GOODS = "wood_goods"
    METAL = "metal"
    TOOLS = "tools"
    WEAPONS = "weapons"
    ARMOR = "armor"
    POTIONS = "potions"
    POISONS = "poisons"
    MEDICINE = "medicine"
    LUXURY = "luxury"
    MECHANISMS = "mechanisms"
    MAGIC_ARTIFACTS = "magic_artifacts"


class EconomicBuildingType(Enum):
    MARKET = "market"
    WORKSHOP = "workshop"
    FORGE = "forge"
    ALCHEMY_HUT = "alchemy_hut"
    TEMPLE = "temple"
    BARRACKS = "barracks"
    WAREHOUSE = "warehouse"
    PORT = "port"
    MINE = "mine"


class TradeNodeType(Enum):
    SETTLEMENT = "settlement"
    RESOURCE = "resource"
    PORT = "port"
    PASS = "pass"
    BRIDGE = "bridge"
    MARKET = "market"


class TradeEdgeType(Enum):
    ROAD = "road"
    TRAIL = "trail"
    RIVER = "river"
    SEA = "sea"
    MOUNTAIN_PASS = "mountain_pass"
    TUNNEL = "tunnel"