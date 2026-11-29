from enum import Enum, auto

class Item:
	def __init__(self, name: str):
		self.name = name
		self.amount = 0

	def GetName(self):
		return self.name

	def SetAmount(self, amount: int):
		self.amount = amount

	def GetAmount(self) -> int:
		return self.amount


class UniqueItem(Item):
	def __init__(self, name: str):
		super().__init__(name)
		self.amount = 1


class ShipSlot(Enum):
	CHASSIS_BASE = auto()
	CHASSIS_EXTENSION = auto()

	WEAPON_KINETIC = auto()


class ShipItem(UniqueItem):
	def __init__(self, name: str, slotType: ShipSlot):
		super().__init__(name)
		self.modifiers: list[str] = []
		self.slotType = slotType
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
	def __init__(self, name: str, slotType: ShipSlot):
		super().__init__(name, slotType)


class KineticWeaponItem(WeaponItem):
	def __init__(self, name: str,
						baseDamage: float,
						criticalChance: float,
						criticalMultiplier: float,
						jammingChance: float,
						jammingDuration: int,
						fireRate: float):
		super().__init__(name, ShipSlot.WEAPON_KINETIC)
		self.baseDamage = baseDamage
		self.criticalChance = criticalChance
		self.criticalMultiplier = criticalMultiplier
		self.jammingChance = jammingChance
		self.jammingDuration = jammingDuration
		self.fireRate = fireRate



class Stat:
	def __init__(self, value: float = 0, minValue: float | None = None, maxValue: float | None = None):
		self.base_value: float = value # this might not be used
		self.offset: float = 0
		self.bonus: float = 0
		self.min = minValue
		self.max = maxValue

	def SetBase(self, value: float):
		self.base_value = value

	def GetInt(self) -> int:
		return int(self.GetFloat())

	def GetFloat(self) -> float:
		value = (self.base_value + self.offset) * (1 + self.bonus)

		if self.max is not None and value > self.max:
			return self.max
		elif self.min is not None and value < self.min:
			return self.min
		else:
			return value

	def Add(self, value: float):
		self.offset += value

	def AddPercentage(self, percent: float):
		self.offset += percent / 100.0

	def BonusAddPercentage(self, percent: float):
		self.bonus += percent / 100.0

	def ResetModifiers(self):
		self.offset = 0
		self.bonus = 0

class ShipSheet:
	def __init__(self, name: str):
		self.name = name

		self.maxShieldPoints = Stat()
		self.shieldPoints = 0

		self.maxArmorPoints = Stat()
		self.armorPoints = 0

		self.maxHullPoints = Stat()
		self.hullPoints = 0

		self.hullSurfaceArea = Stat()
		self.armorSurfaceArea = Stat()
		self.armorAbsorptionChance = Stat(0.00, minValue=0.0, maxValue=1.0) #((self.armorPoints/self.maxArmorPoints)*self.armorSurfaceArea)/self.hullSurfaceArea

		self.mass = Stat()
		self.thrustingForce = Stat()
		self.thrustingAcceleration = Stat()

		self.powerGeneration = Stat()
		self.powerConsumption = Stat()
		self.powerCapacity = Stat()
		self.powerPoints = 0

		self.heatProduction = Stat()
		self.heatDissipation = Stat()
		self.heatPoints = 0

		self.cargoVolume = Stat()

		self.module: ShipItem | None = None
		self.weapons = []

	def AddKineticWeapon(self,
						 baseDamage: float,
						 criticalChance: float,
						 criticalMultiplier: float,
						 jammingChance: float,
						 jammingDuration: int,
						 fireRate: float):
		self.weapons.append({
			"type": "kinetic",
			"baseDamage": baseDamage,
			"criticalChance": criticalChance,
			"criticalMultiplier": criticalMultiplier,
			"jammingChance": jammingChance,
			"jammingDuration": jammingDuration,
			"fireDelay": 10.0 / fireRate,
			"fireTimer": 0
		})