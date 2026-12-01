# SmartCart DZ

Simulation d'un caddie de supermarché intelligent (RFID virtuel, détection d'obstacles, panier en DA) sous ROS 2 Jazzy et Gazebo Sim (Harmonic), dans un magasin avec produits algériens.

Auteur : Athmani Roumaissa Aïcha — Module PPP, RSI 4e année.

## Prérequis
Ubuntu 24.04, ROS 2 Jazzy, Gazebo Sim 8, ros-jazzy-ros-gz, ros-jazzy-teleop-twist-keyboard, Python 3 avec Pillow.

## Lancement
- Terminal 1 : `bash start.sh` (génère le magasin, lance Gazebo, le pont ROS 2, la sécurité et le clavier)
- Terminal 2 : `bash panier.sh` (RFID virtuel et panier)

Caddie : i avancer, k stop, j / l tourner, "," reculer.
Panier : taper la lettre du produit puis Entrée ; annuler, vider, fin.

## Contenu
- make_store.py : génération du magasin (SDF) et de obstacles.json
- safety_node.py : arrêt automatique à 0,8 m (capteur de distance virtuel)
- panier_node.py : RFID virtuel, panier, récapitulatif à la caisse
- products.csv : produits et prix (DA)

## État
Réalisé : magasin, caddie, sécurité, RFID virtuel, panier, caisse. Prévu : trajectoire automatique (jalon 3).
