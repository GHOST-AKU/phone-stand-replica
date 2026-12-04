import unittest

from phone_stand.controller import MotorCommand, decide_command


class ControllerTests(unittest.TestCase):
    image_size = (500, 400)

    def test_face_left_of_dead_band(self):
        result = decide_command((20, 100, 120, 220), self.image_size)
        self.assertEqual(result.command, MotorCommand.LEFT)
        self.assertLess(result.horizontal_error, -0.2)

    def test_face_right_of_dead_band(self):
        result = decide_command((380, 100, 480, 220), self.image_size)
        self.assertEqual(result.command, MotorCommand.RIGHT)
        self.assertGreater(result.horizontal_error, 0.2)

    def test_face_inside_dead_band_stops(self):
        result = decide_command((210, 100, 310, 220), self.image_size)
        self.assertEqual(result.command, MotorCommand.NOTHING)
        self.assertAlmostEqual(result.horizontal_error, 0.04)

    def test_no_face_is_centered_and_stops(self):
        result = decide_command(None, self.image_size)
        self.assertEqual(result.command, MotorCommand.NOTHING)
        self.assertEqual(result.side, "CENTER")
        self.assertEqual(result.face_center, result.image_center)

    def test_exact_threshold_is_dead_band(self):
        # The source code uses strict < and > comparisons.
        result = decide_command((250, 100, 350, 220), self.image_size, threshold=0.2)
        self.assertEqual(result.command, MotorCommand.NOTHING)

    def test_invalid_image_size_is_rejected(self):
        with self.assertRaises(ValueError):
            decide_command(None, (0, 400))


if __name__ == "__main__":
    unittest.main()
