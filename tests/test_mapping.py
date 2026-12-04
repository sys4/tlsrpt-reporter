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

import io
import unittest
import logging
from tlsrpt_reporter.mapping import DestinationMap, MapActionAccept, MapActionDiscard, MapActionAppend, \
    MapActionReplace, InvalidDestinationScheme, MapParseError, MapActionRegexpTransform, _domain_match


class MyTestCase(unittest.TestCase):
    def setUp(self):
        line = 0
        self.dm=DestinationMap()
        line += 1
        self.dm.add_rua_mapping("domain", "accept.example.com",MapActionAccept(), line)
        line += 1
        self.dm.add_rua_mapping("domain", "replace.example.com",MapActionReplace(["https://replaced.org",]), line)
        line += 1
        self.dm.add_rua_mapping("domain", "discard.example.com",MapActionDiscard(), line)
        line += 1
        self.dm.add_rua_mapping("domain", "append.example.com",MapActionAppend(["https://appended.org",]), line)
        line += 1
        self.dm.add_rua_mapping("domain", "example.com",MapActionReplace(["directory:/completely.replaced",]), line)
        line += 1
        self.dm.add_rua_mapping("domain", "sample.org", MapActionRegexpTransform("example", "sample"), line)
        self.dm.add_rua_mapping("regexp", ".*sample.*", MapActionRegexpTransform("example", "anothersample"), line)
        self.logger = logging.getLogger()
        self.logger.setLevel(logging.DEBUG)
        #self.logger.addHandler(logging.StreamHandler(sys.stdout))

    def test_ruamap(self):
        """
        Test for correct rua map transformations
        """
        ruas = ["mailto:report@example.net", "https://report.example.net"]
        testcases = [{"dom":"accept.example.com", "rua":ruas},
                     {"dom": "replace.example.com", "rua": ["https://replaced.org",]},
                     {"dom": "discard.example.com", "rua": []},
                     {"dom": "append.example.com", "rua": ["mailto:report@example.net", "https://report.example.net", "https://appended.org"]},
                     {"dom": "example.com", "rua": ["directory:/completely.replaced",]},
                     {"dom": "example.org", "rua": ruas},
                     {"dom": "sample.org", "rua": ["mailto:report@sample.net", "https://report.sample.net"]},
                     {"dom": "subdomain.sample.org", "rua": ["mailto:report@anothersample.net", "https://report.anothersample.net"]},
                     ]
        i = 0
        for tc in testcases:
            i += 1
            with self.subTest(i=i):
                testrua = self.dm.map_destination(tc["dom"], ruas, self.logger)
                self.assertListEqual(tc["rua"], testrua)

    def test_pre_flight_check_valid(self):
        """
        Test valid report destinations that must pass pre_flight_check
        """
        valid_ruas = [["mailto:report@example.net", "https://report.example.net"],
                      ["mailto:report@example.net"],
                      ["https://report.example.net"],
                      [],
                      ];
        for rua in valid_ruas:
            is_valid = self.dm.pre_flight_check(rua)
            self.assertTrue(is_valid)

    def test_pre_flight_check_invalid(self):
        """
        Test invalid report destinations that must be caught in pre_flight_check
        """
        invalid_ruas = [["mailto:report@example.net", "https://report.example.net", "directory:/hacking/attempt"],
                        ["directory:/hacking/attempt"],
                        ["http://just.plain.http/is/invalid"],
                        ["mail:typo@not.valid"],
                        ["not.even.a.scheme"],
                        [""],
                        ];
        for rua in invalid_ruas:
            with self.assertRaises(InvalidDestinationScheme):
                is_valid = self.dm.pre_flight_check(rua)

    def test_parse_error_match_type(self):
        """
        Test for proper exception to be thrown for various parse errors
        """
        tests = {".subdomain.example" : "rua map line 1: Missing action",
                 ".subdomain.example ": "rua map line 1: Missing action",
                 ".subdomain.example WRONGACTION": "rua map line 1: Unknown action WRONGACTION",
                 ".subdomain.example REJECT": "rua map line 1: Unknown action REJECT",  # we use "DISCARD", not "REJECT"
                 ".subdomain.example ACCEPT unexpected_parameter":
                     "rua map line 1: Map action ACCEPT does not accept additional parameters",
                 ".subdomain.example DISCARD unexpected_parameter":
                     "rua map line 1: Map action DISCARD does not accept additional parameters",
                 ".subdomain.example APPEND": "rua map line 1: Map action APPEND needs additional parameters",
                 ".subdomain.example REPLACE": "rua map line 1: Map action REPLACE needs additional parameters",
                 ".subdomain.example REGEXP":
                     "rua map line 1: Map action REGEXP needs 2 additional parameters but got 0",
                 ".subdomain.example REGEXP onlyone":
                     "rua map line 1: Map action REGEXP needs 2 additional parameters but got 1",
                 ".subdomain.example REGEXP too many parameters":
                     "rua map line 1: Map action REGEXP needs 2 additional parameters but got 3",
                 "wrongtype:.subdomain.example ACCEPT": "rua map line 1: Unsupported match type 'wrongtype'",
                 }
        for cfgline in tests:
            description = tests[cfgline]
            dm = DestinationMap()
            mockfile = io.StringIO(cfgline)
            with self.assertRaises(MapParseError) as pe:
                dm.read_from_ios(mockfile, None, None)
            self.assertEqual(description, str(pe.exception))

    def test_clean_parsing(self):
        """
        Test for proper exception to be thrown for various parse errors
        """
        tests = [".subdomain.example ACCEPT",
                 ".subdomain.example DISCARD",
                 ".subdomain.example APPEND mailto:test@example.com",
                 ".subdomain.example REPLACE mailto:test@example.com",
                 ".subdomain.example REGEXP example sample",
                 "regexp:.*subdomain.* ACCEPT",
                 "regexp:.*subdomain.* DISCARD",
                 "regexp:.*subdomain.* APPEND mailto:test@example.com",
                 "regexp:.*subdomain.* REPLACE mailto:test@example.com",
                 "regexp:.*subdomain.* REGEXP example sample",
                 ]
        for cfgline in tests:
            dm = DestinationMap()
            mockfile = io.StringIO(cfgline)
            dm.read_from_ios(mockfile, mockfile, mockfile)
            self.assertEqual(len(dm.ruamap), 1)  # should contain the one rule parsed
            self.assertEqual(len(dm.httpmap), 0)  # should contain zero rules, no lines were left in mockfile
            self.assertEqual(len(dm.mailmap), 0)  # should contain zero rules, no lines were left in mockfile

    def test_domain_match(self):
        """
        Test the _domain_match function for proper handling of sub-domain patterns and trailing dots
        """
        domain = "many.sub.domains.example.com"
        patterns = ["many.sub.domains.example.com.",
                    "many.sub.domains.example.com",
                    ".sub.domains.example.com.",
                    ".sub.domains.example.com",
                    ".domains.example.com.",
                    ".domains.example.com",
                    ".example.com.",
                    ".example.com",
                    ".com.",
                    ".com",
                    ".",
                    "MANY.SUB.DOMAINS.EXAMPLE.COM",
                    ".SUB.DOMAINS.EXAMPLE.COM",
                    "mAny.sUb.dOmains.example.com",
                    ".sUb.dOmains.example.com.",
                    ]
        for pattern in patterns:
            self.assertTrue(_domain_match(domain, pattern), f"Pattern {pattern} should match {domain}")

    def test_domain_no_match(self):
        """
        Test the _domain_match function for proper handling of non-matching patterns
        """
        domain = "many.sub.domains.example.com"
        patterns = [".many.sub.domains.example.com.",  # leading dot only matches true sub-domains
                    ".many.sub.domains.example.com",
                    "sub.domains.example.com.",
                    "sub.domains.example.com",
                    "..",
                    "completely.different.pattern"
                    ]
        for pattern in patterns:
            self.assertFalse(_domain_match(domain, pattern), f"Pattern {pattern} should NOT match {domain}")


if __name__ == '__main__':
    unittest.main()
