"""Contrôle du Ned 1 avec PyNiryo. Fournit sort_one(fruit, x, y) (voir docs/interface.md).

Les hauteurs (z) sont dans le MÊME repère que celui affiché par Niryo Studio
(celui utilisé pour mesurer les ArUco).
"""
from pyniryo import NiryoRobot, PoseObject

ROBOT_IP = "10.10.10.10"
SPEED = 30                    # % vitesse max (prudent pour les tests)

# Orientation "pince vers le bas"
ROLL, PITCH, YAW = 0.0, 1.57, 0.0

Z_TABLE = 0.13                # z lu dans Studio quand la pince touche la table
Z_GRASP_OFFSET = 0.02         # prise à 2 cm au-dessus -> à régler avec une vraie pomme
Z_HOVER = 0.10                # survol : 10 cm au-dessus du point de prise

# Position d'attente (bras hors de l'image si possible) -> à ajuster
HOME = (0.15, 0.0, 0.30)

# Dépôt : pommes à GAUCHE du robot (+y), oranges à DROITE (-y) -> à ajuster
PLACE = {
    "apple":  (0.05, 0.25, 0.20),
    "orange": (0.05, -0.25, 0.20),
}


def pose(x, y, z):
    return PoseObject(x, y, z, ROLL, PITCH, YAW)


class Robot:
    def __init__(self, ip=ROBOT_IP):
        print(f"[robot] connexion à {ip} ...")
        self.r = NiryoRobot(ip)
        self.r.calibrate_auto()
        self.r.update_tool()
        self.r.set_learning_mode(False)
        self.r.set_arm_max_velocity(SPEED)
        print("[robot] prêt")

    def go_home(self):
        self.r.move_pose(pose(*HOME))

    def hover(self, x, y):
        self.r.move_pose(pose(x, y, Z_TABLE + Z_GRASP_OFFSET + Z_HOVER))

    def pick(self, x, y):
        self.r.pick_from_pose(pose(x, y, Z_TABLE + Z_GRASP_OFFSET))

    def place(self, fruit):
        self.r.place_from_pose(pose(*PLACE[fruit]))

    def sort_one(self, fruit, x, y):
        """Prend le fruit en (x, y), le dépose dans sa boîte, revient. Bloquant.
        Renvoie True si tout s'est bien passé, False sinon (ne lève pas d'exception)."""
        if fruit not in PLACE:
            print(f"[robot] pas de boîte pour '{fruit}'")
            return False
        try:
            self.pick(x, y)
            self.place(fruit)
            self.go_home()
            return True
        except Exception as e:
            print("[robot] erreur :", e)
            try:
                self.go_home()
            except Exception:
                pass
            return False

    def close(self):
        self.r.close_connection()
