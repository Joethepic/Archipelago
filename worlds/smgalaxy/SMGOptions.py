from dataclasses import dataclass
from typing import Dict, Any


from Options import Choice, Range, PerGameCommonOptions, OptionSet, Toggle, OptionCounter, OptionDict, OptionGroup, \
    DeathLinkMixin, random_weighted_range, OptionError, _RANDOM_OPTS


class RandomOptionCounter(OptionCounter):
    """OptionCounter whose values also accept Range text: random, random-high, random-range-5-20, random-low, etc."""

    def __init__(self, value: dict[str, Any]) -> None:
        random_dict: dict = {}
        for key, amt in value.items():
            if isinstance(amt, int):
                random_dict[key] = amt

            elif isinstance(amt, str):
                # Since Range Objects hardcode range start and range end, I cannot just call Random.from_text, so
                #   enjoy 4am Jake being pissed and instead re-making this code here just to make option counters random.

                parsed_txt = str(amt).lower()
                if parsed_txt == "high":
                    random_dict[key] = self.max
                elif parsed_txt == "low":
                    random_dict[key] = self.min
                elif parsed_txt.startswith("random"):
                    if parsed_txt in ["random", "random-low", "random-middle", "random-high"]:
                        random_dict[key] = random_weighted_range(parsed_txt, self.min, self.max)
                        continue

                    if not parsed_txt.startswith("random-range-"):
                        raise OptionError(f"Invalid value provided for option {self.__class__.__name__}. You must "
                            f"provide either an integer directly or a valid range option, such as {"; ".join(_RANDOM_OPTS)}")

                    # Get the users random min, max to pass directly to random_weighted_range
                    random_parts: list = parsed_txt.split("-")
                    user_min, user_max = int(random_parts[-2]), int(random_parts[-1])
                    if user_min < self.min:
                        raise OptionError(f"{user_min} is lower than minimum {self.min} "
                            f"for option {self.__class__.__name__}")
                    elif user_max > self.max:
                        raise OptionError(f"{user_max} is higher than maximum {self.max} "
                            f"for option {self.__class__.__name__}")
                    elif user_min > user_max:
                        raise OptionError(f"Range value for max {user_max} cannot be higher than Range value "
                            f"for min {user_min} for option {self.__class__.__name__}")

                    self.min = user_min
                    self.max = user_max
                    print(f"{self.__class__.__name__}; {key}; {user_min}; {user_max}")

                    # Since random_weighted_range has multiple "modes", I split to make the mode tage basically
                    random_mode: str = "random"
                    random_tag = random_parts[2] if random_parts[2] in ["low", "middle", "high"] else random_mode
                    if random_tag != random_mode:
                        random_mode = f"random-{random_tag}"
                    random_dict[key] = random_weighted_range(random_mode, self.min, self.max)

            else:
                raise OptionError(f"Invalid value provided for option {self.__class__.__name__}. You must provide "
                    f"either an integer directly or a valid range option, such as {"; ".join(_RANDOM_OPTS)}")

        super().__init__(random_dict)


class GalaxyShuffle(OptionSet):
    """
    Determine what kinds of galaxies should be added to the shuffle pool. Leave empty to disable shuffling

    Full: Any galaxy in any galaxy position

    Dome Majors: Add Major galaxies to shuffle pool

    Dome Minors: Add Minor galaxies to shuffle pool

    Observatory Specials: Add Direct from Observatory galaxies to shuffle pool, such as Trials or Hungry Luma galaxies

    Bosses: Add Boss galaxies to shuffle pool
    """
    display_name = "Galaxy Shuffle"
    internal_name = "galaxy_shuffle"
    valid_keys = {"Full", "Dome Majors", "Dome Minors", "Observatory Specials", "Bosses"}

class GalaxyShuffleType(Choice):
    """
    Choose how galaxies are shuffled between slots. Does nothing if no galaxies are randomized

    By Type - Galaxies will only be shuffled between slots of the same kind. Major galaxies on major galaxies,
    Boss galaxies on Boss galaxies, Observatory Galaxies on observatory galaxies

    Major Separately - Major galaxies will only be shuffled among themselves, but all other galaxies can go anywhere

    Full - Any galaxy can go on any Galaxy slot
    """
    display_name = "Galaxy Shuffle Type"
    internal_name = "galaxy_shuffle_type"
    option_By_Type = 0
    option_Major_Separate = 1
    option_Full = 2

