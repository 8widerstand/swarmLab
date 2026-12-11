from swarmlab.robot import Robot


class Comms:
    def __init__(self, comm_range: float, enabled: bool = True):
        self.comm_range = comm_range
        self.enabled = enabled
        self.messages_sent = 0

    def deliver(self, robots: list[Robot]):
        if not self.enabled:
            return
        # Keyed by the robot object itself (identity), so duplicate robot_ids can't overwrite each other.
        messages = {robot: robot.create_message() for robot in robots}
        for sender in robots:
            for receiver in robots:
                if sender is receiver:
                    continue
                if sender.position.distance_to(receiver.position) <= self.comm_range:
                    receiver.receive_message(messages[sender])
                    self.messages_sent += 1
