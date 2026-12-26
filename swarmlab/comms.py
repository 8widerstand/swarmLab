import random

from swarmlab.robot import Robot


class Comms:
    def __init__(self, comm_range: float, enabled: bool = True, loss_rate: float = 0.0, seed: int = 0):
        self.comm_range = comm_range
        self.enabled = enabled
        self.messages_sent = 0
        self.seed = seed
        self.messages_lost = 0
        self.random_number = random.Random(self.seed)

        if not isinstance(loss_rate, bool) and 0 <= loss_rate <= 1:
            self.loss_rate = loss_rate
        else:
            raise ValueError("loss_rate must be between 0 and 1")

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
                    self.messages_sent += 1
                    if self.is_message_lost():
                        self.messages_lost += 1
                    else:
                        receiver.receive_message(messages[sender])

    def is_message_lost(self) -> bool:
        return self.random_number.random() < self.loss_rate
