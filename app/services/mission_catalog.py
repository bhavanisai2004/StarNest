"""Canonical planetary environment catalog, difficulty profiles, and mission templates."""

from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class EnvironmentProfile:
    """Immutable mission planning profile for a supported planetary environment."""

    objectives: tuple[str, ...]
    hazards: tuple[str, ...]
    challenges: tuple[str, ...]
    precautions: tuple[str, ...]


@dataclass(frozen=True)
class DifficultyProfile:
    """Immutable challenge intensity profile for a mission difficulty level (1-5)."""

    label: str
    operational_pressure: str
    tactical_modifiers: tuple[str, ...]


SUPPORTED_ENVIRONMENTS: tuple[str, ...] = (
    "desert",
    "ice field",
    "volcanic terrain",
    "rocky terrain",
    "alien forest",
)

MIN_DIFFICULTY: int = 1
MAX_DIFFICULTY: int = 5

REQUIRED_DESERT_L3_OBJECTIVE: str = "rescue the stranded rover"

ENVIRONMENT_CATALOG: MappingProxyType[str, EnvironmentProfile] = MappingProxyType(
    {
        "desert": EnvironmentProfile(
            objectives=(
                "rescue the stranded rover",
                "recover buried solar relay telemetry",
                "chart shifting dune aquifers",
                "deploy an automated sandstorm weather beacon",
            ),
            hazards=(
                "blinding silica dust storms",
                "extreme midday thermal spikes",
                "unstable dune sinkholes",
                "electrostatic sand abrasion",
            ),
            challenges=(
                "navigating iron-rich dunes that disrupt magnetic compasses",
                "maintaining rover coolant pressure under relentless heat",
                "locating faint transponder pings beneath wind-blown drifts",
            ),
            precautions=(
                "equip triple-sealed dust filters and thermal shielding",
                "schedule surface traverses outside peak solar zenith",
                "deploy laser-reflective breadcrumb markers every two kilometers",
            ),
        ),
        "ice field": EnvironmentProfile(
            objectives=(
                "extract deep-core cryosphere samples",
                "restore an iced-over orbital uplink dish",
                "map sub-glacial fissure networks",
                "deploy thermal seismic probes across the shelf",
            ),
            hazards=(
                "concealed glacial crevasses",
                "flash-freezing cryo-gale gusts",
                "brittle ice-bridge collapses",
                "whiteout visibility drops",
            ),
            challenges=(
                "anchoring survey rigs on slick, fracturing permafrost",
                "preventing actuator lockup in sub-zero brine fog",
                "distinguishing solid ice sheets from hollow vapor pockets",
            ),
            precautions=(
                "activate heated suit joints and ground-penetrating radar",
                "tether crew members across every unverified snow bridge",
                "carry high-density battery warmers for emergency extraction",
            ),
        ),
        "volcanic terrain": EnvironmentProfile(
            objectives=(
                "collect fresh basaltic mineral cores",
                "stabilize a geothermal vent monitoring station",
                "recover heat-shielded drone telemetry pods",
                "survey active magma-tube pressure vents",
            ),
            hazards=(
                "unpredictable pyroclastic ash bursts",
                "superheated sulfur gas plumes",
                "razor-sharp obsidian crust fractures",
                "sudden lava-tube ceiling collapses",
            ),
            challenges=(
                "interpreting seismic tremors amid constant tectonic rumble",
                "routing heavy equipment around molten fissure overflows",
                "keeping optical sensors clear of corrosive ash fallout",
            ),
            precautions=(
                "wear aluminized proximity suits and closed-cycle respirators",
                "monitor real-time infrared ground-heat telemetry continuously",
                "maintain an unobstructed uphill evacuation corridor",
            ),
        ),
        "rocky terrain": EnvironmentProfile(
            objectives=(
                "retrieve ore samples from the impact escarpment",
                "install a high-elevation communications repeater",
                "inspect a damaged autonomous drilling rig",
                "survey ancient sedimentary canyon strata",
            ),
            hazards=(
                "loose scree landslides on steep inclines",
                "jagged boulder fields that shred wheel treads",
                "unmapped canyon drop-offs in low light",
                "micro-meteorite ricochet zones along exposed ridges",
            ),
            challenges=(
                "hauling heavy anchor gear up fractured cliff faces",
                "maintaining line-of-sight radio links inside deep gorges",
                "stabilizing sampling tripods on uneven talus slopes",
            ),
            precautions=(
                "use reinforced grip treads and multi-point climbing anchors",
                "deploy temporary cliff-rim relay drones before descent",
                "inspect harness lines and boot seals after every ascent",
            ),
        ),
        "alien forest": EnvironmentProfile(
            objectives=(
                "catalog bioluminescent canopy flora",
                "recover a drifting atmospheric research balloon",
                "sample symbiotic root-network microbes",
                "establish a non-invasive acoustic wildlife relay",
            ),
            hazards=(
                "dense neuro-irritant spore clouds",
                "tangled carnivorous vine snares",
                "electromagnetic interference from towering mega-flora",
                "disorienting mist across bioluminescent thickets",
            ),
            challenges=(
                "filtering biological noise from short-range scanner returns",
                "crossing suspended root bridges without disturbing native fauna",
                "preserving sterile containment seals inside humid undergrowth",
            ),
            precautions=(
                "maintain positive-pressure bio-suits with HEPA spore scrubbers",
                "rely on inertial dead-reckoning when canopy signals degrade",
                "carry emergency containment flares and ultrasonic deterrents",
            ),
        ),
    }
)