class ShuffleDomes(Toggle):
    """
    Shuffle Dome entrances
    """
    display_name = "Dome Shuffle"
    internal_name = "dome_shuffle"

# this defines the enable_purple_coin_stars setting 
class EnablePurpleCoinStars(Toggle):
    """
    Add Purple Coin star locations. These will turn Purple Coin stars into locations, accessible before Final Bowser. If
    this option is off, Purple Coin stars will give nothing when completed.
    """
    display_name = "Enable Purple Coin Stars"
    internal_name = "enable_purple_coin_stars"
    slot_req = True

# this allows players to pick their own star count to finish the game. 
class StarstoFinish(Range):
    """
    This will set the number of stars required to reach the center of the universe.
    This will be capped at 103 stars if extra locations are not enabled.
    """
    display_name = "Stars to finish"
    internal_name = "stars_to_finish"
    range_start = 25
    range_end = 119
    default = 60

class Dome1Offsets(RandomOptionCounter):
    """
    Set the star requirements for each galaxy in the Dome 1, which is the Terrace in vanilla.
    Each number corresponds to how many more stars are needed than the last orbit,
    and will be capped based on an estimated number of available locations
    The first orbit in Dome 1 will always have no star requirement.

    These are based on each orbit in the dome, in case levels are shuffled. First Orbit is excluded, to ensure you have
    at least one world to start.

    You are allowed to use the various random options directly next to the offset you want to be random, instead of a number
    Example:
        "Second Orbit": random
        "Second Orbit": random-range-1-8
    The range is between 0 and 8
    """
    display_name = "Dome 1 Access"
    internal_name = "dome_one_counts"
    min = 0
    max = 8
    valid_keys = ["Second Orbit", "Third Orbit", "Fourth Orbit", "Fifth Orbit"]
    default = {
        "Second Orbit": 0,
        "Third Orbit": 0,
        "Fourth Orbit": 0,
        "Fifth Orbit": 0
    }


class Dome2Offsets(RandomOptionCounter):
    """
    Set the star requirements for each galaxy in the Dome 2, which is the Fountain in vanilla.
    Each number corresponds to how many more stars are needed than the last orbit,
    and will be capped based on an estimated number of available locations

    These are based on each orbit in the dome, in case levels are shuffled.
    You are allowed to use the various random options directly next to the offset you want to be random, instead of a number
    Example:
        "First Orbit": random
        "First Orbit": random-range-1-10
    The range is between 0 and 10
    """
    display_name = "Dome 2 Access"
    internal_name = "dome_two_counts"
    min = 0
    max = 10
    valid_keys = ["First Orbit", "Second Orbit", "Third Orbit", "Fourth Orbit", "Fifth Orbit"]
    default = {
        "First Orbit": 0,
        "Second Orbit": 0,
        "Third Orbit": 0,
        "Fourth Orbit": 0,
        "Fifth Orbit": 0
    }

class Dome3Offsets(RandomOptionCounter):
    """
    Set the star requirements for each galaxy in the Dome 3, which is the Kitchen in vanilla.
    Each number corresponds to how many more stars are needed than the last orbit,
    and will be capped based on an estimated number of available locations

    These are based on each orbit in the dome, in case levels are shuffled.
    You are allowed to use the various random options directly next to the offset you want to be random, instead of a number
    Example:
        "First Orbit": random
        "First Orbit": random-range-1-10
    The range is between 0 and 10
    """
    display_name = "Dome 3 Access"
    internal_name = "dome_three_counts"
    min = 0
    max = 10
    valid_keys = ["First Orbit", "Second Orbit", "Third Orbit", "Fourth Orbit", "Fifth Orbit"]
    default = {
        "First Orbit": 0,
        "Second Orbit": 0,
        "Third Orbit": 0,
        "Fourth Orbit": 0,
        "Fifth Orbit": 0
    }

class Dome4Offsets(RandomOptionCounter):
    """
    Set the star requirements for each galaxy in the Dome 4, which is the Bedroom in vanilla.
    Each number corresponds to how many more stars are needed than the last orbit,
    and will be capped based on an estimated number of available locations

    These are based on each orbit in the dome, in case levels are shuffled.
    You are allowed to use the various random options directly next to the offset you want to be random, instead of a number
    Example:
        "First Orbit": random
        "First Orbit": random-range-1-10
    The range is between 0 and 10
    """
    display_name = "Dome 4 Access"
    internal_name = "dome_four_counts"
    min = 0
    max = 10
    valid_keys = ["First Orbit", "Second Orbit", "Third Orbit", "Fourth Orbit", "Fifth Orbit"]
    default = {
        "First Orbit": 0,
        "Second Orbit": 0,
        "Third Orbit": 0,
        "Fourth Orbit": 0,
        "Fifth Orbit": 0
    }

