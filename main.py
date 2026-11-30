import numpy as np
from numpy import random as ran
from enum import Enum, auto

class KineticWeaponStat(Enum):
	BASE_DAMAGE = auto()
	CRITICAL_DAMAGE = auto()
	CRITICAL_MULTIPLIER = auto()
	JAMMING_CHANCE = auto()
	JAMMING_DURATION = auto()
	FIRE_RATE = auto()


class ShipSheetStat(Enum):
	MAX_SHIELD_POINTS = auto()
	MAX_ARMOR_POINTS = auto()
	MAX_HULL_POINTS = auto()

	HULL_SURFACE_AREA = auto()
	ARMOR_SURFACE_AREA = auto()

	MASS = auto()
	THRUST_FORCE = auto()

	POWER_PRODUCTION = auto()
	POWER_CONSUMPTION = auto()
	POWER_CAPACITY = auto()

	HEAT_PRODUCTION = auto()
	HEAT_CONSUMPTION = auto()
	HEAT_CAPACITY = auto()

	MAX_CARGO_VOLUME = auto()


class Modifier:
	def __init__(self, targetStat: ShipSheetStat | KineticWeaponStat, offset: float = 0.0, bonus: float = 0.0, lifetime: float | None = None):
		self.offset = offset
		self.bonus = bonus
		self.lifetime = lifetime

		self.targetStat = targetStat

	def UpdateTimer(self, amount: float = 0.1) -> bool:
		if self.lifetime is not None:
			self.lifetime -= amount
			if self.lifetime + amount <= 0.0:
				return True
		return False

	def Value(self) -> float:
		"""
		This is different from the value as it's retrieved from the stat.
		:return:
		"""
		return self.offset * (1 + self.bonus)

	def Add(self, value: float):
		self.offset += value

	def AddPercentage(self, percent: float):
		"""
		This changes the value of the offset. BonusAddPercentage() changes the value of the bonus percentage.
		"""
		self.offset += percent / 100.0

	def BonusAddPercentage(self, percent: float):
		self.bonus += percent / 100.0

	def Clone(self):
		return Modifier(targetStat=self.targetStat, offset=self.offset, bonus=self.bonus, lifetime=self.lifetime)


class Stat:
	def __init__(self, minValue: float | None = None, maxValue: float | None = None):
		self.id: int|None = None
		self.offset: float = 0
		self.bonus: float = 0
		self.min = minValue
		self.max = maxValue
		self.modifiers: list[Modifier] = []

	def RefreshFromModifiers(self):
		self.ResetValues()
		for mod in self.modifiers:
			self.offset += mod.offset
			self.bonus += mod.bonus

	def UpdateModifiers(self):
		update = False
		for index, mod in reversed(list(enumerate(self.modifiers))):
			if mod.UpdateTimer():
				self.modifiers.pop(index)
				update = True
		if update:
			self.RefreshFromModifiers()

	def RemoveCountdownModifiers(self):
		"""
		Removes all modifiers with a lifetime. Use at the end of combat.
		"""
		for index, mod in reversed(list(enumerate(self.modifiers))):
			if mod.lifetime is not None:
				self.modifiers.pop(index)

	def Value(self) -> float:
		value = self.offset * (1 + self.bonus)

		if self.max is not None and value > self.max:
			return self.max
		elif self.min is not None and value < self.min:
			return self.min
		else:
			return value

	def ResetValues(self):
		self.offset = 0
		self.bonus = 0

	def ResetModifierList(self):
		self.modifiers.clear()

	def ResetAll(self):
		"""
		Call this before reapplying equipment modifiers.
		:return:
		"""
		self.ResetValues()
		self.ResetModifierList()


class Item:
	def __init__(self, name: str, unique: bool = False):
		self.name = name
		self.amount = 0
		self.unique = unique

	def GetName(self):
		return self.name

	def SetAmount(self, amount: int):
		self.amount = amount

	def GetAmount(self) -> int:
		return self.amount


