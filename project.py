from functools import lru_cache
import itertools

import pulp
from collections import Counter

artificer_dice = {
    1: "wrench",
    2: "wrench",
    3: "wrench",
    4: "gear",
    5: "gear",
    6: "bolt"
}

dice_symbols_appearance = {
    "wrench": 3,
    "gear": 2,
    "bolt": 1
}

class Artificer_spell():
    def __init__(self, spell_name = None, spell_req = [], damage = 0, defendable = True, available = 1):
        self.spell_name = spell_name
        self.spell_req = spell_req
        self.damage = damage
        self.defendable = defendable
        self.available = available
        

basic1 = Artificer_spell("basic 1", ["wrench","wrench","wrench"], 3)
basic2 = Artificer_spell("basic 2", ["wrench","wrench","wrench","wrench"], 4)
basic3 = Artificer_spell("basic 3", ["wrench","wrench","wrench","wrench","wrench"], 5)
schematics = Artificer_spell("schematics", ["gear","gear","gear","bolt"], 0)
s_straight = Artificer_spell("small straight", [[1,2,3,4], [2,3,4,5], [3,4,5,6]], 7)
l_straight = Artificer_spell("large straight", [[1,2,3,4,5], [2,3,4,5,6]], 9)
eureka = Artificer_spell("eureka", ["wrench", "wrench", "gear", "gear", "gear"], 7)
overclock = Artificer_spell("overclock", ["bolt", "bolt", "bolt", "bolt"], 6, False)
ultimate = Artificer_spell("ultimate", ["bolt", "bolt", "bolt", "bolt","bolt"], 10, False)

artificer_active_spells = {
    "basic 1": basic1,
    "basic 2": basic2,
    "basic 3": basic3,
    "schematics": schematics,
    "large straight": l_straight,
    "small straight": s_straight,
    "eureka": eureka,
    "overclock": overclock,
    "ultimate": ultimate
}


active_bots = {}

def validate_dice(x):
    x = int(x)
    if x not in range(1,7):
        raise Exception("Invalid dice number")
    return x

def transform_dice(numbers):
    symbols = []
    for n in numbers:
        symbols.append(artificer_dice.get(n))
    return symbols

def list_possible_spells(dice_input, dice_symbols):
    possible_spells = {}
    for spell, object in artificer_active_spells.items():
        match spell:
            case "large straight" | "small straight":
                if dice_input in object.spell_req:
                    possible_spells.update({spell : object})
                else:
                    for sublist in object.spell_req:
                        if all(item in dice_input for item in sublist):
                            possible_spells.update({spell : object})
                            break
            case "basic 1" | "basic 2" | "basic 3":
                if dice_symbols.count("wrench") >= object.spell_req.count("wrench"):
                    possible_spells.update({spell : object})
            case "schematics":
                if dice_symbols.count("gear") >= object.spell_req.count("gear") and dice_symbols.count("bolt") >= object.spell_req.count("bolt"):
                    possible_spells.update({spell : object})
            case "eureka":
                if dice_symbols.count("wrench") == object.spell_req.count("wrench") and dice_symbols.count("gear") == object.spell_req.count("gear"):
                    possible_spells.update({spell : object})
            case "overclock" | "ultimate":
                if dice_symbols.count("bolt") >= object.spell_req.count("bolt"):
                    possible_spells.update({spell : object})
    return possible_spells if possible_spells else None

def max_dmg(possible_spells):
    problem = pulp.LpProblem("max_dmg_spell", pulp.LpMaximize)

    #Variables
    x = {}
    for spell in possible_spells:
        x[spell] = problem.add_variable(f"x{spell}", cat="Binary")

    #Objective function
    problem += pulp.lpSum(object.damage * x[spell] for spell,object in possible_spells.items())
    
    #Constraints
    problem += pulp.lpSum(x[spell] for spell in x) == 1

    problem.solve(pulp.getSolver("COIN_CMD", msg=False))

    #Display
    for spell, object in possible_spells.items():
        if pulp.value(x[spell]) == 1:
            print("The spell that deals most damage is:", spell, "with damage =", object.damage)
            return spell
    return None