class Dome5Offsets(RandomOptionCounter):
    """
    Set the star requirements for each galaxy in the Dome 5, which is the Engine Room in vanilla.
    Each number corresponds to how many more stars are needed than the last orbit,
    and will be capped based on an estimated number of available locations

    These are based on each orbit in the dome, in case levels are shuffled.
    You are allowed to use the various random options directly next to the offset you want to be random, instead of a number
    Example:
        "First Orbit": random
        "First Orbit": random-range-1-10
    The range is between 0 and 10
    """
    display_name = "Dome 5 Access"
    internal_name = "dome_five_counts"
    min = 0
    max = 10
    valid_keys = ["First Orbit", "Second Orbit", "Third Orbit", "Fourth Orbit", "Fifth Orbit"]
    default = {
        "First Orbit": 0,
        "Second Orbit": 0,
        "Third Orbit": 0,
        "Fourth Orbit": 0,
        "Fifth Orbit": 0
    }

class Dome6Offsets(RandomOptionCounter):
    """
    Set the star requirements for each galaxy in the Dome 6, which is the Garden in vanilla.
    Each number corresponds to how many more stars are needed than the last orbit,
    and will be capped based on an estimated number of available locations

    These are based on each orbit in the dome, in case levels are shuffled.
    You are allowed to use the various random options directly next to the offset you want to be random, instead of a number
    Example:
        "First Orbit": random
        "First Orbit": random-range-1-20
    The range is between 0 and 20
    """
    display_name = "Dome 6 Access"
    internal_name = "dome_six_counts"
    min = 0
    max = 20
    valid_keys = ["First Orbit", "Second Orbit", "Third Orbit", "Fourth Orbit"]
    default = {
        "First Orbit": 0,
        "Second Orbit": 0,
        "Third Orbit": 0,
        "Fourth Orbit": 0
    }


class MarioColors(OptionDict):
    """
    Choose new colors for part of Mario's Outfit! (These will also be applied to Luigi)
    4 pieces are changeable: 'Hat' , 'Overalls', 'Shoes', 'Gloves'

    The following predetermined colors are available:
    "Red", "Orange", "Yellow", "Green", "Blue", "Purple", "Black", "Brown", "White", "Pink", "Gray"

    Putting Random with any color will set all 4 pieces to a random color. If a piece of clothing is missing from the option,
    a random color will be chosen for it. (example Random: Green)
    If a given piece of clothing does not have a valid value or is not included at all, one will be chosen for you.
    Invalid colors other than the ones above will turn into a random color.
    """
    display_name = "Mario Colors"
    internal_name = "mario_colors"
    valid_keys = ["Hat", "Overalls", "Shoes", "Gloves", "Random"]
    valid_values = ["Red", "Orange", "Yellow", "Green", "Blue", "Purple", "Black", "Brown", "White", "Pink", "Gray"]
    default = {
        "Hat": "Red",
        "Overalls": "Blue",
        "Shoes": "Brown",
        "Gloves": "White"
    }
    slot_req = False

class HideGalaxy(Choice):
    """
    Choose Galaxy visibility in domes

    Visible - All galaxies will have a shadow silhouette represent the galaxy present and show star count required to open

    Hide Minors - Minor Galaxies will appear as question mark blocks until opened for the first time. Majors will still
        show a galaxy silhouette but minors will not show the star count required to open them.

    Hide All - All Galaxies will appear as question mark blocks until opened for the first time. Neither will show how
        many stars are required to open the galaxy.
    """
    display_name = "Hide Galaxy"
    internal_name = "hide_galaxy"
    default = 1
    option_Visible = 0
    option_Hide_Minors = 1
    option_Hide_All = 2
    slot_req = False

