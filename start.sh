#!/bin/bash
cd "$(dirname "$0")"
source /opt/ros/jazzy/setup.bash
export GZ_IP=127.0.0.1
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 make_store.py harmonic
gz sim -r --render-engine ogre algerian_store.sdf &
GZPID=$!
sleep 10
ros2 run ros_gz_bridge parameter_bridge \
  "/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist" \
  "/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry" &
BRPID=$!
sleep 2
python3 safety_node.py &
SAFEPID=$!
sleep 1
echo "=== i: avancer | k: STOP | j: gauche | l: droite | ,: reculer ==="
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r cmd_vel:=cmd_vel_in -p key_timeout:=0.0
kill $SAFEPID $BRPID $GZPID 2>/dev/null
