"""Simple tests for recipe system."""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.recipes import apply_recipe, match_recipe, parse_item, parse_coords, parse_amount


def test_sample_inputs():
    """Test sample inputs and print responses."""
    test_cases = [
        ("give me diamonds", "bedrock", "survival", True),
        ("tp to 100 64 -20", "bedrock", "survival", True),
        ("make it day", "bedrock", "survival", True),
        ("stop the rain", "bedrock", "survival", True),
        ("find a village", "bedrock", "survival", True),
        ("summon a wolf", "bedrock", "survival", True),
        ("give me 10 diamonds", "java", "creative", True),
        ("teleport to 0 100 0", "java", "survival", False),
    ]
    
    print("=" * 80)
    print("RECIPE SYSTEM TESTS")
    print("=" * 80)
    
    for text, platform, mode, cheats in test_cases:
        print(f"\n{'=' * 80}")
        print(f"Input: '{text}'")
        print(f"Platform: {platform}, Mode: {mode}, Cheats: {cheats}")
        print("-" * 80)
        
        # Test match_recipe
        recipe_id = match_recipe(text)
        print(f"Matched recipe: {recipe_id}")
        
        # Test apply_recipe
        response = apply_recipe(text, platform, mode, cheats)
        if response:
            print(f"Spoken Summary: {response.spoken_summary}")
            print(f"Steps: {response.steps}")
            print(f"Commands: {response.commands}")
            print(f"Questions: {response.questions}")
            print(f"Notes: {response.notes}")
        else:
            print("No recipe matched")
    
    print(f"\n{'=' * 80}")
    print("PARSING TESTS")
    print("=" * 80)
    
    # Test parsing functions
    print("\nparse_item tests:")
    print(f"  'diamonds' (bedrock): {parse_item('diamonds', 'bedrock')}")
    print(f"  'diamonds' (java): {parse_item('diamonds', 'java')}")
    print(f"  'netherite ingot' (bedrock): {parse_item('netherite ingot', 'bedrock')}")
    print(f"  'command block' (java): {parse_item('command block', 'java')}")
    
    print("\nparse_coords tests:")
    print(f"  '100 64 -20': {parse_coords('100 64 -20')}")
    print(f"  'tp to 0 100 0': {parse_coords('tp to 0 100 0')}")
    print(f"  'no coords': {parse_coords('no coords')}")
    
    print("\nparse_amount tests:")
    print(f"  'give me 10 diamonds': {parse_amount('give me 10 diamonds')}")
    print(f"  'give me diamonds': {parse_amount('give me diamonds', default=64)}")
    print(f"  'i want 5': {parse_amount('i want 5')}")
    
    print("\n" + "=" * 80)
    print("All tests completed!")


if __name__ == "__main__":
    test_sample_inputs()

