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


class ShipSlot(Enum):
	CHASSIS_BASE = auto()
	CHASSIS_EXTENSION = auto()

	ARMOR_ARMORPLATING = auto()

	WEAPON_KINETIC_BASE = auto()


class ShipItem(Item):
	def __init__(self, name: str, slotType: ShipSlot, formFactor: str):
		super().__init__(name, unique=True)
		self.modifiers: list[Modifier] = []
		self.slotType = slotType
		self.formFactor = formFactor
		self.slots = []

	def AddSlot(self, name: str, slotType: ShipSlot, formFactor: str, required: bool = False):
		for slot in self.slots:
			if name == slot["name"]:
				raise ValueError(f"Duplicate slot name \"{name}\" in Ship Item \"{self.name}\"")
		self.slots.append({
			"name": name,
			"slotType": slotType,
			"formFactor": formFactor,
			"required": required
		})


class WeaponItem(ShipItem):
	def __init__(self, name: str, slotType: ShipSlot, formFactor: str):
		super().__init__(name, slotType, formFactor)


class KineticWeaponItem(WeaponItem):
	def __init__(self, name: str, formFactor: str):
		super().__init__(name, ShipSlot.WEAPON_KINETIC_BASE, formFactor)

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
	defaultMass = Modifier(ShipSheetStat.MASS, offset=100.0)
	defaultMass.BonusAddPercentage(20.0)