DIFFICULTY_PROFILES: MappingProxyType[int, DifficultyProfile] = MappingProxyType(
    {
        1: DifficultyProfile(
            label="routine reconnaissance",
            operational_pressure="calm atmospheric windows and predictable surface telemetry",
            tactical_modifiers=(
                "operating under baseline single-squad protocols",
                "with ample reserve margins and clear orbital comms",
            ),
        ),
        2: DifficultyProfile(
            label="guarded expedition",
            operational_pressure="moderate sensor interference and localized terrain shifts",
            tactical_modifiers=(
                "requiring periodic checkpoint verification and backup battery packs",
                "with scheduled telemetry check-ins across staggered waypoints",
            ),
        ),
        3: DifficultyProfile(
            label="high-risk operation",
            operational_pressure="severe environmental strain and a tightening extraction window",
            tactical_modifiers=(
                "demanding dual-system redundancy and disciplined pace control",
                "under degraded long-range communications and strict resource limits",
            ),
        ),
        4: DifficultyProfile(
            label="critical response",
            operational_pressure="rapidly escalating surface hazards and minimal margin for error",
            tactical_modifiers=(
                "requiring continuous hazard triage and staged emergency extraction rigs",
                "under heavy telemetry blackout risk and accelerated suit wear",
            ),
        ),
        5: DifficultyProfile(
            label="extreme survival deployment",
            operational_pressure="near-catastrophic conditions and zero-margin life-support demand",
            tactical_modifiers=(
                "requiring autonomous failover protocols and immediate abort readiness",
                "against relentless environmental hostility and strict mission time-boxing",
            ),
        ),
    }
)

MISSION_TEMPLATES: tuple[str, ...] = (
    (
        "Expedition dispatch to the {environment} sector: primary objective is to {objective} "
        "while confronting level {difficulty} challenges ({difficulty_label}) marked by "
        "{operational_pressure}. Crews must overcome {env_challenge} amid {hazard}, "
        "{tactical_modifier}. Mission protocol: {precaution}."
    ),
    (
        "Mission brief [{environment} | level {difficulty} challenges]: command directs the "
        "landing team to {objective} under {difficulty_label} conditions "
        "({operational_pressure}). Field units should anticipate {hazard} and focus on "
        "{env_challenge}, {tactical_modifier}. Safety directive: {precaution}."
    ),
    (
        "StarNest planetary tasking for {environment}: execute a sortie under {difficulty_label} "
        "parameters to {objective}, prepared for level {difficulty} challenges involving "
        "{operational_pressure}. Primary field obstacles include {hazard} while {env_challenge}, "
        "{tactical_modifier}. Required safeguard: {precaution}."
    ),
    (
        "Deployment order — {environment} zone: the expedition team will {objective} under "
        "level {difficulty} challenges ({difficulty_label}) driven by {operational_pressure}. "
        "Expect {hazard} and prepare for {env_challenge}, {tactical_modifier}. "
        "Before departure, {precaution}."
    ),
)
