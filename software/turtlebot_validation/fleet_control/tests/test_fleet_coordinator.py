from __future__ import annotations

from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fleet_coordinator import bounded_turns, remote_python_command, ssh_command  # noqa: E402


class FleetCoordinatorTests(unittest.TestCase):
    def test_restore_turn_is_split_at_agent_bound(self) -> None:
        self.assertEqual(bounded_turns(-270.0), [-90.0, -90.0, -90.0])
        self.assertEqual(bounded_turns(135.0), [90.0, 45.0])
        self.assertEqual(bounded_turns(0.0), [])

    def test_remote_arguments_are_shell_quoted(self) -> None:
        car = {
            "working_directory": "fleet agent",
            "python": "python3",
            "ssh_target": "car-alias",
        }
        command = remote_python_command(car, "turn_agent.py", ["--degrees", "90; false"])
        self.assertIn("'fleet agent'", command)
        self.assertIn("'90; false'", command)

    def test_ssh_uses_strict_host_key_checking_without_embedded_key(self) -> None:
        car = {"ssh_target": "car-alias"}
        command = ssh_command(car, "true", None)
        self.assertIn("StrictHostKeyChecking=yes", command)
        self.assertNotIn("-i", command)
        self.assertEqual(command[-2:], ["car-alias", "true"])


if __name__ == "__main__":
    unittest.main()
