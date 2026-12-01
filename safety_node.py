import json, math, os
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry

SEUIL = 0.8
PORTEE = 4.0
AVANT = 0.42
START = (-8.0, -5.0)
ANGLES = [-0.12, -0.06, 0.0, 0.06, 0.12]


def rayon_boite(ox, oy, dx, dy, b):
    cx, cy, sx, sy = b
    tmin, tmax = 0.0, float("inf")
    for o, d, lo, hi in ((ox, dx, cx - sx / 2, cx + sx / 2), (oy, dy, cy - sy / 2, cy + sy / 2)):
        if abs(d) < 1e-9:
            if o < lo or o > hi:
                return None
        else:
            t1, t2 = (lo - o) / d, (hi - o) / d
            if t1 > t2:
                t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax:
                return None
    return tmin


def distance(x, y, yaw, boites):
    ox, oy = x + AVANT * math.cos(yaw), y + AVANT * math.sin(yaw)
    best = float("inf")
    for a in ANGLES:
        dx, dy = math.cos(yaw + a), math.sin(yaw + a)
        for b in boites:
            t = rayon_boite(ox, oy, dx, dy, b)
            if t is not None and t < best:
                best = t
    return best if best <= PORTEE else float("inf")


class Securite(Node):
    def __init__(self):
        super().__init__("securite_smartcart")
        chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), "obstacles.json")
        self.boites = json.load(open(chemin))
        self.get_logger().info(f"{len(self.boites)} obstacles charges")
        self.cmd = Twist()
        self.pos = None
        self.bloque = False
        self.create_subscription(Twist, "/cmd_vel_in", self.on_cmd, 10)
        self.create_subscription(Odometry, "/odom", self.on_odom, 10)
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.create_timer(0.05, self.boucle)

    def on_cmd(self, msg):
        self.cmd = msg

    def on_odom(self, msg):
        q = msg.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.pos = (START[0] + msg.pose.pose.position.x, START[1] + msg.pose.pose.position.y, yaw)

    def boucle(self):
        out = Twist()
        out.linear = self.cmd.linear
        out.angular = self.cmd.angular
        d = distance(*self.pos, self.boites) if self.pos else float("inf")
        obstacle = d < SEUIL
        if obstacle and out.linear.x > 0.0:
            out.linear.x = 0.0
        if obstacle != self.bloque:
            self.bloque = obstacle
            if obstacle:
                self.get_logger().warn(f"OBSTACLE detecte a {d:.2f} m -> arret")
            else:
                self.get_logger().info("Chemin libre")
        self.pub.publish(out)


def main():
    rclpy.init()
    rclpy.spin(Securite())


if __name__ == "__main__":
    main()
