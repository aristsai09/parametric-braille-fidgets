import unittest
import support
from encoding import ALPHABET, CAPITAL, LETTER, NUMBER, encode


class EncodingTests(unittest.TestCase):
    def test_alphabet(self):
        expected=["1","12","14","145","15","124","1245","125","24","245","13","123","134","1345","135","1234","12345","1235","234","2345","136","1236","2456","1346","13456","1356"]
        self.assertEqual(encode("abcdefghijklmnopqrstuvwxyz"),[[int(x) for x in dots] for dots in expected])

    def test_capitals_and_spaces(self):
        self.assertEqual(encode("A b"),[list(CAPITAL),[1],[],[1,2]])

    def test_digits(self):
        self.assertEqual(encode("1234567890"),[list(NUMBER)]+encode("abcdefghij"))

    def test_numeric_runs(self):
        self.assertEqual(encode("1 2"),[list(NUMBER),[1],[],list(NUMBER),[1,2]])

    def test_digit_to_letter(self):
        self.assertEqual(encode("1a"),[list(NUMBER),[1],list(LETTER),[1]])
        self.assertEqual(encode("1k"),[list(NUMBER),[1],[1,3]])

    def test_unsupported_input(self):
        for text in ("", " ", "é", "K", "1.2", "a\nb", None):
            with self.subTest(text=text),self.assertRaises(ValueError):
                encode(text)


if __name__=="__main__":
    unittest.main()