class ShipItem(Item):
	def __init__(self, name: str, requirements: tuple[str] | tuple = ()):
		super().__init__(name, unique=True)
		self.modifiers: list[Modifier] = []
		self.requirements: list[str] = list(requirements)
		"""
		The requirements this ship items provides to any slot it's attached to.
		"""
		self.slots = []

	def AddSlot(self, name: str, requirements: tuple[str] | tuple = (), required: bool = False) -> int:
		"""
		:param name: The name of the slot as it's displayed.
		:param requirements: The list of requirements in string form that items need to include for installation.
		:param required: If true, the item will need to be installed in order for the parent item to be valid.
		:return: The index the slot is stored in ShipItem.slots
		"""
		"""
		for slot in self.slots:
			if name == slot["name"]:
				raise ValueError(f"Duplicate slot name \"{name}\" in Ship Item \"{self.name}\"")
		"""
		index = len(self.slots)
		self.slots.append({
			"name": name,
			"requirements": requirements,
			"required": required,
			"item": None
		})
		return index

	def AddRequirement(self, requirement: str):
		"""
		"Requirement" in this context refers to the features this ship item makes available to slot requirements. To add requirements to install onto this item, create a slot and add requirements there.
		"""
		self.requirements.append(requirement)

	def GetSlot(self, index: int) -> dict:
		return self.slots[index]

	def CanFitToSlot(self, item: ShipItem, slotIndex: int) -> bool:
		slot = self.GetSlot(slotIndex)
		for requirement in slot["requirements"]:
			if requirement not in item.requirements:
				return False
		return True

	def RequiredSlotsFilled(self) -> bool:
		for slot in self.slots:
			if slot["required"] and slot["item"] is None:
				return False
		return True

	def FitItem(self, item: ShipItem, slotIndex: int):
		slot = self.GetSlot(slotIndex)

		for requirement in slot["requirements"]:
			if requirement not in item.requirements:
				raise ValueError(
					f"Can't fit item \"{item.name}\" to slot \"{slot["name"]}\" in item \"{self.name}\". Missing requirement \"{requirement}\"")
		slot["item"] = item

	def AddModifier(self, mod: Modifier):
		self.modifiers.append(mod)


class WeaponItem(ShipItem):
	def __init__(self, name: str):
		super().__init__(name)


class KineticWeaponItem(WeaponItem):
	def __init__(self, name: str):
		super().__init__(name)

		self.requirements.append("category:Kinetic Weapon")

		self.stats = { stat: Stat() for stat in KineticWeaponStat }

		self.jammed = False
		self.fireCounter = 0
		"""
		Measures how many times the turret fires every 10 in-game turns.
		"""

class ShipSheet:
	def __init__(self, name: str):
		self.name = name

		self.stats = { stat: Stat() for stat in ShipSheetStat }

		self.shieldPoints = 0
		self.armorPoints = 0
		self.hullPoints = 0
		self.powerPoints = 0
		self.heatPoints = 0

		self.requiredSlotsFilled = False
		self.valid = False

		self.equipment: ShipItem | None = None
		self.weapons: list[WeaponItem] = []

	def EquipShipItem(self, shipItem: ShipItem):
		self.equipment = shipItem

	def GetStat(self, statid: ShipSheetStat) -> Stat:
		return self.stats[statid]

	def GetArmorAbsorptionChance(self) -> float:
		max_armor_points = self.GetStat(ShipSheetStat.MAX_ARMOR_POINTS)
		armor_surface_area = self.GetStat(ShipSheetStat.ARMOR_SURFACE_AREA)
		hull_surface_area = self.GetStat(ShipSheetStat.HULL_SURFACE_AREA)

		if max_armor_points.Value() == 0 or hull_surface_area.Value() == 0:
			return 0.0
		return ((self.armorPoints / max_armor_points.Value()) * (armor_surface_area.Value()))/hull_surface_area.Value()

	def GetThrustingAcceleration(self) -> float:
		thrustForce = self.GetStat(ShipSheetStat.THRUST_FORCE)
		mass = self.GetStat(ShipSheetStat.MASS)

		if mass.Value() == 0:
			return 0.0
		else:
			return thrustForce.Value()/mass.Value()

if __name__ == "__main__":
	plating = ShipItem("Basic Armor Plating")
	plating.AddRequirement("category:Armor Plating")
	plating.AddModifier(Modifier(ShipSheetStat.MAX_ARMOR_POINTS, offset=100))
	plating.AddModifier(Modifier(ShipSheetStat.ARMOR_SURFACE_AREA, offset=50))
	for i in range(6):
		boltslot = plating.AddSlot("Bolt", requirements=("category:Bolt","2cm diameter"))
		bolt = ShipItem("2cm Bolt", requirements=("category:Bolt","2cm diameter"))

		plating.FitItem(bolt,boltslot)