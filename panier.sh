#!/bin/bash
cd "$(dirname "$0")"
source /opt/ros/jazzy/setup.bash
export GZ_IP=127.0.0.1
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 panier_node.py