class StarColors(Choice):
    """
    Vanilla = All stars in the Star Select menu of a galaxy will start clear and become colored according to item
    classification after clearing the stage.

    Colored = Each star in the Star Select screen will be colored according to the classification of
    the item on that star location. After it has been collected, the star will be clear

    Hide Traps = As Colored, but traps are disguised as other types of items
    """
    display_name = "Star Colors"
    internal_name = "star_colors"
    option_Vanilla = 0
    option_Colored = 1
    option_Hide_Traps = 2
    slot_req = False

class ObservatoryLumaBehavior(Choice): #TODO Jake wants to make a custom option type
    """
    Choose how Observatory Lumas' starbit counts are determined.

    Vanilla - The counts remained unchanged from their original values

    Choice - Hungry Luma starbit requirements will be set exactly, using the Starbit Luma Count option.

    By Sphere - Counts are determined by placement in the multiworld, using Gateway Luma as the maximum. All hungry lumas
    logically require access to a Starbit farming area in this option.

    Progressive Values Low - If a value for a hungry luma in Starbit Luma Counts are not higher than the last one, the
    number will be randomly rolled so that it is higher than the last luma. This option primarily enforces that counts are
    always increasing. This is capped at a max of 5000 and does skew towards that

    Progressive Values High - The same as Progressive Counts Low but capped at 9999
    """
    display_name = "Observatory Hungry Luma Behavior"
    internal_name = "observatory_hungry_luma_behavior"
    slot_req = True
    option_Vanilla = 0
    option_Choice = 1
    option_By_Sphere = 2
    option_Progressive_Values_Low = 3
    option_Progressive_Values_High = 4


class ObservatoryLumaCounts(RandomOptionCounter):
    """
    Determine how many star bits are required for each Hungry Luma in the observatory. Maximum is 9999

    You are allowed to use the various random options directly next to the luma you want to be random, instead of a number
    Example:
        "Dome 1 Hungry Luma": random
        "Dome 1 Hungry Luma": random-range-1-500
    The range is between 0 and 9999
    """
    display_name = "Observatory Luma Counts"
    internal_name = "observatory_luma_counts"
    min = 0
    max = 9999
    valid_keys: list[str] = ["Dome 1 Hungry Luma", "Dome 2 Hungry Luma", "Dome 3 Hungry Luma", "Dome 4 Hungry Luma",
                  "Dome 5 Hungry Luma", "Dome 6 Hungry Luma", "Gateway Hungry Luma"]
    default = {
        "Dome 1 Hungry Luma": 400,
        "Dome 2 Hungry Luma": 400,
        "Dome 3 Hungry Luma": 600,
        "Dome 4 Hungry Luma": 800,
        "Dome 5 Hungry Luma": 1000,
        "Dome 6 Hungry Luma": 1600,
        "Gateway Hungry Luma": 1200
    }
    slot_req = True

# this defines all the options.
@dataclass
class SMGOptions(PerGameCommonOptions, DeathLinkMixin):
    enable_purple_coin_stars: EnablePurpleCoinStars
    stars_to_finish: StarstoFinish
    mario_colors: MarioColors
    dome_one_counts: Dome1Offsets
    dome_two_counts: Dome2Offsets
    dome_three_counts: Dome3Offsets
    dome_four_counts: Dome4Offsets
    dome_five_counts: Dome5Offsets
    dome_six_counts: Dome6Offsets
    dome_shuffle: ShuffleDomes
    galaxy_shuffle: GalaxyShuffle
    galaxy_shuffle_type: GalaxyShuffleType
    hide_galaxy: HideGalaxy
    star_colors: StarColors
    observatory_hungry_luma_behavior: ObservatoryLumaBehavior
    observatory_luma_counts: ObservatoryLumaCounts

option_groups = [
    OptionGroup("Extra Locations", [
        EnablePurpleCoinStars,
    ]),
    OptionGroup("Logic Options", [
        StarstoFinish,
        ShuffleDomes,
        GalaxyShuffle,
        GalaxyShuffleType,
    ]),
    OptionGroup("Observatory Luma Behavior", [
        ObservatoryLumaBehavior,
        ObservatoryLumaCounts,
    ]),
    OptionGroup("Dome Offsets", [
       Dome1Offsets,
       Dome2Offsets,
       Dome3Offsets,
       Dome4Offsets,
       Dome5Offsets,
       Dome6Offsets
    ]),
    OptionGroup("Cosmetics", [
        MarioColors,
        StarColors,
        HideGalaxy,
    ]),
]


option_presets: dict[str, dict[str, Any]] = {

}
