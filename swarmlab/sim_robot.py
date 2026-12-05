from swarmlab.robot import Robot


class SimRobot(Robot):
    def move(self, dt: float):
        self.position = self.position + self.velocity * dt
