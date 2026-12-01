import csv, json, os, threading
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from std_msgs.msg import String

START = (-8.0, -5.0)
SHELF_Y = {1: -4.0, 2: -1.5, 3: 1.0, 4: 3.5}
PORTEE_Y = 1.4
X_MIN, X_MAX = -5.0, 5.0
CAISSE = (7.5, -3.0, 3.0, 2.4)
LETTRES = "abcdefgh"


def charger(chemin):
    produits = []
    with open(chemin, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            produits.append({"nom": r["nom"], "prix": int(r["prix_DA"]),
                             "rayon": int(r["rayon"]), "niveau": int(r["niveau"])})
    return produits


def produits_proches(x, y, produits):
    if not (X_MIN <= x <= X_MAX):
        return []
    res = [p for p in produits if abs(y - SHELF_Y[p["rayon"]]) <= PORTEE_Y]
    return sorted(res, key=lambda p: (p["rayon"], p["niveau"]))[: len(LETTRES)]


def a_la_caisse(x, y):
    cx, cy, w, d = CAISSE
    return abs(x - cx) <= w / 2 and abs(y - cy) <= d / 2


def ticket(panier, titre):
    lignes = ["", "=" * 38, f"  {titre}", "=" * 38]
    if not panier:
        lignes.append("  (panier vide)")
    for i, p in enumerate(panier, 1):
        lignes.append(f"  {i}. {p['nom']:<22}{p['prix']:>6} DA")
    lignes += ["-" * 38, f"  TOTAL{sum(p['prix'] for p in panier):>31} DA", "=" * 38, ""]
    return "\n".join(lignes)


class Panier(Node):
    def __init__(self):
        super().__init__("panier_smartcart")
        dossier = os.path.dirname(os.path.abspath(__file__))
        self.produits = charger(os.path.join(dossier, "products.csv"))
        self.panier, self.proches = [], []
        self.pos = None
        self.fin = False
        self.verrou = threading.Lock()
        self.create_subscription(Odometry, "/odom", self.on_odom, 10)
        self.pub = self.create_publisher(String, "/panier", 10)
        self.create_timer(0.3, self.maj)
        threading.Thread(target=self.clavier, daemon=True).start()
        print("\nPanier SmartCart DZ pret. Conduisez la caddie pres des rayons.")
        print("Commandes : une lettre (a, b, c...) = prendre le produit | annuler | vider | fin\n", flush=True)

    def on_odom(self, msg):
        p = msg.pose.pose.position
        self.pos = (START[0] + p.x, START[1] + p.y)

    def maj(self):
        if self.pos is None:
            return
        x, y = self.pos
        with self.verrou:
            nouveaux = produits_proches(x, y, self.produits)
            if [p["nom"] for p in nouveaux] != [p["nom"] for p in self.proches]:
                self.proches = nouveaux
                if nouveaux:
                    print("\n--- Produits a portee du lecteur RFID ---")
                    for l, p in zip(LETTRES, nouveaux):
                        print(f"  [{l}] {p['nom']:<22}{p['prix']:>6} DA")
                    print("Tapez la lettre puis Entree pour prendre un produit.", flush=True)
                else:
                    print("\n(aucun produit a portee)", flush=True)
            if a_la_caisse(x, y):
                if not self.fin:
                    self.fin = True
                    print(ticket(self.panier, "ARRIVEE A LA CAISSE - RECAPITULATIF"), flush=True)
            else:
                self.fin = False

    def publier(self):
        self.pub.publish(String(data=json.dumps(
            {"produits": [p["nom"] for p in self.panier], "total": sum(p["prix"] for p in self.panier)})))

    def clavier(self):
        while True:
            try:
                rep = input().strip().lower()
            except EOFError:
                return
            with self.verrou:
                if rep and rep in LETTRES and LETTRES.index(rep) < len(self.proches):
                    p = self.proches[LETTRES.index(rep)]
                    self.panier.append(p)
                    print(f"RFID lu : {p['nom']} - {p['prix']} DA")
                    print(ticket(self.panier, "MON PANIER"), flush=True)
                elif rep == "annuler" and self.panier:
                    r = self.panier.pop()
                    print(f"Retire : {r['nom']}")
                    print(ticket(self.panier, "MON PANIER"), flush=True)
                elif rep == "vider":
                    self.panier.clear()
                    print(ticket(self.panier, "MON PANIER"), flush=True)
                elif rep == "fin":
                    print(ticket(self.panier, "RECAPITULATIF DE LA COMMANDE"), flush=True)
                elif rep:
                    print("Commande inconnue. Lettre, annuler, vider ou fin.", flush=True)
                self.publier()


def main():
    rclpy.init()
    rclpy.spin(Panier())


if __name__ == "__main__":
    main()
