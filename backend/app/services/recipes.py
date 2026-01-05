"""Deterministic recipe system for Minecraft Helper."""
import json
import re
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from ..models.schemas import AssistResponse
from ..core.config import settings

logger = logging.getLogger(__name__)

# Global recipe registry (will be populated on startup)
_recipe_registry: Dict[str, Dict[str, Any]] = {}

# Item alias mappings for Bedrock
ITEM_ALIASES_BEDROCK = {
    "diamond": "diamond",
    "diamonds": "diamond",
    "emerald": "emerald",
    "emeralds": "emerald",
    "netherite": "netherite_ingot",
    "netherite ingot": "netherite_ingot",
    "iron": "iron_ingot",
    "iron ingot": "iron_ingot",
    "gold": "gold_ingot",
    "gold ingot": "gold_ingot",
    "wood": "oak_log",
    "logs": "oak_log",
    "planks": "oak_planks",
    "stick": "stick",
    "sticks": "stick",
    "torch": "torch",
    "torches": "torch",
    "bed": "bed",
    "tnt": "tnt",
    "bow": "bow",
    "arrow": "arrow",
    "arrows": "arrow",
    "elytra": "elytra",
    "ender pearl": "ender_pearl",
    "ender pearls": "ender_pearl",
    "shulker box": "shulker_box",
    "command block": "command_block"
}

# Item alias mappings for Java
ITEM_ALIASES_JAVA = {
    "diamond": "minecraft:diamond",
    "diamonds": "minecraft:diamond",
    "emerald": "minecraft:emerald",
    "emeralds": "minecraft:emerald",
    "netherite": "minecraft:netherite_ingot",
    "netherite ingot": "minecraft:netherite_ingot",
    "iron": "minecraft:iron_ingot",
    "iron ingot": "minecraft:iron_ingot",
    "gold": "minecraft:gold_ingot",
    "gold ingot": "minecraft:gold_ingot",
    "wood": "minecraft:oak_log",
    "logs": "minecraft:oak_log",
    "planks": "minecraft:oak_planks",
    "stick": "minecraft:stick",
    "sticks": "minecraft:stick",
    "torch": "minecraft:torch",
    "torches": "minecraft:torch",
    "bed": "minecraft:bed",
    "tnt": "minecraft:tnt",
    "bow": "minecraft:bow",
    "arrow": "minecraft:arrow",
    "arrows": "minecraft:arrow",
    "elytra": "minecraft:elytra",
    "ender pearl": "minecraft:ender_pearl",
    "ender pearls": "minecraft:ender_pearl",
    "shulker box": "minecraft:shulker_box",
    "command block": "minecraft:command_block"
}


def normalize_text(text: str) -> str:
    """Normalize text for matching: lowercase, strip, collapse whitespace."""
    return re.sub(r'\s+', ' ', text.strip().lower())


def parse_amount(text: str, default: int = 64) -> int:
    """Parse amount from text. Returns default (64) for give_item if not specified."""
    # Look for numbers
    numbers = re.findall(r'\d+', text)
    if numbers:
        try:
            amount = int(numbers[0])
            # Clamp to reasonable range
            return max(1, min(9999, amount))
        except ValueError:
            pass
    return default


def parse_item(text: str, platform: str) -> Optional[str]:
    """Parse item ID from text using platform-specific aliases."""
    text_lower = normalize_text(text)
    aliases = ITEM_ALIASES_BEDROCK if platform == "bedrock" else ITEM_ALIASES_JAVA
    
    # Try exact matches first (including multi-word aliases)
    for alias, item_id in aliases.items():
        if " " in alias:
            # Multi-word alias - check for exact phrase
            if alias in text_lower:
                return item_id
        else:
            # Single-word alias - use word boundaries
            if re.search(r'\b' + re.escape(alias) + r'\b', text_lower):
                return item_id
    
    # Try compound patterns
    patterns = [
        (r"diamond\s+sword", "diamond_sword" if platform == "bedrock" else "minecraft:diamond_sword"),
        (r"diamond\s+pickaxe", "diamond_pickaxe" if platform == "bedrock" else "minecraft:diamond_pickaxe"),
        (r"diamond\s+axe", "diamond_axe" if platform == "bedrock" else "minecraft:diamond_axe"),
        (r"diamond\s+shovel", "diamond_shovel" if platform == "bedrock" else "minecraft:diamond_shovel"),
        (r"diamond\s+block", "diamond_block" if platform == "bedrock" else "minecraft:diamond_block"),
        (r"command\s+block", "command_block" if platform == "bedrock" else "minecraft:command_block"),
    ]
    
    for pattern, item in patterns:
        if re.search(pattern, text_lower):
            return item
    
    return None