@lru_cache(maxsize=None)
def calculate_expected_damage(keep_dice, reroll_dice):
    expected_damage = 0
    total_outcomes = 6 ** len(reroll_dice)
    for outcome in itertools.product(range(1, 7), repeat=len(reroll_dice)):
        new_dice = tuple(sorted(keep_dice + list(outcome)))
        new_dice_symbols = transform_dice(new_dice)
        possible_spells = list_possible_spells(new_dice, new_dice_symbols)
        best_spell = max_dmg(possible_spells) if possible_spells else None
        if best_spell is not None:
            expected_damage += artificer_active_spells[best_spell].damage
    return expected_damage/total_outcomes
    

def best_strategy(dice_input, dice_symbols):
    problem = pulp.LpProblem("best_strategy", pulp.LpMaximize)

    #Variables
    x = { i: pulp.LpVariable(f"reroll_{i}", cat="Binary") for i in range(5) } #Binary variable for each die, 1 if reroll, 0 if keep

    #Objective function
    problem += pulp.lpSum(calculate_expected_damage(tuple(dice_input[i] for i in range(5) if x[i] == 0), tuple(dice_input[i] for i in range(5) if x[i] == 1)) for i in range(5))

    #Constraints
    problem += pulp.lpSum(x[i] for i in range(5)) <= 5



    
def evaluate_reroll(new_dice, current_max_damage):
    new_dice_symbols = transform_dice(new_dice)
    possible_spells = list_possible_spells(new_dice, new_dice_symbols)
    new_best_spell = max_dmg(possible_spells) if possible_spells else None
    return new_best_spell if (new_best_spell != None and artificer_active_spells[new_best_spell].damage > current_max_damage) else None

def completed_spells_percentage(dice_input, dice_symbols):
    keep_dice_dict = {}
    for spell in artificer_active_spells.values():
        keep_dice = []
        if spell.spell_name == "large straight" or spell.spell_name == "small straight":
            for sublist in spell.spell_req:
                list_dice = list((Counter(dice_input) & Counter(sublist)).elements())
                if not keep_dice or len(list_dice) > len(keep_dice[0]):
                    keep_dice = [list_dice]
                elif len(list_dice) == len(keep_dice[0]):
                    keep_dice.append(list_dice)
            percentage = round(len(keep_dice[0])/len(spell.spell_req[0])*100, 2)
        else:
            keep_dice = list((Counter(dice_symbols) & Counter(spell.spell_req)).elements())
            percentage = round(len(keep_dice)/len(spell.spell_req)*100, 2)
        keep_dice_dict.update({spell.spell_name : {"keep_dice" : keep_dice if keep_dice else None, "percentage" : percentage}})
    return keep_dice_dict



file = open("Project/input.txt", "r")
for index, line in enumerate(file, 1):
    print(index, end = ": ")
    dice_input = [validate_dice(x) for x in line.split()]
    if len(dice_input) != 5:
        raise Exception("Number of dice invalid: ", dice_input)
    dice_input.sort()
    dice_symbols = transform_dice(dice_input)
    possible_spells = list_possible_spells(dice_input,dice_symbols)
    print("Possible spells:", list(possible_spells.keys()) if possible_spells else None)
    chosen_spell = max_dmg(possible_spells) if possible_spells else None
    print(completed_spells_percentage(dice_input, dice_symbols))
    if index == 5:
        if chosen_spell is not None:
            print(evaluate_reroll([6,6,6,6,6], artificer_active_spells[chosen_spell].damage))
        else:
            print(evaluate_reroll([6,6,6,6,6], -1))
    if index == 2:
        print(evaluate_reroll([2,5,4,3,1], -1))
    

file.close()


    
