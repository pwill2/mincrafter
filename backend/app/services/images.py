"""Image service for Minecraft items/mobs."""
from typing import Optional, List
from ..models.schemas import ImageItem

# Trusted domain for images
MINECRAFT_WIKI_BASE = "https://minecraft.wiki/images"


class ImageService:
    """Service for finding Minecraft item/mob images."""
    
    def __init__(self):
        # Curated mapping of common items/mobs to Minecraft Wiki image URLs
        # In production, you might want to use an API or more comprehensive mapping
        self.image_map: dict[str, str] = {
            # Items
            "diamond": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Diamond_JE3_BE3.png/150px-Diamond_JE3_BE3.png",
            "diamond_sword": f"{MINECRAFT_WIKI_BASE}/thumb/6/6a/Diamond_Sword_JE3_BE3.png/150px-Diamond_Sword_JE3_BE3.png",
            "diamond_pickaxe": f"{MINECRAFT_WIKI_BASE}/thumb/9/9c/Diamond_Pickaxe_JE3_BE3.png/150px-Diamond_Pickaxe_JE3_BE3.png",
            "diamond_axe": f"{MINECRAFT_WIKI_BASE}/thumb/6/6f/Diamond_Axe_JE3_BE3.png/150px-Diamond_Axe_JE3_BE3.png",
            "diamond_shovel": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Diamond_Shovel_JE3_BE3.png/150px-Diamond_Shovel_JE3_BE3.png",
            "bow": f"{MINECRAFT_WIKI_BASE}/thumb/6/6f/Bow_JE2_BE2.png/150px-Bow_JE2_BE2.png",
            "arrow": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Arrow_JE2_BE2.png/150px-Arrow_JE2_BE2.png",
            "torch": f"{MINECRAFT_WIKI_BASE}/thumb/0/0f/Torch_JE4_BE2.png/150px-Torch_JE4_BE2.png",
            "apple": f"{MINECRAFT_WIKI_BASE}/thumb/0/0f/Apple_JE3_BE3.png/150px-Apple_JE3_BE3.png",
            "cooked_beef": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Cooked_Beef_JE3_BE3.png/150px-Cooked_Beef_JE3_BE3.png",
            
            # Mobs
            "creeper": f"{MINECRAFT_WIKI_BASE}/thumb/3/3f/Creeper_JE3_BE3.png/150px-Creeper_JE3_BE3.png",
            "zombie": f"{MINECRAFT_WIKI_BASE}/thumb/6/6f/Zombie_JE3_BE3.png/150px-Zombie_JE3_BE3.png",
            "skeleton": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Skeleton_JE3_BE3.png/150px-Skeleton_JE3_BE3.png",
            "spider": f"{MINECRAFT_WIKI_BASE}/thumb/0/0f/Spider_JE3_BE3.png/150px-Spider_JE3_BE3.png",
            "cow": f"{MINECRAFT_WIKI_BASE}/thumb/6/6f/Cow_JE3_BE3.png/150px-Cow_JE3_BE3.png",
            "pig": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Pig_JE3_BE3.png/150px-Pig_JE3_BE3.png",
            "chicken": f"{MINECRAFT_WIKI_BASE}/thumb/0/0f/Chicken_JE3_BE3.png/150px-Chicken_JE3_BE3.png",
            "sheep": f"{MINECRAFT_WIKI_BASE}/thumb/6/6f/Sheep_JE3_BE3.png/150px-Sheep_JE3_BE3.png",
            "horse": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Horse_JE3_BE3.png/150px-Horse_JE3_BE3.png",
            "wolf": f"{MINECRAFT_WIKI_BASE}/thumb/0/0f/Wolf_JE3_BE3.png/150px-Wolf_JE3_BE3.png",
            "cat": f"{MINECRAFT_WIKI_BASE}/thumb/6/6f/Cat_JE3_BE3.png/150px-Cat_JE3_BE3.png",
            
            # Blocks
            "diamond_block": f"{MINECRAFT_WIKI_BASE}/thumb/9/9f/Diamond_Block_JE3_BE3.png/150px-Diamond_Block_JE3_BE3.png",
            "command_block": f"{MINECRAFT_WIKI_BASE}/thumb/0/0f/Command_Block_JE3_BE3.png/150px-Command_Block_JE3_BE3.png",
        }
    
    def find_images(self, text: str, commands: List[str]) -> Optional[List[ImageItem]]:
        """Find relevant images based on text and commands."""
        images = []
        text_lower = text.lower()
        
        # Check text for item/mob mentions
        for key, url in self.image_map.items():
            if key in text_lower or key.replace("_", " ") in text_lower:
                title = key.replace("_", " ").title()
                images.append(ImageItem(title=title, url=url))
        
        # Check commands for item/mob mentions
        for command in commands:
            command_lower = command.lower()
            for key, url in self.image_map.items():
                if key in command_lower:
                    title = key.replace("_", " ").title()
                    # Avoid duplicates
                    if not any(img.title == title for img in images):
                        images.append(ImageItem(title=title, url=url))
        
        return images if images else None


# Global instance
image_service = ImageService()