def parse_coords(text: str) -> Optional[Tuple[int, int, int]]:
    """Parse coordinates from text. Recognizes 3 integers, including negatives."""
    # Look for three numbers (including negatives)
    numbers = re.findall(r'-?\d+', text)
    if len(numbers) >= 3:
        try:
            x, y, z = int(numbers[0]), int(numbers[1]), int(numbers[2])
            return (x, y, z)
        except ValueError:
            pass
    return None


def parse_player_name(text: str) -> Optional[str]:
    """Parse player name from text. Basic: last word after 'to' for tp-to-player."""
    text_lower = normalize_text(text)
    
    # Look for "to" followed by a potential name
    match = re.search(r'\bto\s+(\w+)', text_lower)
    if match:
        name = match.group(1)
        # Basic validation: should be alphanumeric, not a number
        if name.isalpha() and len(name) > 1:
            # Capitalize first letter (common for player names)
            return name.capitalize()
    
    # Fallback: look for capitalized words (potential player names)
    words = text.split()
    for word in words:
        if word[0].isupper() and len(word) > 2 and word.isalnum():
            # Skip common words
            if word.lower() not in ["to", "my", "friend", "player", "the", "me", "i"]:
                return word
    
    return None


def match_recipe(text: str) -> Optional[str]:
    """Match text to a recipe ID. Returns recipe_id or None."""
    if not text:
        return None
    
    normalized = normalize_text(text)
    
    # give_item triggers
    if any(phrase in normalized for phrase in ["give me", "i want", "can i have", "get me", "spawn", "give"]):
        # Check if it's actually a summon request
        if any(mob in normalized for mob in ["horse", "wolf", "creeper", "zombie", "cow", "pig"]):
            # This might be summon, but could also be give item
            # Prefer give_item if item is parseable
            return "give_item"
        return "give_item"
    
    # teleport triggers
    if any(phrase in normalized for phrase in ["teleport", "tp"]):
        coords = parse_coords(text)
        if coords:
            return "teleport_coords"
        # Check for player name pattern
        if "to" in normalized:
            player = parse_player_name(text)
            if player:
                return "teleport_player"
        # Ambiguous - will ask in apply_recipe
        return "teleport_coords"  # Default to coords, will ask if unclear
    
    # gamemode triggers
    if "creative" in normalized and any(word in normalized for word in ["mode", "go", "make me", "switch"]):
        return "gamemode_creative"
    if "survival" in normalized and any(word in normalized for word in ["mode", "go", "make me", "switch"]):
        return "gamemode_survival"
    
    # time triggers
    if any(word in normalized for word in ["day", "daytime", "morning", "sunrise"]):
        return "time_day"
    if any(word in normalized for word in ["night", "nighttime", "midnight"]):
        return "time_night"
    
    # weather triggers
    if any(word in normalized for word in ["rain", "raining"]):
        if "stop" in normalized or "clear" in normalized:
            return "weather_clear"
        return "weather_rain"
    if any(word in normalized for word in ["thunder", "storm", "lightning"]):
        return "weather_thunder"
    if any(phrase in normalized for phrase in ["clear weather", "stop rain", "no rain", "sunny"]):
        return "weather_clear"
    
    # difficulty triggers
    if "peaceful" in normalized or ("no monsters" in normalized and "stop mobs" in normalized):
        return "difficulty_peaceful"
    if "easy" in normalized and "difficulty" in normalized:
        return "difficulty_easy"
    if "normal" in normalized and "difficulty" in normalized:
        return "difficulty_normal"
    if "hard" in normalized and "difficulty" in normalized:
        return "difficulty_hard"
    
    # locate triggers
    if any(phrase in normalized for phrase in ["find", "locate", "where is", "where's"]):
        if "village" in normalized:
            return "locate_village"
        if "stronghold" in normalized or "end portal" in normalized:
            return "locate_stronghold"
        # Default to village if just "find" or "locate"
        if "find" in normalized or "locate" in normalized:
            return "locate_village"
    
    # summon triggers
    if any(word in normalized for word in ["summon", "spawn"]):
        if "horse" in normalized:
            return "summon_horse"
        if "wolf" in normalized or "dog" in normalized:
            return "summon_wolf"
        if "creeper" in normalized:
            return "summon_creeper"
        # Generic summon - will need to ask
        return "summon_horse"  # Default, will ask
    
    # command block
    if "command block" in normalized:
        return "get_command_block"
    
    # keep inventory
    if "keep inventory" in normalized or "keep my items" in normalized or "dont lose my stuff" in normalized:
        if "off" in normalized or "turn off" in normalized:
            return "keep_inventory_off"
        return "keep_inventory_on"
    
    return None


