#
#    Copyright (C) 2024-2026 sys4 AG
#    Author Boris Lohner bl@sys4.de
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU General Public License for more details.
#
#    You should have received a copy of the GNU General Public License
#    along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#

import unittest

from tlsrpt_reporter.mapping import _domain_match


class MyTestCase(unittest.TestCase):
    def test_domain_match_catch_all(self):
        for d in ["example.com", "example.com.", "com", ""]:
            self.assertTrue(_domain_match(d,"."))

    def test_domain_match_empty_pattern(self):
        for d in ["example.com", "example.com.", "com"]:
            self.assertFalse(_domain_match(d, ""))

    def test_domain_exact_match(self):
        for d in ["example.com", "example.com.", "com"]:
            pattern = "com"
            self.assertEqual(_domain_match(d, pattern), d == pattern)

    def test_domain_subdomain_match(self):
        tests = {"example.com": True,
                 "example.com.": True,
                 "example.com..": False,
                 "com": False,  # pure subdomain match
                 "com.": False,
                 "example.net": False,
                 "example.com.net": False,
                 "example.net.com": True,
                 }
        pattern = ".com"
        for d in tests.keys():
            self.assertEqual(_domain_match(d, pattern), tests[d])


if __name__ == '__main__':
    unittest.main()
