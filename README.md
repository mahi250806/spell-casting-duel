Spell Casting Duel - Detailed Explanation
Game Concept
A real-time combat game where you (the player) and an AI opponent cast spells at each other in a 2D arena. The twist: spells are created dynamically by combining elements and modifiers, and the AI learns which spell combinations are most effective using a genetic algorithm.

Core Mechanics
1. Spell System (No Grids)
Spells are created by combining:

Elements: Fire, Ice, Lightning
Modifiers: Speed (slow/fast), Size (small/large), Duration (short/long)

Example spells:

"Fast Small Fire" - quick projectile, low damage, hard to dodge
"Slow Large Ice" - slow moving, freezes you, easy to see coming
"Medium Lightning" - bounces around the arena

2. Player Mechanics

Health bar at the bottom
Cast spells by selecting element + modifier (simple menu or hotkeys)
Movement: WASD or arrow keys to dodge incoming spells
Spell cooldown: Can't spam spells

3. AI Mechanics

AI moves to dodge your spells using simple steering behavior
AI casts spells it learns from a genetic algorithm
Genetic Algorithm: After each duel, AI evolves better spell combinations based on which ones hit you most

4. Spell Physics

Spells move in parabolic arcs or straight lines (not grid-based)
Collision detection: If spell touches you, you take damage
Visual effects: Fire = red, Ice = blue, Lightning = yellow