def apply_recipe(
    text: str,
    platform: str,
    mode: str,
    cheats: bool
) -> Optional[AssistResponse]:
    """Apply a matched recipe and return response dict or None."""
    recipe_id = match_recipe(text)
    if not recipe_id:
        return None
    
    normalized = normalize_text(text)
    
    # Recipe handlers
    if recipe_id == "give_item":
        return _handle_give_item(text, platform, mode, cheats)
    
    elif recipe_id == "gamemode_creative":
        return _handle_gamemode_creative(platform, mode, cheats)
    
    elif recipe_id == "gamemode_survival":
        return _handle_gamemode_survival(platform, mode, cheats)
    
    elif recipe_id == "teleport_coords":
        return _handle_teleport_coords(text, platform, mode, cheats)
    
    elif recipe_id == "teleport_player":
        return _handle_teleport_player(text, platform, mode, cheats)
    
    elif recipe_id == "time_day":
        return _handle_time_day(platform, mode, cheats)
    
    elif recipe_id == "time_night":
        return _handle_time_night(platform, mode, cheats)
    
    elif recipe_id == "weather_clear":
        return _handle_weather_clear(platform, mode, cheats)
    
    elif recipe_id == "weather_rain":
        return _handle_weather_rain(platform, mode, cheats)
    
    elif recipe_id == "weather_thunder":
        return _handle_weather_thunder(platform, mode, cheats)
    
    elif recipe_id == "difficulty_peaceful":
        return _handle_difficulty(platform, mode, cheats, "peaceful")
    
    elif recipe_id == "difficulty_easy":
        return _handle_difficulty(platform, mode, cheats, "easy")
    
    elif recipe_id == "difficulty_normal":
        return _handle_difficulty(platform, mode, cheats, "normal")
    
    elif recipe_id == "difficulty_hard":
        return _handle_difficulty(platform, mode, cheats, "hard")
    
    elif recipe_id == "keep_inventory_on":
        return _handle_keep_inventory(platform, mode, cheats, True)
    
    elif recipe_id == "keep_inventory_off":
        return _handle_keep_inventory(platform, mode, cheats, False)
    
    elif recipe_id == "locate_village":
        return _handle_locate_village(platform, mode, cheats)
    
    elif recipe_id == "locate_stronghold":
        return _handle_locate_stronghold(platform, mode, cheats)
    
    elif recipe_id == "summon_horse":
        return _handle_summon_horse(platform, mode, cheats)
    
    elif recipe_id == "summon_wolf":
        return _handle_summon_wolf(platform, mode, cheats)
    
    elif recipe_id == "summon_creeper":
        return _handle_summon_creeper(platform, mode, cheats)
    
    elif recipe_id == "get_command_block":
        return _handle_get_command_block(platform, mode, cheats)
    
    return None


def _create_base_steps(platform: str) -> List[str]:
    """Create base kid-friendly steps."""
    if platform == "bedrock":
        return [
            "Press Right on the D-pad to open chat.",
            "Type the command below.",
            "Press Send."
        ]
    else:
        return [
            "Press T to open chat.",
            "Type the command below.",
            "Press Enter."
        ]


