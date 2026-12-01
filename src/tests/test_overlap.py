"""When do two slots overlap? Every combo of slot types, worked out by hand from the rules:

LEC MO = Mon/Wed/Fri, 1 hour      LEC TU = Tue/Thu, 1.5 hours
TUT MO = Mon/Wed, 1 hour          TUT TU = Tue/Thu, 1 hour      TUT FR = Fri only, 2 hours
Back to back (one ends exactly when the other starts) is NOT an overlap.
"""

import unittest

from model.slot import Slot


def lecture(day, time):
    return Slot("LEC", day, time, 1, 0, 0)


def tutorial(day, time):
    return Slot("TUT", day, time, 1, 0, 0)


# (first slot, second slot, should they overlap?, why)
cases = [
    (lecture("MO", "9:00"), tutorial("MO", "9:00"), True, "same hour on Mon and Wed"),
    (lecture("MO", "9:00"), tutorial("MO", "10:00"), False, "back to back"),
    (lecture("MO", "10:00"), tutorial("MO", "9:00"), False, "back to back, other way"),
    (lecture("MO", "9:00"), tutorial("FR", "8:00"), True, "lecture is Fri 9-10, lab Fri 8-10"),
    (lecture("MO", "8:00"), tutorial("FR", "8:00"), True, "Fri 8-9 inside Fri 8-10"),
    (lecture("MO", "10:00"), tutorial("FR", "8:00"), False, "lab ends Fri 10:00 as lecture starts"),
    (lecture("MO", "11:00"), tutorial("FR", "10:00"), True, "Fri 11-12 inside Fri 10-12"),
    (lecture("MO", "9:00"), tutorial("FR", "10:00"), False, "lecture ends Fri 10:00 as lab starts"),
    (lecture("MO", "19:00"), tutorial("FR", "18:00"), True, "Fri 19-20 inside Fri 18-20"),
    (lecture("MO", "20:00"), tutorial("FR", "18:00"), False, "lab ends Fri 20:00, lecture starts"),
    (lecture("MO", "8:00"), tutorial("TU", "8:00"), False, "MWF and TR never share a day"),
    (lecture("TU", "9:30"), tutorial("TU", "10:00"), True, "10-11 inside 9:30-11"),
    (lecture("TU", "9:30"), tutorial("TU", "9:00"), True, "9-10 overlaps 9:30-11"),
    (lecture("TU", "9:30"), tutorial("TU", "11:00"), False, "lecture ends at 11:00"),
    (lecture("TU", "9:30"), tutorial("TU", "8:00"), False, "tutorial ends at 9:00"),
    (lecture("TU", "8:00"), tutorial("TU", "9:00"), True, "9-10 overlaps 8-9:30"),
    (lecture("TU", "11:00"), tutorial("MO", "11:00"), False, "TR and MW"),
    (lecture("TU", "11:00"), tutorial("FR", "10:00"), False, "TR and Fri"),
    (lecture("TU", "17:00"), tutorial("TU", "18:00"), True, "18-19 overlaps 17-18:30"),
    (lecture("TU", "18:30"), tutorial("TU", "18:00"), True, "18-19 overlaps 18:30-20"),
    (lecture("MO", "9:00"), lecture("MO", "9:00"), True, "same lecture slot"),
    (lecture("MO", "9:00"), lecture("MO", "10:00"), False, "back to back lectures"),
    (lecture("TU", "8:00"), lecture("TU", "9:30"), False, "back to back TU lectures"),
    (lecture("MO", "9:00"), lecture("TU", "9:30"), False, "MWF and TR"),
    (tutorial("MO", "9:00"), tutorial("FR", "8:00"), False, "MW and Fri"),
    (tutorial("MO", "9:00"), tutorial("TU", "9:00"), False, "MW and TR"),
    (tutorial("FR", "8:00"), tutorial("FR", "10:00"), False, "back to back Fri labs"),
    (tutorial("TU", "18:00"), tutorial("TU", "18:00"), True, "same tutorial slot"),
]


class SlotOverlapTest(unittest.TestCase):
    def testEveryCase(self):
        for first, second, expected, reason in cases:
            with self.subTest(first=f"{first.kind} {first}", second=f"{second.kind} {second}"):
                self.assertEqual(first.overlaps(second), expected, msg=reason)

    def testOverlapIsTheSameBothWays(self):
        for first, second, expected, reason in cases:
            with self.subTest(first=f"{first.kind} {first}", second=f"{second.kind} {second}"):
                self.assertEqual(first.overlaps(second), second.overlaps(first), msg=reason)

    def testMeetingDaysAndLengths(self):
        # (kind, day, meeting days, minutes long)
        patterns = [
            ("LEC", "MO", {"M", "W", "F"}, 60),
            ("LEC", "TU", {"T", "R"}, 90),
            ("TUT", "MO", {"M", "W"}, 60),
            ("TUT", "TU", {"T", "R"}, 60),
            ("TUT", "FR", {"F"}, 120),
        ]

        for kind, day, days, length in patterns:
            with self.subTest(kind=kind, day=day):
                slot = Slot(kind, day, "8:00", 1, 0, 0)
                self.assertEqual(slot.days, days)
                self.assertEqual(slot.end - slot.start, length)


if __name__ == "__main__":
    unittest.main()