def _handle_give_item(text: str, platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle give item request."""
    item = parse_item(text, platform)
    amount = parse_amount(text, default=64)
    
    if not item:
        return AssistResponse(
            spoken_summary="I can give you items! What do you want?",
            steps=[],
            commands=[],
            questions=["What item do you want? (diamond, iron, wood, etc.)"],
            notes=[],
            images=[],
        )
    
    # Build command
    if platform == "bedrock":
        command = f"/give @p {item} {amount}"
    else:
        command = f"/give @p {item} {amount}"
    
    steps = _create_base_steps(platform)
    steps.append("Check your inventory - you should see the item!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("In survival mode, you can find items by exploring and mining!")
    
    item_name = item.replace("_", " ").replace("minecraft:", "").title()
    spoken_summary = f"I'll give you {amount} {item_name}!" if amount > 1 else f"I'll give you a {item_name}!"
    
    # Include command even if cheats are off (it's definitely correct)
    return AssistResponse(
        spoken_summary=spoken_summary,
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_gamemode_creative(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle gamemode creative request."""
    command = "/gamemode creative"
    
    steps = _create_base_steps(platform)
    steps.append("You're now in creative mode!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    return AssistResponse(
        spoken_summary="I'll switch you to creative mode!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_gamemode_survival(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle gamemode survival request."""
    command = "/gamemode survival"
    
    steps = _create_base_steps(platform)
    steps.append("You're now in survival mode!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    return AssistResponse(
        spoken_summary="I'll switch you to survival mode!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_teleport_coords(text: str, platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle teleport to coordinates request."""
    coords = parse_coords(text)
    
    if not coords:
        return AssistResponse(
            spoken_summary="I can teleport you! Where do you want to go?",
            steps=[],
            commands=[],
            questions=["Where do you want to teleport? Give me three numbers like: 100 64 -20"],
            notes=[],
            images=[],
        )
    
    x, y, z = coords
    command = f"/tp @p {x} {y} {z}"
    
    steps = _create_base_steps(platform)
    steps.append("You'll be teleported instantly!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("In survival mode, you can walk or use a boat/horse to travel!")
    
    return AssistResponse(
        spoken_summary=f"I'll teleport you to {x}, {y}, {z}!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_teleport_player(text: str, platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle teleport to player request."""
    player = parse_player_name(text)
    
    if not player:
        return AssistResponse(
            spoken_summary="I can teleport you to a friend!",
            steps=[],
            commands=[],
            questions=["Who do you want to teleport to? (player name)"],
            notes=[],
            images=[],
        )
    
    command = f"/tp @p {player}"
    
    steps = _create_base_steps(platform)
    steps.append("You'll be teleported to your friend!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("Player name must match exactly.")
    
    return AssistResponse(
        spoken_summary=f"I'll teleport you to {player}!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_time_day(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle time set day request."""
    command = "/time set day"
    
    steps = _create_base_steps(platform)
    steps.append("It's now daytime!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("In survival mode, you can sleep in a bed to skip the night!")
    
    return AssistResponse(
        spoken_summary="I'll make it daytime!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_time_night(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle time set night request."""
    command = "/time set night"
    
    steps = _create_base_steps(platform)
    steps.append("It's now nighttime!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    return AssistResponse(
        spoken_summary="I'll make it nighttime!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_weather_clear(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle weather clear request."""
    command = "/weather clear"
    
    steps = _create_base_steps(platform)
    steps.append("The weather is now clear!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    return AssistResponse(
        spoken_summary="I'll clear the weather!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_weather_rain(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle weather rain request."""
    command = "/weather rain"
    
    steps = _create_base_steps(platform)
    steps.append("It's now raining!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    return AssistResponse(
        spoken_summary="I'll make it rain!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_weather_thunder(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle weather thunder request."""
    command = "/weather thunder"
    
    steps = _create_base_steps(platform)
    steps.append("There's now a thunderstorm!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    return AssistResponse(
        spoken_summary="I'll start a thunderstorm!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_difficulty(platform: str, mode: str, cheats: bool, level: str) -> AssistResponse:
    """Handle difficulty change request."""
    command = f"/difficulty {level}"
    
    steps = _create_base_steps(platform)
    steps.append(f"The difficulty is now {level}!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    return AssistResponse(
        spoken_summary=f"I'll set the difficulty to {level}!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_keep_inventory(platform: str, mode: str, cheats: bool, keep: bool) -> AssistResponse:
    """Handle keep inventory gamerule request."""
    if platform == "bedrock":
        command = f"/gamerule keepinventory {'true' if keep else 'false'}"
    else:
        command = f"/gamerule keepInventory {'true' if keep else 'false'}"
    
    steps = _create_base_steps(platform)
    steps.append("Your inventory setting has changed!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
    
    spoken = f"I'll {'keep' if keep else 'stop keeping'} your items when you die!" if keep else "I'll turn off keep inventory!"
    
    return AssistResponse(
        spoken_summary=spoken,
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_locate_village(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle locate village request."""
    command = "/locate structure village"
    
    steps = _create_base_steps(platform)
    steps.append("Look at the chat - it will show you where the village is!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("In survival mode, you can explore to find villages naturally!")
    
    return AssistResponse(
        spoken_summary="I'll help you find a village!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_locate_stronghold(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle locate stronghold request."""
    command = "/locate structure stronghold"
    
    steps = _create_base_steps(platform)
    steps.append("Look at the chat - it will show you where the stronghold is!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("In survival mode, you can use an Eye of Ender to find strongholds!")
    
    return AssistResponse(
        spoken_summary="I'll help you find a stronghold!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_summon_horse(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle summon horse request."""
    if platform == "bedrock":
        command = "/summon horse"
    else:
        command = "/summon minecraft:horse"
    
    steps = _create_base_steps(platform)
    steps.append("A horse will appear right in front of you!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("In survival mode, you can find horses in plains/savanna and tame by riding until hearts appear!")
    
    return AssistResponse(
        spoken_summary="I'll summon a horse for you!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_summon_wolf(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle summon wolf request."""
    if platform == "bedrock":
        command = "/summon wolf"
    else:
        command = "/summon minecraft:wolf"
    
    steps = _create_base_steps(platform)
    steps.append("A wolf will appear right in front of you!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("In survival mode, you can find wolves in forests/taiga and feed them bones to tame!")
    
    return AssistResponse(
        spoken_summary="I'll summon a wolf for you!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_summon_creeper(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle summon creeper request."""
    if platform == "bedrock":
        command = "/summon creeper"
    else:
        command = "/summon minecraft:creeper"
    
    steps = _create_base_steps(platform)
    steps.append("A creeper will appear right in front of you!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("Creepers can explode—be careful!")
    
    return AssistResponse(
        spoken_summary="I'll summon a creeper for you!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _handle_get_command_block(platform: str, mode: str, cheats: bool) -> AssistResponse:
    """Handle get command block request."""
    if platform == "bedrock":
        command = "/give @p command_block 1"
    else:
        command = "/give @p minecraft:command_block 1"
    
    steps = _create_base_steps(platform)
    steps.append("Check your inventory - you should see a command block!")
    
    notes = []
    if not cheats:
        notes.append("Cheats must be ON to use commands.")
        notes.append("Command blocks work best in Creative mode.")
    
    return AssistResponse(
        spoken_summary="I'll give you a command block!",
        steps=steps,
        commands=[command],
        questions=["Do you want to turn Cheats ON?"] if not cheats else [],
        notes=notes,
        images=[],
    )


def _load_dynamic_recipes() -> List[Dict[str, Any]]:
    """Load dynamic recipes from file."""
    dynamic_path = Path(settings.dynamic_recipes_path)
    if not dynamic_path.exists():
        return []
    
    try:
        with open(dynamic_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("recipes", [])
    except Exception as e:
        logger.error(f"Failed to load dynamic recipes: {e}")
        return []


def _reload_recipes():
    """Reload recipes (static + dynamic) into registry."""
    # This function is called on startup
    # Dynamic recipes are loaded via _load_dynamic_recipes() when needed
    pass


# Global instance for backward compatibility
class RecipeLibrary:
    """Backward compatibility wrapper."""
    
    def match_recipe(
        self,
        text: str,
        platform: str = "bedrock",
        mode: str = "survival",
        cheats: bool = False
    ) -> Optional[AssistResponse]:
        """Try to match and apply a recipe."""
        return apply_recipe(text, platform, mode, cheats)


recipe_library = RecipeLibrary()
